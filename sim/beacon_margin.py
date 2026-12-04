"""Minimum beacon signal (R19) and sensitivity for beacon profiles (SIMULATED).

Base = the calibrated Monte Carlo of sim/sensitivity.py (GPS mode, radio calibrated from our real phone test,
receiver v1.2, two-way off, same fixed seeds, 2,000 crossings per point).

1. Minimum signal: the lowest transmit offset (dB vs the calibrated phone, integer dB, bisection) at which
   warned >= 3 s stays >= 95 % with (a) 20 dB body/pocket blocking, (b) 10 m RMS GPS error, (c) both plus
   the other worst cases of the tornado (rider 25-35 km/h, 40 % packet loss, 9 m road, 600 riders/h, 0.75 m/s).
2. Tornado for two profiles:
   beacon = dedicated beacon, +10 dBm (SPEC) on legacy 1M. The calibrated phone advertised at Android
            AdvertisingSetParameters.TX_POWER_HIGH (+1 dBm, Android API), so +9 dB vs calibrated (EST: same antenna).
   coded  = the same beacon's LE Coded (S8) copy, heard by receivers that scan Coded PHY: receiver sensitivity
            8 dB better (ESP32-C3 datasheet v2.5 Tables 6-12 / 6-14: -97 dBm at 1 Mbps, -105 dBm at 125 kbps).
            Same packet rate and loss as 1M (ASSUMPTION; longer Coded airtime is not modelled).

Run:  python sim/beacon_margin.py [--n 2000]   -> docs/sensitivity/beacon_margin.json|md, tornado_beacon.png, tornado_coded.png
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
from sensitivity import FACTORS, OUT  # noqa: E402

PHONE_TX_DBM = 1.0        # Android TX_POWER_HIGH
BEACON_TX_DBM = 10.0      # SPEC: dedicated vehicle beacons transmit at +10 dBm
CODED_GAIN_DB = 8.0       # ESP32-C3 datasheet: -105 (125 kbps) vs -97 dBm (1 Mbps)
PROFILES = {"phone": dict(tx=0.0), "beacon": dict(tx=BEACON_TX_DBM - PHONE_TX_DBM),
            "coded": dict(tx=BEACON_TX_DBM - PHONE_TX_DBM, sens=-CODED_GAIN_DB)}


def _apply(cal, changes):
    import mc_params
    import params
    import world
    params.RADIO.update(cal)
    for key, val in changes.items():
        if key == "walk":
            params.PEDESTRIAN["walk_speed_mps"] = (val, 0.15); mc_params.BEHAVIOUR["walk_speed_clip_mps"] = (0.5, 1.5)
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
        elif key == "sens":
            params.RADIO["sensitivity_dbm"] = -95.0 + val
        elif key == "lane":
            w = val
            mc_params.SCENE.update(road_half_width_m=w, lane_y_m=(-w / 2, w / 2), ped_wait_y_m=-(w + 1.0), ped_end_y_m=w + 1.0)
            mc_params.TRAFFIC_MC["parked_y_m"] = (-(w + 2.0), w + 2.0)
        elif key == "density":
            mc_params.TRAFFIC_MC["main_rate_per_h"] = val
    world.Channel.__init__.__defaults__ = (params.RADIO["path_loss_n"], params.RADIO["packet_loss"],
                                           params.RADIO["shadowing_sigma_db"], params.RADIO["body_loss_pocket_db"])
    world.GpsError.__init__.__defaults__ = (params.GPS["sigma_per_axis_m"], params.GPS["tau_s"])


def point(cal, changes, n, workers):
    import montecarlo as mc
    tasks = [("gps", list(range(s, min(n, s + 10))), mc.SEED, {}) for s in range(0, n, 10)]
    rows = []
    with Pool(workers, initializer=_apply, initargs=(cal, changes)) as pool:
        for r in pool.imap(mc.run_chunk, tasks, chunksize=1):
            rows.extend(r)
    s = mc.summarise(sorted(rows, key=lambda r: r["idx"]))
    return dict(warned_ge3_pct=round(100 * s["share_ge3"], 2), close_calls_per_1000=round(s["conflicts_per_1000"], 2))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args()
    cal = json.load(open(os.path.join(HERE, "..", "docs", "field_test", "calibrated_mc.json"), encoding="utf-8"))["meta"]["calibrated_radio"]
    t0 = time.time()
    worst_all = {k: FACTORS[k][3] for k in FACTORS if k != "tx"}
    cases = {"a_body20": dict(body=20.0), "b_gps10": dict(gps=FACTORS["gps"][3]),
             "c_body20_gps10": dict(body=20.0, gps=FACTORS["gps"][3]), "d_all_worst": worst_all}
    margin = {}
    for name, ch in cases.items():
        lo, hi, seen = -8, 40, {}
        def ok(x):
            if x not in seen:
                seen[x] = point(cal, dict(ch, tx=float(x)), a.n, a.workers)
                print(name, x, seen[x], flush=True)
            return seen[x]["warned_ge3_pct"] >= 95.0
        if ok(lo):
            hi = lo
        elif not ok(hi):
            hi = None
        else:
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if ok(mid): hi = mid
                else: lo = mid
        margin[name] = dict(changes=ch, min_tx_offset_db=hi, min_rssi_1m_dbm=None if hi is None else round(cal["tx_power_1m_dbm"] + hi, 1),
                            equiv_tx_dbm=None if hi is None else PHONE_TX_DBM + hi, points={str(k): v for k, v in sorted(seen.items())})
    tornado = {}
    for prof, pc in PROFILES.items():
        if prof == "phone":
            continue
        base = point(cal, pc, a.n, a.workers)
        fs = {}
        for k, (label, rng, b, w, bst) in FACTORS.items():
            if k == "tx":
                wv, bv = dict(pc, tx=pc["tx"] - 8.0), dict(pc, tx=pc["tx"] + 8.0)
            else:
                wv, bv = dict(pc, **{k: w}), dict(pc, **{k: bst})
            fs[k] = dict(label=label, values=rng, worst=point(cal, wv, a.n, a.workers), best=point(cal, bv, a.n, a.workers))
            print(prof, k, fs[k]["worst"], flush=True)
        tornado[prof] = dict(base=base, factors=fs)
    res = dict(meta=dict(label="SIMULATED (calibrated radio, GPS mode, receiver v1.2), one factor at a time unless stated",
                         generated_by="sim/beacon_margin.py", n=a.n, profiles=PROFILES, phone_tx_dbm=PHONE_TX_DBM,
                         calibrated_rssi_1m_dbm=cal["tx_power_1m_dbm"], runtime_s=round(time.time() - t0, 1)),
               margin=margin, tornado=tornado)
    json.dump(res, open(os.path.join(OUT, "beacon_margin.json"), "w", encoding="utf-8"), indent=1)
    report(res)


def report(res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    n = res["meta"]["n"]
    names = {"beacon": "dedicated beacon +10 dBm, legacy 1M", "coded": "dedicated beacon +10 dBm, LE Coded S8 receiver"}
    for prof, t in res["tornado"].items():
        base, fs = t["base"], t["factors"]
        fig, axes = plt.subplots(1, 2, figsize=(14, 6.2), dpi=130)
        for ax, (m, title, target) in zip(axes, [("warned_ge3_pct", "Warned ≥ 3 s (%)", 95.0), ("close_calls_per_1000", "Close calls per 1,000", None)]):
            b = base[m]
            order = sorted(fs, key=lambda k: abs(fs[k]["worst"][m] - fs[k]["best"][m]))
            for i, k in enumerate(order):
                w, bs = fs[k]["worst"][m], fs[k]["best"][m]
                ax.barh(i, w - b, left=b, color="#d32f2f", height=.6); ax.barh(i, bs - b, left=b, color="#2e7d32", height=.6)
                ax.text(w, i, f" {w:g} ", va="center", ha="left" if w >= b else "right", fontsize=8.5)
                ax.text(bs, i, f" {bs:g} ", va="center", ha="left" if bs > b else "right", fontsize=8.5)
            lab = lambda k: (fs[k]["label"].replace("dB vs calibrated", "dB vs this beacon") if k == "tx" else fs[k]["label"])
            ax.set_yticks(range(len(order)), [f"{lab(k)}\n{fs[k]['values']}" for k in order], fontsize=8.5)
            vals = [fs[k][x][m] for k in fs for x in ("worst", "best")] + [b]
            pad = 0.12 * (max(vals) - min(vals) or 1)
            ax.set_xlim(min(vals) - pad, max(vals) + pad)
            ax.axvline(b, color="k", lw=1)
            if target:
                ax.axvline(target, color="#ff9f0a", lw=1.5, ls="--", label="95 % target"); ax.legend(loc="lower left", fontsize=8.5)
            ax.set_title(f"{title}\nbase {b:g}", fontsize=10.5); ax.grid(axis="x", alpha=.3)
        fig.legend(handles=[Patch(color="#d32f2f", label="worst realistic value"), Patch(color="#2e7d32", label="best realistic value")],
                   loc="lower center", ncol=2, fontsize=9)
        fig.suptitle(f"HearMe sensitivity, {names[prof]} (SIMULATED, {n:,} crossings per bar, fixed seed, receiver v1.2)", fontsize=11)
        fig.tight_layout(rect=(0, 0.05, 1, 0.95))
        fig.savefig(os.path.join(OUT, f"tornado_{prof}.png")); plt.close(fig)
    cal = res["meta"]["calibrated_rssi_1m_dbm"]
    L = ["# Minimum beacon signal (R19) and dedicated-beacon sensitivity (SIMULATED)", "",
         f"Calibrated Monte Carlo (GPS mode, radio from our real phone test, receiver v1.2), {n:,} crossings per point, fixed seed. "
         f"Transmit level is given as dB relative to the calibrated phone (Android TX_POWER_HIGH, +1 dBm; {cal} dBm at 1 m) and as the "
         "received level at 1 m. Code: `sim/beacon_margin.py`; raw: `beacon_margin.json`.", "",
         "## Minimum signal for warned ≥ 3 s ≥ 95 %", "", "| Case | Min. offset vs phone | RSSI at 1 m | Equivalent TX (EST) |", "|---|---|---|---|"]
    lbl = {"a_body20": "(a) 20 dB body/pocket blocking", "b_gps10": "(b) 10 m RMS GPS error", "c_body20_gps10": "(c) (a) and (b) together",
           "d_all_worst": "(d) all other tornado worst cases together"}
    for k, m in res["margin"].items():
        if m["min_tx_offset_db"] is None:
            L.append(f"| {lbl[k]} | not reached by +40 dB | – | – |")
        else:
            L.append(f"| {lbl[k]} | **{m['min_tx_offset_db']:+d} dB** | **{m['min_rssi_1m_dbm']} dBm** | {m['equiv_tx_dbm']:+.0f} dBm |")
    L += ["", "Integer-dB bisection between −8 and +40 dB; every evaluated point is in the JSON.", ""]
    for prof, t in res["tornado"].items():
        L += [f"## Tornado: {names[prof]} (`tornado_{prof}.png`)", "",
              f"Base: warned ≥ 3 s **{t['base']['warned_ge3_pct']} %**, close calls **{t['base']['close_calls_per_1000']}** per 1,000.", "",
              "| Assumption | Worst / best | Warned ≥ 3 s worst | best | Close calls worst | best |", "|---|---|---|---|---|---|"]
        for k, f in sorted(t["factors"].items(), key=lambda kv: kv[1]["worst"]["warned_ge3_pct"]):
            flag = " **(< 95 %)**" if f["worst"]["warned_ge3_pct"] < 95 else ""
            L.append(f"| {f['label'].replace('vs calibrated', 'vs this profile')} | {f['values']} | {f['worst']['warned_ge3_pct']} %{flag} | "
                     f"{f['best']['warned_ge3_pct']} % | {f['worst']['close_calls_per_1000']} | {f['best']['close_calls_per_1000']} |")
        L.append("")
    L += ["Limits: the +9 dB beacon offset assumes the same antenna and mounting as the phone in our test (EST, to be measured); "
          "Coded PHY is modelled only as 8 dB better sensitivity (no longer airtime, no collisions at busy junctions); "
          "iPhones and most phones scan legacy 1M only, so the Coded row applies only to Coded-capable receivers."]
    open(os.path.join(OUT, "beacon_margin.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--report-only" in sys.argv:
        report(json.load(open(os.path.join(OUT, "beacon_margin.json"), encoding="utf-8")))
    else:
        main()
