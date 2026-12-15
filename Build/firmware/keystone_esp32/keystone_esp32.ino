/*
  keystone_esp32.ino - Organic Connections, F3 touch: keystones -> OSC -> TouchDesigner

  Board: ESP32-S3 DevKitC-1 (clone "XH-S3E N16R8"). Arduino IDE, esp32 core 3.x,
  board "ESP32S3 Dev Module". Also builds for a classic ESP32 (touch values run the other
  way there; handled below). Wiring + setup: README.md next to this file.

  ONE keystone per board. Set BOARD below (1 = K1 ... 4 = K4) before flashing each board, or
  build with -DBOARD=2.

  What it does
    - the touch PAD (a wire to foil / copper tape / a material sample on a touch pin)
      is the keystone; its id comes from BOARD
    - on start (and when you press BOOT) it measures the pad untouched = its baseline,
      so keep hands off the pad for a second after power-up
    - touched = the reading moves more than TOUCH_ON away from the baseline, released when
      it falls under RELEASE_SHARE of the touch's peak, or under TOUCH_OFF
    - sends to TouchDesigner (contract in docs/contracts.md):
        /keystone/<id>/touch  int   0/1   on every change + every HEARTBEAT_MS (Wi-Fi and USB)
        /keystone/<id>/value  float 0..1  how strongly it is touched, SEND_MS apart
    - LINK: USE_WIFI = false sends the same messages as text lines over the USB cable
      ("/keystone/K1/touch 1", read in TD with a Serial DAT): no Wi-Fi needed for a desk test
    - on-board RGB LED: off (STATUS_LED); if on: blue = joining Wi-Fi, green = connected,
      red = no Wi-Fi, white = USB mode
    - Serial Monitor (115200): raw readings, to tune TOUCH_ON / TOUCH_OFF per material
*/

#include <WiFi.h>
#include <WiFiUdp.h>

// ------------------------------------------------------------ edit these
const bool USE_WIFI = false;       // false = USB cable (text lines on Serial), true = OSC over Wi-Fi

// Wi-Fi: put your network in secrets.h next to this file (copy secrets.h.example; git
// ignores secrets.h so the password never ends up in the repo)
#if __has_include("secrets.h")
#include "secrets.h"
#else
const char *WIFI_SSID = "your-network";      // a phone hotspot or home router (not eduroam)
const char *WIFI_PASS = "your-password";
#endif
IPAddress TD_HOST(192, 168, 129, 5);          // the Mac running TouchDesigner (26 Nov: en0; README: how to find it)
const uint16_t TD_PORT = 7000;                // touch COMP OSC In port

// WHICH KEYSTONE THIS BOARD IS: 1 = K1 ... 4 = K4 (one board per stone; ids from config/venue_*.json)
// 3 Dec: board 5B420128491 flashed as K1, board 5B420129111 as K4 (build with -DBOARD=4)
#ifndef BOARD
#define BOARD 1
#endif
const int NUM_PADS = 1;
const char *PAD_ID[NUM_PADS] = {BOARD == 1 ? "K1" : BOARD == 2 ? "K2" : BOARD == 3 ? "K3" : "K4"};
const int PAD_PIN[NUM_PADS]  = {4};                         // the pad wire: GPIO 4 on every board

const bool STATUS_LED = false;    // on-board RGB LED (blue/green/red/white status); false = always off
const int RECAL_PIN = 0;                                     // the BOOT button: recalibrate

// thresholds as a share of the baseline (tune with the Serial Monitor per material)
const float TOUCH_ON  = 0.15;    // touched when the reading moved 15 % from the baseline
const float TOUCH_OFF = 0.07;    // released again below 7 % (wide gap: no flicker, 26 Nov)
const uint32_t DEBOUNCE_MS = 80; // a change has to last this long before it counts
// 3 Dec: a hand on crumpled foil flickers (K4: +1.5 -> under +0.45 for a moment -> +1.2), which
// released and touched again mid-hold. A RELEASE has to last this long; a touch still 80 ms.
const uint32_t RELEASE_MS = 250;
// release relative to the touch (3 Dec): a hand on bare foil reads +3.7, but a body standing
// next to the stone (or a hand hovering) still reads +0.1-0.2, above TOUCH_OFF: the stone
// stayed "touched" until the 60 s limit. Now it also releases once the reading falls below
// this share of the touch's peak (+3.7 peak -> released below +1.1). Light touches (+0.2 peak)
// keep TOUCH_OFF as the floor.
const float RELEASE_SHARE = 0.30;
const float VALUE_FULL = 0.60;   // a 60 % change = value 1.0
// stuck touch: a stone that stays touched for MAX_HOLD_MS releases and takes its current level
// as the new baseline (a bag leaning on it, a wet coating, a pad squashed onto metal). A hand
// that is really still there just touches again. (26 Nov: "is it steady?" checks failed both
// ways: a calm hand looked stuck, and pad noise looked like a hand.)
const uint32_t MAX_HOLD_MS = 60000;
// weak touch (3 Dec): a "touch" that never got firmer than WEAK_PEAK is a body standing next to
// the stone, not a hand on it (hand on bare foil +3.7, someone leaning on the box +0.15-0.3).
// It releases after WEAK_HOLD_MS and takes its level as the new baseline. K4 sat 7 x 60 s.
const float WEAK_PEAK = 0.60;
const uint32_t WEAK_HOLD_MS = 8000;

const uint32_t SEND_MS = 50;       // value messages, 20 per second
const uint32_t HEARTBEAT_MS = 500; // resend touch state, in case a packet got lost
const uint32_t PRINT_MS = 250;     // Serial Monitor lines
// ------------------------------------------------------------

WiFiUDP udp;
float baseline[NUM_PADS];
float change[NUM_PADS];
float peak[NUM_PADS];                        // highest change during the current touch
float rearm[NUM_PADS];                       // after a release: a new touch must beat this until the pad rests
uint32_t touchedSince[NUM_PADS];             // start of the current touch
uint32_t pendingSince[NUM_PADS];             // debounce: when the reading first crossed over
bool touched[NUM_PADS];
uint32_t lastSend = 0, lastBeat = 0, lastPrint = 0;

// ---- OSC: just enough to send one int or one float (no library needed) ----
static int oscPad(uint8_t *buf, int n) {        // zero-pad to a multiple of 4
  do { buf[n++] = 0; } while (n % 4);
  return n;
}

static void oscSend(const char *address, char type, int32_t i, float f) {
  uint8_t buf[96];
  int n = 0;
  for (const char *c = address; *c && n < 60; c++) buf[n++] = *c;
  n = oscPad(buf, n);
  buf[n++] = ','; buf[n++] = type;
  n = oscPad(buf, n);
  uint32_t v;
  if (type == 'i') v = (uint32_t)i;
  else memcpy(&v, &f, 4);
  buf[n++] = v >> 24; buf[n++] = v >> 16; buf[n++] = v >> 8; buf[n++] = v;   // big-endian
  udp.beginPacket(TD_HOST, TD_PORT);
  udp.write(buf, n);
  udp.endPacket();
}

static void sendTouch(int k) {
  char a[40];
  snprintf(a, sizeof a, "/keystone/%s/touch", PAD_ID[k]);
  if (USE_WIFI) oscSend(a, 'i', touched[k] ? 1 : 0, 0);
  else Serial.printf("%s %d\n", a, touched[k] ? 1 : 0);
}

static void sendValue(int k) {
  char a[40];
  snprintf(a, sizeof a, "/keystone/%s/value", PAD_ID[k]);
  float v = change[k] / VALUE_FULL;
  v = v < 0 ? 0 : (v > 1 ? 1 : v);
  if (USE_WIFI) { oscSend(a, 'f', 0, v); return; }
  static float lastV[NUM_PADS];                 // USB: only when it changed (keeps the monitor readable)
  if (fabsf(v - lastV[k]) < 0.02f && !(v == 0 && lastV[k] != 0)) return;
  lastV[k] = v;
  Serial.printf("%s %.3f\n", a, v);
}

// ---- touch ----
static float readPad(int k) {
  return (float)touchRead(PAD_PIN[k]);
}

// 3 Dec: the K1 board jumped +0.05 <-> +0.23 from one sample to the next with nobody near;
// smoothing over ~25 ms (EMA, loop ~5 ms) calms it without slowing a touch noticeably
static float readPadSmooth(int k) {
  static float sm[NUM_PADS];
  float r = readPad(k);
  sm[k] = sm[k] <= 0 ? r : sm[k] + (r - sm[k]) * 0.2f;
  return sm[k];
}

// how far the reading moved from the baseline, as a share of it (positive = touched)
static float padChange(int k, float raw) {
#if CONFIG_IDF_TARGET_ESP32
  return (baseline[k] - raw) / baseline[k];     // classic ESP32: reading DROPS when touched
#else
  return (raw - baseline[k]) / baseline[k];     // ESP32-S2/S3: reading RISES when touched
#endif
}

static void calibrate() {
  Serial.println("Calibrating: hands off the pads...");
  // the S3 touch sensor reads far too high for its first moments after power-up: warm up first
  for (uint32_t t0 = millis(); millis() - t0 < 1500;) {
    for (int k = 0; k < NUM_PADS; k++) readPad(k);
    delay(10);
  }
  for (int k = 0; k < NUM_PADS; k++) baseline[k] = 0;
  const int N = 40;
  for (int s = 0; s < N; s++) {
    for (int k = 0; k < NUM_PADS; k++) baseline[k] += readPad(k);
    delay(20);
  }
  for (int k = 0; k < NUM_PADS; k++) {
    baseline[k] = max(baseline[k] / N, 1.0f);
    Serial.printf("  %s (GPIO %d): baseline %.0f\n", PAD_ID[k], PAD_PIN[k], baseline[k]);
  }
}

// ---- status LED ----
static void status(uint8_t r, uint8_t g, uint8_t b) {
#ifdef RGB_BUILTIN
  if (!STATUS_LED) r = g = b = 0;               // 3 Dec: off, the stone glows through otherwise
  rgbLedWrite(RGB_BUILTIN, r, g, b);
#endif
}

static void connectWifi() {
  status(0, 0, 40);
  Serial.printf("Joining Wi-Fi \"%s\"", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 15000) {
    delay(300);
    Serial.print(".");
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf("\nConnected, my IP %s, sending to %s:%u\n", WiFi.localIP().toString().c_str(),
                  TD_HOST.toString().c_str(), TD_PORT);
    status(0, 30, 0);
  } else {
    Serial.println("\nNo Wi-Fi (check name/password; it retries)");
    status(40, 0, 0);
  }
}

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("\nOrganic Connections keystone");
  status(0, 0, 0);
  for (int k = 0; k < NUM_PADS; k++) {
    touched[k] = false;
    change[k] = 0;
    peak[k] = 0;
    rearm[k] = 0;
  }
  Serial.printf("Board %d = keystone %s (pad on GPIO %d)\n", BOARD, PAD_ID[0], PAD_PIN[0]);
  pinMode(RECAL_PIN, INPUT_PULLUP);
  calibrate();
  for (int k = 0; k < NUM_PADS; k++) sendTouch(k);   // initial state (all released)
  if (USE_WIFI) {
    connectWifi();
    udp.begin(0);
  } else {
    Serial.println("USB mode: messages go over this cable (USE_WIFI = false)");
    status(15, 15, 15);
  }
}

void loop() {
  uint32_t now = millis();

  if (USE_WIFI && WiFi.status() != WL_CONNECTED) {          // lost Wi-Fi: try again every few seconds
    static uint32_t lastTry = 0;
    if (now - lastTry > 5000) { lastTry = now; connectWifi(); }
  }

  if (digitalRead(RECAL_PIN) == LOW) {          // BOOT pressed: new baselines
    calibrate();
    for (int k = 0; k < NUM_PADS; k++) { touched[k] = false; sendTouch(k); }
    while (digitalRead(RECAL_PIN) == LOW) delay(10);
  }

  for (int k = 0; k < NUM_PADS; k++) {
    float raw = readPadSmooth(k);
    change[k] = padChange(k, raw);
    // follow slow drift while untouched (temperature, humidity, a pad moved): quickly when the
    // reading moved away from "touched", very slowly when a little toward it
    if (!touched[k]) {
      float target = raw;
      if (change[k] < 0) baseline[k] += (target - baseline[k]) * 0.05f;
      else if (change[k] < TOUCH_OFF * 0.5f) baseline[k] += (target - baseline[k]) * 0.001f;
      // 3 Dec: a steady offset under TOUCH_ON (new K1 sat at +0.14-0.22 with nobody near,
      // its baseline taken while the cable moved) is followed too, slowly (~25 s)
      else if (change[k] < TOUCH_ON) baseline[k] += (target - baseline[k]) * 0.0002f;
    }
    if (touched[k]) peak[k] = max(peak[k], change[k]);
    float off = max(TOUCH_OFF, peak[k] * RELEASE_SHARE);
    // a hand lifting off reads +3.7 -> +0.3 -> 0: without this, the release at +1.1 was followed
    // by a second touch at +0.3 (3 Dec). Re-armed once the reading is back under TOUCH_ON.
    if (!touched[k] && change[k] < TOUCH_ON) rearm[k] = 0;
    bool t = touched[k] ? (change[k] > off) : (change[k] > max(TOUCH_ON, rearm[k]));
    if (t == touched[k]) pendingSince[k] = now;  // debounce: only a change that lasts counts
    else if (now - pendingSince[k] < (touched[k] ? RELEASE_MS : DEBOUNCE_MS)) t = touched[k];
    if (t != touched[k]) {                       // changed: tell TD right away
      touched[k] = t;
      if (!t) rearm[k] = off;
      peak[k] = t ? change[k] : 0;
      sendTouch(k);
      Serial.printf("%s %s\n", PAD_ID[k], t ? "TOUCHED" : "released");
    }
    if (!touched[k]) {
      touchedSince[k] = now;
    } else if (now - touchedSince[k] > (peak[k] < WEAK_PEAK ? WEAK_HOLD_MS : MAX_HOLD_MS)) {
      bool weak = peak[k] < WEAK_PEAK;
      baseline[k] = raw;                        // steady for too long / too weak: not a hand
      change[k] = 0;
      peak[k] = 0;
      rearm[k] = 0;
      touched[k] = false;
      sendTouch(k);
      Serial.printf("%s released (%s %lus: new baseline %.0f)\n", PAD_ID[k], weak ? "weak for" : "held",
                    (unsigned long)((weak ? WEAK_HOLD_MS : MAX_HOLD_MS) / 1000), raw);
    }
  }

  if (now - lastSend >= SEND_MS) {
    lastSend = now;
    for (int k = 0; k < NUM_PADS; k++) sendValue(k);
  }
  if (now - lastBeat >= HEARTBEAT_MS) {   // resend the state: UDP can drop packets, and over USB
                                          // TD may open the port after a touch began (1 Dec)
    lastBeat = now;
    for (int k = 0; k < NUM_PADS; k++) sendTouch(k);
  }
  if (now - lastPrint >= PRINT_MS) {             // tuning help: change per pad (0.20 = 20 %)
    lastPrint = now;
    for (int k = 0; k < NUM_PADS; k++) Serial.printf("%s %+.2f%s  ", PAD_ID[k], change[k], touched[k] ? "*" : " ");
    Serial.println();
  }
  delay(5);
}
