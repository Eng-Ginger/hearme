/*
 * HearMe wristband - ESP32-C3.
 *
 *  - passive NimBLE scan, keeps manufacturer data with company ID 0xFFFF
 *  - feeds lib/hearme_receiver (C port of sim/receiver.py), 10 Hz tick
 *  - haptics: PWM on GPIO5 (vibration motor through a transistor)
 *        side patterns, same as the phone app's vibration-only mode and the Lab band
 *        (receiver-core VIB_PRESETS / DEFAULT_VIB):
 *        2 short            = vehicle warning from the LEFT
 *        3 short            = vehicle warning from the RIGHT
 *        2 long             = vehicle warning, side unknown / ahead / behind
 *        1 long             = URGENT (repeats while it lasts)
 *        slow double pulse  = aware / vehicle nearby (soft)
 *        single short tick  = place or bus arriving (bus stop / crossing / school zone)
 *  - status LED GPIO8, button GPIO9 (BOOT): short press = ack (stop + 10 s quiet for
 *    non-urgent repeats), long press = mute/unmute aware/place/bus cues.
 *    warn and urgent are never muted.
 *  - events are printed on Serial as JSON lines (same format as firmware/tools/run_trace.c)
 *  - serial commands (all builds): POSE <lat> <lon> <heading>, TIME <unix>
 *
 * HEARME_WOKWI build (env wristband_wokwi): Wokwi does not simulate BLE, so the radio is
 * replaced by serial packet injection: lines "PKT <rssi> <hex>" (t = now), "POSE ...",
 * "TIME <unix>". Motor stand-in: LED on GPIO5 (PWM) + buzzer on GPIO6 (tone()).
 */
#include <Arduino.h>

#ifndef HEARME_WOKWI
#include <NimBLEDevice.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <esp_sleep.h>
#include <driver/gpio.h>
#if CONFIG_PM_ENABLE
#include <esp_pm.h>
#endif
#endif

#include "hearme_packet.h"
#include "hearme_receiver.h"

#ifndef HEARME_FLEET_KEY_HEX
#define HEARME_FLEET_KEY_HEX ""
#endif
#ifndef HEARME_REQUIRE_MAC
#define HEARME_REQUIRE_MAC 0
#endif
// Power (docs/sustainability.md, sim/wrist_duty.py): scan 60 ms every 100 ms while walking (warned >= 3 s within
// 1 point of continuous scanning in simulation), full rate for 30 s after a crossing or bus-stop beacon,
// no scanning while the wearer is still, automatic light sleep between scan windows.
#ifndef HEARME_SCAN_WINDOW_MS
#define HEARME_SCAN_WINDOW_MS 60
#endif
#ifndef HEARME_SCAN_INTERVAL_MS
#define HEARME_SCAN_INTERVAL_MS 100
#endif
#ifndef HEARME_BOOST_S
#define HEARME_BOOST_S 30
#endif
#ifndef HEARME_STILL_S
#define HEARME_STILL_S 60     // no step for this long -> not walking -> stop scanning
#endif
#ifndef HEARME_LED_RGB
#define HEARME_LED_RGB 1
#endif
#ifndef HEARME_BASE_TIME
#define HEARME_BASE_TIME 0  // unix seconds at boot until TIME is received
#endif

static const int PIN_MOTOR = 5, PIN_BUZZER = 6, PIN_LED = 8, PIN_BUTTON = 9;
static const int MOTOR_CH = 0;          // LEDC channel 0 (timer 0)
static const int TONE_CH = 2;           // tone() on channel 2 (timer 1) so it never retunes the motor
static const uint32_t TICK_MS = 100;
static uint32_t last_step_ms = 0;     // motion gating: last step (simulated step detector in the prototype)

// ------------------------------------------------------------------ clock
static double base_unix = HEARME_BASE_TIME;  // unix time at millis() == 0
static double now_s() { return base_unix + millis() / 1000.0; }

// ------------------------------------------------------------------ haptics
struct Step { uint16_t on_ms, off_ms; uint8_t duty; uint16_t tone_hz; };
static const Step PAT_AWARE[] = { {150, 150, 170, 440}, {150, 0, 170, 440} };
// timings (ms) = receiver-core VIB_PRESETS: two_short 150/120/150, three_short, two_long 450/200/450, one_long 900
static const Step PAT_LEFT[] = { {150, 120, 230, 880}, {150, 0, 230, 880} };
static const Step PAT_RIGHT[] = { {150, 120, 230, 1046}, {150, 120, 230, 1046}, {150, 0, 230, 1046} };
static const Step PAT_OTHER[] = { {450, 200, 230, 660}, {450, 0, 230, 660} };
static const Step PAT_URGENT[] = { {900, 0, 255, 1760} };
static const Step PAT_PLACE[] = { {100, 0, 150, 660} };

static const Step *pat = nullptr;
static int pat_len = 0, pat_idx = 0, pat_prio = -1;
static bool pat_on = false;
static uint32_t pat_next = 0;

static void motor(uint8_t duty, uint16_t hz) {
  ledcWrite(MOTOR_CH, duty);
#ifdef HEARME_WOKWI
  if (duty) tone(PIN_BUZZER, hz); else noTone(PIN_BUZZER);
#else
  (void)hz;
#endif
}

static void play(const Step *p, int n, int prio) {
  if (pat && prio < pat_prio) return;  // never interrupt a more urgent cue
  pat = p; pat_len = n; pat_idx = 0; pat_prio = prio; pat_on = false; pat_next = millis();
}

static void stop_pattern() { pat = nullptr; pat_prio = -1; motor(0, 0); }

static void haptics_poll() {
  if (!pat) return;
  uint32_t now = millis();
  if ((int32_t)(now - pat_next) < 0) return;
  if (!pat_on) {
    if (pat_idx >= pat_len) { stop_pattern(); return; }
    motor(pat[pat_idx].duty, pat[pat_idx].tone_hz);
    pat_on = true;
    pat_next = now + pat[pat_idx].on_ms;
  } else {
    motor(0, 0);
    pat_on = false;
    pat_next = now + pat[pat_idx].off_ms;
    pat_idx++;
  }
}

// ------------------------------------------------------------------ LED / button
static void led(uint8_t r, uint8_t g, uint8_t b) {
#if HEARME_LED_RGB
  neopixelWrite(PIN_LED, r, g, b);
#else
  digitalWrite(PIN_LED, (r | g | b) ? HIGH : LOW);
#endif
}

static bool muted = false;           // mutes aware / place / bus cues only
static uint32_t ack_until = 0;       // quiet period for repeats after a short press

static void button_poll() {
  static bool prev = false;
  static uint32_t down_ms = 0;
  bool pressed = digitalRead(PIN_BUTTON) == LOW;
  uint32_t now = millis();
  if (pressed && !prev) { down_ms = now; last_step_ms = now; }   // prototype: any press also counts as a step
  if (!pressed && prev) {
    uint32_t held = now - down_ms;
    if (held > 1000) {
      muted = !muted;
      Serial.printf("{\"button\": \"%s\"}\n", muted ? "mute" : "unmute");
      play(PAT_PLACE, 1, 0);
    } else if (held > 30) {
      stop_pattern();
      ack_until = now + 10000;
      Serial.println("{\"button\": \"ack\"}");
    }
  }
  prev = pressed;
}

// ------------------------------------------------------------------ events
static void json_str(const char *s) {
  Serial.write('"');
  for (; *s; s++) {
    unsigned char c = (unsigned char)*s;
    if (c == '"' || c == '\\') { Serial.write('\\'); Serial.write(c); }
    else if (c < 0x20) Serial.printf("\\u%04x", c);
    else Serial.write(c);
  }
  Serial.write('"');
}

static void print_event(const hm_rx_event_t *e) {
  Serial.printf("{\"t\": %.17g, \"id\": ", e->t); json_str(e->id);
  Serial.print(", \"kind\": "); json_str(e->kind);
  Serial.print(", \"type\": "); json_str(e->type);
  Serial.print(", \"side\": "); json_str(e->side);
  if (e->has_seconds) Serial.printf(", \"seconds\": %d", e->seconds); else Serial.print(", \"seconds\": null");
  Serial.printf(", \"urgency\": %d, \"text_en\": ", e->urgency); json_str(e->text_en);
  Serial.print(", \"text_ar\": "); json_str(e->text_ar);
  Serial.println("}");
}

static uint32_t boost_until = 0;      // full-rate scanning until (millis)
static void handle_event(const hm_rx_event_t *e) {
  print_event(e);
  if (!strcmp(e->kind, "place")) boost_until = millis() + HEARME_BOOST_S * 1000UL;   // crossing or bus stop near
  if (!strcmp(e->kind, "vehicle_urgent")) play(PAT_URGENT, 1, 3);
  else if (!strcmp(e->kind, "vehicle_warn")) {
    if (!strcmp(e->side, "left")) play(PAT_LEFT, 2, 2);
    else if (!strcmp(e->side, "right")) play(PAT_RIGHT, 3, 2);
    else play(PAT_OTHER, 2, 2);
  }
  else if (muted) return;
  else if (!strcmp(e->kind, "vehicle_aware")) play(PAT_AWARE, 2, 1);
  else if (!strcmp(e->kind, "bus_arriving")) play(PAT_PLACE, 1, 1);
  else if (!strcmp(e->kind, "place")) play(PAT_PLACE, 1, 0);
}

static void feed(double t, double rssi, const uint8_t *payload, size_t len, int has_tx = 0, int tx = 0) {
  hm_rx_event_t ev[HM_RX_MAX_EVENTS];
  int n = hm_rx_process_payload_tx(t, rssi, payload, len, has_tx, tx, ev, HM_RX_MAX_EVENTS);
  for (int i = 0; i < n; i++) handle_event(&ev[i]);
}

// Highest current level across tracks: LED colour + urgent repeat while it lasts.
static void status_poll() {
  static uint32_t last_urgent_cue = 0;
  int n, top = HM_LVL_IGNORE;
  const hm_rx_track_t *t = hm_rx_tracks(&n);
  for (int i = 0; i < n; i++) if (t[i].used && t[i].level > top) top = t[i].level;
  uint32_t now = millis();
  switch (top) {
    case HM_LVL_URGENT: led(64, 0, 0); break;
    case HM_LVL_WARN: led(48, 16, 0); break;
    case HM_LVL_AWARE: led(0, 24, 0); break;
    default: led(0, 0, (now % 3000) < 40 ? 16 : 0); break;  // idle heartbeat
  }
  if (top == HM_LVL_URGENT && !pat && (int32_t)(now - ack_until) >= 0 && now - last_urgent_cue > 1500) {
    last_urgent_cue = now;
    play(PAT_URGENT, 1, 3);
  }
}

// ------------------------------------------------------------------ serial commands
static int hexval(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}
static size_t parse_hex(const char *s, uint8_t *out, size_t cap) {
  size_t n = 0;
  while (s[0] && s[1] && n < cap && hexval(s[0]) >= 0 && hexval(s[1]) >= 0) {
    out[n++] = (uint8_t)(hexval(s[0]) * 16 + hexval(s[1]));
    s += 2;
  }
  return n;
}

static void handle_line(char *line) {
  char *tok = strtok(line, " \t\r\n");
  if (!tok) return;
  if (!strcmp(tok, "POSE")) {
    char *a = strtok(nullptr, " \t\r\n"), *b = strtok(nullptr, " \t\r\n"), *c = strtok(nullptr, " \t\r\n");
    if (a && b && c) hm_rx_set_pose(strtod(a, nullptr), strtod(b, nullptr), strtod(c, nullptr));
  } else if (!strcmp(tok, "STEP")) {
    // prototype step detector: a real band uses an accelerometer's step / motion interrupt (e.g. LIS2DH12,
    // ~10 uA); here a serial "STEP" line (or the button, see button_poll) stands in for it
    last_step_ms = millis();
  } else if (!strcmp(tok, "TIME")) {
    char *a = strtok(nullptr, " \t\r\n");
    if (a) base_unix = strtod(a, nullptr) - millis() / 1000.0;
#ifdef HEARME_WOKWI
  } else if (!strcmp(tok, "PKT")) {
    char *r = strtok(nullptr, " \t\r\n"), *h = strtok(nullptr, " \t\r\n");
    if (r && h) {
      uint8_t buf[40];
      size_t n = parse_hex(h, buf, sizeof buf);
      feed(now_s(), strtod(r, nullptr), buf, n);
    }
#endif
  } else if (tok[0] != '#') {
    Serial.printf("{\"error\": \"unknown command\"}\n");
  }
}

static void serial_poll() {
  static char line[160];
  static size_t n = 0;
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (n) { line[n] = 0; handle_line(line); n = 0; }
    } else if (n < sizeof line - 1) {
      line[n++] = c;
    }
  }
}

// ------------------------------------------------------------------ BLE scan
#ifndef HEARME_WOKWI
struct RawAdv { int8_t rssi; int8_t tx; uint8_t has_tx; uint8_t len; uint8_t data[HM_MAX_BODY]; uint32_t ms; };
static QueueHandle_t adv_queue = nullptr;
static bool ble_on = false;
static int mode = 1;                   // scan_policy: 0 off, 1 duty-cycled, 2 full rate

class ScanCallbacks : public NimBLEAdvertisedDeviceCallbacks {
  void onResult(NimBLEAdvertisedDevice *dev) override {
    if (!dev->haveManufacturerData()) return;
    std::string md = dev->getManufacturerData();   // includes the 2-byte company ID
    if (md.size() < 2 + HM_HEADER_LEN + HM_MAC_LEN || md.size() > 2 + HM_MAX_BODY) return;
    if ((uint8_t)md[0] != (HM_COMPANY_ID & 0xFF) || (uint8_t)md[1] != (HM_COMPANY_ID >> 8)) return;
    RawAdv a;
    a.rssi = (int8_t)dev->getRSSI();
    a.has_tx = dev->haveTXPower();                 // TX Power Level from the scan response (v1.1+)
    a.tx = a.has_tx ? dev->getTXPower() : 0;
    a.len = (uint8_t)(md.size() - 2);
    memcpy(a.data, md.data() + 2, a.len);
    a.ms = millis();
    xQueueSend(adv_queue, &a, 0);  // drop if full; receiver runs in loop()
  }
};
static ScanCallbacks scan_cb;

static void ble_start() {
  if (!adv_queue) adv_queue = xQueueCreate(64, sizeof(RawAdv));
  mode = 1;
  NimBLEDevice::init("");
  NimBLEScan *scan = NimBLEDevice::getScan();
  scan->setAdvertisedDeviceCallbacks(&scan_cb, true);  // want duplicates: every advert counts
  scan->setActiveScan(true);                           // v1.1: active, so the scan-response UUID is seen too (matching still uses manufacturer data)
  scan->setDuplicateFilter(false);
  scan->setMaxResults(0);                              // do not store results
  scan->setInterval(HEARME_SCAN_INTERVAL_MS);          // ms
  scan->setWindow(HEARME_SCAN_WINDOW_MS);              // 60 % duty cycle (full rate while boosted)
  scan->start(0, nullptr, false);                      // forever
#if CONFIG_PM_ENABLE
  // automatic light sleep between scan windows (needs the BLE low-power clock; measure on the real board)
  esp_pm_config_esp32c3_t pm = {};
  pm.max_freq_mhz = 160; pm.min_freq_mhz = 40; pm.light_sleep_enable = true;
  esp_pm_configure(&pm);
#endif
}

// walking + boost decide the scan setting; restart the scan only when it changes
static void scan_policy() {
  uint32_t now = millis();
  bool walking = now - last_step_ms < HEARME_STILL_S * 1000UL;
  int want = !walking ? 0 : (int32_t)(boost_until - now) > 0 ? 2 : 1;
  if (want == mode) return;
  mode = want;
  NimBLEScan *scan = NimBLEDevice::getScan();
  scan->stop();
  if (want == 0) { Serial.println("{\"power\": \"still: scan off\"}"); return; }
  scan->setWindow(want == 2 ? HEARME_SCAN_INTERVAL_MS : HEARME_SCAN_WINDOW_MS);
  scan->start(0, nullptr, false);
  Serial.printf("{\"power\": \"scan %s\"}\n", want == 2 ? "full (crossing / stop near)" : "duty-cycled");
}

static void ble_poll() {
  RawAdv a;
  static uint32_t last_restart = 0;
  while (xQueueReceive(adv_queue, &a, 0) == pdTRUE)
    feed(base_unix + a.ms / 1000.0, a.rssi, a.data, a.len, a.has_tx, a.tx);
  scan_policy();
  NimBLEScan *scan = NimBLEDevice::getScan();
  bool walking = millis() - last_step_ms < HEARME_STILL_S * 1000UL;
  if (walking && !scan->isScanning() && millis() - last_restart > 1000) {  // recover if the stack stopped it
    last_restart = millis();
    scan->start(0, nullptr, false);
  }
}
#endif

// ------------------------------------------------------------------ main
void setup() {
#ifdef HEARME_WOKWI
  Serial.setRxBufferSize(4096);  // injected traces can arrive in bursts
#endif
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  ledcSetup(MOTOR_CH, 5000, 8);
  ledcAttachPin(PIN_MOTOR, MOTOR_CH);
  ledcWrite(MOTOR_CH, 0);
#ifdef HEARME_WOKWI
  setToneChannel(TONE_CH);
#endif

  hm_rx_config_t cfg;
  hm_rx_default_config(&cfg);
  cfg.fleet_key_len = parse_hex(HEARME_FLEET_KEY_HEX, cfg.fleet_key, sizeof cfg.fleet_key);
  cfg.has_fleet_key = cfg.fleet_key_len > 0;
  cfg.require_mac = HEARME_REQUIRE_MAC;
  hm_rx_init(&cfg);

#ifdef HEARME_WOKWI
  Serial.println("{\"hello\": \"HearMe wristband (Wokwi: serial injection, no BLE)\"}");
#else
  ble_start(); ble_on = true;
  Serial.println("{\"hello\": \"HearMe wristband\"}");
#endif
  play(PAT_PLACE, 1, 0);  // boot tick
}

#ifndef HEARME_WOKWI
// Wearer still (no step for HEARME_STILL_S): Bluetooth off and light sleep, woken every 2 s or at once by the
// step input (prototype: the button on GPIO9; a real band wires the accelerometer's motion interrupt here).
static void still_sleep() {
  if (ble_on) { NimBLEDevice::deinit(true); ble_on = false; led(0, 0, 0); Serial.println("{\"power\": \"still: bluetooth off, light sleep\"}"); Serial.flush(); }
  esp_sleep_enable_timer_wakeup(2000000ULL);
  gpio_wakeup_enable((gpio_num_t)PIN_BUTTON, GPIO_INTR_LOW_LEVEL);
  esp_sleep_enable_gpio_wakeup();
  esp_light_sleep_start();
  if (digitalRead(PIN_BUTTON) == LOW) last_step_ms = millis();   // woken by a step
}
#endif

void loop() {
  static uint32_t next_tick = 0;
#ifndef HEARME_WOKWI
  if (millis() - last_step_ms >= HEARME_STILL_S * 1000UL && !pat) { still_sleep(); return; }
  if (!ble_on) { ble_start(); ble_on = true; }
#endif
  serial_poll();
#ifndef HEARME_WOKWI
  ble_poll();
#endif
  uint32_t now = millis();
  if ((int32_t)(now - next_tick) >= 0) {
    next_tick = now + TICK_MS;
    hm_rx_tick(now_s());
    status_poll();
  }
  button_poll();
  haptics_poll();
  delay(1);
}
