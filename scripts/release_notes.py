"""Check the built feed and print the release notes in Markdown."""
import csv
import io
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/ColombiaTransit/gtfs-florencia"


def main(directory):
    notices = json.loads((directory / "validation/report.json").read_text())["notices"]
    count = lambda level: sum(n.get("totalNotices", 0) for n in notices if n.get("severity") == level)
    if count("ERROR"):
        raise SystemExit("Validator errors; refusing release")
    with zipfile.ZipFile(directory / "gtfs-florencia.zip") as z:
        rows = lambda name: list(csv.DictReader(io.StringIO(z.read(name + ".txt").decode())))
        routes, stops, info = rows("routes"), rows("stops"), rows("feed_info")[0]
    with (ROOT / "data/routes.csv").open(encoding="utf-8", newline="") as f:
        known = {r["route_id"]: r for r in csv.DictReader(f)}
    day = lambda d: f"{d[:4]}-{d[4:6]}-{d[6:]}"
    table = "\n".join(f"| {r['route_short_name']} | {r['route_long_name']} | {k['start']}-{k['end']} | {k['headway_min']} |" for r in routes for k in [known[r["route_id"]]])
    print(f"""GTFS feed for the city buses (*busetas*) of CyberBus in Florencia, Caquetá. Unofficial: made by ColombiaTransit, not by the municipality or the company.

**The lines are from the maps on the website of CyberBus, which may be some years old. Stops, hours, passing times and headways are estimates. Use this feed to see which bus goes where, not when it comes.**

**Download:** {REPO}/releases/latest/download/gtfs-florencia.zip

Valid from {day(info['feed_start_date'])} to {day(info['feed_end_date'])}. {len(routes)} lines, {len(stops)} stops. MobilityData validator: errors 0, warnings {count('WARNING')}.

## Assumptions

- **Lines:** the [route maps of CyberBus](https://www.cyberbus.com.co/mapas.php), laid on the streets of OpenStreetMap. We could not confirm that all routes still run like this in 2026.
- **Route 13-14:** CyberBus has one map for routes 13 and 14: a bus starts as one and comes back as the other. The feed has them as one line. The names of its ends, Torasso and Monserrate, are ours, after the nearest schools on the map.
- **Route 3:** the drawing goes against the traffic in the centre. The feed has the line the other way round, which fits all one-way streets.
- **Route 5** goes to the prison Las Heliconias. Its headway is a guess of 60 minutes.
- **Headways:** nothing is published. The feed has 20 minutes on all city routes, as a guess. That takes about 23 buses; CyberBus reported 70 vehicles in 2015.
- **Hours:** 6:00-19:00, and 6:00-18:00 on route 5, as a guess.
- **Sundays and public holidays:** 1.5 times the headway, as a guess. Saturdays are the same as working days.
- **Travel times:** 16 km/h in the city, stops included, and 32 km/h on the roads west of the river.
- **Stops:** no list is published. Stops are placed about every 300 m, and every 800 m outside the city.
- **Fare:** COP 2,800 on the city routes, [the fare of March 2025, still valid in January 2026](https://culturavial.net/2026/01/20/asi-estan-las-tarifas-de-transporte-publico-para-20-ciudades-y-municipios-de-colombia-en-2026/). It may have gone up since. The fare of route 5 is higher, but we do not know the amount, so the feed has none.

## Not in the feed

- Routes 6 and 10 (Cootranscaquetá) and 4/7 (Coomotor Florencia): we found no description of their streets.
- Buses to other towns.

## Routes

The headway is for working days.

| Route | Name | Hours | Every (min) |
|---|---|---|---|
{table}

Corrections are welcome as an [issue]({REPO}/issues), in Spanish or English. [PROVENANCE.md]({REPO}/blob/main/data/PROVENANCE.md) describes the sources.

Contains data © OpenStreetMap contributors, available under the [ODbL](https://www.openstreetmap.org/copyright).

> **En español:** feed no oficial de las busetas de CyberBus en Florencia, Caquetá. Los recorridos son los de los mapas publicados por la empresa y pueden haber cambiado. Los paraderos, el horario, las horas de paso y las frecuencias son estimados. Faltan las rutas 6, 10 y 4/7 de las otras empresas.""")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
