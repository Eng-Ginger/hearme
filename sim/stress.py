"""HearMe busy-junction stress test (SIMULATED).

How many HearMe vehicles can be in radio range of one pedestrian's phone before warnings fail?

Model (every number is in STRESS below with its source or ASSUMPTION):
  * BLE legacy advertising: every advertising event sends the packet on channels 37, 38, 39 in turn.
    Events are spaced advInterval + advDelay, advDelay uniform 0-10 ms (BLE Core v5.3 Vol 6 Part B 4.4.2.2).
  * Real airtime on the LE 1M PHY (8 us per byte): preamble 1 + access address 4 + header 2 + AdvA 6 +
    AdvData + CRC 3. Our GPS packet: AdvData 24 bytes -> 40 bytes = 320 us. Scan request 22 bytes = 176 us,
    scan response (UUID + TX Power, 21 bytes) 37 bytes = 296 us, T_IFS 150 us between them.
  * Phone receiver: Android SCAN_MODE_LOW_LATENCY = scan window 4096 ms every 4096 ms (100 % duty), one
    advertising channel per window, rotating 37 -> 38 -> 39. Active scanning: the phone sends one scan
    request per new beacon (first packet heard); during the request/response exchange it hears nothing else.
  * Collisions: two packets on the same channel that overlap in time destroy each other unless the wanted
    one is >= 6 dB stronger than the strongest overlapping one (capture effect, ASSUMPTION).
  * Radio channel calibrated from our real two-phone field test (docs/field_test): -68.9 dBm at 1 m,
    n = 1.37, 4.2 dB scatter (correlated, 0.8 s), phone in pocket (10 dB body loss at the worst angle),
    sensitivity -95 dBm, plus 5 % residual random loss (ASSUMPTION: Wi-Fi coexistence, other 2.4 GHz use).
  * Receiver: the real sim/receiver.py, GPS mode, "phone" profile, 32 tracks, ticked at 10 Hz.
  * Traffic: N HearMe vehicles in range = 1 critical rider approaching the crossing on the main road
    (20-30 km/h from 130 m) + N-1 others: 30 % parked (beacon on) along the kerbs, 70 % riding 3-8 m/s on
    the junction's other streets (25 m and 30 m away, cross street 40 m away). Nobody else rides on the
    crossing road, so only the critical rider should be warned about.
  * Adaptive mode: (a) a beacon that hears many other HearMe beacons lowers its rate so the offered load
    per channel stays near 0.5 packets per airtime (ALOHA optimum): rate = clamp(1 / (2 x neighbours x
    320 us), 4 Hz, 10 Hz); here every beacon hears the other N-1. (b) the receiver uses priority_admit.

Run:  python sim/stress.py [--trials 400] [--workers 19]
Writes docs/stress/stress_results.json, docs/stress/stress_test.png. Everything is SIMULATED.
"""
from __future__ import annotations

import argparse
import functools
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "protocol", "python"))
import hearme_protocol as hp  # noqa: E402

hp.rolling_id_for = functools.lru_cache(maxsize=None)(hp.rolling_id_for)   # same epoch all trial: cache HMAC
from receiver import WARN, Config, Receiver, apply_profile  # noqa: E402
from world import T0, Beacon, GpsError, Vehicle, to_latlon  # noqa: E402

US = 1e-6
STRESS = dict(
    adv_interval_s=0.100,          # HearMe SPEC: 10 Hz
    adv_delay_max_s=0.010,         # BLE Core v5.3 Vol 6 Part B 4.4.2.2
    adv_air_s=40 * 8 * US,         # 1+4+2+6+24+3 bytes at 1 Mbit/s = 320 us (our 24-byte GPS AdvData)
    scan_req_air_s=22 * 8 * US,    # 1+4+2+12+3 bytes = 176 us
    scan_rsp_air_s=37 * 8 * US,    # 1+4+2+6+21+3 bytes = 296 us (UUID + TX Power Level)
    t_ifs_s=150 * US,              # inter frame space
    chan_hop_s=0.75e-3,            # ASSUMPTION: gap between the channel 37/38/39 copies of one event
    scan_window_s=4.096,           # Android SCAN_MODE_LOW_LATENCY window = interval (AOSP ScanManager)
    listen_window_s=None,          # duty-cycled scanner (wristband): listen this long every scan_window_s; None = always
    capture_db=6.0,                # ASSUMPTION: capture threshold
    residual_loss=0.05,            # ASSUMPTION: Wi-Fi coexistence and other 2.4 GHz interference
    p1m_dbm=-68.9, path_loss_n=1.37, shadow_sd_db=4.2, shadow_tau_s=0.8,   # REAL field-test calibration
    body_db=10.0, sensitivity_dbm=-95.0,
    adaptive_min_hz=4.0, adaptive_max_hz=10.0, adaptive_target_load=0.5,
    parked_share=0.30, crit_start_m=130.0, crit_kmh=(20.0, 30.0), bg_speed_mps=(3.0, 8.0),
    ped_y=-4.5, lead_ok_s=3.0, near_m=25.0,
)
NS = [1, 10, 25, 50, 100, 200, 300, 500]
SEED = 20271203
S = STRESS


def adaptive_interval_ms(neighbours: int) -> int:
    """Adaptive advertising interval. Integer rule shared with the firmware (hm_adaptive_interval_ms in
    protocol/c/hearme_packet.h) and the Android SDK (HearMeCodec.adaptiveIntervalMs): keep the offered
    load per channel near 0.5 packets per 320 us airtime -> interval = neighbours x 0.64 ms, clamped to
    100-250 ms (10 Hz down to 4 Hz)."""
    return min(250, max(100, (neighbours * 64 + 50) // 100))


def adaptive_rate_hz(neighbours: int) -> float:
    return 1000.0 / adaptive_interval_ms(neighbours)


def scene(rng, n):
    """List of (Vehicle, kind). Index 0 = critical rider."""
    far = rng.random() < 0.5
    v = rng.uniform(*S["crit_kmh"]) / 3.6
    y = 1.75 if far else -1.75
    x0 = S["crit_start_m"] if far else -S["crit_start_m"]
    out = [(Vehicle(rng.choice(["e_bike", "e_scooter"]), (x0, y), 270.0 if far else 90.0, v, secret=b"crit"), "crit")]
    for i in range(1, n):
        sec = b"bg%d" % i
        if rng.random() < S["parked_share"]:
            ky = rng.choice([-6.0, 6.0, 23.0, 27.0, -28.0, -32.0])
            x = rng.uniform(6.0, 80.0) * rng.choice([-1, 1])
            out.append((Vehicle("e_bike", (x, ky), 90.0, 0.0, secret=sec), "parked"))
        else:
            sp = rng.uniform(*S["bg_speed_mps"])
            street = rng.integers(4)
            s_mid = rng.uniform(-100, 100)          # position along the street at t = 12 s
            d = rng.choice([-1, 1])
            if street < 2:                          # east-west streets
                yy = 25.0 if street == 0 else -30.0
                hd = 90.0 if d > 0 else 270.0
                start = (s_mid - d * sp * 12.0, yy)
            else:                                   # north-south cross street(s)
                xx = 40.0 if street == 2 else -40.0
                hd = 0.0 if d > 0 else 180.0
                start = (xx, s_mid - d * sp * 12.0)
            out.append((Vehicle(rng.choice(["e_bike", "e_scooter", "motorcycle"]), start, hd, sp, secret=sec), "moving"))
    return out


def positions(vehs, t):
    xy = np.array([v.state(float(t))[:2] for v, _ in vehs])
    return xy


def trial(args):
    n, k, adaptive = args[:3]
    if len(args) > 3:
        S.update(args[3])          # per-task overrides (duty cycle, body loss); every task sets the same keys
    rng = np.random.default_rng(np.random.SeedSequence([SEED, n, k]))
    rmac = np.random.default_rng(np.random.SeedSequence([SEED, n, k, 1 + int(adaptive)]))
    vehs = scene(rng, n)
    crit = vehs[0][0]
    t_arr = S["crit_start_m"] / crit.speed_mps
    T = t_arr + 0.5
    rate = adaptive_rate_hz(n - 1) if adaptive else 1.0 / S["adv_interval_s"]
    per = 1.0 / rate

    # ---- advertising events (N x K)
    K = int(math.ceil(T / per)) + 2
    gaps = per + rmac.uniform(0, S["adv_delay_max_s"], size=(n, K))
    ev = rmac.uniform(0, per, size=(n, 1)) + np.concatenate([np.zeros((n, 1)), np.cumsum(gaps[:, :-1], axis=1)], axis=1)
    bid = np.repeat(np.arange(n), K)
    ev = ev.ravel()
    keep = ev < T
    ev, bid = ev[keep], bid[keep]
    phase = rmac.uniform(0, 3 * S["scan_window_s"])
    ch = ((ev + phase) // S["scan_window_s"]).astype(np.int64) % 3
    st = ev + ch * S["chan_hop_s"]                     # the copy that lands on the scanned channel
    order = np.argsort(st)
    st, bid = st[order], bid[order]
    sent = np.bincount(bid, minlength=n)

    # ---- RSSI per packet (positions on a 0.1 s grid, correlated scatter, body loss)
    G = int(T / 0.1) + 2
    tg = np.arange(G) * 0.1
    pos = np.stack([positions(vehs, t) for t in tg], axis=1)      # n x G x 2
    a = math.exp(-0.1 / S["shadow_tau_s"])
    sh = np.empty((n, G))
    sh[:, 0] = rmac.normal(0, S["shadow_sd_db"], n)
    for g in range(1, G):
        sh[:, g] = a * sh[:, g - 1] + S["shadow_sd_db"] * math.sqrt(1 - a * a) * rmac.normal(size=n)
    gi = np.minimum((st / 0.1).astype(np.int64), G - 1)
    px, py = pos[bid, gi, 0], pos[bid, gi, 1] - S["ped_y"]
    d = np.maximum(np.hypot(px, py), 0.3)
    rel = np.degrees(np.arctan2(px, py))                           # pedestrian faces north (the road)
    body = S["body_db"] * (1 - np.cos(np.radians(rel))) / 2.0
    rssi = S["p1m_dbm"] - 10 * S["path_loss_n"] * np.log10(d) + sh[bid, gi] - body

    # ---- collisions with capture
    air = S["adv_air_s"]
    m = len(st)
    imax = np.full(m, -np.inf)
    for kk in range(1, 64):
        if kk >= m:
            break
        ov = (st[kk:] - st[:-kk]) < air
        if not ov.any():
            break
        idx = np.nonzero(ov)[0]
        imax[idx] = np.maximum(imax[idx], rssi[idx + kk])          # later packet interferes with earlier
        imax[idx + kk] = np.maximum(imax[idx + kk], rssi[idx])     # and vice versa
    ok = (rssi >= S["sensitivity_dbm"]) & ((imax == -np.inf) | (rssi - imax >= S["capture_db"]))
    ok &= rmac.random(m) >= S["residual_loss"]
    if S.get("listen_window_s") is not None:      # duty-cycled scan: the packet must fit inside a listen window
        ok &= ((st + phase) % S["scan_window_s"]) + air <= S["listen_window_s"]
    # active scanning: one scan request/response per beacon after its first packet; phone deaf meanwhile
    first = {}
    for j in np.nonzero(ok)[0]:
        b = bid[j]
        if b not in first:
            first[b] = j
    busy_s = np.array(sorted(st[j] + air for j in first.values()))
    if busy_s.size:
        busy_len = S["t_ifs_s"] + S["scan_req_air_s"] + S["t_ifs_s"] + S["scan_rsp_air_s"]
        ii = np.searchsorted(busy_s, st + air, side="right") - 1    # last exchange starting before this packet ends
        hit = (ii >= 0) & (st < busy_s[np.maximum(ii, 0)] + busy_len)
        own = np.zeros(m, dtype=bool)
        for j in first.values():
            own[j] = True
        ok &= ~(hit & ~own)
    recv = np.bincount(bid[ok], minlength=n)
    strong = np.bincount(bid[rssi >= S["sensitivity_dbm"]], minlength=n)   # packets the phone could hear alone

    # ---- metrics for vehicles within 25 m (at mid-trial): share of the packets strong enough to be heard
    # that survive collisions and scan-request gaps, and time to first detection
    mid = positions(vehs, T / 2)
    near = np.hypot(mid[:, 0], mid[:, 1] - S["ped_y"]) <= S["near_m"]
    near &= strong > 0
    share = (recv[near] / strong[near]).tolist()
    det = []
    succ_t = [st[ok & (bid == b)] for b in range(n)]
    horizon = 10.0
    for b in np.nonzero(near)[0]:
        if T <= horizon + 1:
            break
        for q in rmac.uniform(0, T - horizon, size=3):
            ts = succ_t[b]
            jx = np.searchsorted(ts, q)
            det.append(float(ts[jx] - q) if jx < ts.size and ts[jx] - q <= horizon else math.inf)

    # ---- the real receiver on the received packets
    cfg = apply_profile(Config(), "phone")
    cfg.priority_admit = adaptive
    rx = Receiver(cfg)
    beacons = [Beacon(v, rng) for v, _ in vehs]
    crit_key = hp.rolling_id_for(b"crit", hp.epoch_of(T0 + 0.0)) + ":" + crit.vtype
    perr = GpsError(rng)
    first_warn = math.nan
    oi = np.nonzero(ok)[0]
    jj = 0
    t = 0.0
    while t < T:
        tn = t + 0.1
        ex, ey = perr.at(t)
        lat, lon = to_latlon(ex, S["ped_y"] + ey)
        rx.set_pose(lat, lon, 0.0)
        while jj < oi.size and st[oi[jj]] < tn:
            j = oi[jj]
            jj += 1
            for e in rx.process_packet(float(st[j]), float(round(rssi[j])), beacons[bid[j]].packet(float(st[j]))):
                if e["urgency"] >= WARN and e["id"] + ":" + e["type"] == crit_key and math.isnan(first_warn):
                    first_warn = e["t"]
        rx.tick(tn)
        t = tn
    lead = t_arr - first_warn if not math.isnan(first_warn) else 0.0
    return dict(n=n, adaptive=adaptive, rate_hz=rate, warned3=bool(lead >= S["lead_ok_s"]), lead=lead,
                share=share, det=det, crit_share=float(recv[0] / max(sent[0], 1)))


def wilson(k, n, z=1.959964):
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def summarise(rows):
    out = {}
    for mode in (False, True):
        lst = []
        for n in NS:
            r = [x for x in rows if x["n"] == n and x["adaptive"] == mode]
            k = sum(x["warned3"] for x in r)
            share = [s for x in r for s in x["share"]]
            det = np.array([s for x in r for s in x["det"]])
            def pct(q):
                v = float(np.percentile(det, q)) if det.size else math.nan
                return None if not math.isfinite(v) else round(v, 3)
            lst.append(dict(n=n, trials=len(r), rate_hz=round(r[0]["rate_hz"], 2),
                            warned3=k / len(r), warned3_ci=wilson(k, len(r)),
                            lead_median_s=float(np.median([x["lead"] for x in r])),
                            packet_share_mean=float(np.mean(share)) if share else math.nan,
                            packet_share_vehicles=len(share),
                            crit_packet_share_mean=float(np.mean([x["crit_share"] for x in r])),
                            detect_median_s=pct(50), detect_p95_s=pct(95), detect_samples=int(det.size),
                            detect_over_10s=float(np.mean(~np.isfinite(det))) if det.size else math.nan))
        out["adaptive" if mode else "baseline"] = lst
    return out


def plot(res, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8), dpi=150)
    for key, lab, col, mk in [("baseline", "10 Hz beacons, v1.1 receiver", "#c0392b", "o"),
                              ("adaptive", "adaptive rate + priority receiver", "#1f6fd1", "s")]:
        L = res[key]
        x = [p["n"] for p in L]
        y = [100 * p["warned3"] for p in L]
        lo = [100 * (p["warned3"] - p["warned3_ci"][0]) for p in L]
        hi = [100 * (p["warned3_ci"][1] - p["warned3"]) for p in L]
        a1.errorbar(x, y, yerr=[lo, hi], color=col, marker=mk, capsize=3, lw=2, label=lab)
        a2.plot(x, [100 * p["packet_share_mean"] for p in L], color=col, marker=mk, lw=2, label=lab)
    for a in (a1, a2):
        a.set_xscale("log")
        a.set_xticks(NS)
        a.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        a.set_xlabel("HearMe vehicles in radio range (N)")
        a.grid(alpha=0.3, which="both")
        a.set_ylim(0, 102)
    a1.axhline(95, color="#555", ls=":", lw=1)
    a1.set_ylabel("crossings warned ≥ 3 s ahead (%)")
    a1.set_title("Warned ≥ 3 s ahead (95% CI)")
    a2.set_ylabel("packets received of those above sensitivity (%)")
    a2.set_title("Packets received per vehicle (≤ 25 m)")
    a1.legend(loc="lower left", fontsize=9)
    fig.suptitle("HearMe busy-junction stress test (SIMULATED, radio calibrated from our real phone test)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=400)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args()
    out = os.path.join(HERE, "..", "docs", "stress")
    os.makedirs(out, exist_ok=True)
    jobs = [(n, k, ad) for ad in (False, True) for n in sorted(NS, reverse=True) for k in range(a.trials)]
    t0 = time.time()
    with Pool(a.workers) as pool:
        rows = pool.map(trial, jobs, chunksize=4)
    rt = time.time() - t0
    res = summarise(rows)
    res["meta"] = dict(label="SIMULATED busy-junction stress test (radio calibrated from REAL phone test)",
                       generated_by="sim/stress.py", trials_per_point=a.trials, seed=SEED, runtime_s=round(rt, 1),
                       params=STRESS)
    json.dump(res, open(os.path.join(out, "stress_results.json"), "w", encoding="utf-8"), indent=1)
    plot(res, os.path.join(out, "stress_test.png"))
    for key in ("baseline", "adaptive"):
        print(key)
        for p in res[key]:
            print(f"  N={p['n']:4d} rate {p['rate_hz']:5.2f} Hz  pkts {100*p['packet_share_mean']:5.1f}%  "
                  f"det med {p['detect_median_s']} p95 {p['detect_p95_s']} (>10s {100*p['detect_over_10s']:.1f}%)  "
                  f"warned>=3s {100*p['warned3']:5.1f}% ({100*p['warned3_ci'][0]:.1f}-{100*p['warned3_ci'][1]:.1f})")
    print(f"runtime {rt:.0f} s")


if __name__ == "__main__":
    main()
