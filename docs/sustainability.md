# Power and sustainability

Every number is tagged: **DS** = ESP32-C3 Series Datasheet **v2.5 (2026-11-11)**, section 5.6 "Current Consumption"
([Espressif](https://documentation.espressif.com/esp32-c3_datasheet_en.pdf)); **FW** = our firmware; **EST** =
estimate or assumption. Arithmetic: `analysis/power_calc.py` → `docs/power_calc.json`. Nothing here is measured
on our boards yet. Board extras (USB bridge, LEDs, regulator) add current and must be measured.

## 1. Currents used

| State | Current | Source |
|---|---|---|
| Radio receiving (scan window) | 84 mA | DS Table 5-7, RX 802.11b/g/n HT20. **v2.5 has no Bluetooth LE current row**, so this is used as the radio-on proxy (EST) |
| CPU idle / running, 160 MHz, radio off (Modem-sleep, peripherals on) | 21 / 28 mA | DS Table 5-8 |
| Light-sleep | 130 µA | DS Table 5-9 |
| Deep-sleep (RTC timer + memory) | 5 µA | DS Table 5-9 |
| BLE TX burst at +9 dBm incl. CPU | ~100 mA, ~5 % of the time (legacy + LE Coded sets) | EST (not in DS) |
| GPS module tracking | 25–50 mA | EST (ATGM336H-class to NEO-6M) |
| LDO + protection quiescent | 50 µA | EST |

## 2. Wristband (v1.3: 300 mAh LiPo, 85 % usable; v1.2 had 150–200 mAh)

**v1.2 firmware** (`firmware/src/wristband/main.cpp`): scan 60 ms every 100 ms while walking (the lowest duty cycle
that keeps warned ≥ 3 s within 1 point of continuous scanning, `docs/stress/wrist_duty.md`), full rate for 30 s after
a crossing or bus-stop beacon, Bluetooth off + light sleep when no step for 60 s (prototype: the button stands in for
an accelerometer step interrupt). Day (EST): 2 h walking with 10 full-rate boosts of 30 s, 22 h still, 100 alerts.

| Firmware | Current while walking | Per day | 150 mAh | 200 mAh | **300 mAh (v1.3 cell)** |
|---|---|---|---|---|---|
| v1.1, continuous scan | 84 mA | – | 1.5 h | 2.0 h | 3.0 h |
| **v1.2, light sleep between scan windows** | 50.9 mA | 111 mAh | 27.6 h = 1.15 days | 36.7 h = 1.53 days | **55.1 h = 2.30 days** (5.0 h walking) |
| v1.2 as built today (Arduino core has no `CONFIG_PM_ENABLE`, so no light sleep between windows) | 58.9 mA | 126 mAh | 1.01 days | 1.35 days | 48.5 h = 2.02 days |
| Option, not chosen: 30 ms / 300 ms + full rate near crossing beacons | 8.7 mA | 30 mAh | 4.2 days | 5.6 days | 8.5 days |

**Result (v1.3, 300 mAh): PASSES the 2-day target on the estimate: 2.30 days (55.1 h) with light sleep, 2.02 days
(48.5 h) as built.** The as-built margin is only 1 %, and neither figure is measured on a board. With the v1.2 cell
(150–200 mAh) it failed: the scan window that keeps warnings within 1 point needs the radio on 60 %
of the walking time, and the ESP32-C3 receiver draws 84 mA (DS Table 5-7 proxy). The 30/300 option would last 4–6
days but loses 4.5–19 points of warned ≥ 3 s at crossings without a beacon, so it is not used. A BLE SoC with ~5–7 mA
receive current (nRF52-class, to be confirmed from that datasheet) would give far more margin and allow a smaller cell. Light sleep between windows also needs an ESP-IDF build with power
management enabled and must be measured on the board.

**Does a 300 mAh cell still fit a wrist? (EST, v1.3)** A 602030-class LiPo is 6 × 20 × 30 mm (typical vendor size
for 300 mAh; the v1.2 402030-class 200 mAh cell was 4 × 20 × 30 mm). Same footprint, 2 mm thicker. Stack:
cell 6 mm + PCB with ESP32-C3-MINI-1 ~3.5 mm (module 3.2 mm, board 0.8–1.0 mm) + case walls ~2.5 mm ≈ **26 × 36 × 12–13 mm
case**, with the 10 mm coin motor beside the cell. That is smaller than a 40 mm smartwatch case and about as thick
as a sports watch, and fits an adult wrist (~50–65 mm wide across the top).

| Part | Mass (EST) |
|---|---|
| 300 mAh LiPo with protection PCB | ~6.5 g (1.11 Wh at ~170 Wh/kg) |
| PCB + ESP32-C3 module + charger, LDO, passives | ~4–5 g |
| Coin motor | ~1 g |
| Case | ~6–10 g |
| Silicone strap | ~6–10 g |
| **Wristband total** | **≈ 24–33 g** (v1.2 with a ~4 g cell: ≈ 21–30 g) |

So the bigger cell adds about 2.5 g. The total is in the range of a light fitness band or plastic watch.
Charging: R3 10k gives ~130 mA ≈ 0.4C, about 3 h for a full charge (no resistor change needed).

## 3. Vehicle beacon (on the vehicle battery, 85 % efficient buck)

| Situation | Power from the vehicle battery | Effect |
|---|---|---|
| Riding: CPU 21–28 mA + neighbour scan 10 % + TX bursts + GPS (59–91 mA at 3.3 V) | **0.23–0.36 W** | **0.04–0.06 % of a 48 V 13 Ah (624 Wh) e-bike pack per riding hour** |
| Parked, **prototype firmware** (light sleep 5 s / awake 1.5 s, GPS left powered) | 0.12–0.21 W | e-bike: 0.45–0.82 % of the pack per day; **12 V 7 Ah motorbike battery empty in 16–30 days** |
| Parked, production target (deep sleep 5 µA, GPS switched off, buck Iq 10–100 µA at 48 V) | 0.5–4.8 mW | the e-bike pack would take 15–143 years to drain: self-discharge dominates |
| **Parked, v1.2 hardware: ignition switches the buck EN** (U1 in shutdown, MCU and GPS unpowered) | 4.5 µA typ (LM5164 shutdown 3 µA typ, TI SNVSAU4C, + D2/C1 leakage, EST); 63 µA at datasheet worst case | 36 V 10 Ah pack: **3.2 mAh per month (0.03 %)**, worst case 45 mAh (0.45 %); empty after 254 years (worst 18): self-discharge dominates |

So the beacon costs nothing noticeable while riding. Parked drain mattered only for small lead-acid batteries with
the v1.1 prototype board; the production board must switch the GPS off and deep-sleep (`docs/power_budget.md` §3.2).
Integrated beacons (firmware on a BLE chip the vehicle already has) add only the advertising airtime.

## 4. Embodied carbon and e-waste (ESTIMATE)

No LCA exists for HearMe hardware. We built a range from published factors. Published figures vary over 150×
between simple and complex IoT devices ([Pirson & Bol 2021](https://arxiv.org/abs/2105.02082)), so treat these as order of magnitude.

| Part | Beacon (kg CO₂e) | Wristband (kg CO₂e) | Basis |
|---|---|---|---|
| MCU / radio module | 0.08–0.5 | 0.08–0.5 | worst-case MCU ~0.083 kg ([Southampton note](https://eprints.soton.ac.uk/385593/1/carbon_footprint.txt)); upper bound for a module with flash and RF (EST) |
| PCB (~15 cm² beacon, ~10 cm² band) | 0.05–0.48 | 0.03–0.32 | upper bound 0.032 kg/cm² for an 8-layer board with solder paste ([IoTCO2](https://arxiv.org/pdf/2403.10984)); our boards are 2-layer, so the real value is near the bottom |
| GPS module | 0.1–0.5 | – | EST (one more small IC + PCB) |
| Battery (1.11 Wh, 300 mAh LiPo, v1.3) | – | 0.07–0.12 | 61–106 kg CO₂e/kWh for NMC Li-ion production (IVL Swedish Environmental Research Institute, report C444, Emilsson & Dahllöf 2019); a 2025 meta-analysis gives a median of 17.6 kg CO₂e per kg of battery ([arXiv 2506.05531](https://arxiv.org/html/2506.05531v1)), ≈ 0.11 kg for the 6.5 g cell (v1.2 150–200 mAh cell: 0.05–0.08) |
| Buck / charger, passives, motor | 0.05–0.2 | 0.05–0.2 | EST |
| Enclosure / case + strap (25–30 g plastic, ~3–4 kg CO₂e per kg) | 0.09–0.12 | 0.08–0.15 | EST |
| Transport, assembly | 0.05–0.3 | 0.05–0.3 | EST |
| **Total** | **≈ 0.4–2 kg** | **≈ 0.37–1.54 kg** (v1.2: 0.35–1.5) | consistent with the 1–10 kg cradle-to-grave range reported for a representative (larger) IoT node ([arXiv 2405.20706](https://arxiv.org/pdf/2405.20706)) |
| E-waste mass | ≈ 40–60 g | ≈ 23–33 g (incl. a ~6.5 g LiPo for battery recycling; v1.2: 20–30 g with ~4 g) | EST from the BOM (`docs/bom.md`) |

**Comparisons**

| Compared with | Beacon | Wristband |
|---|---|---|
| One smartphone: iPhone 17 (256 GB) lifecycle **55 kg CO₂e** ([Apple PER, Sept 2025](https://www.apple.com/environment/pdf/products/iphone/iPhone_17_PER_Sept2025.pdf)) | ≈ 1–4 % of a phone | ≈ 1–3 % of a phone |
| Driving an average petrol car, ~0.18 kg CO₂e/km ([Energy Saving Trust, 2025 UK factors](https://fleetdecarbonisationtoolkit.energysavingtrust.org.uk/t/decarbonisation-strategy/emissions-calculated/car-van-ghg-kwh-calculations-2/)) | one car trip of **≈ 2–11 km** | one car trip of **≈ 2–9 km** |

The phone app adds no hardware (it uses the phone people already own), and the rider SDK and integrated beacons
add only firmware. That is the lowest-carbon path; the wristband is only for people without a smartphone (20 % of
blind users in the impact calculator). To keep e-waste low: replaceable battery and strap, a sealed beacon that
outlives the vehicle, and take-back through the fleet operator.
