"""Wristband scan duty cycle vs detection and warning (SIMULATED, radio calibrated from the real phone test).
Same model as sim/stress.py (BLE channels, collisions, real receiver in GPS mode, phone profile) with the
wristband scanning W ms every I ms, one advertising channel per scan interval (NimBLE / controller default),
wrist body loss 4 dB (sim/params.py). Fixed 10 Hz beacons, v1.1 track admission.
Run: python sim/wrist_duty.py [--trials 1000]  -> docs/stress/wrist_duty.json"""
import argparse, json, math, os, sys, time
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import stress  # noqa: E402

SETTINGS = [(100, 100), (60, 100), (50, 100), (30, 100), (60, 300), (30, 300)]   # (window ms, interval ms)
NS = [1, 25, 100]

def task(a):
    n, k, (w, i) = a
    ov = {"scan_window_s": i / 1000, "listen_window_s": None if w == i else w / 1000, "body_db": 4.0}
    return dict(w=w, i=i, **stress.trial((n, k, False, ov)))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--trials", type=int, default=1000); a = ap.parse_args()
    jobs = [(n, k, s) for s in SETTINGS for n in NS for k in range(a.trials)]
    t0 = time.time()
    with Pool(max(1, (os.cpu_count() or 2) - 1)) as p:
        rows = p.map(task, jobs, chunksize=8)
    out = []
    for (w, i) in SETTINGS:
        for n in NS:
            r = [x for x in rows if x["w"] == w and x["i"] == i and x["n"] == n]
            k = sum(x["warned3"] for x in r)
            det = np.array([d for x in r for d in x["det"]])
            pct = lambda q: None if not det.size or not math.isfinite(np.percentile(det, q)) else round(float(np.percentile(det, q)), 3)
            out.append(dict(window_ms=w, interval_ms=i, duty=w / i, n=n, trials=len(r), warned3=k / len(r),
                            warned3_ci=stress.wilson(k, len(r)), detect_median_s=pct(50), detect_p95_s=pct(95),
                            crit_packet_share=float(np.mean([x["crit_share"] for x in r]))))
    json.dump(dict(label="SIMULATED (radio calibrated from the real phone test), wristband scan duty cycle", trials=a.trials,
                   runtime_s=round(time.time() - t0, 1), rows=out), open(os.path.join(HERE, "..", "docs", "stress", "wrist_duty.json"), "w"), indent=1)
    for o in out:
        print(f"{o['window_ms']:3d}/{o['interval_ms']:3d} ms ({100*o['duty']:3.0f}%) N={o['n']:3d}  warned>=3s {100*o['warned3']:5.1f}% "
              f"({100*o['warned3_ci'][0]:.1f}-{100*o['warned3_ci'][1]:.1f})  det med {o['detect_median_s']} p95 {o['detect_p95_s']}")
