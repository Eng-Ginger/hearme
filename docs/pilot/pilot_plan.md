# Pilot corridor plan from OpenStreetMap (Ajman University)

**OSM data can be incomplete or out of date. Every site below must be checked on foot before any beacon is ordered.**
Data © OpenStreetMap contributors (ODbL), extract of 2026-12-04T13:08:20Z. Re-run: `python analysis/pilot_osm.py --refresh`.
Interactive map: https://hearme-lab.vercel.app/pilot.html. Static map: `docs/pilot/pilot_map.png`.

## What OSM has within 3.5 km of the campus

| Feature | Count |
|---|---|
| Pedestrian crossings (OSM nodes merged within 40 m, so a divided road counts once) | 134 (from 346 nodes) |
| of which signalled (tagged, or within 30 m of a traffic-signal node) | 4 |
| Bus stops | **0** (none mapped; Ajman has bus routes, so stops must be surveyed) |
| Schools and kindergartens | 43 |
| Gates and entrances on the campus fence | 11 |

Only 4 traffic-signal nodes are mapped in the whole area, and 269 crossing nodes carry no crossing type, so "unsignalled" below means *not mapped as signalled*. Some will turn out to have signals.

## Corridor choice

Rule: a 2.5 km stretch of one named main road that passes a campus gate, scored by (1) unsignalled crossings within 300 m of a school or bus stop, then (2) all unsignalled crossings, then (3) schools. Every road near a gate was tried with the window moved in 100 m steps.

| Road (best window) | Unsignalled crossings | of which near a school/stop | Schools within 300 m |
|---|---|---|---|
| **Sheikh Ammar Bin Hummaid Street** (chosen) | 8 | 2 | 2 |
| University Street | 16 | 0 | 0 |
| Al Imam Ahmed Bin Hanbel Street | 3 | 0 | 8 |

**Chosen: Sheikh Ammar Bin Hummaid Street**, 2.5 km, from 25.39352, 55.50083 to 25.41348, 55.51252. It has the most unsignalled crossings near schools (2), 8 unsignalled crossings in all, 2 schools within 300 m, and passes the campus gate.

## Beacons

| Item | Count |
|---|---|
| Unsignalled crossings | 8 |
| Bus stops (none in OSM) | 0 |
| School gates | 2 |
| Campus gate | 1 |
| **Fixed beacons** | **11** |

The 8 unsignalled crossings sit at 3 junctions. One beacon per junction (BLE range ≥ 40 m, R12) would need only 6 fixed beacons; the count above keeps one beacon per crossing arm. Signalled crossings get no beacon.

## Pilot budget (ESTIMATE, USD; same table as `docs/pilot_budget.md` and the written submission)

| Item | Qty | Unit | Total |
|---|---|---|---|
| Retrofit vehicle beacons with GPS | 50 | $12–24 | $600–1,200 |
| Stop / crossing / gate beacons with enclosures | 11 | $30–60 | $330–660 |
| Wristbands | 20 | $10–19 | $200–380 |
| Android test phones | 4 | $150 | $600 |
| Fitting and mounting | 1 | $1,000 | $1,000 |
| Ethics approval, permits and insurance | 1 | $1,000 | $1,000 |
| Compensation for 20 participants | 1 | $2,000 | $2,000 |
| Orientation-and-mobility instructors and sighted guides | 1 | $1,500 | $1,500 |
| Subtotal | | | $7,230–8,340 |
| Contingency 15 % | | | $1,085–1,251 |
| **Total** | | | **$8,315–9,591** |

At volume the fixed beacons would cost $33–110 (`docs/bom.md`). Prices are estimates, not quotes.

## Sites (check each on site)

| # | Type | Beacon | Lat, lon | OSM tag / name | Near school |
|---|---|---|---|---|---|
| 1 | crossing | yes | 25.398311, 55.504447 | crossing=zebra |  |
| 2 | crossing | yes | 25.398559, 55.504833 | crossing=zebra | Al Rashidyah School for Secondary Education |
| 3 | crossing | yes | 25.399008, 55.504565 | crossing=zebra | Al Rashidyah School for Secondary Education |
| 4 | crossing | yes | 25.40935, 55.508629 | crossing=zebra |  |
| 5 | crossing | yes | 25.409145, 55.509112 | crossing=not tagged |  |
| 6 | crossing | yes | 25.409721, 55.508841 | crossing=zebra |  |
| 7 | crossing | yes | 25.409516, 55.509305 | crossing=zebra |  |
| 8 | crossing | yes | 25.414525, 55.511367 | crossing=not tagged |  |
| 9 | school gate | yes | 25.403523, 55.503262 | (unnamed school) |  |
| 10 | school gate | yes | 25.399798, 55.507161 | Al Rashidyah School for Secondary Education |  |
| 11 | campus gate | yes | 25.410459, 55.507324 | Ajman University gate |  |
