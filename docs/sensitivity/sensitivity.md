# Sensitivity analysis (SIMULATED)

One assumption at a time, from a realistic worst to a realistic best value; all others at base. 2,000 crossings per point, same fixed seeds as `sim/montecarlo.py`. Base = HearMe GPS mode, radio calibrated from our real two-phone test, receiver v1.2, two-way off. Code: `sim/sensitivity.py`; raw: `sensitivity.json`; chart: `tornado.png`.

**Base:** warned ≥ 3 s **98.05 %** (95 % CI 97.35–98.57), close calls **10.0** per 1,000 (CI 6.48–15.4).

| Assumption | Worst / base / best | Warned ≥ 3 s, worst | best | Close calls /1,000, worst | best |
|---|---|---|---|---|---|
| Beacon transmit power (dB vs calibrated) | -8 / 0 / +8 | 36.45 % **(< 95 %)** | 99.45 % | 119.0 | 1.5 |
| Body / pocket blocking (dB) | 20 / 10 / 4 | 73.7 % **(< 95 %)** | 99.3 % | 60.5 | 2.0 |
| GPS error, phone and vehicle (RMS m) | 10 / 4 / 2 | 88.8 % **(< 95 %)** | 99.5 % | 39.0 | 9.0 |
| Road width (two lanes, m) | 9 / 7 / 6 | 95.9 % | 98.3 % | 16.0 | 8.5 |
| Rider speed (km/h) | 25-35 / 20-30 / 15-25 | 97.2 % | 98.85 % | 16.5 | 4.5 |
| Packet loss | 40 % / 10 % / 2 % | 97.1 % | 98.65 % | 9.5 | 10.5 |
| Rider traffic (per hour) | 600 / 200 / 60 | 97.95 % | 97.85 % | 64.5 | 2.5 |
| Walking speed (mean, m/s) | 0.75 / 1.0 / 1.2 | 98.15 % | 98.1 % | 25.0 | 8.0 |

**Matters most:** for warned ≥ 3 s, **Beacon transmit power (dB vs calibrated)** (spread 63.0 points); for close calls, **Beacon transmit power (dB vs calibrated)** (spread 117.5 per 1,000).

**The 95 % warned target is broken** at the realistic worst value of: GPS error, phone and vehicle (RMS m) (88.8 %), Body / pocket blocking (dB) (73.7 %), Beacon transmit power (dB vs calibrated) (36.45 %). R1 holds only at base assumptions.

Why transmit power and body blocking dominate: the calibrated radio comes from two phones (−68.9 dBm at 1 m, path-loss exponent 1.37), which already leaves little margin above the −95 dBm sensitivity at 40–70 m. 8 dB less signal (a weak phone advertiser) or 10 dB more body loss pushes most of the approach below sensitivity. A dedicated beacon at +10 dBm (SPEC) sits on the best side of this bar; the pilot must measure real beacon power and body loss before trusting R1.

Limits: one factor at a time (no interactions); "realistic" ranges are our assumptions, listed in the code with the reason; close calls assume riders never yield, as in the main study.
