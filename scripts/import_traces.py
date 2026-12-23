"""Copy the lines of the route maps of Cyberbus (KML from Google My Maps) to sources/traces.csv.

Usage: python scripts/import_traces.py FOLDER_WITH_KML
The maps are listed in data/PROVENANCE.md. Runs: 0 is away from the first place in the name of the route.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# file name part, placemark -> run
RUNS = {("Ruta_1_", "Línea 1"): "1_loop", ("Ruta_3_", "Ruta 3"): "3_loop", ("Ruta_5_", "Inicio Florencia - EP Las Heliconias"): "5_0", ("Ruta_5_", "Retorno"): "5_1",
        ("Ruta_9_", "Retorno"): "9_0", ("Ruta_9_", "Inicio"): "9_1", ("Ruta_11_", "Ruta 11 Hacia Villa Monica"): "11_0", ("Ruta_11_", "Ruta 11 Hacia la Gloria"): "11_1",
        ("Ruta_12_", "Inicio"): "12_0", ("Ruta_12_", "Retorno"): "12_1", ("Ruta_13_", "Inicio desde Ruta 13 hacia la Ruta14"): "13-14_0", ("Ruta_13_", "Retorno"): "13-14_1"}
SPLIT = {"1_loop": lambda p: p[1], "3_loop": lambda p: -p[0]}  # one line for both ways: cut at the far end (north, west)


def main(folder):
    runs = {}
    for file in sorted(Path(folder).glob("*.kml*")):
        for mark in re.findall(r"<Placemark>(.*?)</Placemark>", file.read_text(encoding="utf-8"), re.S):
            run = next((r for (f, n), r in RUNS.items() if f in file.name and n == re.search("<name>(.*?)</name>", mark)[1]), None)
            if run:
                runs[run] = [tuple(map(float, x.split(",")[:2])) for x in re.search("<coordinates>(.*?)</coordinates>", mark, re.S)[1].split()]
    assert len(runs) == len(RUNS), sorted(set(RUNS.values()) - set(runs))
    runs["3_loop"].reverse()  # as drawn it goes against the one-way streets in the centre and round the roundabout; the other way round it fits
    for loop, far in SPLIT.items():
        points = runs.pop(loop)
        i = max(range(len(points)), key=lambda k: far(points[k]))
        runs[loop.replace("loop", "0")], runs[loop.replace("loop", "1")] = points[:i + 1], points[i:]
    with (ROOT / "sources/traces.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["run", "sequence", "lat", "lon"])
        for run in sorted(runs, key=lambda r: (int(re.match(r"\d+", r)[0]), r)):
            w.writerows([run, i, round(y, 5), round(x, 5)] for i, (x, y) in enumerate(runs[run], 1))


if __name__ == "__main__":
    main(sys.argv[1])
