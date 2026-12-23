"""Lay the drawn lines of sources/traces.csv on the roads of OpenStreetMap.

Writes build/work/lines.json: run -> line. For every 20 m of the drawn line the script looks at the streets nearby, and it picks
the drive that stays closest to the drawing and is not longer than it has to be. Driving against a one-way street is possible
but expensive: sometimes the map and the drawing disagree.
"""
import csv
import heapq
import json
import math
from collections import defaultdict
from pathlib import Path

from roadnet import RoadNet, haversine

ROOT = Path(__file__).resolve().parents[1]
STEP, NEAR, SIGMA, BETA = 20, 45, 9, 6
WRONG = 4  # a metre against the traffic counts as four


def resample(points):
    out, left = [points[0]], STEP
    for a, b in zip(points, points[1:]):
        length = haversine(a, b)
        while length and left <= length:
            f = left / length
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            left += STEP
        left -= length
    return out + [points[-1]]


class Match:
    def __init__(self):
        self.R = RoadNet()
        self.out = defaultdict(dict)
        for a, row in self.R.adj.items():
            for b, _, w in row:
                self.out[a][b] = haversine(self.R.coord[a], self.R.coord[b])
        self.right = {(a, b) for a in self.out for b in self.out[a]}
        for a, b in list(self.right):
            self.out[b].setdefault(a, self.out[a][b] * WRONG)
        self.grid = defaultdict(set)
        for a in list(self.out):
            for b in self.out[a]:
                p, q = self.R.coord[a], self.R.coord[b]
                for k in range(int(self.length(a, b) // 40) + 2):
                    f = min(1, k * 40 / max(1, self.length(a, b)))
                    self.grid[self.cell((p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f))].add((a, b))
        self.memo = {}

    def length(self, a, b):
        return haversine(self.R.coord[a], self.R.coord[b])

    @staticmethod
    def cell(p):
        return int(p[0] // 0.0006), int(p[1] // 0.0006)

    def candidates(self, at):
        x, y = self.cell(at)
        found = []
        for a, b in {e for i in (-1, 0, 1) for j in (-1, 0, 1) for e in self.grid[x + i, y + j]}:
            p, q = self.R.coord[a], self.R.coord[b]
            kx, ky = 111270, 110600
            ax, ay, dx, dy = (at[0] - p[0]) * kx, (at[1] - p[1]) * ky, (q[0] - p[0]) * kx, (q[1] - p[1]) * ky
            f = max(0, min(1, (ax * dx + ay * dy) / (dx * dx + dy * dy or 1)))
            off = math.hypot(ax - f * dx, ay - f * dy)
            if off <= NEAR:
                found.append((off, a, b, f))
        return sorted(found)[:14]

    def reach(self, start, limit=450):
        if start not in self.memo:
            best, prev, heap = {start: 0}, {}, [(0, start)]
            while heap:
                d, n = heapq.heappop(heap)
                if d > best[n]:
                    continue
                for m, c in self.out[n].items():
                    if d + c < min(limit, best.get(m, 1e9)):
                        best[m], prev[m] = d + c, n
                        heapq.heappush(heap, (d + c, m))
            self.memo[start] = best, prev
        return self.memo[start]

    def drive(self, u, v):
        """Cost in metres from a place on one edge to a place on another."""
        (_, a, b, f), (_, c, d, g) = u, v
        if (a, b) == (c, d) and g >= f:
            return (g - f) * self.out[a][b]
        gap = self.reach(b)[0].get(c)
        return None if gap is None else (1 - f) * self.out[a][b] + gap + g * self.out[c][d]

    def line(self, points):
        points = resample(points)
        rows = [(p, self.candidates(p)) for p in points]
        far = [p for p, c in rows if not c]
        rows = [(p, c) for p, c in rows if c]
        cost, back = [(o / SIGMA) ** 2 for o, *_ in rows[0][1]], []
        for (p, us), (q, vs) in zip(rows, rows[1:]):
            step, new, frm = haversine(p, q), [], []
            for v in vs:
                options = [(cost[i] + abs(r - step) / BETA, i) for i, u in enumerate(us) if cost[i] < 1e8 and (r := self.drive(u, v)) is not None]
                best = min(options, default=(1e9, 0))
                new.append(best[0] + (v[0] / SIGMA) ** 2)
                frm.append(best[1])
            assert min(new) < 1e8, ("no drive", p, q)
            cost = new
            back.append(frm)
        i = min(range(len(cost)), key=cost.__getitem__)
        path = [i]
        for frm in reversed(back):
            path.append(frm[path[-1]])
        edges = [c[i] for (_, c), i in zip(rows, reversed(path))]
        spot = lambda e: tuple(self.R.coord[e[1]][k] + (self.R.coord[e[2]][k] - self.R.coord[e[1]][k]) * e[3] for k in (0, 1))
        nodes = [edges[0][1], edges[0][2]]
        for u, v in zip(edges, edges[1:]):
            if u[1:3] == v[1:3] and v[3] >= u[3]:
                continue
            leg, n = [], v[1]
            prev = self.reach(u[2])[1]
            while n != u[2]:
                leg.append(n)
                n = prev[n]
            nodes += leg[::-1] + [v[2]]
        nodes = [n for i, n in enumerate(nodes) if i == 0 or n != nodes[i - 1]]
        # spikes of a few metres to and fro
        i = 1
        while i < len(nodes) - 1:
            if nodes[i - 1] == nodes[i + 1] and self.length(nodes[i - 1], nodes[i]) < 25:
                del nodes[i:i + 2]
                i = max(1, i - 1)
            else:
                i += 1
        wrong = [(a, b) for a, b in zip(nodes, nodes[1:]) if (a, b) not in self.right]
        coords = [spot(edges[0])] + [self.R.coord[n] for n in nodes[1:-1]] + [spot(edges[-1])]
        out = [coords[0]] + [q for p, q in zip(coords, coords[1:]) if haversine(p, q) > 0.5]
        return out, wrong, far, max(e[0] for e in edges), sum(e[0] for e in edges) / len(edges)


def main():
    traces = defaultdict(list)
    with (ROOT / "sources/traces.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            traces[r["run"]].append((float(r["lon"]), float(r["lat"])))
    M, result = Match(), {}
    km = lambda line: sum(haversine(a, b) for a, b in zip(line, line[1:])) / 1000
    for run, points in traces.items():
        line, wrong, far, worst, mean = M.line(points)
        result[run] = dict(line=[(round(x, 6), round(y, 6)) for x, y in line])
        names = defaultdict(float)
        for a, b in wrong:
            names[next((M.R.ways[w].get("name", "?") for m, _, w in M.R.adj[b] if m == a), "?")] += M.length(a, b)
        print(f"{run:8} drawn {km(points):5.1f} km, line {km(line):5.1f} km, beside it {mean:4.1f} m (most {worst:3.0f}), no street near {len(far)} points {[(round(p[1], 5), round(p[0], 5)) for p in far[:3]]}, against one-way:", {k: round(v) for k, v in names.items()})
    (ROOT / "build/work").mkdir(parents=True, exist_ok=True)
    (ROOT / "build/work/lines.json").write_text(json.dumps(result))


if __name__ == "__main__":
    main()
