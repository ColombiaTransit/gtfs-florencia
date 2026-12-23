# Where the data comes from

| Source | What | Rights |
|---|---|---|
| Route maps of CyberBus on [cyberbus.com.co](https://www.cyberbus.com.co/mapas.php): [1](https://www.google.com/maps/d/viewer?mid=11vwLU_xQx7osut0cHWGni6Ldv3xOW1VB), [3](https://www.google.com/maps/d/viewer?mid=11l8ukSbp-tjhYcE5wguAxhEZPodKKk1m), [5](https://www.google.com/maps/d/viewer?mid=1RD3ui1cGWtpUuRX4gFyN9kxIViDUjBfd), [9](https://www.google.com/maps/d/viewer?mid=1b9AhJyNQcigBKZaxq_rBAv2kRH2Amc6Y), [11](https://www.google.com/maps/d/viewer?mid=19diq0mgpBCV7MDnfHdOJQapiNb7PrALy), [12](https://www.google.com/maps/d/viewer?mid=16Bu4ioUZg9UL-RVf-WmoOuZeUPshTZmR), [13-14](https://www.google.com/maps/d/viewer?mid=1z40Xd59FM188FhjhFhBpKyfYCXia0sLo). Downloaded 23 December 2026 | Where the buses drive | public on the website of the company, no licence given |
| [CulturaVial](https://culturavial.net/2026/01/20/asi-estan-las-tarifas-de-transporte-publico-para-20-ciudades-y-municipios-de-colombia-en-2026/), 20 January 2026 | Fare in the city | facts from the news |
| [Wikipedia](https://es.wikipedia.org/wiki/Florencia_(Caquet%C3%A1)) | Which company runs which route | CC BY-SA, only read |
| [Tribunal Administrativo del Caquetá](https://www.ramajudicial.gov.co/documents/118935662/119625631/18001333300320170015901.pdf/2ab09b33-62a1-4ac7-b77d-73a72a147d52), 24 August 2022 | CyberBus keeps its licence; 70 vehicles in 2015 | public document |
| [OpenStreetMap](https://www.openstreetmap.org/copyright), 23 December 2026, in `sources/osm/` | Streets, one-way streets, names, places | ODbL |

The maps say that routes 1, 5 and 9 were awarded in tender LPOAJC 018 of 2019, and routes 12 and 13-14 in LPOAJC 010 of 2016.

## Tables

- `routes.csv`: from `sources/routes.csv`. Hours and headways are guesses.
- `shapes.csv`: the streets that fit the drawn lines, made by `scripts/build_lines.py` from `sources/traces.csv`.
- `patterns.csv`, `stops.csv`: made by `scripts/make_tables.py`. All stops are estimated.
- The fare is in `scripts/build_gtfs.py`.

## How the lines were made

`scripts/import_traces.py` copies the drawn lines to `sources/traces.csv`. `scripts/build_lines.py` looks every 20 m for the streets within 45 m, and picks the drive that stays closest to the drawing. The result is 2 to 5 m beside the drawing on average, 44 m at most, and never against a one-way street.

- Route 1 is one line for both ways on the map; it is cut at Villa del Recreo. The map also has a second line for the way back, which is not used.
- Route 3 is one line too, cut at Calle 16 in the centre. As drawn it goes against the one-way streets for 2.2 km; the other way round for 0 km. The feed uses the other way round.
- The descriptions of the maps of routes 9 and 13-14 are copies of those of routes 1 and 12, so they were not used.
- `sources/places.csv` says for each end where its name comes from.
