# Requirements and verification matrix

Results come from the tests and simulations named in each row (re-run them to check). **SIM** = simulated,
**SIM-CAL** = simulated with radio values calibrated from our real two-phone test, **REAL** = real measurement,
**EST** = estimate, **INSP** = verified by inspection. Pass/fail is judged against the target as written. A pass
in simulation is not a field result.

| ID | Requirement | Target | How verified | Test file | Measured result | Pass/fail |
|---|---|---|---|---|---|---|
| R1 | Warning time | ≥ 95 % of crossings warned ≥ 3 s before the rider arrives | Monte Carlo, 2,000 crossings, GPS mode | `sim/montecarlo.py`, `analysis/phone_test.py` | SIM 99.6 % (99.1–99.8); SIM-CAL 98.1 % | PASS |
| R2 | Correct side | ≥ 95 % of warnings name the true side | first WARN/URGENT side vs truth, 2,000 approaches | `sim/side_accuracy.py` | SIM-CAL 99.7 % (99.4–99.9) of 1,991 warnings; 5 said "ahead" | PASS |
| R3 | False alarms | ≤ 0.1 per crossing (parked and parallel-street bikes) | Monte Carlo | `sim/montecarlo.py` | SIM 0.036; SIM-CAL 0.020 | PASS |
| R4 | Fewer close calls | ≥ 90 % fewer than no warning (193 per 1,000) | Monte Carlo | `sim/montecarlo.py` | SIM 0.0 (−100 %); SIM-CAL 11.5 (−94 %) | PASS |
| R5 | Packet size | Advertising data ≤ 31 bytes (legacy BLE) | shared test vectors in 4 codecs | `protocol/test_vectors.json`, `protocol/c/test/test_packet.c` | vehicle with GPS 24 B, pedestrian 17 B, scan response 21 B | PASS |
| R6 | Offline operation | Warns with no internet, SIM card or server | code inspection + all tests run with no network | `packages/receiver-core`, `firmware/lib/hearme_receiver`, `tests/run_all_tests.py` | no network calls in the receiver or firmware | PASS (INSP) |
| R7 | Privacy | No identifier lasts > 10 min; pedestrian packet has no location or motion | vectors + decoder rejection cases + trace | `protocol/test_vectors.json`, `tests/traces/two_way_off_by_default.json` | rolling ID per 600 s epoch; decoders reject pedestrian packets with position, motion or flags (4 invalid vectors) | PASS |
| R8 | Same behaviour on every platform | Python = TypeScript = C receiver output | 17 traces × 7 configs | `tests/cross_language/run_all.py` | all identical; Kotlin rider alert = Python on `two_way_rider_alert` | PASS |
| R9 | Latency | Packet on air → speech starts ≤ 1 s | budget: measured where possible | `docs/stress/latency.md`, `packages/receiver-core/scripts/bench.ts`, `apps/lab/e2e/tts_latency.mjs` | ≈ 66 ms laptop (receiver 0.015 ms and TTS start 13 ms measured); ≈ 0.5 s phone worst case (EST) | PASS (part EST) |
| R10 | Busy junction | ≥ 95 % warned ≥ 3 s with 100 HearMe vehicles in range | BLE channel stress test, 2,000 crossings per point | `sim/stress.py` | SIM-CAL N=100: 96.4 % (10 Hz), 98.0 % (adaptive). First N below 95 %: 200 (10 Hz), 500 (adaptive) | PASS |
| R11 | Fast detection | Median time to first packet of a new vehicle ≤ 0.2 s (N ≤ 100) | stress test | `sim/stress.py` | SIM-CAL 65–80 ms median, 95th pct 0.92–1.09 s | PASS |
| R12 | Range | Phone-to-phone reception ≥ 40 m | two-phone field test (Android → iPhone) | `analysis/phone_test.py`, `docs/field_test/results_real.md` | REAL: heard to about 70 m in hand | PASS |
| R13 | Wristband battery | ≥ 1 day of typical walking on 150–200 mAh | datasheet-based budget | `analysis/power_calc.py`, `docs/sustainability.md` | EST: 0.9–1.2 days walking pattern; only 1.5–2.0 h of the firmware's continuous scanning | **FAIL** (needs duty-cycled scan or a low-power SoC) |
| R14 | Parked beacon drain | < 1 mW from the vehicle battery | datasheet-based budget | `analysis/power_calc.py` | EST: prototype 116–213 mW (GPS left on); production design 0.5–4.8 mW | **FAIL** (prototype) |
| R15 | Accessibility | 0 serious / critical axe-core issues on every page | axe-core, WCAG 2.0/2.1 A + AA, 8 page states | `apps/lab/e2e/axe.mjs`, `apps/lab/e2e/phone.mjs` | before 14 serious → after 0 (and 0 in Urdu RTL) | PASS |
| R16 | Languages | Alerts in ≥ 5 languages incl. right-to-left; text fallback without a voice | e2e | `apps/lab/e2e/phone.mjs` | EN, AR, UR, HI, FR; RTL for AR/UR; text-only fallback shown when no voice | PASS (UR/HI/FR texts are drafts) |
| R17 | Cost per unit | ≤ $10 at 10k units | BOM with vendor price ranges | `docs/bom.md` | EST: beacon $2.4–5.3 (no GPS), $3.9–7.8 (GPS); wristband $2.7–4.7; phone app and rider SDK $0 | PASS (EST) |
| R18 | Two-way warning | Off by default; fewer close calls when used | trace + Monte Carlo (rider reaction = assumption) | `tests/traces/two_way_off_by_default.json`, `sim/two_way.py` | off by default: yes. SIM-CAL close calls 11.5 → 1.5 if warned riders give way, but 15.5 if they only slow down | PARTIAL |

Not yet verified at all: real blind users, real riders, a busy real junction, iPhone background scanning, battery
measurements on our own boards.
