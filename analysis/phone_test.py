"""HearMe two-phone field test analysis.

Reads docs/field_test/results.csv (and nRF Connect exports in docs/field_test/logs/ if any),
fits the log-distance model  RSSI(d) = P1m - 10 n log10(d)  to the in-hand readings, compares it
with the simulation's assumptions (sim/params.py RADIO), and reports measured detection range and
in-pocket loss. Then reruns the Monte Carlo HearMe conditions (same seed and N as
docs/results/results.json) with the measured radio values and writes:

  docs/field_test/rssi_vs_distance.png
  docs/field_test/calibrated_mc.json      (calibrated run; docs/results/ is never touched)
  docs/field_test/results_real.md         (plain-English summary + original vs calibrated table)

Run:  python analysis/phone_test.py [--n 2000] [--workers 4] [--no-mc]
      log file names: <distance>m_<hand|pocket>.<csv|txt>, e.g. 10m_pocket.csv
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import math
import os
import re
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SIM = os.path.join(ROOT, "sim")
FT = os.path.join(ROOT, "docs", "field_test")
sys.path.insert(0, SIM)
sys.path.insert(0, os.path.join(ROOT, "protocol", "python"))

from params import RADIO  # noqa: E402

SIM_DEFAULTS = dict(RADIO)
MC_CONDS = ["rssi", "gps"]
METRICS = [("share_ge3", "≥3 s warning", lambda v: f"{100 * v:.1f} %"),
           ("lead_median_s", "median lead", lambda v: f"{v:.2f} s"),
           ("conflicts_per_1000", "conflicts /1000", lambda v: f"{v:.1f}"),
           ("false_alarms_per_attempt", "false alarms /attempt", lambda v: f"{v:.3f}"),
           ("wait_mean_s", "mean wait", lambda v: f"{v:.1f} s")]


# ------------------------------------------------------------------ data
def read_results(path):
    """-> list of dict(d, pos, rssi or None, notes)."""
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                d = float(r["distance_m"])
            except (TypeError, ValueError):
                continue
            v = (r.get("rssi_dbm") or "").strip()
            rows.append(dict(d=d, pos=(r.get("position") or "").strip().lower(),
                             rssi=float(v) if v else None, notes=(r.get("notes") or "").strip(), src="csv"))
    return rows


def read_logs(folder):
    """nRF Connect exports. Distance/position from the file name; RSSI from an 'rssi' CSV column
    or from '-NN dBm' / 'RSSI: -NN' patterns in text logs."""
    rows = []
    for p in sorted(glob.glob(os.path.join(folder, "*"))):
        m = re.search(r"(\d+(?:\.\d+)?)\s*m[_\- ]*(hand|pocket)", os.path.basename(p), re.I)
        if not m or not os.path.isfile(p):
            continue
        d, pos = float(m.group(1)), m.group(2).lower()
        txt = open(p, encoding="utf-8", errors="replace").read()
        vals = []
        lines = txt.splitlines()
        if lines and "rssi" in lines[0].lower() and ("," in lines[0] or ";" in lines[0]):
            sep = "," if "," in lines[0] else ";"
            hdr = [h.strip().lower() for h in lines[0].split(sep)]
            k = next(i for i, h in enumerate(hdr) if "rssi" in h)
            for ln in lines[1:]:
                parts = ln.split(sep)
                try:
                    vals.append(float(parts[k]))
                except (IndexError, ValueError):
                    pass
        else:
            vals = [float(x) for x in re.findall(r"RSSI[^-\d\n]{0,6}(-\d{2,3})", txt, re.I)] or \
                   [float(x) for x in re.findall(r"(-\d{2,3})\s*dBm", txt)]
        vals = [v for v in vals if -120 <= v <= 0]
        rows += [dict(d=d, pos=pos, rssi=v, notes="", src=os.path.basename(p)) for v in vals]
        if not vals:
            rows.append(dict(d=d, pos=pos, rssi=None, notes="not found (empty log)", src=os.path.basename(p)))
    return rows


# ------------------------------------------------------------------ analysis
def fit_logdistance(ds, rs):
    x = -10 * np.log10(np.asarray(ds))
    A = np.vstack([np.ones_like(x), x]).T
    (p1, n), *_ = np.linalg.lstsq(A, np.asarray(rs), rcond=None)
    resid = np.asarray(rs) - (p1 + n * x)
    sd = float(np.std(resid, ddof=2)) if len(rs) > 2 else float("nan")
    return float(p1), float(n), sd


def analyse(rows):
    hand = [r for r in rows if r["pos"] == "hand"]
    pocket = [r for r in rows if r["pos"] == "pocket"]
    walk = [r["d"] for r in rows if r["pos"] == "walkup"]
    hd = [(r["d"], r["rssi"]) for r in hand if r["rssi"] is not None]
    out = dict(n_readings=sum(r["rssi"] is not None for r in rows))
    if len({d for d, _ in hd}) < 2:
        raise SystemExit("need in-hand RSSI at >= 2 distances to fit the model")
    out["p1m"], out["n"], out["resid_sd"] = fit_logdistance(*zip(*hd))

    def med(rs, pos):
        by = {}
        for r in rs:
            by.setdefault(r["d"], []).append(r["rssi"])
        return {d: (float(np.median([v for v in vs if v is not None])) if any(v is not None for v in vs) else None)
                for d, vs in sorted(by.items())}
    out["hand_med"], out["pocket_med"] = med(hand, "hand"), med(pocket, "pocket")
    pairs = [(out["hand_med"][d] - out["pocket_med"][d]) for d in out["hand_med"]
             if out["pocket_med"].get(d) is not None and out["hand_med"][d] is not None]
    out["pocket_loss_db"] = float(np.mean(pairs)) if pairs else None
    out["pocket_loss_pairs"] = len(pairs)

    def rng(meds):
        found = [d for d, v in meds.items() if v is not None]
        lost = [d for d, v in meds.items() if v is None]
        return (max(found) if found else None), (min([d for d in lost if not found or d > min(found)], default=None))
    out["range_hand"], out["first_lost_hand"] = rng(out["hand_med"])
    out["range_pocket"], out["first_lost_pocket"] = rng(out["pocket_med"])
    out["walkup"] = walk
    allr = [r["rssi"] for r in rows if r["rssi"] is not None]
    out["weakest_rssi"] = float(min(allr))
    out["any_lost"] = out["first_lost_hand"] is not None or out["first_lost_pocket"] is not None
    return out


def calibrated_radio(a):
    """Measured values replace the simulation's radio assumptions where the test measured them."""
    cal = dict(tx_power_1m_dbm=round(a["p1m"], 1), path_loss_n=round(a["n"], 2))
    if a["pocket_loss_db"] is not None:
        cal["body_loss_pocket_db"] = round(max(0.0, a["pocket_loss_db"]), 1)
    if not math.isnan(a["resid_sd"]):
        # One number everywhere: the measured scatter around the fit already contains shadowing AND
        # fast fading, so it is used as the calibrated shadowing sigma and fast fading is set to 0.
        cal["shadowing_sigma_db"] = round(a["resid_sd"], 1)
        cal["fast_fading_sigma_db"] = 0.0
    if a["any_lost"]:
        # packets stopped somewhere in the test: the phone's floor is near the weakest value seen
        cal["sensitivity_dbm"] = round(a["weakest_rssi"] - 2.0, 1)
    return cal


# ------------------------------------------------------------------ plot
def plot(rows, a, cal, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    for pos, col, mk in [("hand", "#2a6fdb", "o"), ("pocket", "#d9822b", "s")]:
        pts = [(r["d"], r["rssi"]) for r in rows if r["pos"] == pos and r["rssi"] is not None]
        if pts:
            ax.scatter(*zip(*pts), s=14, alpha=0.35, color=col, marker=mk, label=f"measured, {pos}")
    d = np.linspace(1, max(70, max(r["d"] for r in rows)), 300)
    ax.plot(d, a["p1m"] - 10 * a["n"] * np.log10(d), color="#2a6fdb", lw=2,
            label=f"fit (hand): {a['p1m']:.1f} dBm at 1 m, n = {a['n']:.2f}")
    if a["pocket_loss_db"] is not None:
        ax.plot(d, a["p1m"] - 10 * a["n"] * np.log10(d) - a["pocket_loss_db"], color="#d9822b", lw=1.5, ls="--",
                label=f"fit − measured pocket loss ({a['pocket_loss_db']:.1f} dB)")
    s = SIM_DEFAULTS
    ax.plot(d, s["tx_power_1m_dbm"] - 10 * s["path_loss_n"] * np.log10(d), color="#666", lw=1.5, ls=":",
            label=f"simulation: {s['tx_power_1m_dbm']:.0f} dBm at 1 m, n = {s['path_loss_n']}")
    ax.axhline(s["sensitivity_dbm"], color="#b00", lw=1, ls="-.", label=f"sim sensitivity {s['sensitivity_dbm']:.0f} dBm")
    ax.set_xscale("log")
    ax.set_xticks([1, 2, 5, 10, 20, 30, 50, 70])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xlabel("distance (m, log scale)")
    ax.set_ylabel("RSSI (dBm)")
    ax.set_title("HearMe phone-to-phone RSSI vs distance (REAL measurements)")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ------------------------------------------------------------------ Monte Carlo
def _patch(cal):
    import params
    import world
    params.RADIO.update(cal)   # same dict object world.py / montecarlo.py imported
    world.Channel.__init__.__defaults__ = (params.RADIO["path_loss_n"], params.RADIO["packet_loss"],
                                           params.RADIO["shadowing_sigma_db"], params.RADIO["body_loss_pocket_db"])


def run_mc(cal, n, workers):
    _patch(cal)
    import montecarlo as mc
    tasks, keys = [], []
    for c in MC_CONDS:
        for s in range(0, n, 10):
            tasks.append((c, list(range(s, min(n, s + 10))), mc.SEED, {}))
            keys.append(c)
    rows = {c: [] for c in MC_CONDS}
    with Pool(workers, initializer=_patch, initargs=(cal,)) as pool:
        for k, r in zip(keys, pool.imap(mc.run_chunk, tasks, chunksize=1)):
            rows[k].extend(r)
    out = {}
    for c in MC_CONDS:
        s = mc.summarise(sorted(rows[c], key=lambda r: r["idx"]))
        s.pop("lead_values"), s.pop("sustained_values")
        out[c] = s
    return out, mc.SEED, mc.LABELS


# ------------------------------------------------------------------ report
def write_md(path, a, cal, mc_res, orig, seed, n, labels, n_orig):
    s = SIM_DEFAULTS
    L = ["# HearMe field test: real phone-to-phone measurements", "",
         "**REAL data** from two phones: an Android phone running the HearMe Rider app (beacon) and an iPhone running nRF Connect (receiver). "
         "Simulated results in `docs/results/` are unchanged; the calibrated rerun is in `docs/field_test/calibrated_mc.json`.", "",
         "![RSSI vs distance](rssi_vs_distance.png)", "",
         "## What we measured", "",
         f"- {a['n_readings']} RSSI readings.",
         f"- **Signal at 1 m:** {a['p1m']:.1f} dBm (the simulation assumed {s['tx_power_1m_dbm']:.0f} dBm). "
         f"{'Weaker' if a['p1m'] < s['tx_power_1m_dbm'] else 'Stronger'} by {abs(a['p1m'] - s['tx_power_1m_dbm']):.1f} dB. "
         "This is expected because a phone transmits less power than the +10 dBm HearMe hardware beacon.",
         f"- **How fast the signal fades (exponent n):** {a['n']:.2f} (the simulation assumed {s['path_loss_n']}). "
         + ("The signal fades faster than assumed." if a["n"] > s["path_loss_n"] else "The signal fades about as fast as assumed, or slower."),
         f"- **Scatter around the fit:** {a['resid_sd']:.1f} dB. This one value is used as the calibrated fading spread (the simulation assumed {s['shadowing_sigma_db']:.0f} dB shadowing + {s['fast_fading_sigma_db']:.0f} dB fast fading)."]
    if a["pocket_loss_db"] is not None:
        L.append(f"- **In-pocket loss (back turned):** {a['pocket_loss_db']:.1f} dB on average over {a['pocket_loss_pairs']} distances "
                 f"(the simulation assumed {s['body_loss_pocket_db']:.0f} dB).")
    else:
        L.append("- **In-pocket loss:** not measured (no distance has both hand and pocket readings).")
    for pos in ("hand", "pocket"):
        r, lost = a[f"range_{pos}"], a[f"first_lost_{pos}"]
        if r is not None:
            L.append(f"- **Detection range, {pos}:** found up to {r:g} m" +
                     (f"; not found at {lost:g} m." if lost else " (the farthest distance tested)."))
    if a["walkup"]:
        w = a["walkup"]
        L.append(f"- **Walk-up from 70 m:** first seen at {', '.join(f'{x:g}' for x in w)} m (mean {np.mean(w):.0f} m).")
    obs = os.path.join(FT, "observations.md")
    if os.path.exists(obs):
        L += ["", "## Field notes", "", open(obs, encoding="utf-8").read().strip()]
    L += ["", "## Simulation vs measurement", "", "| parameter | simulation | measured / calibrated |", "|---|---|---|"]
    names = dict(tx_power_1m_dbm="RSSI at 1 m (dBm)", path_loss_n="path-loss exponent n", body_loss_pocket_db="pocket body loss (dB)",
                 shadowing_sigma_db="shadowing σ (dB)", fast_fading_sigma_db="fast fading σ (dB, folded into the scatter)", sensitivity_dbm="receiver sensitivity (dBm)")
    for k, lab in names.items():
        L.append(f"| {lab} | {s[k]:g} | {cal.get(k, s[k]):g}{'' if k in cal else ' (not measured, kept)'} |")
    if mc_res:
        L += ["", "## Monte Carlo rerun with the measured values", "",
              f"Same seed ({seed}) and N ({n} attempts per condition) as the original run"
              + ("" if n == n_orig else f" (**N differs from the original {n_orig}, smoke run only**)")
              + ". Only the radio values in the table above changed.", "",
              "| condition | run | " + " | ".join(m[1] for m in METRICS) + " |",
              "|---|---|" + "---|" * len(METRICS)]
        for c in MC_CONDS:
            if c in orig:
                L.append(f"| {labels[c]} | original (simulated) | " + " | ".join(f(orig[c][k]) for k, _, f in METRICS) + " |")
            L.append(f"| {labels[c]} | **calibrated with real measurements** | " + " | ".join(f(mc_res[c][k]) for k, _, f in METRICS) + " |")
        g0, g1 = orig.get("gps", {}).get("share_ge3"), mc_res["gps"]["share_ge3"]
        if g0 is not None:
            L += ["", f"In plain words: with the radio behaving as measured, HearMe (GPS) gives at least 3 s of warning in "
                      f"{100 * g1:.0f} % of crossings, compared with {100 * g0:.0f} % in the original simulation.",
                  "", "The headline numbers for the current receiver with this same calibration are in `docs/results/two_way.md` "
                  "(the stored run in `calibrated_mc.json` was made with receiver v1.1)."]
    L += ["", "## Limits", "",
          "- One pair of phones, one place, one day. Other phones and streets will differ by several dB.",
          "- The beacon was a phone, not the +10 dBm HearMe hardware. Real e-bike beacons should reach farther.",
          "- Only one median per distance; the fit rests on few points, and one weak spot (30 m) pulls it noticeably.",
          ("- Pocket loss was measured with the body fully blocking the path (worst angle), which is what the simulation's value means."
           if a["pocket_loss_db"] is not None else "- Pocket loss was not measured; the simulation's 10 dB assumption is still unchecked."), ""]
    open(path, "w", encoding="utf-8").write("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=os.path.join(FT, "results.csv"))
    ap.add_argument("--logs", default=os.path.join(FT, "logs"))
    ap.add_argument("--out", default=FT)
    ap.add_argument("--n", type=int, default=None, help="attempts per condition (default: same as original run)")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--no-mc", action="store_true")
    a_ = ap.parse_args()
    rows = read_results(a_.csv) + read_logs(a_.logs)
    if not any(r["rssi"] is not None for r in rows):
        raise SystemExit(f"no RSSI readings in {a_.csv} or {a_.logs} yet; fill in the CSV after the field test")
    a = analyse(rows)
    cal = calibrated_radio(a)
    os.makedirs(a_.out, exist_ok=True)
    plot(rows, a, cal, os.path.join(a_.out, "rssi_vs_distance.png"))
    orig_res = json.load(open(os.path.join(ROOT, "docs", "results", "results.json"), encoding="utf-8"))
    orig = orig_res["main"]
    n_orig = orig["gps"]["n"]
    n = a_.n or n_orig
    mc_res, seed, labels = None, orig_res["meta"]["base_seed"], {}
    if not a_.no_mc:
        print(f"Monte Carlo rerun: {MC_CONDS}, N={n}, calibrated radio {cal}", flush=True)
        mc_res, seed, labels = run_mc(cal, n, a_.workers)
        json.dump(dict(meta=dict(label="SIMULATED with radio parameters CALIBRATED from REAL phone measurements",
                                 base_seed=seed, n=n, calibrated_radio=cal, fit=dict(p1m=a["p1m"], n=a["n"], resid_sd=a["resid_sd"])),
                       main=mc_res), open(os.path.join(a_.out, "calibrated_mc.json"), "w", encoding="utf-8"), indent=1)
    write_md(os.path.join(a_.out, "results_real.md"), a, cal, mc_res, orig, seed, n, labels, n_orig)
    print(f"P1m {a['p1m']:.1f} dBm  n {a['n']:.2f}  pocket loss {a['pocket_loss_db']}  -> {a_.out}")


if __name__ == "__main__":
    main()
