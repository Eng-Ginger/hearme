"""Reproduce every simulation, figure and key number of the HearMe submission from fixed seeds.

  python tools/reproduce.py            # full: reruns everything in place with the published sample sizes (~30 min)
  python tools/reproduce.py --quick    # quick: every generator with tiny samples in a temporary copy of the repo
                                       # (published files untouched), deterministic numbers recomputed exactly,
                                       # then every key number checked against the committed output files
  python tools/reproduce.py --check    # only the key-number check
  python tools/reproduce.py --write-provenance   # regenerate docs/results_provenance.md from KEY below

Exit code 1 if a step fails or a key number differs from the value quoted in the submission.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
NPX = "npx.cmd" if os.name == "nt" else "npx"

# (script, full args, quick args). Order matters: later steps read earlier outputs.
STEPS = [
    ("analysis/phone_test.py", [], ["--n", "40"]),                    # real phone data -> fit -> calibrated MC
    ("sim/montecarlo.py", [], ["--quick"]),                           # main study (quick -> docs/results/quick/)
    ("sim/report.py", [], []),                                        # results.md from results.json
    ("sim/plots.py", [], []),                                         # docs/results/*.png|svg
    ("sim/compare_v1_v2.py", [], []),                                 # receiver v1 vs v2 comparison
    ("sim/two_way.py", [], ["--n", "40"]),                            # R1/R3/R4/R18 numbers (receiver v1.2)
    ("sim/side_accuracy.py", [], ["--n", "60"]),                      # R2
    ("sim/stress.py", ["--trials", "2000"], ["--trials", "20"]),      # R10/R11 busy junction
    ("sim/wrist_duty.py", [], ["--trials", "20"]),                    # wristband duty cycle
    ("sim/sensitivity.py", [], ["--n", "40"]),                        # tornado chart
    ("sim/beacon_margin.py", [], ["--n", "20"]),                      # R19 minimum signal, dedicated-beacon / Coded tornado
    ("sim/gen_city_data.py", [], []),                                 # synthetic dashboard data (labelled synthetic)
    ("sim/make_traces.py", [], []),                                   # cross-language test traces
    ("analysis/power_calc.py", [], []),                               # battery / parked drain (R13/R14)
    ("analysis/pilot_osm.py", [], []),                                # pilot corridor from the cached OSM extract
    ("docs/schematics/vehicle_beacon.py", [], []),
    ("docs/schematics/wristband.py", [], []),
]
TS_STEPS = [("tools/impact_numbers.ts", [])]                          # impact calculator ($1.17, $54k)

j = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))


def req_counts():
    rows = [l for l in (ROOT / "docs/requirements.md").read_text(encoding="utf-8").splitlines() if re.match(r"\| R\d+ ", l)]
    res = [l.rstrip(" |").split("|")[-1].strip().strip("*").upper() for l in rows]
    return dict(n=len(rows), pass_=sum(r.startswith("PASS") for r in res), partial=sum(r.startswith("PARTIAL") for r in res),
                fail=sum(r.startswith("FAIL") for r in res))


def pilot_total():
    lo, hi = j("docs/pilot/sites.json")["cost"]["total_usd"]
    txt = f"${lo:,}–{hi:,}"
    for p in ("docs/pilot_budget.md", "docs/pilot/pilot_plan.md"):
        if f"**{txt}**" not in (ROOT / p).read_text(encoding="utf-8"):
            return f"{txt} (MISSING in {p})"
    return txt


def sens_top():
    s = j("docs/sensitivity/sensitivity.json")["factors"]
    return max(s, key=lambda k: abs(s[k]["worst"]["warned_ge3_pct"] - s[k]["best"]["warned_ge3_pct"]))


# Key numbers quoted in the submission: (quoted text, meaning, extractor -> value, expected, script, output file)
KEY = [
    ("98.05 %", "Warned ≥ 3 s, GPS mode, phone-calibrated radio, receiver v1.2 (R1)",
     lambda: round(100 * j("docs/results/two_way.json")["phone_calibrated_radio"]["off"]["share_ge3"], 2), 98.05,
     "sim/two_way.py", "docs/results/two_way.json"),
    ("10.0", "Close calls per 1,000 crossings, same run (R4)",
     lambda: round(j("docs/results/two_way.json")["phone_calibrated_radio"]["off"]["conflicts_per_1000"], 1), 10.0,
     "sim/two_way.py", "docs/results/two_way.json"),
    ("193", "Close calls per 1,000 with no warning (baseline)",
     lambda: round(j("docs/results/results.json")["main"]["none"]["conflicts_per_1000"]), 193,
     "sim/montecarlo.py", "docs/results/results.json"),
    ("99.55 %", "Warned ≥ 3 s, GPS mode, default (uncalibrated) radio, receiver v1.2",
     lambda: round(100 * j("docs/results/two_way.json")["default_radio"]["off"]["share_ge3"], 2), 99.55,
     "sim/two_way.py", "docs/results/two_way.json"),
    ("70 m", "Real two-phone range (Android → iPhone, in hand): farthest distance with packets (R12, REAL)",
     lambda: max(int(r.split(",")[0]) for r in (ROOT / "docs/field_test/results.csv").read_text(encoding="utf-8").splitlines()[1:]
                 if r and ",hand," in r and r.split(",")[2].strip() not in ("", "none")), 70,
     "analysis/phone_test.py (data: docs/field_test/results.csv)", "docs/field_test/results_real.md"),
    ("95 % at 300 vehicles", "Warned ≥ 3 s with 300 HearMe vehicles in range, adaptive rate (busy junction)",
     lambda: round(100 * next(r["warned3"] for r in j("docs/stress/stress_results.json")["adaptive"] if r["n"] == 300), 2), 95.45,
     "sim/stress.py", "docs/stress/stress_results.json"),
    ("99.7 %", "Warnings that name the correct side (R2)",
     lambda: round(100 * j("docs/results/side_accuracy.json")["share"], 1), 99.7, "sim/side_accuracy.py", "docs/results/side_accuracy.json"),
    ("$1.17", "Cost per protected person, Dubai, impact calculator defaults (EST)",
     lambda: j("docs/impact_numbers.json")["dubai"]["cost_per_protected_person_usd"], 1.17, "tools/impact_numbers.ts", "docs/impact_numbers.json"),
    ("54,000", "Upfront cost, Dubai, impact calculator defaults: $53,640 ≈ $54k (EST)",
     lambda: round(j("docs/impact_numbers.json")["dubai"]["upfront_cost_usd"], -3), 54000, "tools/impact_numbers.ts", "docs/impact_numbers.json"),
    ("2.3 days", "Wristband battery, 300 mAh, v1.2 firmware, 2 h walking day (R13, EST)",
     lambda: round(j("docs/power_calc.json")["wrist_v12_light_sleep"]["days_300mAh"], 1), 2.3, "analysis/power_calc.py", "docs/power_calc.json"),
    ("17 of 19", "Requirements passing (2 partial: R18, R19; 0 fail)",
     lambda: f"{req_counts()['pass_']} of {req_counts()['n']}", "17 of 19", "(table) docs/requirements.md", "docs/requirements.md"),
    ("−64.9 dBm (R19)", "Minimum received signal at 1 m for ≥ 95 % warned with 20 dB body blocking (+4 dB over the calibrated phone)",
     lambda: j("docs/sensitivity/beacon_margin.json")["margin"]["a_body20"]["min_rssi_1m_dbm"], -64.9, "sim/beacon_margin.py", "docs/sensitivity/beacon_margin.json"),
    ("94.65 %", "Dedicated +10 dBm beacon, 10 m GPS error: the one worst case still below 95 %",
     lambda: j("docs/sensitivity/beacon_margin.json")["tornado"]["beacon"]["factors"]["gps"]["worst"]["warned_ge3_pct"], 94.65, "sim/beacon_margin.py", "docs/sensitivity/beacon_margin.json"),
    ("sensitivity base", "Sensitivity base: warned ≥ 3 s % (must equal R1)",
     lambda: j("docs/sensitivity/sensitivity.json")["base"]["warned_ge3_pct"], 98.05, "sim/sensitivity.py", "docs/sensitivity/sensitivity.json"),
    ("sensitivity top", "Assumption that moves warned ≥ 3 s the most",
     sens_top, None, "sim/sensitivity.py", "docs/sensitivity/sensitivity.json"),
    ("11 fixed beacons", "Pilot corridor fixed beacons (8 unsignalled crossings + 0 bus stops + 2 school gates + 1 campus gate)",
     lambda: j("docs/pilot/sites.json")["cost"]["fixed_beacons"], 11, "analysis/pilot_osm.py", "docs/pilot/sites.json"),
    ("$8,315–9,591", "Pilot total incl. 15 % contingency, 11 fixed beacons (EST); same total in pilot_budget.md and pilot_plan.md",
     lambda: pilot_total(), "$8,315–9,591", "analysis/pilot_osm.py", "docs/pilot/sites.json, docs/pilot_budget.md, docs/pilot/pilot_plan.md"),
]


def check() -> int:
    bad = 0
    print("\nKey numbers")
    for quoted, what, f, exp, script, out in KEY:
        try:
            v = f()
        except Exception as e:   # noqa: BLE001
            v = f"ERROR {e}"
        ok = exp is None or v == exp
        bad += not ok
        print(f"  {'OK ' if ok else 'BAD'} {quoted:22s} -> {v!s:12s} {'' if ok else '(expected ' + str(exp) + ')'}  [{out}]")
    return bad


def write_provenance():
    L = ["# Results provenance", "",
         "Every key number in the submission, the script that produces it and the output file it is read from.",
         "Re-run everything: `python tools/reproduce.py` (full, ~30 min) or `python tools/reproduce.py --quick` (all generators with tiny",
         "samples in a temporary copy, then this table is checked against the committed files; also run by CI on every push).",
         "Labels: SIM = simulated, SIM-CAL = simulated with radio calibrated from our real phone test, REAL = measured, EST = estimate.", "",
         "| Number in the submission | Meaning | Value now | Script | Output file |", "|---|---|---|---|---|"]
    for quoted, what, f, exp, script, out in KEY:
        try:
            v = f()
        except Exception:   # noqa: BLE001
            v = "(not generated)"
        if quoted == "sensitivity top":
            s = j("docs/sensitivity/sensitivity.json")["factors"][v]
            v = f"{s['label']}: {s['worst']['warned_ge3_pct']} % (worst) to {s['best']['warned_ge3_pct']} % (best)"
        L.append(f"| {quoted} | {what} | {v} | `{script}` | `{out}` |")
    s = j("docs/sensitivity/sensitivity.json")
    L += ["", "## Sensitivity (SIM-CAL, one factor at a time, 2,000 crossings per point)", "",
          "| Assumption | Worst / base / best | Warned ≥ 3 s worst / best | Close calls per 1,000 worst / best |", "|---|---|---|---|"]
    for k, r in s["factors"].items():
        L.append(f"| {r['label']} | {r['values']} | {r['worst']['warned_ge3_pct']} / {r['best']['warned_ge3_pct']} % "
                 f"| {r['worst']['close_calls_per_1000']} / {r['best']['close_calls_per_1000']} |")
    L += ["", "## Every generator, in run order", "", "| Script | Full run | Quick run |", "|---|---|---|"]
    for sc, fa, qa in STEPS:
        L.append(f"| `{sc}` | `{' '.join(fa) or '(defaults)'}` | `{' '.join(qa) or '(defaults)'}` |")
    L.append("| `tools/impact_numbers.ts` (npx tsx) | (defaults) | (defaults) |")
    L += ["", "Fixed seeds: Monte Carlo `mc_params.SEED` = 20270101 (every crossing derives its own SeedSequence), stress test 20271203.",
          "OSM pilot data is a cached extract (`docs/pilot/osm_raw.json`); `--refresh` downloads a new one, which can change the counts.",
          "Listening-test results are live data from real people (`/listen-results.html`, `python tools/listening_csv.py`), not reproduced."]
    (ROOT / "docs/results_provenance.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote docs/results_provenance.md")


def run_steps(base: Path, quick: bool) -> int:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", MPLBACKEND="Agg")
    fails = 0
    for sc, fa, qa in STEPS:
        if not (base / sc).exists():
            print(f"  FAIL {sc} (missing)"); fails += 1; continue
        t = time.time()
        r = subprocess.run([PY, sc, *(qa if quick else fa)], cwd=base, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        ok = r.returncode == 0
        if not ok and "No module named 'schemdraw'" in (r.stderr or ""):
            print(f"  SKIP {sc} (schemdraw not installed)"); continue
        fails += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {sc} {' '.join(qa if quick else fa)}  ({time.time() - t:.0f} s)", flush=True)
        if not ok:
            print((r.stderr or r.stdout)[-1500:])
    for sc, args in TS_STEPS:
        t = time.time()
        r = subprocess.run([NPX, "tsx", sc, *args], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        fails += r.returncode != 0
        print(f"  {'ok  ' if r.returncode == 0 else 'FAIL'} {sc}  ({time.time() - t:.0f} s)", flush=True)
        if r.returncode:
            print((r.stderr or r.stdout)[-1500:])
    return fails


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a = set(sys.argv[1:])
    if "--write-provenance" in a:
        write_provenance(); return
    fails = 0
    if "--check" not in a:
        quick = "--quick" in a
        if quick:
            tmp = Path(tempfile.mkdtemp(prefix="hearme-repro-"))
            files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
            for f in files:
                if f.startswith(("apps/", "docs/video", "docs/screenshots")) or f.endswith((".png", ".svg", ".mp4", ".jpg", ".webp", ".hdr")):
                    continue
                d = tmp / f; d.parent.mkdir(parents=True, exist_ok=True)
                try:
                    shutil.copy2(ROOT / f, d)
                except FileNotFoundError:
                    pass
            print(f"Quick run in {tmp} (published files untouched)")
            fails += run_steps(tmp, True)
            # deterministic outputs must match the committed ones exactly
            for p in ("docs/power_calc.json", "docs/pilot/sites.json"):
                same = json.loads((tmp / p).read_text(encoding="utf-8")) == json.loads((ROOT / p).read_text(encoding="utf-8"))
                fails += not same
                print(f"  {'same' if same else 'DIFF'} {p} (deterministic, recomputed)")
            shutil.rmtree(tmp, ignore_errors=True)
        else:
            print("Full run in place (published sample sizes)")
            fails += run_steps(ROOT, False)
    fails += check()
    print(f"\n{'ALL OK' if fails == 0 else str(fails) + ' problem(s)'}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
