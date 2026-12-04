# Pilot budget (estimate)

**All figures are ESTIMATES in USD** for planning only: hardware from `docs/bom.md` (prototype-quantity
prices, upper end), labour and services from typical local rates. They are not quotes.

Pilot design (from `docs/limitations.md`, section 4): stage 1 on a closed course, then stage 2 on one
real corridor (a campus gate or school crossing plus a bus stop) with up to 50 equipped vehicles,
10 stop/crossing beacons and 20 blind or low-vision participants over about three months.

| # | Item | Quantity | Unit (est.) | Total (est.) |
|---|---|---|---|---|
| 1 | Vehicle beacons, retrofit with GPS (prototype price, upper end) | 50 | $24 | $1,200 |
| 2 | Stop / crossing / gate beacons | 10 | $20 | $200 |
| 3 | Wristbands (prototype price, upper end) | 30 | $19 | $570 |
| 4 | Loaner Android phones for participants without one | 10 | $150 | $1,500 |
| 5 | Rider-phone beacons through an operator's app (SDK) | — | $0 hardware | $0 |
| 6 | Installation and fleet onboarding (0.5 h per vehicle) | 25 h | $20/h | $500 |
| 7 | Field-test kit (measuring wheel, cones, hi-vis, first-aid kit) | 1 | $150 | $150 |
| 8 | Participant compensation (3 sessions each) | 60 sessions | $30 | $1,800 |
| 9 | Co-design workshops with blind associations (venue, accessible materials, transport) | 3 | $300 | $900 |
| 10 | Sighted guides / spotters | 20 days | $60/day | $1,200 |
| 11 | Ethics review and insurance (varies by institution) | 1 | $1,000 | $1,000 |
| 12 | Data analysis and reporting (team time) | — | in kind | $0 |
| | **Subtotal** | | | **$9,020** |
| 13 | Contingency (15 %) | | | $1,353 |
| | **Total (estimate)** | | | **≈ $10,400** |

**Minimal version (≈ $3,200, estimate):** stage 1 only, on a closed course: 10 vehicle beacons ($240),
10 wristbands ($190), 2 loaner phones ($300), kit ($150), 10 participants × 1 session ($300),
1 workshop ($300), spotters 5 days ($300), ethics/insurance ($1,000), 15 % contingency (≈ $420); subtotal $2,780.

What drives cost: people (compensation, guides, workshops) more than hardware. A rider-phone pilot
with an operator's app replaces most vehicle beacons at zero hardware cost.

What to measure is listed in `docs/limitations.md` (section 4):
detection range, warning lead time, false alarms per hour, battery life, usability.

**Real corridor (v1.3):** `docs/pilot/pilot_plan.md` picks Sheikh Ammar Bin Hummaid Street next to Ajman University from OpenStreetMap: 11 fixed beacons (8 unsignalled crossings, 2 school gates, 1 campus gate; OSM has no bus stops mapped there) instead of the 10 assumed above, so beacon hardware is $1,420 vs $1,400 (estimate, to be checked on site).
