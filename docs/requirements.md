# Requirements and verification matrix

Results come from the tests and simulations named in each row (re-run them to check). **SIM** = simulated,
**SIM-CAL** = simulated with radio values calibrated from our real two-phone test, **REAL** = real measurement,
**EST** = estimate, **INSP** = verified by inspection. Pass/fail is judged against the target as written. A pass
in simulation is not a field result.

| ID | Requirement | Target | How verified | Test file | Measured result | Pass/fail |
|---|---|---|---|---|---|---|
| R1 | Warning time | ≥ 95 % of crossings warned ≥ 3 s before the rider arrives | Monte Carlo, 2,000 crossings, GPS mode, receiver v1.2 | `sim/two_way.py` (two-way off = main GPS run), `sim/montecarlo.py` | SIM 99.55 % (99.15–99.76); SIM-CAL 98.05 % (97.35–98.57), unchanged by v1.2 | PASS |
| R2 | Correct side | ≥ 95 % of warnings name the true side | first WARN/URGENT side vs truth, 2,000 approaches | `sim/side_accuracy.py` | SIM-CAL 99.7 % (99.4–99.9) of 1,991 warnings; 5 said "ahead" | PASS |
| R3 | False alarms | ≤ 0.1 per crossing (parked and parallel-street bikes) | Monte Carlo, receiver v1.2 | `sim/two_way.py` | SIM 0.033; SIM-CAL 0.021 | PASS |
| R4 | Fewer close calls | ≥ 90 % fewer than no warning (193 per 1,000) | Monte Carlo, receiver v1.2 | `sim/two_way.py` | SIM 0.0 (−100 %); SIM-CAL 10.0 (−95 %; v1.1: 11.5) | PASS |
| R5 | Packet size | Advertising data ≤ 31 bytes (legacy BLE) | shared test vectors in 4 codecs | `protocol/test_vectors.json`, `protocol/c/test/test_packet.c` | vehicle with GPS 24 B, pedestrian 17 B, scan response 21 B | PASS |
| R6 | Offline operation | Warns with no internet, SIM card or server | code inspection + all tests run with no network | `packages/receiver-core`, `firmware/lib/hearme_receiver`, `tests/run_all_tests.py` | no network calls in the receiver or firmware | PASS (INSP) |
| R7 | Privacy | No identifier lasts > 10 min; pedestrian packet has no location or motion | vectors + decoder rejection cases + trace | `protocol/test_vectors.json`, `tests/traces/two_way_off_by_default.json` | rolling ID per 600 s epoch; decoders reject pedestrian packets with position, motion or flags (4 invalid vectors) | PASS |
| R8 | Same behaviour on every platform | Python = TypeScript = C receiver output | 18 traces × 7 configs | `tests/cross_language/run_all.py` | all identical (incl. new `stopped_at_crossing`); Kotlin rider alert = Python on `two_way_rider_alert` | PASS |
| R9 | Latency | Packet on air → speech starts ≤ 1 s | budget: measured where possible | `docs/stress/latency.md`, `packages/receiver-core/scripts/bench.ts`, `apps/lab/e2e/tts_latency.mjs` | ≈ 66 ms laptop (receiver 0.015 ms and TTS start 13 ms measured); ≈ 0.5 s phone worst case (EST) | PASS (part EST) |
| R10 | Busy junction | ≥ 95 % warned ≥ 3 s with 100 HearMe vehicles in range | BLE channel stress test, 2,000 crossings per point | `sim/stress.py` | SIM-CAL N=100: 96.4 % (10 Hz), 98.0 % (adaptive). First N below 95 %: 200 (10 Hz), 500 (adaptive) | PASS |
| R11 | Fast detection | Median time to first packet of a new vehicle ≤ 0.2 s (N ≤ 100) | stress test | `sim/stress.py` | SIM-CAL 65–80 ms median, 95th pct 0.92–1.09 s | PASS |
| R12 | Range | Phone-to-phone reception ≥ 40 m | two-phone field test (Android → iPhone) | `analysis/phone_test.py`, `docs/field_test/results_real.md` | REAL: heard to about 70 m in hand | PASS |
| R13 | Wristband battery | ≥ 2 days with a realistic day (2 h walking) | datasheet-based budget; duty cycle chosen by simulation; v1.3 cell 300 mAh (v1.2: 150–200 mAh) | `analysis/power_calc.py`, `sim/wrist_duty.py`, `docs/sustainability.md` | EST v1.2 firmware (60/100 ms scan, motion gating, crossing boost, light sleep) on the v1.3 300 mAh cell: 55.1 h = 2.30 days; 48.5 h = 2.02 days as built (no light sleep in the Arduino core, 1 % margin). Was 1.15 / 1.53 days on 150 / 200 mAh | PASS (EST; not measured) |
| R14 | Parked beacon drain | < 1 mW from the vehicle battery | datasheet-based budget; ignition switches the buck EN (schematic v1.2) | `analysis/power_calc.py`, `docs/schematics/vehicle_beacon.py` | EST 4.5 µA = 0.16 mW at 36 V (typ); 63 µA = 2.3 mW at datasheet worst-case leakage; 0.03 % of a 36 V 10 Ah pack per month | PASS (typ, EST; not measured) |
| R15 | Accessibility | 0 serious / critical axe-core issues on every page | axe-core, WCAG 2.0/2.1 A + AA, 8 page states | `apps/lab/e2e/axe.mjs`, `apps/lab/e2e/phone.mjs` | before 14 serious → after 0 (and 0 in Urdu RTL) | PASS |
| R16 | Languages | Alerts in ≥ 5 languages incl. right-to-left; text fallback without a voice | e2e | `apps/lab/e2e/phone.mjs` | EN, AR, UR, HI, FR; RTL for AR/UR; text-only fallback shown when no voice | PASS (UR/HI/FR texts are drafts) |
| R17 | Cost per unit | ≤ $10 at 10k units | BOM with vendor price ranges | `docs/bom.md` | EST: beacon $2.4–5.3 (no GPS), $3.9–7.8 (GPS); wristband $2.9–5.0 (v1.3, 300 mAh cell); phone app and rider SDK $0 | PASS (EST) |
| R18 | Two-way warning | Off by default; fewer close calls when used | trace + Monte Carlo (rider reaction = assumption), receiver v1.2 | `tests/traces/two_way_off_by_default.json`, `sim/two_way.py` | off by default: yes. SIM-CAL per 1,000: off 10.0, slow down 5.0, give way 1.5, mixed 6.5 (all fewer). SIM default radio: off 0.0, slow down 8.0, give way 2.0, mixed 7.5 (all more: longer waits, more 90 s forced crossings) | PARTIAL |
| R19 | Minimum beacon signal | Received ≥ −64.9 dBm at 1 m (≥ +4 dB over the calibrated phone, ≈ +5 dBm transmit), so warned ≥ 3 s stays ≥ 95 % with 20 dB body/pocket blocking | calibrated Monte Carlo, GPS mode, receiver v1.2, 2,000 crossings per point, integer-dB bisection | `sim/beacon_margin.py`, `docs/sensitivity/beacon_margin.md` | SIM-CAL: phone (Android TX_POWER_HIGH, +1 dBm) measured −68.9 dBm at 1 m = **4 dB short**; dedicated beacon +10 dBm ≈ −59.9 dBm (EST, +5 dB margin; not measured). No signal level fixes 10 m GPS error (94.4 % even at +40 dB) | PARTIAL (beacon PASS EST; phones FAIL) |

Summary (v1.3): 17 pass, 2 partial (R18, R19), 0 fail, of 19. R13 now passes on an estimate with a 300 mAh cell (the 2-day target is unchanged). R19 was added from the sensitivity analysis. R2, R10, R11 were measured with v1.1; v1.2 only keeps an existing warning longer, so the first-warning results do not change.

Sensitivity (`docs/sensitivity/sensitivity.md`): R1 holds at the base assumptions only. At a realistic worst value of beacon power (−8 dB: 36.5 %), body blocking (20 dB: 73.7 %) or GPS error (10 m RMS: 88.8 %) warned ≥ 3 s falls below 95 %, so R1 must be confirmed in the pilot. With a dedicated +10 dBm beacon (legacy 1M or LE Coded) the power and body-blocking worst cases pass (≥ 98.7 %); 10 m GPS error still fails (94.65 % legacy, 94.2 % Coded) and no signal level fixes it (`docs/sensitivity/beacon_margin.md`).

Not yet verified at all: real blind users, real riders, a busy real junction, iPhone background scanning, battery
measurements on our own boards.
