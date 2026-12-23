import csv
import math
import sys
import unittest
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_gtfs as b


def dist(a, c):
    return math.hypot((a[0] - c[0]) * 110600, (a[1] - c[1]) * 111030)


class FeedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = b.build(date(2026, 12, 23))
        cls.stops = {s["stop_id"]: (float(s["stop_lat"]), float(s["stop_lon"])) for s in cls.t["stops"]}
        cls.lines, cls.patterns = defaultdict(list), defaultdict(list)
        for p in cls.t["shapes"]:
            cls.lines[p["shape_id"]].append((float(p["shape_dist_traveled"]), float(p["shape_pt_lat"]), float(p["shape_pt_lon"])))
        for r in b.read("patterns"):
            cls.patterns[r["pattern_id"]].append(r)
        cls.traces = defaultdict(list)
        with (ROOT / "sources/traces.csv").open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                cls.traces[r["run"]].append((float(r["lat"]), float(r["lon"])))

    def test_routes(self):
        self.assertEqual([r["route_short_name"] for r in self.t["routes"]], ["1", "3", "5", "9", "11", "12", "13-14"])
        self.assertEqual(set(self.lines), {f"{r['route_id']}_{w}" for r in self.t["routes"] for w in "01"})

    def test_lines_follow_the_maps(self):
        self.assertEqual(set(self.traces), set(self.lines))
        for pid, trace in self.traces.items():
            line = [p[1:] for p in self.lines[pid]]
            for at in trace:
                near = 1e9
                for p, q in zip(line, line[1:]):
                    ax, ay, dx, dy = (at[1] - p[1]) * 111270, (at[0] - p[0]) * 110600, (q[1] - p[1]) * 111270, (q[0] - p[0]) * 110600
                    f = max(0, min(1, (ax * dx + ay * dy) / (dx * dx + dy * dy or 1)))
                    near = min(near, math.hypot(ax - f * dx, ay - f * dy))
                self.assertLess(near, 50, (pid, at))
            drawn = sum(dist(p, q) for p, q in zip(trace, trace[1:]))
            self.assertAlmostEqual(self.lines[pid][-1][0] / drawn, 1, delta=0.05, msg=pid)

    def test_distances(self):
        for pid, line in self.lines.items():
            for p, q in zip(line, line[1:]):
                self.assertLess(abs(dist(p[1:], q[1:]) - (q[0] - p[0])), 6, pid)
            stops = [float(s["shape_dist_traveled"]) for s in self.patterns[pid]]
            self.assertEqual((stops[0], stops[-1]), (0, line[-1][0]), pid)
            for x, y in zip(stops, stops[1:]):
                self.assertTrue(90 < y - x < 1400, (pid, y - x))

    def test_stops_lie_beside_their_line(self):
        for pid, stops in self.patterns.items():
            line = self.lines[pid]
            for s in stops:
                d = float(s["shape_dist_traveled"])
                i = next((k for k, p in enumerate(line) if p[0] >= d), len(line) - 1)
                p, q = line[max(0, i - 1)], line[i]
                f = (d - p[0]) / (q[0] - p[0]) if q[0] > p[0] else 0
                at = (p[1] + (q[1] - p[1]) * f, p[2] + (q[2] - p[2]) * f)
                self.assertLess(dist(at, self.stops[s["stop_id"]]), 65 if s in (stops[0], stops[-1]) else 35, (pid, s["stop_id"]))

    def test_directions_belong_together(self):
        for r in self.t["routes"]:
            out, back = self.lines[r["route_id"] + "_0"], self.lines[r["route_id"] + "_1"]
            self.assertLess(dist(out[-1][1:], back[0][1:]), 100, r["route_id"])
            self.assertLess(dist(out[0][1:], back[-1][1:]), 100, r["route_id"])

    def test_speeds_are_plausible(self):
        for pid, stops in self.patterns.items():
            speed = self.lines[pid][-1][0] / int(stops[-1]["run_seconds"]) * 3.6
            self.assertTrue(15.5 < speed < 26, (pid, speed))
            times = [int(s["run_seconds"]) for s in stops]
            self.assertEqual(times, sorted(set(times)), pid)

    def test_names(self):
        for s in self.t["stops"]:
            self.assertNotRegex(s["stop_name"], r"(?i)^\s*$|\s{2}|[-,]$|(?-i:[A-ZÑ]{9,})")
        self.assertTrue(all(t["trip_headsign"] for t in self.t["trips"]))

    def test_calendar_and_headways(self):
        self.assertEqual(Counter(f["trip_id"] for f in self.t["frequencies"]), Counter(t["trip_id"] for t in self.t["trips"]))
        for f in self.t["frequencies"]:
            self.assertTrue(20 * 60 <= f["headway_secs"] <= 90 * 60, f)
        self.assertEqual({r["date"] for r in self.t["calendar_dates"] if r["exception_type"] == 1}, {"20261225", "20270101", "20270111", "20270322"})
        self.assertEqual({s["stop_id"] for s in self.t["stop_times"]}, set(self.stops))

    def test_fares(self):
        self.assertEqual([p["amount"] for p in self.t["fare_products"]], ["2800.00"])
        networks = {r["route_id"]: r["network_id"] for r in self.t["route_networks"]}
        self.assertEqual({k for k, v in networks.items() if v == "urbana"}, {"1", "3", "9", "11", "12", "13-14"})
        self.assertEqual([r["network_id"] for r in self.t["fare_leg_rules"]], ["urbana"])


if __name__ == "__main__":
    unittest.main()
