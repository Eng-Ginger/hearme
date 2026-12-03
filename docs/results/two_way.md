# Two-way warning: close calls with and without (SIMULATED)

HearMe GPS mode, receiver v1.1, 2,000 crossings per row, same seeds as `sim/montecarlo.py`. Rider reaction = **ASSUMPTIONS**: the rider's phone hears the pedestrian's beacon within 40 m in 90 % of approaches; after 1.0 s the rider brakes at 1.5 m/s² to 10 km/h. Code: `sim/two_way.py`, raw: `two_way.json`.

| Rider behaviour | Close calls per 1,000, default radio (95% CI) | Close calls per 1,000, phone-calibrated radio (95% CI) | Warned ≥ 3 s (calibrated) |
|---|---|---|---|
| Two-way off (riders never react) | 0.0 (0.0–1.9) | 11.5 (7.7–17.2) | 98.0% |
| Two-way on: warned riders slow to 10 km/h | 19.0 (13.9–26.0) | 15.5 (10.9–21.9) | 99.5% |
| Two-way on: slow to 10 km/h and give way (stop while the pedestrian waits or crosses) | 0.0 (0.0–1.9) | 1.5 (0.5–4.4) | 99.5% |

A close call = a rider within 2 m of the pedestrian while the pedestrian is on the road (riders otherwise never yield).
These numbers depend on the assumed rider reaction; no rider has been tested.

**Why slowing alone makes it worse in this model.** A rider slowed to 10 km/h spends longer right at the crossing. Once it reaches its closest point, the pedestrian's receiver (with about 4 m of GPS error) treats it as passed, drops the warning, and the simulated pedestrian steps out while the slow bike is still within 2 m. Two-way only helps if the warned rider gives way. The rider alert text should therefore say what to do ("slow down and give way"), and this must be tested with real riders before any claim is made.
