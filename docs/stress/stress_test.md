# Busy-junction stress test (SIMULATED)

**How many HearMe vehicles can be in radio range of one pedestrian's phone before warnings fail?**
Everything here is simulated. The radio values come from our real two-phone field test. Code: `sim/stress.py`, raw
results: `docs/stress/stress_results.json`, 2,000 crossings per point, seed 20271203.

![Stress test](stress_test.png)

## Results

N = HearMe vehicles in radio range: 1 critical rider approaching the crossing and N−1 others (30 % parked with the
beacon on, 70 % riding on the junction's other streets 25–40 m away).

- **Packets received**: share of the packets strong enough to be heard that survive collisions and scan gaps, for
  vehicles within 25 m (N = 1 has no other vehicle that close).
- **Detection**: time from a random moment to the first received packet of a vehicle within 25 m (= time to detect a
  vehicle that just appeared).
- **Warned ≥ 3 s**: the real receiver (`sim/receiver.py`, GPS mode, phone profile) warned about the critical rider at
  least 3 s before it reached the crossing (Wilson 95 % CI).

| N | 10 Hz, v1.1 receiver: packets received | detection median | detection 95th pct | warned ≥ 3 s | adaptive: beacon rate | adaptive: packets received | detection median | detection 95th pct | warned ≥ 3 s |
|---|---|---|---|---|---|---|---|---|---|
| 1 | — | — | — | 98.2% (97.6–98.7) | 10.00 Hz | — | — | — | 98.4% (97.8–98.9) |
| 10 | 93.1% | 65 ms | 0.92 s | 98.2% (97.6–98.7) | 10.00 Hz | 93.0% | 69 ms | 0.97 s | 98.2% (97.5–98.7) |
| 25 | 90.3% | 68 ms | 1.07 s | 98.4% (97.7–98.8) | 10.00 Hz | 90.4% | 67 ms | 0.89 s | 98.2% (97.6–98.7) |
| 50 | 85.9% | 73 ms | 0.94 s | 98.5% (97.8–98.9) | 10.00 Hz | 85.8% | 73 ms | 0.97 s | 97.8% (97.0–98.3) |
| 100 | 77.8% | 79 ms | 1.05 s | 96.4% (95.5–97.1) | 10.00 Hz | 77.8% | 80 ms | 1.09 s | 98.0% (97.3–98.6) |
| 200 | 64.4% | 95 ms | 1.37 s | 91.1% (89.8–92.3) | 7.87 Hz | 69.4% | 111 ms | 1.43 s | 97.5% (96.7–98.1) |
| 300 | 54.1% | 121 ms | 1.68 s | 86.4% (84.8–87.8) | 5.24 Hz | 68.9% | 165 ms | 1.80 s | 95.5% (94.4–96.3) |
| 500 | 39.9% | 196 ms | 2.59 s | 70.5% (68.5–72.5) | 4.00 Hz | 63.3% | 234 ms | 2.22 s | 93.8% (92.7–94.8) |

- **Warned ≥ 3 s drops below 95 %** first at **N = 200** with fixed 10 Hz beacons (N = 100: 96.4 %,
  N = 200: 91.1 %) and at **N = 500** with the adaptive mode (N = 300: 95.5 %,
  CI 94.4–96.3 %; N = 500: 93.8 %).
- Even with one vehicle the result is about 98 %, not 100 %: with the real-phone radio values and the phone in a
  pocket, a far-lane rider is sometimes heard too late. This matches the calibrated Monte Carlo (98.1 %).
- Two things fail at high N with fixed 10 Hz: (1) collisions (only 40 % of packets survive
  at N = 500); (2) the phone's 32-track table fills with near parked bikes, and the old rule keeps the nearest
  tracks, so a far approaching rider is admitted late. The adaptive mode fixes (2) completely (`priority_admit`)
  and roughly halves the collision loss at N = 500.

## Model

| Item | Value | Source |
|---|---|---|
| Advertising | 3 channels per event, 100 ms + advDelay 0–10 ms | HearMe SPEC; BLE Core v5.3 Vol 6 Part B 4.4.2.2 |
| Airtime (LE 1M, 8 µs/byte) | packet 320 µs (24-byte AdvData), scan request 176 µs, scan response 296 µs, T_IFS 150 µs | BLE Core v5.3 Vol 6 Part B 2.1, 2.3 |
| Gap between channel copies | 0.75 ms | ASSUMPTION |
| Phone scanning | window = interval = 4096 ms (100 % duty), one channel per window; active scan: one scan request per new beacon, phone deaf during the exchange | Android SCAN_MODE_LOW_LATENCY (AOSP ScanManager) |
| Collision | overlapping packets on the same channel both lost, unless the wanted one is ≥ 6 dB stronger | ASSUMPTION (capture threshold) |
| Radio channel | −68.9 dBm at 1 m, n = 1.37, 4.2 dB scatter (0.8 s correlation), pocket body loss 10 dB, sensitivity −95 dBm | REAL field test (`docs/field_test/`) + `sim/params.py` |
| Other loss | 5 % random | ASSUMPTION: Wi-Fi coexistence and other 2.4 GHz traffic |
| Receiver | `sim/receiver.py`, GPS mode, phone profile, 32 tracks, 10 Hz tick, phone GPS error | real receiver code |
| Critical rider | 20–30 km/h from 130 m, near or far lane | `sim/params.py` |
| Not modelled | other BLE devices (earbuds, watches, phones), other scanning phones sending scan requests, Wi-Fi interference beyond the 5 %, buildings blocking the signal | limitations |

### Adaptive mode (new, optional, SPEC v1.3 "Busy junctions")

1. **Beacons slow down.** Each beacon counts other HearMe vehicle beacons heard in the last 3 s and advertises every
   `clamp(round(neighbours × 0.64 ms), 100, 250)` ms (10 Hz down to 4 Hz). This keeps the load per channel near
   0.5 packets per airtime, the best point for random access. Below 157 neighbours nothing changes.
   Implemented in the firmware (`firmware/src/vehicle_beacon/main.cpp`, passive scan 30 ms every 300 ms,
   `HEARME_ADAPTIVE_RATE=1`), the Android rider SDK (`HearMeBeacon.setNeighbourCount`, fed by `HearMeRiderScanner` with the number of HearMe vehicle beacons heard in the last 3 s)
   and the codecs (`hm_adaptive_interval_ms`, `HearMeCodec.adaptiveIntervalMs`, `hearme_protocol.adaptive_interval_ms`),
   with shared test vectors (`protocol/test_vectors.json` → `adaptive_interval`). The simulation assumes every
   beacon hears all N−1 others.
2. **The receiver keeps the most dangerous tracks.** `priority_admit` (receiver-core config, Python = TypeScript = C,
   cross-language trace `priority_admit_busy`): when the table is full, a newcomer is judged by its first packet's
   geometry, and tracks are ranked by alert level, then "approaching", then time to reach (or distance). A far
   approaching rider now replaces a near parked bike. Default off (v1.1 behaviour unchanged).

## Limitations

This is a simulation. The channel was calibrated with two phones, not at a busy junction. Real phones differ in scan
duty cycle, Wi-Fi coexistence and how they report duplicates. 300–500 beaconing vehicles within ~100 m of one person
is an extreme case (a large festival or a delivery-rider hub), included to find where the design breaks.
