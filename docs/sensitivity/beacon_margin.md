# Minimum beacon signal (R19) and dedicated-beacon sensitivity (SIMULATED)

Calibrated Monte Carlo (GPS mode, radio from our real phone test, receiver v1.2), 2,000 crossings per point, fixed seed. Transmit level is given as dB relative to the calibrated phone (Android TX_POWER_HIGH, +1 dBm; -68.9 dBm at 1 m) and as the received level at 1 m. Code: `sim/beacon_margin.py`; raw: `beacon_margin.json`.

## Minimum signal for warned ≥ 3 s ≥ 95 %

| Case | Min. offset vs phone | RSSI at 1 m | Equivalent TX (EST) |
|---|---|---|---|
| (a) 20 dB body/pocket blocking | **+4 dB** | **-64.9 dBm** | +5 dBm |
| (b) 10 m RMS GPS error | not reached by +40 dB | – | – |
| (c) (a) and (b) together | not reached by +40 dB | – | – |
| (d) all other tornado worst cases together | not reached by +40 dB | – | – |

Integer-dB bisection between −8 and +40 dB; every evaluated point is in the JSON.

## Tornado: dedicated beacon +10 dBm, legacy 1M (`tornado_beacon.png`)

Base: warned ≥ 3 s **99.6 %**, close calls **1.0** per 1,000.

| Assumption | Worst / best | Warned ≥ 3 s worst | best | Close calls worst | best |
|---|---|---|---|---|---|
| GPS error, phone and vehicle (RMS m) | 10 / 4 / 2 | 94.65 % **(< 95 %)** | 100.0 % | 21.0 | 0.0 |
| Beacon transmit power (dB vs this profile) | -8 / 0 / +8 | 98.7 % | 99.6 % | 4.0 | 1.0 |
| Road width (two lanes, m) | 9 / 7 / 6 | 99.4 % | 99.75 % | 3.0 | 1.0 |
| Body / pocket blocking (dB) | 20 / 10 / 4 | 99.65 % | 99.5 % | 2.0 | 1.5 |
| Rider traffic (per hour) | 600 / 200 / 60 | 99.65 % | 99.7 % | 82.0 | 0.0 |
| Walking speed (mean, m/s) | 0.75 / 1.0 / 1.2 | 99.75 % | 99.5 % | 2.5 | 0.5 |
| Packet loss | 40 % / 10 % / 2 % | 99.75 % | 99.9 % | 1.0 | 0.0 |
| Rider speed (km/h) | 25-35 / 20-30 / 15-25 | 99.85 % | 99.65 % | 0.5 | 0.0 |

## Tornado: dedicated beacon +10 dBm, LE Coded S8 receiver (`tornado_coded.png`)

Base: warned ≥ 3 s **99.6 %**, close calls **1.0** per 1,000.

| Assumption | Worst / best | Warned ≥ 3 s worst | best | Close calls worst | best |
|---|---|---|---|---|---|
| GPS error, phone and vehicle (RMS m) | 10 / 4 / 2 | 94.2 % **(< 95 %)** | 100.0 % | 23.5 | 0.0 |
| Road width (two lanes, m) | 9 / 7 / 6 | 99.1 % | 99.8 % | 1.5 | 0.5 |
| Packet loss | 40 % / 10 % / 2 % | 99.5 % | 99.85 % | 0.5 | 0.5 |
| Body / pocket blocking (dB) | 20 / 10 / 4 | 99.5 % | 99.75 % | 1.0 | 0.5 |
| Beacon transmit power (dB vs this profile) | -8 / 0 / +8 | 99.6 % | 99.8 % | 1.0 | 0.5 |
| Rider speed (km/h) | 25-35 / 20-30 / 15-25 | 99.65 % | 99.6 % | 2.0 | 0.5 |
| Walking speed (mean, m/s) | 0.75 / 1.0 / 1.2 | 99.7 % | 99.65 % | 0.0 | 1.0 |
| Rider traffic (per hour) | 600 / 200 / 60 | 99.8 % | 99.65 % | 86.5 | 0.0 |

Limits: the +9 dB beacon offset assumes the same antenna and mounting as the phone in our test (EST, to be measured); Coded PHY is modelled only as 8 dB better sensitivity (no longer airtime, no collisions at busy junctions); iPhones and most phones scan legacy 1M only, so the Coded row applies only to Coded-capable receivers.
