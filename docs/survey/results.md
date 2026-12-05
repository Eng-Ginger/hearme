# Survey results (aggregate, anonymous)

**35 responses, 3–4 December 2026.** Online questionnaire shared by the team. This is a **self-selected
sample**: people who chose to answer, not a random sample of blind or low-vision people, so the shares below
describe these 35 people only. No names or contact details are kept; only these aggregate numbers are in the repo.

## Who answered

| Group | People |
|---|---|
| Low vision | 7 |
| Sighted carer of a blind or low-vision person | 5 |
| Sighted | 23 |
| Fully blind | 0 |
| **Total** | **35** |

No fully blind person answered, so the results do not represent blind cane or guide-dog users; the listening
test (`/listen.html`) and the pilot are where that gap must be closed.

## Results

| Question | Result |
|---|---|
| Surprised by a quiet e-bike, scooter or car | **30 of 35 (86 %)**; 6 of 7 people with low vision |
| How useful HearMe would be (1–5) | average **3.9**; 24 of 35 rated 4 or 5 |
| Preferred alert (more than one allowed) | wristband vibration **19**, voice in earphones 16, phone vibration 16, phone speaker 14; 5 of 7 people with low vision chose the wristband |

**Main worries:** false or too frequent alerts, alerts that are too strong, privacy.

**Requests:** customisable vibration, smartwatch support, warning the riders as well.

## What we changed because of it

- Customisable vibration: vibration-only mode with selectable patterns (left 2 short, right 3 short, urgent 1 long
  by default) in the phone app (`docs/a11y/accessibility.md`).
- Warning riders: the opt-in two-way mode (protocol v1.3, `docs/results/two_way.md`).
- False / frequent alerts: "aware" level is vibration only, warn hold and near hold limit repeats; false alarms are
  a tracked requirement (R3, `docs/requirements.md`).
- Privacy: rolling IDs, no location in pedestrian packets (R7, `docs/threats.md`).
- Smartwatch support: not built yet.
