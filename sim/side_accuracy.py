"""Correct-side check (SIMULATED): does the first WARN/URGENT say the side the rider really comes from?
Single rider approaching the crossing from 130 m (near or far lane, from the left or right, 20-30 km/h),
real receiver (GPS mode, phone profile), radio calibrated from the real phone test, phone in pocket,
GPS error on both sides. Run: python sim/side_accuracy.py [--n 2000]  -> docs/results/side_accuracy.json"""
import argparse, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "protocol", "python"))
import params, world  # noqa: E402
CAL = json.load(open(os.path.join(HERE, "..", "docs", "field_test", "calibrated_mc.json"), encoding="utf-8"))["meta"]["calibrated_radio"]
params.RADIO.update(CAL)
from receiver import WARN, Config, Receiver, apply_profile  # noqa: E402
from world import Beacon, Channel, GpsError, Vehicle, rel_angle, to_latlon  # noqa: E402

def one(k):
    rng = np.random.default_rng([20271204, k])
    from_left = rng.random() < 0.5            # pedestrian at (0,-4.5) facing north: west = left
    far = rng.random() < 0.5
    y = (1.75 if far else -1.75) + rng.normal(0, 0.3)
    v = rng.uniform(20, 30) / 3.6
    x0 = -130.0 if from_left else 130.0
    veh = Vehicle("e_bike", (x0, y), 90.0 if from_left else 270.0, v, secret=b"side%d" % k)
    b, ch, perr = Beacon(veh, rng), Channel(rng, n=CAL["path_loss_n"], sigma=CAL["shadowing_sigma_db"]), GpsError(rng)
    rx = Receiver(apply_profile(Config(), "phone"))
    t, tn_adv = 0.0, rng.uniform(0, 0.1)
    while t < 130.0 / v:
        ex, ey = perr.at(t); lat, lon = to_latlon(ex, -4.5 + ey); rx.set_pose(lat, lon, 0.0)
        while tn_adv < t + 0.1:
            x, yy, _ = veh.state(tn_adv)
            r = ch.rssi(0, tn_adv, math.hypot(x, yy + 4.5), rel_angle((0.0, -4.5), 0.0, x, yy))
            if r is not None:
                for e in rx.process_packet(tn_adv, float(round(r)), b.packet(tn_adv)):
                    if e["urgency"] >= WARN:
                        return dict(truth="left" if from_left else "right", said=e["side"], far=far)
            tn_adv += 0.1 + rng.uniform(0, 0.01)
        rx.tick(t + 0.1); t += 0.1
    return dict(truth="left" if from_left else "right", said=None, far=far)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=2000); a = ap.parse_args()
    from multiprocessing import Pool
    with Pool(max(1, (os.cpu_count() or 2) - 1)) as p:
        rows = p.map(one, range(a.n))
    warned = [r for r in rows if r["said"] is not None]
    ok = sum(r["said"] == r["truth"] for r in warned)
    from montecarlo import wilson
    res = dict(label="SIMULATED, radio calibrated from the real phone test", n=a.n, warned=len(warned), correct_side=ok,
               share=ok / len(warned), ci=wilson(ok, len(warned)), wrong=[r for r in warned if r["said"] != r["truth"]][:10],
               said_counts={s: sum(r["said"] == s for r in warned) for s in ("left", "right", "ahead", "behind", "unknown")})
    json.dump(res, open(os.path.join(HERE, "..", "docs", "results", "side_accuracy.json"), "w"), indent=1)
    print(json.dumps({k: res[k] for k in ("n", "warned", "correct_side", "share", "ci", "said_counts")}))
