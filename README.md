# GTFS Florencia

GTFS feed for the city buses (*busetas*) of CyberBus in Florencia, Caquetá, Colombia: routes 1, 3, 5, 9, 11, 12 and 13-14.

**Download:** https://github.com/ColombiaTransit/gtfs-florencia/releases/latest/download/gtfs-florencia.zip

This feed is unofficial. The lines are from the maps of the company. Stops, hours, passing times and headways are estimates. The routes of the other two companies (4/7, 6 and 10) are missing. The [release notes](https://github.com/ColombiaTransit/gtfs-florencia/releases/latest) list all assumptions.

## Building and releasing

```sh
pip install 'holidays>=0.60,<1'
python scripts/build_gtfs.py
```

This writes `build/gtfs-florencia.zip` from the tables in `data/`. The calendar covers three months from the build date; use `--start` for another date. [PROVENANCE.md](data/PROVENANCE.md) describes every table and how it was made.

*Build and validate GTFS* does the same with tests and the MobilityData validator. *Release GTFS* publishes the feed when the data or scripts change on `main`, and every month to extend the calendar. The download address stays the same.

## Changing a route

- **Names, hours or headway:** `sources/routes.csv`, then run `python scripts/make_tables.py`.
- **Lines:** download the KML files of the maps to one folder and run `python scripts/import_traces.py FOLDER`, or change `sources/traces.csv` by hand. Then run `python scripts/build_lines.py` and `python scripts/make_tables.py`. The numbers of the stops can change.

## Next steps

- Ask CyberBus whether the maps are up to date, and for the hours and headways.
- Find the streets of routes 4/7, 6 and 10. They may be in the papers of tender LPOAJC 018 of 2019 or in Resolución 0031 of 2011.
- Check the fare of 2026, also for route 5.
