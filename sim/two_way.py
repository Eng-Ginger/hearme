"""Two-way warning Monte Carlo (SIMULATED; rider behaviour = ASSUMPTIONS in sim/mc_params.TWO_WAY).

Same crossing, traffic, seeds and receiver as sim/montecarlo.py, HearMe GPS mode, 2,000 attempts each:
  off         - riders never react (the published baseline; riders never yield)
  slow        - a rider whose phone hears the pedestrian's beacon within 40 m (90 %) brakes after 1 s
                at 1.5 m/s^2 to 10 km/h, but does not yield
  slow_yield  - as slow, and the slowed rider gives way: stops 2.5 m before the crossing while the pedestrian
                waits at the kerb or is on the road
Run for the default radio and for the radio calibrated from our real phone test.

Run:  python sim/two_way.py [--n 2000]
Writes docs/results/two_way.json and docs/results/two_way.md.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
MODES = ["off", "slow", "slow_yield"]


def _patch(cal):
    import params
    import world
    if cal:
        params.RADIO.update(cal)
        world.Channel.__init__.__defaults__ = (params.RADIO["path_loss_n"], params.RADIO["packet_loss"],
                                               params.RADIO["shadowing_sigma_db"], params.RADIO["body_loss_pocket_db"])


def run(cal, n, workers):
    _patch(cal)
    import montecarlo as mc
    tasks, keys = [], []
    for m in MODES:
        ov = {} if m == "off" else {"two_way": m}
        for s in range(0, n, 10):
            tasks.append(("gps", list(range(s, min(n, s + 10))), mc.SEED, ov))
            keys.append(m)
    rows = {m: [] for m in MODES}
    with Pool(workers, initializer=_patch, initargs=(cal,)) as pool:
        for k, r in zip(keys, pool.imap(mc.run_chunk, tasks, chunksize=1)):
            rows[k].extend(r)
    out = {}
    for m in MODES:
        s = mc.summarise(sorted(rows[m], key=lambda r: r["idx"]))
        out[m] = {k: s[k] for k in ("n", "conflicts", "conflicts_per_1000", "conflicts_per_1000_ci", "share_ge3",
                                    "wait_mean_s", "false_alarms_per_attempt")}
    return out


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args()
    cal = json.load(open(os.path.join(HERE, "..", "docs", "field_test", "calibrated_mc.json"), encoding="utf-8"))["meta"]["calibrated_radio"]
    t0 = time.time()
    res = {"default_radio": run(None, a.n, a.workers)}
    res["phone_calibrated_radio"] = run(cal, a.n, a.workers)
    from mc_params import TWO_WAY
    res["meta"] = dict(label="SIMULATED. Rider reaction model = ASSUMPTIONS (mc_params.TWO_WAY)", generated_by="sim/two_way.py",
                       n=a.n, condition="HearMe with GPS, receiver v1.1", two_way=TWO_WAY, calibrated_radio=cal,
                       runtime_s=round(time.time() - t0, 1))
    out = os.path.join(HERE, "..", "docs", "results")
    json.dump(res, open(os.path.join(out, "two_way.json"), "w", encoding="utf-8"), indent=1)
    lab = {"off": "Two-way off (riders never react)", "slow": "Two-way on: warned riders slow to 10 km/h",
           "slow_yield": "Two-way on: slow to 10 km/h and give way (stop while the pedestrian waits or crosses)"}
    L = ["# Two-way warning: close calls with and without (SIMULATED)", "",
         f"HearMe GPS mode, receiver v1.1, {a.n:,} crossings per row, same seeds as `sim/montecarlo.py`. "
         "Rider reaction = **ASSUMPTIONS**: the rider's phone hears the pedestrian's beacon within 40 m in 90 % of "
         "approaches; after 1.0 s the rider brakes at 1.5 m/s² to 10 km/h. Code: `sim/two_way.py`, raw: `two_way.json`.", "",
         "| Rider behaviour | Close calls per 1,000, default radio (95% CI) | Close calls per 1,000, phone-calibrated radio (95% CI) | Warned ≥ 3 s (calibrated) |",
         "|---|---|---|---|"]
    for m in MODES:
        d, c = res["default_radio"][m], res["phone_calibrated_radio"][m]
        L.append(f"| {lab[m]} | {d['conflicts_per_1000']:.1f} ({d['conflicts_per_1000_ci'][0]:.1f}–{d['conflicts_per_1000_ci'][1]:.1f}) "
                 f"| {c['conflicts_per_1000']:.1f} ({c['conflicts_per_1000_ci'][0]:.1f}–{c['conflicts_per_1000_ci'][1]:.1f}) "
                 f"| {100 * c['share_ge3']:.1f}% |")
    L += ["", "A close call = a rider within 2 m of the pedestrian while the pedestrian is on the road (riders otherwise never yield).",
          "These numbers depend on the assumed rider reaction; no rider has been tested.", "",
          "**Why slowing alone makes it worse in this model.** A rider slowed to 10 km/h spends longer right at the "
          "crossing. Once it reaches its closest point, the pedestrian's receiver (with about 4 m of GPS error) treats it "
          "as passed, drops the warning, and the simulated pedestrian steps out while the slow bike is still within 2 m. "
          "Two-way only helps if the warned rider gives way. The rider alert text should therefore say what to do "
          "(\"slow down and give way\"), and this must be tested with real riders before any claim is made."]
    open(os.path.join(out, "two_way.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
