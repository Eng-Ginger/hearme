# Listening test (real people)

- **Take it:** https://hearme-lab.vercel.app/listen.html (also linked from the Lab menu bar). About 3 minutes, anonymous,
  works on phones and laptops, keyboard and screen-reader accessible, optional eyes-closed mode (dark screen).
- **Live results:** https://hearme-lab.vercel.app/listen-results.html (refreshes every 30 s).
- **CSV of every trial:** `python tools/listening_csv.py` -> `docs/listening/results.csv`.

## Method
1. One-line consent and one question: blind / low vision / sighted helper / sighted.
2. Headphone check: a left-only and a right-only 600 Hz tone in random order. Both must be named correctly to go on
   (retries allowed, count stored).
3. 12 trials in random order: each of e-bike / e-scooter × left / right × normal / urgent once (8), plus 4 drawn
   at random. Each trial uses the Lab's real alert engine (`apps/lab/src/audio/audio.ts`): HRTF 3D vehicle sound
   driving along the road 4 m in front from the chosen side, moderate street background (the Lab's 62 dB(A) setting),
   then at 2 s the spatial earcon (warn or urgent) and the spoken alert from `vehicleText()` in receiver-core
   (normal = WARN, "… from your left, 4 seconds"; urgent = URGENT, "Stop! … 2 seconds").
4. Answers: big buttons or arrow keys (← →, then ↓ normal / ↑ urgent). Stored: correct side, correct urgency,
   reaction time from alert start to each answer.

## What is stored (and not)
Stored per finished test (private Vercel Blob store `hearme-listening`, one JSON per test, via `api/listen.ts`):
group, eyes-closed flag, phone or laptop (from pointer type), headphone-check tries, the 12 trials, and the date
(no time of day). **Not stored:** name, e-mail, IP address, user agent, cookies, location.

## Limits (be honest when reporting)
- The spoken warning names the side, so "correct side" measures the whole HearMe alert (3D sound + speech), not 3D
  sound alone.
- Self-selected, unsupervised volunteers; headphone placement and volume are not controlled beyond the check.
- Groups with few people are not reliable; report n for every number.
