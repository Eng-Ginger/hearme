# Wristband scan duty cycle (SIMULATED)

Same model as `sim/stress.py` (BLE channels, collisions, real receiver in GPS mode, phone profile, radio calibrated
from our real phone test) with the wristband scanning W ms every I ms, one advertising channel per scan interval,
wrist body loss 4 dB, fixed 10 Hz beacons. 1,000 crossings per point. Code: `sim/wrist_duty.py`, raw: `wrist_duty.json`.

| Scan (window / interval) | Duty | N | Warned ≥ 3 s (95% CI) | vs continuous | First detection median | 95th pct |
|---|---|---|---|---|---|---|
| 100 / 100 ms | 100 % | 1 | 98.9 % (98.0–99.4) | +0.0 pt | – | – |
| 100 / 100 ms | 100 % | 25 | 99.1 % (98.3–99.5) | +0.0 pt | 60 ms | 0.23 s |
| 100 / 100 ms | 100 % | 100 | 98.4 % (97.4–99.0) | +0.0 pt | 72 ms | 0.37 s |
| 60 / 100 ms | 60 % | 1 | 99.0 % (98.2–99.5) | +0.1 pt | – | – |
| 60 / 100 ms | 60 % | 25 | 98.4 % (97.4–99.0) | -0.7 pt | 103 ms | 0.97 s |
| 60 / 100 ms | 60 % | 100 | 97.8 % (96.7–98.5) | -0.6 pt | 169 ms | 1.06 s |
| 50 / 100 ms | 50 % | 1 | 97.7 % (96.6–98.5) | -1.2 pt | – | – |
| 50 / 100 ms | 50 % | 25 | 97.0 % (95.7–97.9) | -2.1 pt | 180 ms | 1.23 s |
| 50 / 100 ms | 50 % | 100 | 96.5 % (95.2–97.5) | -1.9 pt | 286 ms | 1.30 s |
| 30 / 100 ms | 30 % | 1 | 95.7 % (94.3–96.8) | -3.2 pt | – | – |
| 30 / 100 ms | 30 % | 25 | 95.5 % (94.0–96.6) | -3.6 pt | 535 ms | 1.67 s |
| 30 / 100 ms | 30 % | 100 | 92.9 % (91.1–94.3) | -5.5 pt | 657 ms | 1.77 s |
| 60 / 300 ms | 20 % | 1 | 96.1 % (94.7–97.1) | -2.8 pt | – | – |
| 60 / 300 ms | 20 % | 25 | 97.2 % (96.0–98.1) | -1.9 pt | 316 ms | 1.40 s |
| 60 / 300 ms | 20 % | 100 | 92.4 % (90.6–93.9) | -6.0 pt | 457 ms | 1.74 s |
| 30 / 300 ms | 10 % | 1 | 94.4 % (92.8–95.7) | -4.5 pt | – | – |
| 30 / 300 ms | 10 % | 25 | 92.3 % (90.5–93.8) | -6.8 pt | 882 ms | 2.26 s |
| 30 / 300 ms | 10 % | 100 | 79.0 % (76.4–81.4) | -19.4 pt | 1019 ms | 3.57 s |

**Chosen: 60 ms every 100 ms** (60 %): the lowest tested setting within 1 point of continuous scanning at every N
(N = 1: +0.1, N = 25: −0.7, N = 100: −0.6 points). 50 % already loses 1.2–2.1 points; 10 % (30 / 300 ms) loses 4.5–19.4 points.
Firmware (`firmware/src/wristband/main.cpp`): 60/100 ms while walking, full rate for 30 s after a crossing or bus-stop
beacon, Bluetooth off and light sleep when no step for 60 s. Battery: `docs/sustainability.md`.
