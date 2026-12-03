"""Battery-life arithmetic for docs/sustainability.md. Every input is tagged DS (ESP32-C3 datasheet v2.5,
2026-11-11, section 5.6), FW (our firmware), or EST (estimate / assumption). Run: python analysis/power_calc.py"""
import json

DS = dict(rx_mA=84.0,            # Table 5-7: RX current, 802.11b/g/n HT20 (no Bluetooth LE row in v2.5): radio-on proxy
          modem_idle_160_mA=21.0,   # Table 5-8: Modem-sleep, 160 MHz, CPU idle, all peripheral clocks enabled
          modem_run_160_mA=28.0,    # Table 5-8: CPU running
          light_sleep_mA=0.130,     # Table 5-9
          deep_sleep_mA=0.005)      # Table 5-9: RTC timer + RTC memory
EST = dict(tx_burst_mA=100.0,    # BLE TX at +9 dBm incl. CPU: not in the datasheet
           tx_duty=0.05,         # legacy 3 x (320 us + scan-resp window) + LE Coded set (~2.5-3 ms) per 100 ms
           gps_mA=(25.0, 50.0),  # ATGM336H-class .. NEO-6M tracking
           buck_eff=0.85, buck_iq_uA_48v=(10.0, 100.0),
           usable=0.85,          # usable share of a LiPo's rated capacity
           motor_mAh_day=1.8,    # 100 alerts x 0.8 s x 80 mA
           ldo_mA=0.05)
FW = dict(wrist_scan_duty=1.0,   # wristband: window 100 ms / interval 100 ms (firmware/src/wristband/main.cpp)
          beacon_nb_scan_duty=0.1,   # adaptive neighbour scan 30 ms / 300 ms
          park_awake_s=1.5, park_sleep_s=5.0)   # prototype park_sleep(): light sleep 5 s, then 1.5 s awake

out = {}
# ---------------- wristband, prototype firmware (continuous scan)
i_scan = FW["wrist_scan_duty"] * DS["rx_mA"] + (1 - FW["wrist_scan_duty"]) * DS["light_sleep_mA"] + EST["ldo_mA"]
for cap in (150, 200):
    out[f"wrist_{cap}mAh_continuous_h"] = round(cap * EST["usable"] / i_scan, 2)
# duty-cycled option (60 % window, light sleep between) and a walking day (3 h out, 1.5 h with beacons in range)
i60 = 0.6 * DS["rx_mA"] + 0.4 * DS["light_sleep_mA"] + EST["ldo_mA"]
for cap in (150, 200):
    out[f"wrist_{cap}mAh_60pct_h"] = round(cap * EST["usable"] / i60, 2)
day = 1.5 * i_scan + 1.5 * (0.1 * DS["rx_mA"] + 0.9 * DS["light_sleep_mA"]) + EST["motor_mAh_day"] + 21 * DS["deep_sleep_mA"] + 24 * EST["ldo_mA"]
out["wrist_walking_day_mAh"] = round(day, 1)
for cap in (150, 200):
    out[f"wrist_{cap}mAh_walking_days"] = round(cap * EST["usable"] / day, 2)
out["wrist_off_deep_sleep_days_200mAh"] = round(200 * EST["usable"] / (DS["deep_sleep_mA"] + EST["ldo_mA"]) / 24, 0)

# ---------------- wristband v1.2 firmware: 60 ms / 100 ms scan while walking, full rate 30 s after a crossing or
# stop beacon, Bluetooth off + light sleep while still (sim/wrist_duty.py picked 60/100: within 1 point of continuous)
DAY = dict(walk_h=2.0, boosts=10, boost_s=30, accel_mA=0.010, wake_ms=2.0)   # EST: realistic day, accelerometer, wake cost
def wrist_day(window, interval, between_mA):
    duty = window / interval
    wake = (1000 / interval) * DAY["wake_ms"] / 1000 * DS["modem_idle_160_mA"] if between_mA < 1 else 0.0
    i_walk = duty * DS["rx_mA"] + (1 - duty) * between_mA + wake + EST["ldo_mA"] + DAY["accel_mA"]
    t_boost = DAY["boosts"] * DAY["boost_s"] / 3600
    walk = i_walk * (DAY["walk_h"] - t_boost) + (DS["rx_mA"] + EST["ldo_mA"]) * t_boost
    still = (24 - DAY["walk_h"]) * (DS["light_sleep_mA"] + 0.02 + EST["ldo_mA"] + DAY["accel_mA"])   # 2 s wake checks ~0.02 mA
    return i_walk, walk + still + EST["motor_mAh_day"]
for name, (w, i, between) in {"v12_light_sleep": (60, 100, DS["light_sleep_mA"]),
                              "v12_arduino_no_pm": (60, 100, DS["modem_idle_160_mA"]),
                              "option_30_300_light_sleep": (30, 300, DS["light_sleep_mA"])}.items():
    i_walk, day_mAh = wrist_day(w, i, between)
    out[f"wrist_{name}"] = dict(walking_mA=round(i_walk, 1), day_mAh=round(day_mAh, 1),
                               **{f"days_{c}mAh": round(c * EST["usable"] / day_mAh, 2) for c in (150, 200, 300)},
                               **{f"hours_{c}mAh": round(24 * c * EST["usable"] / day_mAh, 1) for c in (150, 200, 300)},
                               **{f"walking_hours_{c}mAh": round(c * EST["usable"] / i_walk, 1) for c in (150, 200, 300)})
# v1.3 hardware: BT1 = 300 mAh LiPo, 602030-class (6 x 20 x 30 mm, ~6.5 g): EST from typical vendor listings
CELL = dict(mAh=300, V=3.7, mass_g=6.5, dims_mm=[6, 20, 30])
out["wrist_cell_v13"] = dict(CELL, Wh=round(CELL["mAh"] * CELL["V"] / 1000, 2))

# ---------------- vehicle beacon
i_ride_lo = DS["modem_idle_160_mA"] + FW["beacon_nb_scan_duty"] * DS["rx_mA"] + EST["tx_duty"] * EST["tx_burst_mA"] + EST["gps_mA"][0]
i_ride_hi = DS["modem_run_160_mA"] + FW["beacon_nb_scan_duty"] * DS["rx_mA"] + EST["tx_duty"] * EST["tx_burst_mA"] + EST["gps_mA"][1]
w = lambda mA: mA * 3.3 / 1000 / EST["buck_eff"]   # W drawn from the vehicle battery
out["beacon_ride_mA_3v3"] = [round(i_ride_lo, 1), round(i_ride_hi, 1)]
out["beacon_ride_W"] = [round(w(i_ride_lo), 3), round(w(i_ride_hi), 3)]
ebike_Wh, moto_Wh = 48 * 13, 12 * 7
out["ebike_pack_pct_per_riding_hour"] = [round(100 * w(i_ride_lo) / ebike_Wh, 3), round(100 * w(i_ride_hi) / ebike_Wh, 3)]
# parked, prototype firmware: light sleep 5 s / awake 1.5 s at modem idle, GPS left powered (prototype schematic)
f_awake = FW["park_awake_s"] / (FW["park_awake_s"] + FW["park_sleep_s"])
i_park_proto = [f_awake * DS["modem_idle_160_mA"] + (1 - f_awake) * DS["light_sleep_mA"] + g for g in EST["gps_mA"]]
out["parked_prototype_W"] = [round(w(x), 3) for x in i_park_proto]
out["parked_prototype_moto_12V_7Ah_days_to_empty"] = [round(moto_Wh / (w(x) * 24), 0) for x in reversed(i_park_proto)]
out["parked_prototype_ebike_pct_per_day"] = [round(100 * w(x) * 24 / ebike_Wh, 2) for x in i_park_proto]
# parked, production target: deep sleep + GPS switched off + low-Iq buck
p_target = [DS["deep_sleep_mA"] * 3.3 / 1000 / EST["buck_eff"] + iq * 1e-6 * 48 for iq in EST["buck_iq_uA_48v"]]
out["parked_target_mW"] = [round(1000 * p, 3) for p in p_target]
out["parked_target_ebike_years_to_empty"] = [round(ebike_Wh / (p * 24 * 365), 0) for p in reversed(p_target)]
out["inputs"] = dict(DS=DS, EST=EST, FW=FW)
print(json.dumps(out, indent=1))
json.dump(out, open("docs/power_calc.json", "w"), indent=1)

# ---------------- v1.2 parked beacon: ignition switches U1 EN -> only converter shutdown + input leakage
PARK = dict(lm5164_shdn_uA=(3.0, 15.0),   # TI LM5164 datasheet SNVSAU4C: shutdown IQ 3 uA typ, 15 uA max (VEN = 0 V)
            tvs_leak_uA=(0.5, 1.0),       # EST: SMBJ58CA reverse leakage well below its 58 V stand-off
            c1_leak_uA=(1.0, 47.0))       # EST: 47 uF 100 V electrolytic, conditioned ~1-5 uA; spec max 0.01 CV = 47 uA
pk_typ = PARK["lm5164_shdn_uA"][0] + PARK["tvs_leak_uA"][0] + PARK["c1_leak_uA"][0]
pk_max = PARK["lm5164_shdn_uA"][1] + PARK["tvs_leak_uA"][1] + PARK["c1_leak_uA"][1]
cap_mAh, v = 10000, 36
for k, uA in (("typ", pk_typ), ("max", pk_max)):
    out[f"parked_v12_{k}_uA"] = round(uA, 1)
    out[f"parked_v12_{k}_mW_36V"] = round(uA * 1e-3 * v, 3)
    out[f"parked_v12_{k}_mAh_per_month_36V10Ah"] = round(uA * 1e-3 * 720, 1)
    out[f"parked_v12_{k}_pct_per_month_36V10Ah"] = round(100 * uA * 1e-3 * 720 / cap_mAh, 3)
    out[f"parked_v12_{k}_years_to_empty_36V10Ah"] = round(cap_mAh / (uA * 1e-3) / 8760, 0)
out["inputs"]["PARK"] = PARK
json.dump(out, open("docs/power_calc.json", "w"), indent=1)
