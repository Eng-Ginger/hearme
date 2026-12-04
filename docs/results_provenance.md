# Results provenance

Every key number in the submission, the script that produces it and the output file it is read from.
Re-run everything: `python tools/reproduce.py` (full, ~30 min) or `python tools/reproduce.py --quick` (all generators with tiny
samples in a temporary copy, then this table is checked against the committed files; also run by CI on every push).
Labels: SIM = simulated, SIM-CAL = simulated with radio calibrated from our real phone test, REAL = measured, EST = estimate.

| Number in the submission | Meaning | Value now | Script | Output file |
|---|---|---|---|---|
| 98.05 % | Warned ≥ 3 s, GPS mode, phone-calibrated radio, receiver v1.2 (R1) | 98.05 | `sim/two_way.py` | `docs/results/two_way.json` |
| 10.0 | Close calls per 1,000 crossings, same run (R4) | 10.0 | `sim/two_way.py` | `docs/results/two_way.json` |
| 193 | Close calls per 1,000 with no warning (baseline) | 193 | `sim/montecarlo.py` | `docs/results/results.json` |
| 99.55 % | Warned ≥ 3 s, GPS mode, default (uncalibrated) radio, receiver v1.2 | 99.55 | `sim/two_way.py` | `docs/results/two_way.json` |
| 70 m | Real two-phone range (Android → iPhone, in hand): farthest distance with packets (R12, REAL) | 70 | `analysis/phone_test.py (data: docs/field_test/results.csv)` | `docs/field_test/results_real.md` |
| 95 % at 300 vehicles | Warned ≥ 3 s with 300 HearMe vehicles in range, adaptive rate (busy junction) | 95.45 | `sim/stress.py` | `docs/stress/stress_results.json` |
| 99.7 % | Warnings that name the correct side (R2) | 99.7 | `sim/side_accuracy.py` | `docs/results/side_accuracy.json` |
| $1.17 | Cost per protected person, Dubai, impact calculator defaults (EST) | 1.17 | `tools/impact_numbers.ts` | `docs/impact_numbers.json` |
| 54,000 | Upfront cost, Dubai, impact calculator defaults: $53,640 ≈ $54k (EST) | 54000 | `tools/impact_numbers.ts` | `docs/impact_numbers.json` |
| 2.3 days | Wristband battery, 300 mAh, v1.2 firmware, 2 h walking day (R13, EST) | 2.3 | `analysis/power_calc.py` | `docs/power_calc.json` |
| 17 of 19 | Requirements passing (2 partial: R18, R19; 0 fail) | 17 of 19 | `(table) docs/requirements.md` | `docs/requirements.md` |
| −64.9 dBm (R19) | Minimum received signal at 1 m for ≥ 95 % warned with 20 dB body blocking (+4 dB over the calibrated phone) | -64.9 | `sim/beacon_margin.py` | `docs/sensitivity/beacon_margin.json` |
| 94.65 % | Dedicated +10 dBm beacon, 10 m GPS error: the one worst case still below 95 % | 94.65 | `sim/beacon_margin.py` | `docs/sensitivity/beacon_margin.json` |
| sensitivity base | Sensitivity base: warned ≥ 3 s % (must equal R1) | 98.05 | `sim/sensitivity.py` | `docs/sensitivity/sensitivity.json` |
| sensitivity top | Assumption that moves warned ≥ 3 s the most | Beacon transmit power (dB vs calibrated): 36.45 % (worst) to 99.45 % (best) | `sim/sensitivity.py` | `docs/sensitivity/sensitivity.json` |
| 11 fixed beacons | Pilot corridor fixed beacons (8 unsignalled crossings + 0 bus stops + 2 school gates + 1 campus gate) | 11 | `analysis/pilot_osm.py` | `docs/pilot/sites.json` |
| $8,315–9,591 | Pilot total incl. 15 % contingency, 11 fixed beacons (EST); same total in pilot_budget.md and pilot_plan.md | $8,315–9,591 | `analysis/pilot_osm.py` | `docs/pilot/sites.json, docs/pilot_budget.md, docs/pilot/pilot_plan.md` |

## Sensitivity (SIM-CAL, one factor at a time, 2,000 crossings per point)

| Assumption | Worst / base / best | Warned ≥ 3 s worst / best | Close calls per 1,000 worst / best |
|---|---|---|---|
| Walking speed (mean, m/s) | 0.75 / 1.0 / 1.2 | 98.15 / 98.1 % | 25.0 / 8.0 |
| Rider speed (km/h) | 25-35 / 20-30 / 15-25 | 97.2 / 98.85 % | 16.5 / 4.5 |
| GPS error, phone and vehicle (RMS m) | 10 / 4 / 2 | 88.8 / 99.5 % | 39.0 / 9.0 |
| Packet loss | 40 % / 10 % / 2 % | 97.1 / 98.65 % | 9.5 / 10.5 |
| Body / pocket blocking (dB) | 20 / 10 / 4 | 73.7 / 99.3 % | 60.5 / 2.0 |
| Beacon transmit power (dB vs calibrated) | -8 / 0 / +8 | 36.45 / 99.45 % | 119.0 / 1.5 |
| Road width (two lanes, m) | 9 / 7 / 6 | 95.9 / 98.3 % | 16.0 / 8.5 |
| Rider traffic (per hour) | 600 / 200 / 60 | 97.95 / 97.85 % | 64.5 / 2.5 |

## Every generator, in run order

| Script | Full run | Quick run |
|---|---|---|
| `analysis/phone_test.py` | `(defaults)` | `--n 40` |
| `sim/montecarlo.py` | `(defaults)` | `--quick` |
| `sim/report.py` | `(defaults)` | `(defaults)` |
| `sim/plots.py` | `(defaults)` | `(defaults)` |
| `sim/compare_v1_v2.py` | `(defaults)` | `(defaults)` |
| `sim/two_way.py` | `(defaults)` | `--n 40` |
| `sim/side_accuracy.py` | `(defaults)` | `--n 60` |
| `sim/stress.py` | `--trials 2000` | `--trials 20` |
| `sim/wrist_duty.py` | `(defaults)` | `--trials 20` |
| `sim/sensitivity.py` | `(defaults)` | `--n 40` |
| `sim/beacon_margin.py` | `(defaults)` | `--n 20` |
| `sim/gen_city_data.py` | `(defaults)` | `(defaults)` |
| `sim/make_traces.py` | `(defaults)` | `(defaults)` |
| `analysis/power_calc.py` | `(defaults)` | `(defaults)` |
| `analysis/pilot_osm.py` | `(defaults)` | `(defaults)` |
| `docs/schematics/vehicle_beacon.py` | `(defaults)` | `(defaults)` |
| `docs/schematics/wristband.py` | `(defaults)` | `(defaults)` |
| `tools/impact_numbers.ts` (npx tsx) | (defaults) | (defaults) |

Fixed seeds: Monte Carlo `mc_params.SEED` = 20270101 (every crossing derives its own SeedSequence), stress test 20271203.
OSM pilot data is a cached extract (`docs/pilot/osm_raw.json`); `--refresh` downloads a new one, which can change the counts.
Listening-test results are live data from real people (`/listen-results.html`, `python tools/listening_csv.py`), not reproduced.
