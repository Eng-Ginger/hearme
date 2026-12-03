# HearMe two-phone radio test

**What you need:** two Android phones. Phone A sends HearMe packets. Phone B measures them. You also need a tape measure (or count steps, ~0.75 m each) and a long, open place like a pavement, park path or empty car park. A helper makes it easier.

## 1. Install HearMe Rider on Phone A
1. On Phone A, open this link in Chrome: **https://github.com/eng-ginger/hearme/releases/download/field-test-apk/HearMe-Rider.apk**
2. When Chrome warns about the file, tap **Download anyway**.
3. Open the downloaded file. If Android says *"For your security, your phone is not allowed to install unknown apps from this source"*, tap **Settings**, turn on **Allow from this source** for Chrome, then go back and tap **Install**.
4. If Play Protect warns, tap **More details → Install anyway** (the test build is not on the Play Store).
5. A newer build installs over the old one. Download the same link again.

## 2. Start broadcasting (Phone A)
1. Turn on Bluetooth and Location.
2. Open **HearMe Rider** and tap **START**. Allow **Nearby devices** (this one is required). Location and Notifications are optional.
3. The screen shows **Broadcasting HearMe**. The big number counts packets on air (about 10 per second). The **rolling ID** is also shown.
4. You can turn the screen off now. A notification shows that broadcasting is still on. Tap **STOP** when you finish.

## 3. Measure with nRF Connect (Phone B)
1. Install **nRF Connect for Mobile** (Nordic Semiconductor) from the Play Store.
2. Open it and go to the **Scanner** tab. Tap **Filter** and type `HearMe` in the name box (builds before v1.2 used `HearMe-Test`). If the name does not show up, filter by manufacturer data (company `0xFFFF`) instead. The HearMe service UUID `4f2a6c1e-…` is in the scan response.
3. Tap **Scan**. The number next to the signal icon is the **RSSI** in dBm, for example −67. Closer to 0 means a stronger signal.
4. To log it, tap the device row so it opens. Then use the **RSSI graph** tab (swipe the scanner list left) and let it run for 20 s.
5. To export, open the **⋮ menu → Export** (or the log screen → **Save / Share**). Send the file to yourself, for example by email or Google Drive.
6. Name each file like `10m_hand.csv` or `10m_pocket.txt`. On your PC, put the files in `docs/field_test/logs/`. They are optional. If you don't have them, typing the numbers into the CSV is enough.

## 4. The test
Hold Phone B at chest height, like a pedestrian. Phone A stays still at about 1 m above the ground, like a phone on a bike handlebar.

**Fixed distances:** 1, 5, 10, 15, 20, 30, 40, 50, 60 m. At each distance:
- **in hand:** Phone B in your hand, screen facing Phone A. Wait about **20 s** and read the RSSI a few times.
- **in pocket:** Phone B in your front trouser pocket, with your **back** to Phone A (your body is between the two phones). Wait about 20 s. If you can, keep nRF Connect logging. Otherwise take the phone out quickly and read the last value.

**Walk-up test (3 times):** start 70 m away with Phone B in your hand. Walk slowly toward Phone A. Note the distance at which HearMe **first appears** in nRF Connect.

## 5. Write down the results
Fill in `docs/field_test/results.csv`, with one row per reading (several rows per distance are fine):

| distance_m | position | rssi_dbm | notes |
|---|---|---|---|
| 10 | hand | -71 | |
| 10 | pocket | -80 | back turned |
| 60 | pocket | | not found |
| 48 | walkup | | first seen, try 1 |

- `position` is `hand`, `pocket` or `walkup`.
- If the phone is **not found** at a distance, leave `rssi_dbm` empty and write `not found` in notes.

Then run `python analysis/phone_test.py`. It makes the plot and `docs/field_test/results_real.md`.
