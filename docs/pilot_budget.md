# Pilot budget (estimate)

**All figures are ESTIMATES in USD** for planning only, not quotes. This is the same table as in the written
submission and in `docs/pilot/pilot_plan.md`; both are generated from `analysis/pilot_osm.py` (`BUDGET`), and
`python tools/reproduce.py --check` fails if the totals drift apart.

Pilot design (from `docs/limitations.md`, section 4): stage 1 on a closed course, then stage 2 on one real corridor:
**Sheikh Ammar Bin Hummaid Street by Ajman University** (`docs/pilot/pilot_plan.md`, from OpenStreetMap), with
50 equipped vehicles, **11 fixed beacons** (8 unsignalled crossings, 2 school gates, 1 campus gate; OSM has no bus
stops mapped there) and 20 blind or low-vision participants over about three months.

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

Rider-phone beacons through an operator's app (SDK) add no hardware. Data analysis and reporting are team time (in kind).

What drives cost: people (compensation, instructors and guides, fitting) more than hardware: beacons and
wristbands are $1,130–2,240 of the subtotal. The fixed-beacon count must be confirmed on foot; one beacon per
junction instead of per crossing arm would need 6 instead of 11 (−$150 to −$300).

What to measure is listed in `docs/limitations.md` (section 4): detection range, warning lead time, false alarms
per hour, battery life, usability, plus the beacon signal at 1 m and body loss (R19).
