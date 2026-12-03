# Latency budget: packet on air → spoken alert starts

Every row is marked **MEASURED** (we ran it), **CALCULATED** (from the BLE spec or our code) or **ESTIMATE**
(no measurement; typical published or engineering value). The alert is a spoken sentence; the wristband and
phone vibration are triggered by the same event, before speech.

| # | Step | Time | Type | How |
|---|---|---|---|---|
| 1 | Wait for the beacon's next advertising event after the vehicle crosses the warning threshold | 0–110 ms, mean 55 ms | CALCULATED | 100 ms interval + 0–10 ms advDelay (SPEC; BLE Core v5.3 Vol 6 Part B 4.4.2.2) |
| 1b | Same, including lost packets (collisions, scan gaps, weak signal): time to first received packet | median 65–80 ms, 95th pct 0.9–1.1 s (N ≤ 100 vehicles) | SIMULATED | `sim/stress.py`, `docs/stress/stress_test.md` |
| 2 | Packet airtime | 0.32 ms | CALCULATED | 40 bytes at 1 Mbit/s |
| 3 | Phone Bluetooth controller → Android/iOS → app scan callback (report delay 0) | 5–20 ms | ESTIMATE | not measured on our phones |
| 4 | Filter + decision (decode, MAC check, track update, geometry, alert level) | 0.015 ms (TypeScript), 0.009 ms (Python) per packet; phone ≈ 0.05 ms | MEASURED on a laptop (`packages/receiver-core/scripts/bench.ts`, 2,888 trace packets); phone = ESTIMATE (≈ 3× slower CPU) |
| 5 | Filter delay in GPS mode | 0 ms | CALCULATED | the first packet whose time-to-reach is under the threshold raises the warning (no averaging on this path). RSSI-only mode needs 3 packets: +200 ms |
| 6 | Event → speech queue (UI thread, next frame) | 0–16 ms | ESTIMATE | one 60 Hz frame |
| 7 | Text-to-speech start (`speechSynthesis.speak()` → `start` event) | median 13 ms, first call 76 ms | MEASURED (Chromium, Windows voice "Microsoft George", 12 runs, `apps/lab/e2e/tts_latency.mjs`) |
| 7b | Same on Android phone TTS | 100–300 ms | ESTIMATE | not measured |
| 8 | Audio output buffer until sound leaves the speaker / earbuds | 20–50 ms wired/phone speaker; 100–200 ms Bluetooth earbuds | ESTIMATE |

## Totals

| Case | Total |
|---|---|
| Packet on air → speech starts, laptop browser (steps 2–8, measured where possible) | **≈ 0.3 + 10 + 0.02 + 0 + 8 + 13 + 35 ≈ 66 ms** |
| Same, plus the wait for the next packet (step 1, mean) | **≈ 120 ms** |
| Phone, worst estimate without lost packets (110 + 0.3 + 20 + 0.05 + 16 + 300 + 50) | **≈ 0.5 s** (with Bluetooth earbuds ≈ 0.65 s) |
| Phone, 95th percentile including lost packets (1.1 s + the rest) | **≈ 1.5 s** |

HearMe warns when the rider is about 9 s away (7 m road ÷ 1 m/s + 2 s margin). Even the worst case above uses
under a fifth of that. The simulated lead times already include steps 1–5 (the receiver runs on simulated packet
times); steps 6–8 are not simulated, so real lead times are about 0.1–0.5 s shorter than the simulated ones.
