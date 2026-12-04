"""One-at-a-time sensitivity analysis (SIMULATED).

Base case = the published calibrated run: HearMe GPS mode, radio calibrated from our real phone test
(docs/field_test/calibrated_mc.json), receiver v1.2, two-way off, same seeds as sim/montecarlo.py.
Each assumption is moved alone to a realistic worst and best value; everything else stays at base.

Run:  python sim/sensitivity.py [--n 2000] [--workers N]
Writes docs/sensitivity/sensitivity.json, sensitivity.md and tornado.png.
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
OUT = os.path.join(HERE, "..", "docs", "sensitivity")

# key: (label, unit text, base, worst, best). Ranges are ASSUMPTIONS of "realistic", with the reason.
FACTORS = {
    "walk":    ("Walking speed (mean, m/s)", "0.75 / 1.0 / 1.2", 1.0, 0.75, 1.2),            # slow blind / older walkers .. brisk
    "rider":   ("Rider speed (km/h)", "25-35 / 20-30 / 15-25", (20.0, 30.0), (25.0, 35.0), (15.0, 25.0)),   # speeding e-bikes .. slow scooters
    "gps":     ("GPS error, phone and vehicle (RMS m)", "10 / 4 / 2", 2.83, 7.07, 1.41),    # urban canyon .. open sky (per-axis sigma = RMS/sqrt 2)
    "loss":    ("Packet loss", "40 % / 10 % / 2 %", 0.10, 0.40, 0.02),                      # busy channel + scan gaps .. clean channel
    "body":    ("Body / pocket blocking (dB)", "20 / 10 / 4", 10.0, 20.0, 4.0),             # deep pocket behind body .. wrist
    "tx":      ("Beacon transmit power (dB vs calibrated)", "-8 / 0 / +8", 0.0, -8.0, 8.0),  # weak phone/beacon .. +10 dBm beacon
    "lane":    ("Road width (two lanes, m)", "9 / 7 / 6", 3.5, 4.5, 3.0),                   # lane width 4.5 / 3.5 / 3.0 m
    "density": ("Rider traffic (per hour)", "600 / 200 / 60", 200.0, 600.0, 60.0),          # density sweep range of sim/montecarlo.py
}


def _apply(cal, key, val):
    import mc_params
    import params
    import world
    params.RADIO.update(cal)
    if key == "walk":
        params.PEDESTRIAN["walk_speed_mps"] = (val, 0.15)
        mc_params.BEHAVIOUR["walk_speed_clip_mps"] = (0.5, 1.5)       # widened so the shifted mean is not clipped
    elif key == "rider":
        params.TRAFFIC["ebike_speed_kmh"] = tuple(val)
    elif key == "gps":
        params.GPS["sigma_per_axis_m"] = val
    elif key == "loss":
        params.RADIO["packet_loss"] = val
    elif key == "body":
        params.RADIO["body_loss_pocket_db"] = val
    elif key == "tx":
        params.RADIO["tx_power_1m_dbm"] = cal["tx_power_1m_dbm"] + val
    elif key == "lane":
        w = val
        mc_params.SCENE.update(road_half_width_m=w, lane_y_m=(-w / 2, w / 2), ped_wait_y_m=-(w + 1.0), ped_end_y_m=w + 1.0)
        mc_params.TRAFFIC_MC["parked_y_m"] = (-(w + 2.0), w + 2.0)
        params.TRAFFIC["lane_width_m"] = w
    elif key == "density":
        mc_params.TRAFFIC_MC["main_rate_per_h"] = val
    world.Channel.__init__.__defaults__ = (params.RADIO["path_loss_n"], params.RADIO["packet_loss"],
                                           params.RADIO["shadowing_sigma_db"], params.RADIO["body_loss_pocket_db"])
    world.GpsError.__init__.__defaults__ = (params.GPS["sigma_per_axis_m"], params.GPS["tau_s"])


def run_point(cal, key, val, n, workers):
    import montecarlo as mc
    tasks = [("gps", list(range(s, min(n, s + 10))), mc.SEED, {}) for s in range(0, n, 10)]
    rows = []
    with Pool(workers, initializer=_apply, initargs=(cal, key, val)) as pool:
        for r in pool.imap(mc.run_chunk, tasks, chunksize=1):
            rows.extend(r)
    s = mc.summarise(sorted(rows, key=lambda r: r["idx"]))
    return dict(close_calls_per_1000=round(s["conflicts_per_1000"], 2), close_calls_ci=[round(x, 2) for x in s["conflicts_per_1000_ci"]],
                warned_ge3_pct=round(100 * s["share_ge3"], 2), warned_ge3_ci=[round(100 * x, 2) for x in s["share_ge3_ci"]],
                false_alarms=round(s["false_alarms_per_attempt"], 4), n=s["n"])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args()
    cal = json.load(open(os.path.join(HERE, "..", "docs", "field_test", "calibrated_mc.json"), encoding="utf-8"))["meta"]["calibrated_radio"]
    t0 = time.time()
    base = run_point(cal, None, None, a.n, a.workers)
    print("base", base, flush=True)
    res = {}
    for k, (label, rng, b, w, bst) in FACTORS.items():
        res[k] = dict(label=label, values=rng, worst=run_point(cal, k, w, a.n, a.workers), best=run_point(cal, k, bst, a.n, a.workers))
        print(k, res[k]["worst"]["warned_ge3_pct"], res[k]["best"]["warned_ge3_pct"],
              res[k]["worst"]["close_calls_per_1000"], res[k]["best"]["close_calls_per_1000"], flush=True)
    os.makedirs(OUT, exist_ok=True)
    meta = dict(label="SIMULATED, one factor at a time", generated_by="sim/sensitivity.py", n=a.n,
                base="HearMe GPS mode, phone-calibrated radio, receiver v1.2, two-way off", calibrated_radio=cal,
                runtime_s=round(time.time() - t0, 1))
    json.dump(dict(meta=meta, base=base, factors=res), open(os.path.join(OUT, "sensitivity.json"), "w", encoding="utf-8"), indent=1)
    figures(base, res, a.n)


def figures(base, res, n):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    metrics = [("warned_ge3_pct", "Warned ≥ 3 s before the rider arrives (%)", 95.0), ("close_calls_per_1000", "Close calls per 1,000 crossings", None)]
    fig, axes = plt.subplots(1, 2, figsize=(14, 6.2), dpi=130)
    for ax, (m, title, target) in zip(axes, metrics):
        b = base[m]
        order = sorted(res, key=lambda k: abs(res[k]["worst"][m] - res[k]["best"][m]))
        for i, k in enumerate(order):
            w, bs = res[k]["worst"][m], res[k]["best"][m]
            ax.barh(i, w - b, left=b, color="#d32f2f", height=.6)
            ax.barh(i, bs - b, left=b, color="#2e7d32", height=.6)
            ax.text(w, i, f" {w:g} ", va="center", ha="left" if w >= b else "right", fontsize=8.5)
            ax.text(bs, i, f" {bs:g} ", va="center", ha="left" if bs > b else "right", fontsize=8.5)
        ax.set_yticks(range(len(order)), [f"{res[k]['label']}\n{res[k]['values']}" for k in order], fontsize=8.5)
        ax.axvline(b, color="k", lw=1)
        vals = [res[k][x][m] for k in res for x in ("worst", "best")] + [b]
        pad = 0.12 * (max(vals) - min(vals))
        ax.set_xlim(min(vals) - pad, max(vals) + pad)
        if target:
            ax.axvline(target, color="#ff9f0a", lw=1.5, ls="--", label="95 % target")
            ax.legend(loc="lower left", fontsize=8.5)
        ax.set_title(f"{title}\nbase {b:g}", fontsize=10.5)
        ax.grid(axis="x", alpha=.3)
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color="#d32f2f", label="worst realistic value"), Patch(color="#2e7d32", label="best realistic value")],
               loc="lower center", ncol=2, fontsize=9)
    fig.suptitle(f"HearMe sensitivity (SIMULATED, {n:,} crossings per bar, fixed seed): GPS mode, phone-calibrated radio, receiver v1.2", fontsize=11)
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    fig.savefig(os.path.join(OUT, "tornado.png"))
    plt.close(fig)

    # markdown
    sw = lambda k, m: abs(res[k]["worst"][m] - res[k]["best"][m])
    top_w = max(res, key=lambda k: sw(k, "warned_ge3_pct"))
    top_c = max(res, key=lambda k: sw(k, "close_calls_per_1000"))
    broke = [k for k in res if res[k]["worst"]["warned_ge3_pct"] < 95.0]
    L = ["# Sensitivity analysis (SIMULATED)", "",
         f"One assumption at a time, from a realistic worst to a realistic best value; all others at base. {n:,} crossings per point, "
         "same fixed seeds as `sim/montecarlo.py`. Base = HearMe GPS mode, radio calibrated from our real two-phone test, receiver v1.2, "
         "two-way off. Code: `sim/sensitivity.py`; raw: `sensitivity.json`; chart: `tornado.png`.", "",
         f"**Base:** warned ≥ 3 s **{base['warned_ge3_pct']} %** (95 % CI {base['warned_ge3_ci'][0]}–{base['warned_ge3_ci'][1]}), "
         f"close calls **{base['close_calls_per_1000']}** per 1,000 (CI {base['close_calls_ci'][0]}–{base['close_calls_ci'][1]}).", "",
         "| Assumption | Worst / base / best | Warned ≥ 3 s, worst | best | Close calls /1,000, worst | best |", "|---|---|---|---|---|---|"]
    for k in sorted(res, key=lambda k: -sw(k, "warned_ge3_pct")):
        r = res[k]
        flag = " **(< 95 %)**" if r["worst"]["warned_ge3_pct"] < 95 else ""
        L.append(f"| {r['label']} | {r['values']} | {r['worst']['warned_ge3_pct']} %{flag} | {r['best']['warned_ge3_pct']} % "
                 f"| {r['worst']['close_calls_per_1000']} | {r['best']['close_calls_per_1000']} |")
    L += ["", f"**Matters most:** for warned ≥ 3 s, **{res[top_w]['label']}** (spread {sw(top_w, 'warned_ge3_pct'):.1f} points); "
          f"for close calls, **{res[top_c]['label']}** (spread {sw(top_c, 'close_calls_per_1000'):.1f} per 1,000).", ""]
    if broke:
        L.append("**The 95 % warned target is broken** at the realistic worst value of: " +
                 ", ".join(f"{res[k]['label']} ({res[k]['worst']['warned_ge3_pct']} %)" for k in broke) + ". R1 holds only at base assumptions.")
    else:
        L.append("No single realistic worst case breaks the 95 % warned target (but combined worst cases were not tested).")
    L += ["", "Why transmit power and body blocking dominate: the calibrated radio comes from two phones (−68.9 dBm at 1 m, path-loss "
          "exponent 1.37), which already leaves little margin above the −95 dBm sensitivity at 40–70 m. 8 dB less signal (a weak phone "
          "advertiser) or 10 dB more body loss pushes most of the approach below sensitivity. A dedicated beacon at +10 dBm (SPEC) sits on "
          "the best side of this bar; the pilot must measure real beacon power and body loss before trusting R1.", "",
          "Limits: one factor at a time (no interactions); \"realistic\" ranges are our assumptions, listed in the code with the reason; "
          "close calls assume riders never yield, as in the main study."]
    open(os.path.join(OUT, "sensitivity.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--figures-only" in sys.argv:      # redraw chart + table from sensitivity.json without rerunning
        d = json.load(open(os.path.join(OUT, "sensitivity.json"), encoding="utf-8"))
        figures(d["base"], d["factors"], d["meta"]["n"])
    else:
        main()
