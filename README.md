# HearMe

**Electric vehicles are silent. We made them speak.**

**60-second tour for judges: https://hearme-lab.vercel.app/?tour=1** (use headphones)

**Live demo: https://hearme-lab.vercel.app** · phone app at `/phone.html` · city dashboard at `/dashboard` · put on headphones, press **D** for the 85 s demo

## Results at a glance

- **98.05 %** of crossings warned ≥ 3 s before the rider arrives, and close calls **193 → 10.0 per 1,000** (simulated, radio calibrated from our real phone test, receiver v1.2); **1.0 per 1,000** with a dedicated +10 dBm beacon. [`docs/results_provenance.md`](docs/results_provenance.md), [`docs/sensitivity`](docs/sensitivity/beacon_margin.md)
- Heard to **about 70 m** in a real two-phone test (Android → iPhone, in hand). [`docs/field_test`](docs/field_test/results_real.md)
- **≥ 95 %** warned with up to **300 HearMe vehicles** in range (simulated busy junction, adaptive rate). [`docs/stress`](docs/stress/stress_test.md)
- **17 of 19** requirements pass, 2 partial, 0 fail. [`docs/requirements.md`](docs/requirements.md)
- Survey of **35 people**: **86 %** had been surprised by a quiet vehicle (self-selected sample). [`docs/survey/results.md`](docs/survey/results.md) · listening test: [/listen.html](https://hearme-lab.vercel.app/listen.html)
- About **$1.17 per protected person** in Dubai (estimate). [/impact.html](https://hearme-lab.vercel.app/impact.html)
- Pilot corridor by Ajman University with **11 fixed beacons**, about **$8,300–9,600** in total (estimate). [/pilot.html](https://hearme-lab.vercel.app/pilot.html)

Run it locally (Node 24, see `.nvmrc`):

```powershell
npm ci
npm run dev                # HearMe Lab on http://localhost:5173
```

Static production build, exactly as Vercel builds it: `npm run build:vercel` → `apps/lab/dist`.

WFEO Hackathon 2027 · Challenge 1: Inclusive Mobility
Team: Mohammed Shehadeh (lead), M. Ghaith Ali, Moundir Mekkaoui

Asia and Africa are switching to electric two- and three-wheelers fast, and they are nearly silent.
Blind and low-vision pedestrians cross streets by ear, so this transition removes their main safety cue.
HearMe is a low-cost Bluetooth Low Energy signal: e-bikes, tuk-tuks and buses broadcast a tiny packet
(type, speed, heading, optional position) ten times a second; bus stops and crossings broadcast their
names. A pedestrian's free phone app or vibrating wristband turns that into a directional warning,
*"Electric bike, fast, from your left, 3 seconds"*, or an announcement, *"Bus 12 arriving, front door on
your left"*. No internet, nothing installed on the road. Receivers can upload anonymous, aggregated
counts so a city can see where fast two-wheelers and near misses cluster near schools and stops.

> The Lab, traffic and city data are simulated, and every simulated number is labelled as such.
> A real two-phone BLE test was done on campus (heard to about 70 m), see [`docs/field_test`](docs/field_test/results_real.md).

![Director mode: HearMe ON, warning from the left](docs/screenshots/director-5-hearme-on-alert.png)

## What is in the repo

| Path | What it is | Status |
|---|---|---|
| [`protocol/`](protocol/SPEC.md) | Packet spec (31-byte BLE legacy advertising, rolling ID, truncated HMAC), threat model, privacy design, path to a standard. Codecs in C (header-only), TypeScript and Python with shared [test vectors](protocol/test_vectors.json) | ✅ tested |
| [`packages/receiver-core`](packages/receiver-core/src/receiver.ts) | Receiver: RSSI → distance, alpha-beta filter, GPS closest-point-of-approach, ignore→aware→warn→urgent with hysteresis, English + Arabic alert text (the phone app adds Urdu, Hindi, French). Identical ports in [`sim/receiver.py`](sim/receiver.py) and [`firmware/lib/hearme_receiver`](firmware/lib/hearme_receiver) | ✅ C = TS = Python on all traces |
| [`apps/lab`](apps/lab) | **HearMe Lab**: the 3D demo (Vite + React + three.js / react-three-fiber), HRTF 3D audio, simulated BLE radio, director mode | ✅ e2e: 60 fps, 0 console errors |
| [`apps/receiver-pwa`](apps/receiver-pwa/src/PhoneApp.tsx) | Accessible pedestrian phone app (installable PWA, 5 languages: EN, AR, UR, HI, FR with right-to-left; vibration-only mode; two-way toggle; screen-reader live region) | ✅ |
| [`firmware/`](firmware/README.md) | ESP32-C3 vehicle beacon + wristband (PlatformIO), Wokwi setup with serial packet injection, native unit tests | ✅ all envs compile; not run on hardware |
| [`sim/`](sim) + [`docs/results`](docs/results/results.md) | Monte Carlo of 79,400 simulated crossing attempts, charts and results table | ✅ |
| [`apps/dashboard`](apps/dashboard/README.md) | City dashboard: FastAPI + SQLite + React/Leaflet, anonymous aggregates only, top-10 ranking, CSV export | ✅ |
| [`docs/`](docs/architecture.md) | Architecture, Mermaid diagrams (PNG/SVG), schematics (schemdraw), [BOM](docs/bom.md), [power budget](docs/power_budget.md), [maintenance](docs/maintenance.md), [limitations](docs/limitations.md) | ✅ |

## Run it

Requirements: Node 24 (see `.nvmrc`) and Python 3.11+ (with `numpy`, `matplotlib`, `fastapi`, `uvicorn`, `pytest`).

```powershell
npm install
npm run dev                      # HearMe Lab on http://localhost:5173
```

Open http://localhost:5173, **put on headphones**, press **Start**. For the linked phone screen, open
http://localhost:5173/phone.html in a second tab of the same browser: it receives the Lab's
simulated radio over a `BroadcastChannel` and runs its own copy of the receiver.

**Director mode** (the scripted 85-second video sequence, rendered at 1920×1080): press **D**, or open
http://localhost:5173/?director=1 and press Start. To record, make the browser full screen on a
1080p display and capture the window. The sequence goes: sighted street → blind mode → silent e-bike,
HearMe OFF → the same bike, HearMe ON → bus arrival → title.

| Key | Action |
|---|---|
| **D** | Start director mode |
| **Esc** | Stop director mode |
| **C** | Burned-in captions on/off |
| B | Blind mode / sighted view |
| H | Cycle HearMe OFF / ON / AVAS sound only |
| 1-4 | Scenarios: School crossing, Bus stop, Busy street at night, Two bikes from both sides |
| P / F / W | Side panel / phone / wristband |
| L | Speech language English / Arabic |
| Space | Pause |
| ? | Shortcut help |

Arabic speech needs an Arabic voice installed in the operating system (Windows: Settings → Time &
language → Speech). Captions and the phone app show the Arabic text either way.

City dashboard:

```powershell
npm --prefix apps/dashboard/web install
npm --prefix apps/dashboard/web run build
python -m uvicorn apps.dashboard.api.main:app --port 8000   # http://127.0.0.1:8000
```

Simulation (about 5 minutes on 19 worker processes; `--quick` for a 25 s smoke run):

```powershell
python sim/montecarlo.py
```

## Tests

```powershell
python tests/run_all_tests.py
```

This runs:

- the Python codec tests;
- the TypeScript codec and receiver tests (vitest);
- the **cross-language check**: C, TypeScript and Python receivers produce identical events on 14 shared traces, plus 28 config variants for C against Python;
- the C codec test;
- the firmware native unit tests;
- the dashboard API tests.

All suites pass. The Lab end-to-end test (Playwright, needs the dev server running) plays director mode
start to finish, fails on any console error, measures frame rate and writes the screenshots in
[`docs/screenshots`](docs/screenshots):

```powershell
$env:LAB_URL = "http://localhost:5173"; node apps/lab/e2e/director.mjs
```

Last run: director completed in 85 s, **60 fps** in director mode, the school scenario and the night
scenario, **0 console errors**. Director narration came from the run itself: *"You heard nothing.
An electric bike just passed 2.1 m in front of you at 26 km/h"*, then *"HearMe warned you 5.7 s before
it passed"*.

## Key simulation results (simulated, not measured)

Monte Carlo of a blind pedestrian at an unsignalised two-lane zebra crossing with random e-bike traffic
(200 riders/h, riders assumed **not** to yield, phone in pocket), 2,000 attempts per condition, seed
20270101. Current receiver v1.2 (near hold) on top of v1.1 (crossing-aware warning, GPS-uncertainty pass radius, warn hold); v1 and v1.1
rows are earlier versions, same seed and N. Full tables: [`docs/results/results.md`](docs/results/results.md),
[`docs/results/comparison_v1_v2.md`](docs/results/comparison_v1_v2.md).

| Condition | Warned ≥ 3 s | Continuous ≥ 3 s | Conflicts per 1,000 (95% CI) | False alarms / attempt | Mean wait | Phone-calibrated: warned ≥ 3 s | Phone-calibrated: conflicts per 1,000 |
|---|---|---|---|---|---|---|---|
| No warning (tyre noise only) | 0.0% | 0.0% | 193.0 (176.3–210.9) | 0.000 | 2.5 s | 0.0% | 193.0 |
| AVAS-style speaker | 0.0% | 0.0% | 193.0 (176.3–210.9) | 0.000 | 2.5 s | 0.0% | 193.0 |
| HearMe with GPS, receiver v1 (earlier) | 94.0% | 79.0% | 22.0 (16.4–29.4) | 0.004 | 4.9 s | — | — |
| **HearMe with GPS, receiver v1.2 (current)** | **99.55%** | – | **0.0 (0.0–1.9)** | **0.033** | **9.1 s** | **98.05%** | **10.0** |
| HearMe with GPS, receiver v1.1 (earlier) | 99.6% | 98.9% | 0.0 (0.0–1.9) | 0.036 | 7.9 s | 98.1% | 11.5 |
| HearMe RSSI-only, receiver v1.1 (earlier) | 99.9% | 93.5% | 86.0 (74.5–99.1) | 16.311 | 50.1 s | 91.9% | 110.0 |

Phone-calibrated columns: radio calibrated with our real two-phone field test (4.2 dB scatter). v1.2 row from `docs/results/two_way.md` (two-way off); its continuous-warning share was not recomputed (–).

- With GPS, v1.1 had no conflicts in 2,000 simulated crossings (v1: 44) and far-lane riders now get a
  continuous warning in 98.1% of cases (v1: 67.4%), at the cost of 3 s more waiting at the kerb.
- RSSI-only mode remains unusable as a crossing aid: many false alarms, long waits and give-ups.
- Audio: an AVAS speaker warns in time only in a very quiet street (35 dB(A)); from 40 dB(A) up, and in
  normal traffic noise, it fails (`docs/results/audio_background_noise.png`). These rest on assumed sound levels.

### Engineering evidence (new)

| Topic | Result (labelled as in each doc) | Doc |
|---|---|---|
| Busy junction (BLE collisions, 1–500 vehicles in range) | warned ≥ 3 s stays ≥ 95 % up to N = 100 with 10 Hz beacons; up to N = 300 with the adaptive rate + priority receiver (SIMULATED) | [`docs/stress/stress_test.md`](docs/stress/stress_test.md) |
| Latency, packet → speech | ≈ 66 ms on a laptop (part measured), ≈ 0.5 s worst case on a phone (estimate) | [`docs/stress/latency.md`](docs/stress/latency.md) |
| Two-way warning (opt-in), receiver v1.2 | phone-calibrated: close calls 10.0 → slow down 5.0, give way 1.5, mixed 6.5 per 1,000; default radio: 0.0 → 8.0 / 2.0 / 7.5 (worse) (SIMULATED, rider reaction assumed) | [`docs/results/two_way.md`](docs/results/two_way.md) |
| Requirements (19) and threats | 17 pass, 2 partial (two-way; R19 minimum signal: phones 4 dB short), 0 fail, of 19 | [`docs/requirements.md`](docs/requirements.md), [`docs/threats.md`](docs/threats.md) |
| Power and carbon | wristband 2.30 days on a 300 mAh cell (2.02 as built, 2 h walking; was 1.15 / 1.53 days on 150 / 200 mAh); parked beacon 4.5 µA, 0.03 % of a 36 V 10 Ah pack per month; beacon 0.4–2 kg CO₂e (estimates) | [`docs/sustainability.md`](docs/sustainability.md), [`docs/stress/wrist_duty.md`](docs/stress/wrist_duty.md) |
| Accessibility | axe-core: 14 serious → 0 on every page; vibration-only mode; EN/AR/UR/HI/FR | [`docs/a11y/accessibility.md`](docs/a11y/accessibility.md) |
| Survey (35 people, self-selected) | 86 % surprised by a quiet vehicle; usefulness 3.9 / 5; wristband vibration the top alert choice (19) | [`docs/survey/results.md`](docs/survey/results.md) |
| Listening test (real people) | anonymous 3-minute test of the real alert engine; live results by group | [/listen.html](https://hearme-lab.vercel.app/listen.html), [results](https://hearme-lab.vercel.app/listen-results.html), [`docs/listening/README.md`](docs/listening/README.md) |
| Pilot corridor (OpenStreetMap) | Sheikh Ammar Bin Hummaid St by Ajman University: 8 unsignalled crossings, 2 school gates, campus gate = 11 fixed beacons; pilot total $8,315–9,591 incl. 15 % contingency (EST; OSM incomplete, no bus stops mapped) | [/pilot.html](https://hearme-lab.vercel.app/pilot.html), [`docs/pilot/pilot_plan.md`](docs/pilot/pilot_plan.md) |
| Sensitivity | base 98.05 % warned ≥ 3 s; three realistic worst cases break 95 %: beacon power −8 dB (36.5 %), body blocking 20 dB (73.7 %), GPS error 10 m (88.8 %); transmit power matters most. With a dedicated +10 dBm beacon only 10 m GPS error still fails (94.65 %); R19 minimum signal −64.9 dBm at 1 m (SIMULATED) | [`docs/sensitivity/sensitivity.md`](docs/sensitivity/sensitivity.md) |
| Reproducibility | `python tools/reproduce.py` (full) / `--quick` (CI on every push); every key number traced to a script and file | [`docs/results_provenance.md`](docs/results_provenance.md) |

## Honest status

- **Not done:**
  - The firmware compiles for ESP32-C3 but has not been flashed or run in Wokwi.
  - No user testing with blind pedestrians or riders.
  - Wristband battery passes 2 days only on a datasheet estimate with a 300 mAh cell (2.02 days as built, 1 % margin); not measured (`docs/requirements.md` R13).
- **Assumptions:** all radio, acoustic and behaviour parameters are cited or marked ASSUMPTION in [`sim/params.py`](sim/params.py) and [`apps/lab/src/config/radio.ts`](apps/lab/src/config/radio.ts).
- **Known receiver weaknesses** found by the simulation, listed in [`docs/limitations.md`](docs/limitations.md):
  - RSSI-only time-to-reach is optimistic.
  - An 8 m pass radius is close to GPS error for the far lane.
  - `warn_ttr_s` = 6 s is shorter than the time needed to cross two lanes.
- **Costs:** $1 per vehicle is realistic only as the added cost inside a vehicle that already has Bluetooth. A retrofit is about $2.5–5, or $4–8 with GPS, at 10,000 units (estimates, [`docs/bom.md`](docs/bom.md)).

## Credits

All sounds are synthesised at runtime and all 3D models are built from primitives. See
[`apps/lab/ATTRIBUTION.md`](apps/lab/ATTRIBUTION.md).
