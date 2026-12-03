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

## 2. Wristband (150–200 mAh LiPo, 85 % usable)

| Use | 150 mAh | 200 mAh |
|---|---|---|
| **Our real scan duty cycle: continuous (window 100 ms / interval 100 ms, FW)** | **1.5 h** | **2.0 h** |
| Scan 60 % with light sleep between windows | 2.5 h | 3.4 h |
| Walking day: 1.5 h continuous scan + 1.5 h idle scan at 10 %, 100 alerts, deep sleep otherwise (142 mAh/day) | 0.9 days | 1.2 days |
| Switched off (deep sleep + LDO) | – | ~129 days |

**Honest conclusion:** with the current ESP32-C3 firmware the band lasts about **1.5–2 hours of continuous
listening**. That is enough for demos and a supervised pilot with daily charging, not for daily life. Fixes, in
order: duty-cycle the scan (~60 %) and sleep between windows; scan fully only when the phone or a crossing
beacon says HearMe vehicles are near; move to a low-power BLE SoC (nRF52-class receive current is roughly a
tenth of the ESP32-C3's; earlier estimate in `docs/power_budget.md`: about 2 weeks on 200 mAh for the
walking-day pattern, to be confirmed with that vendor's datasheet).

## 3. Vehicle beacon (on the vehicle battery, 85 % efficient buck)

| Situation | Power from the vehicle battery | Effect |
|---|---|---|
| Riding: CPU 21–28 mA + neighbour scan 10 % + TX bursts + GPS (59–91 mA at 3.3 V) | **0.23–0.36 W** | **0.04–0.06 % of a 48 V 13 Ah (624 Wh) e-bike pack per riding hour** |
| Parked, **prototype firmware** (light sleep 5 s / awake 1.5 s, GPS left powered) | 0.12–0.21 W | e-bike: 0.45–0.82 % of the pack per day; **12 V 7 Ah motorbike battery empty in 16–30 days** |
| Parked, production target (deep sleep 5 µA, GPS switched off, buck Iq 10–100 µA at 48 V) | 0.5–4.8 mW | the e-bike pack would take 15–143 years to drain: self-discharge dominates |

So the beacon costs nothing noticeable while riding. Parked drain matters only for small lead-acid batteries with
the prototype board; the production board must switch the GPS off and deep-sleep (`docs/power_budget.md` §3.2).
Integrated beacons (firmware on a BLE chip the vehicle already has) add only the advertising airtime.

## 4. Embodied carbon and e-waste (ESTIMATE)

No LCA exists for HearMe hardware. We built a range from published factors. Published figures vary over 150×
between simple and complex IoT devices ([Pirson & Bol 2021](https://arxiv.org/abs/2105.02082)), so treat these as order of magnitude.

| Part | Beacon (kg CO₂e) | Wristband (kg CO₂e) | Basis |
|---|---|---|---|
| MCU / radio module | 0.08–0.5 | 0.08–0.5 | worst-case MCU ~0.083 kg ([Southampton note](https://eprints.soton.ac.uk/385593/1/carbon_footprint.txt)); upper bound for a module with flash and RF (EST) |
| PCB (~15 cm² beacon, ~10 cm² band) | 0.05–0.48 | 0.03–0.32 | upper bound 0.032 kg/cm² for an 8-layer board with solder paste ([IoTCO2](https://arxiv.org/pdf/2403.10984)); our boards are 2-layer, so the real value is near the bottom |
| GPS module | 0.1–0.5 | – | EST (one more small IC + PCB) |
| Battery (0.74 Wh LiPo) | – | 0.05–0.08 | 61–106 kg CO₂e/kWh for NMC Li-ion production (IVL Swedish Environmental Research Institute, report C444, Emilsson & Dahllöf 2019); a 2025 meta-analysis gives a median of 17.6 kg CO₂e per kg of battery ([arXiv 2506.05531](https://arxiv.org/html/2506.05531v1)), ≈ 0.07 kg for a 4 g cell |
| Buck / charger, passives, motor | 0.05–0.2 | 0.05–0.2 | EST |
| Enclosure / case + strap (25–30 g plastic, ~3–4 kg CO₂e per kg) | 0.09–0.12 | 0.08–0.15 | EST |
| Transport, assembly | 0.05–0.3 | 0.05–0.3 | EST |
| **Total** | **≈ 0.4–2 kg** | **≈ 0.35–1.5 kg** | consistent with the 1–10 kg cradle-to-grave range reported for a representative (larger) IoT node ([arXiv 2405.20706](https://arxiv.org/pdf/2405.20706)) |
| E-waste mass | ≈ 40–60 g | ≈ 20–30 g (incl. a ~4 g LiPo for battery recycling) | EST from the BOM (`docs/bom.md`) |

**Comparisons**

| Compared with | Beacon | Wristband |
|---|---|---|
| One smartphone: iPhone 17 (256 GB) lifecycle **55 kg CO₂e** ([Apple PER, Sept 2025](https://www.apple.com/environment/pdf/products/iphone/iPhone_17_PER_Sept2025.pdf)) | ≈ 1–4 % of a phone | ≈ 1–3 % of a phone |
| Driving an average petrol car, ~0.18 kg CO₂e/km ([Energy Saving Trust, 2025 UK factors](https://fleetdecarbonisationtoolkit.energysavingtrust.org.uk/t/decarbonisation-strategy/emissions-calculated/car-van-ghg-kwh-calculations-2/)) | one car trip of **≈ 2–11 km** | one car trip of **≈ 2–8 km** |

The phone app adds no hardware (it uses the phone people already own), and the rider SDK and integrated beacons
add only firmware. That is the lowest-carbon path; the wristband is only for people without a smartphone (20 % of
blind users in the impact calculator). To keep e-waste low: replaceable battery and strap, a sealed beacon that
outlives the vehicle, and take-back through the fleet operator.
