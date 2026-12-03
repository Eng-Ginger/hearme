# Accessibility of everything we ship

## axe-core (WCAG 2.0/2.1 A + AA rules), every page

`apps/lab/e2e/axe.mjs` runs axe-core 4 (via `@axe-core/playwright`) on the production build: Lab landing, Lab
running, Lab two-way scenario, 60-second tour, phone app, city dashboard, impact calculator, credits.
Raw results: `axe_before.json`, `axe_after.json`. Counts are affected elements (nodes).

| Page | Before: critical / serious | After: critical / serious |
|---|---|---|
| Lab (landing) | 0 / 1 | 0 / 0 |
| Lab (running) | 0 / 1 | 0 / 0 |
| Lab (two-way scenario) | 0 / 1 | 0 / 0 |
| 60-second tour | 0 / 0 | 0 / 0 |
| Phone app | 0 / 1 | 0 / 0 |
| City dashboard | 0 / 10 | 0 / 0 |
| Impact calculator | 0 / 0 | 0 / 0 |
| Credits | 0 / 0 | 0 / 0 |
| **Total** | **0 / 14** | **0 / 0** |

All 14 were one rule, `label-content-name-mismatch` (the accessible name did not contain the visible text, which
breaks voice control such as "click Listening"):
- the phone app's big Listen button had an `aria-label` that differed from its text (the Lab embeds the phone,
  so it counted on 4 pages): removed; the visible text is the name;
- the dashboard's 10 ranked-cell buttons had a long `aria-label`: replaced by the visible text plus hidden
  "Rank" and "Score … Show on map" text.

`apps/lab/e2e/phone.mjs` also runs axe on the phone app in Urdu (right-to-left) with the vibration settings open: 0
serious / critical. axe checks only part of WCAG; we have not yet tested with screen-reader users.

## Vibration-only (deaf-blind) mode

Phone app (`/phone.html`) and Lab ("Vibration only" button, key V): no speech and no earcons. Side and urgency by
pattern (survey request), shared code `vibOnlyPattern()` in `packages/receiver-core/src/haptics.ts` (unit-tested):

| Alert | Default pattern (ms on/off) |
|---|---|
| Vehicle from the left | 2 short (150, 120, 150) |
| Vehicle from the right | 3 short (150, 120, 150, 120, 150) |
| Urgent, any side | 1 long (900) |
| Other side (ahead / behind / unknown) | 2 long (450, 200, 450) |
| "Vehicle nearby" | none (avoids alert fatigue) |

Each of the four can be changed to 2 short, 3 short, 1 long, 2 long or short + long, with a Test button.
Settings are saved on the phone. Browsers only vibrate after the user has tapped the page; iPhone Safari does not
support web vibration at all (a native app or the wristband is needed there).

## Languages

Phone app: English, Arabic, **Urdu, Hindi, French** (new). Arabic and Urdu use right-to-left layout. Alerts are
spoken with the browser's voices. If the device has no voice for the language, the app says so and shows the
alert as text only. On our test PC (Chromium, Windows) only English and Arabic voices exist, so Urdu, Hindi and
French were text-only there. English and Arabic alert texts come from the receiver core. Urdu, Hindi and French
texts are built from the alert fields (`apps/receiver-pwa/src/i18n.ts`). **They are draft translations and need a
check by native speakers.**

## Video captions

`docs/video/captions.srt` (local video project, not pushed): 49 English captions made from the script and
`voiceover_timings.txt` by `docs/video/make_captions.py`, max 2 lines of 42 characters. Timings come from the 2.2
words/s voice-over pace and must be checked against the recorded voice. The Remotion project shows them burned in
by default; `--props='{"captions":false}'` turns them off.
