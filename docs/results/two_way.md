# Two-way warning: close calls with and without (SIMULATED)

HearMe GPS mode, receiver v1.1, 2,000 crossings per row, same seeds as `sim/montecarlo.py`. Rider reaction = **ASSUMPTIONS**: the rider's phone hears the pedestrian's beacon within 40 m in 90 % of approaches; after 1.0 s the rider brakes at 1.5 m/s² to 10 km/h. Code: `sim/two_way.py`, raw: `two_way.json`.

| Rider behaviour | Close calls per 1,000, default radio (95% CI) | Close calls per 1,000, phone-calibrated radio (95% CI) | Warned ≥ 3 s (calibrated) |
|---|---|---|---|
| Two-way off (riders never react) | 0.0 (0.0–1.9) | 10.0 (6.5–15.4) | 98.0% |
| Two-way on: warned riders slow to 10 km/h | 8.0 (4.9–13.0) | 5.0 (2.7–9.2) | 99.5% |
| Two-way on: slow down and give way (stop while the pedestrian is on the road; wait up to 4 s if still at the kerb) | 2.0 (0.8–5.1) | 1.5 (0.5–4.4) | 99.5% |
| Two-way on: mixed, 50 % slow down only, 50 % give way | 7.5 (4.6–12.3) | 6.5 (3.8–11.1) | 99.5% |

A close call = a rider within 2 m of the pedestrian while the pedestrian is on the road (riders otherwise never yield).
These numbers depend on the assumed rider reaction; no rider has been tested.

**Receiver v1.2** (near hold: a slowed or stopped vehicle near the pedestrian keeps the warning until it is beyond the pass radius). Before v1.2, slowing alone made close calls worse (15.5 vs 11.5 per 1,000, calibrated), because the warning dropped while a slow bike was still at the crossing.
