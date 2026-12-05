# HearMe field test: real phone-to-phone measurements

**REAL data** from two phones: an Android phone running the HearMe Rider app (beacon) and an iPhone running nRF Connect (receiver). Simulated results in `docs/results/` are unchanged; the calibrated rerun is in `docs/field_test/calibrated_mc.json`.

![RSSI vs distance](rssi_vs_distance.png)

## What we measured

- 9 RSSI readings.
- **Signal at 1 m:** -68.9 dBm (the simulation assumed -50 dBm). Weaker by 18.9 dB. This is expected because a phone transmits less power than the +10 dBm HearMe hardware beacon.
- **How fast the signal fades (exponent n):** 1.37 (the simulation assumed 2.2). The signal fades about as fast as assumed, or slower.
- **Scatter around the fit:** 4.2 dB. This one value is used as the calibrated fading spread (the simulation assumed 4 dB shadowing + 2 dB fast fading).
- **In-pocket loss:** not measured (no distance has both hand and pocket readings).
- **Detection range, hand:** found up to 70 m (the farthest distance tested).

## Field notes

- **Setup:** Phone A (Android, HearMe Rider) held upright at chest height by a person; Phone B (iPhone, nRF Connect) in hand at chest height. Outdoors, paved area, at night. Each value is the median RSSI over 10–20 s.
- **Excluded from the fit:** the 1 m "bonnet" reading (−80 dBm), taken with Phone A lying flat on a metal car bonnet. The metal changes the antenna pattern.
- **Packet rate:** at close range the iPhone received a packet about every 120 ms. That is about 8 of the 10 sent each second.
- **Range:** reception continued to about 70 m, close to the edge of range (about 6 packets in 15 s). The 30 m reading (−95 dBm, about 5 packets in 12 s) was a local weak spot, weaker than at 50 m. This shows how much real signals vary from place to place.
- **Walk-back:** after the 70 m reading no packets arrived for about 50 s. Then the signal came back at about −92 dBm and rose smoothly to about −72 dBm while walking back toward Phone A. This is the rising "approaching" trend the receiver uses. Distances during the walk-back were not measured.
- **iOS:** the iPhone received the HearMe 128-bit service UUID from the scan response. iOS needs this for background scanning. Background mode itself has not been tested yet.
- **Pocket test:** not included in this data set, so the simulation's pocket loss (10 dB) is kept.

## Simulation vs measurement

| parameter | simulation | measured / calibrated |
|---|---|---|
| RSSI at 1 m (dBm) | -50 | -68.9 |
| path-loss exponent n | 2.2 | 1.37 |
| pocket body loss (dB) | 10 | 10 (not measured, kept) |
| shadowing σ (dB) | 4 | 4.2 |
| fast fading σ (dB, folded into the scatter) | 2 | 0 |
| receiver sensitivity (dBm) | -95 | -95 (not measured, kept) |

## Monte Carlo rerun with the measured values

Same seed (20270101) and N (2000 attempts per condition) as the original run. Only the radio values in the table above changed.

| condition | run | ≥3 s warning | median lead | conflicts /1000 | false alarms /attempt | mean wait |
|---|---|---|---|---|---|---|
| HearMe RSSI-only | original (simulated) | 99.9 % | 11.45 s | 86.0 | 16.311 | 50.1 s |
| HearMe RSSI-only | **calibrated with real measurements** | 91.9 % | 7.48 s | 110.0 | 10.870 | 32.5 s |
| HearMe with GPS | original (simulated) | 99.6 % | 8.61 s | 0.0 | 0.036 | 7.9 s |
| HearMe with GPS | **calibrated with real measurements** (receiver v1.1, earlier) | 98.0 % | 7.67 s | 11.5 | 0.020 | 6.8 s |

In plain words: with the radio behaving as measured, HearMe (GPS) gives at least 3 s of warning in 98 % of crossings, compared with 100 % in the original simulation.

The table above is the receiver used when this run was made (v1.1, earlier). Current receiver v1.2 with the same calibration: 98.05 % warned ≥ 3 s and 10.0 close calls per 1,000 (`docs/results/two_way.md`).

## Limits

- One pair of phones, one place, one day. Other phones and streets will differ by several dB.
- The beacon was a phone, not the +10 dBm HearMe hardware. Real e-bike beacons should reach farther.
- Only one median per distance; the fit rests on few points, and one weak spot (30 m) pulls it noticeably.
- Pocket loss was not measured; the simulation's 10 dB assumption is still unchecked.
