# Keystone firmware (ESP32-S3 → OSC → TouchDesigner)

Prototype for **F3 touch**: up to 4 touch pads on one ESP32-S3 act as keystones K1–K4 and
send the OSC messages TouchDesigner already listens for (`docs/contracts.md`). An
**addressable LED strip** shows each keystone: dim white at rest, bright white while
touched (brighter the firmer the touch).

| Message | Type | When |
| --- | --- | --- |
| `/keystone/<id>/touch` | int 0 / 1 | on every change, and every 0.5 s as a heartbeat |
| `/keystone/<id>/value` | float 0–1 | 20 × per second (how strongly it is touched) |

Board: **XH-S3E N16R8** (clone of Espressif's ESP32-S3-DevKitC-1: ESP32-S3, 16 MB flash,
8 MB PSRAM, two USB-C, RGB status LED). The ESP32-S3 has capacitive touch built in on
**GPIO 1–14**, so no MPR121 is needed for this prototype.

## What you need

| Part | Note |
| --- | --- |
| ESP32-S3 board + antenna | antenna on the small round connector of the module |
| 2 breadboards, joined | one power-rail strip removed from each so they sit side by side |
| Addressable LED strip, **5 V, WS2812B or SK6812** ("NeoPixel") | 3 wires: **5V / DIN (data) / GND**. 8 LEDs is plenty (cut the strip at the copper pads) |
| 330 Ω resistor | in the data line (orange-orange-brown) |
| 100 µF capacitor (electrolytic) | across the strip's 5V and GND, close to the strip |
| Male-to-male jumper wires | from the breadboard holes |
| Aluminium foil / copper tape | the pad(s); start with one on K1 |
| Button (optional) | a guaranteed "touch" on K1 for testing |

**Buying the strip (desk test):** individually addressable, **WS2812B** (or SK6812 *RGB*,
same code), **5 V**, 3 wires (5V / DIN / GND), 60 LEDs per metre (cuttable per LED), 1 m,
**IP20/IP30** (bare: easy to solder; IP65 silicone is harder), ideally **with pre-soldered
wires**. SK6812 **RGBW** (4 colours) and APA102 / SK9822 (4 wires, clock line) also work but
need a code change. Extra: copper tape or crocodile-clip leads for the pads; a soldering
iron + solder + heat-shrink to attach wires to a cut strip (or buy one pre-wired / an 8-LED
WS2812 stick with header pins); optional: a 74AHCT125 level shifter (DIP, fits the
breadboard) if the 3.3 V data line proves unreliable, and a multimeter.

**Strips that will NOT work:** plain "RGB" strips with **4** wires (+, R, G, B): the whole
strip is one colour, there is no data line. 12 V strips (WS2811 / WS2815) work with the
same code but need their own 12 V supply, so for the desk test use a **5 V** strip.

## How the breadboards connect

- The board sits **across the join** of the two breadboards: the **left header** in one
  breadboard, the **right header** in the other. So the two pin rows are never connected
  to each other.
- Each pin sits in a **5-hole column**; the **free holes in that column are that pin**.
  A wire in a free hole of GPIO 15's column = connected to GPIO 15.
- The **red (+) / blue (−) rails** run along the long outer edges. Every hole of one rail is
  connected; the two breadboards' rails are **not** connected to each other. Do everything
  below on the breadboard under the **left header** (GPIO 4, 15, 5Vin, GND are all there).
- Never put a pin in a rail, and nothing goes to **3V3** in this build.

## Wiring (USB unplugged)

All on the left-header breadboard. Left header, top to bottom: `3V3 3V3 RST 4 5 6 7 15 16 17
18 8 3 46 9 10 11 12 13 14 5Vin GND`.

| Step | From | To | With |
| --- | --- | --- | --- |
| 1 | free hole in **GND**'s column (bottom) | **blue (−) rail** | jumper |
| 2 | free hole in **5Vin**'s column | **red (+) rail** | jumper |
| 3 | strip **GND** wire | blue rail | (strip's own wire / jumper) |
| 4 | strip **5V** wire | red rail | |
| 5 | **100 µF capacitor** | red rail (long leg +) and blue rail (short leg, the side with the stripe −) | close to where the strip connects |
| 6 | free hole in **GPIO 15**'s column | an empty column | **330 Ω resistor** |
| 7 | that empty column | strip **DIN** (data in) | jumper |
| 8 | free hole in **GPIO 4**'s column | foil pad (tape the metal pin flat onto it) | jumper |
| 9 (optional) | free hole in **GPIO 21**'s column (right header) | button | jumper; other button leg → GND (right breadboard's blue rail, linked to the left one with a jumper) |

- **Direction of the strip:** data flows one way. Connect to the end marked **DIN** (arrows
  printed on the strip point away from it). The end marked DO / DOUT doesn't work as input.
- **Capacitor polarity matters:** the stripe on the can marks the **minus** leg → blue rail.
- **A longer strip** (the BTF-LIGHTING WS2812B roll): no need to cut it for the test. The
  sketch only drives the first `NUM_LEDS` (8); the rest stay dark.
- **Power:** the board's 5Vin pin gives the USB's 5 V. Fine for a few LEDs at the low
  brightness the sketch uses (`STRIP_BRIGHTNESS 40`). More LEDs or full brightness → a
  separate 5 V supply for the strip, with its GND joined to the board's GND.
- The strip's data line expects 5 V logic; the ESP32 gives 3.3 V. With a short data wire
  this works with WS2812B / SK6812 in practice. If the LEDs flicker or show wrong colours:
  shorten the data wire, or add a level shifter (74AHCT125) later.

## Power for the strip: 5V0 gives nothing by default (26 Nov)

On this ESP32-S3 clone the **5V0 pin is input-only** while the board runs from USB (a diode; the
**IN-OUT** solder pads next to the RGB LED bypass it). Symptom: strip completely dark, everything
else fine. For the desk test the strip runs from **3V3** (8 LEDs at brightness 40 is fine; never
connect 3V3 and 5V0 together). For real 5 V: bridge IN-OUT with a blob of solder and move the red
jumper back to 5V0, or give the strip its own 5 V supply with its GND joined to the board's GND
(needed anyway for longer strips). `firmware/led_pin_test/` finds the data pin if a strip stays dark.

## Arduino IDE

1. Arduino IDE 2 with **esp32 by Espressif Systems** (installed: 3.3.12) and the
   **Adafruit NeoPixel** library (installed: 1.15.5; else Library Manager).
2. Open `firmware/keystone_esp32/keystone_esp32.ino`.
3. **Tools → Board → esp32 → ESP32S3 Dev Module** (not an auto-picked "4D Systems gen4":
   wrong flash settings = endless reset loop). Flash Size **16MB**, PSRAM **OPI PSRAM**, Flash
   Mode **QIO 80MHz**. Same from Terminal: `arduino-cli compile --upload -p <port> --fqbn
   "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,FlashMode=qio" .`
4. Plug the USB-C port marked **COM / UART** into the Mac. Tools → Port: the
   `/dev/cu.usbserial…` / `/dev/cu.wchusbserial…` one. (Using the other USB-C port: set
   Tools → **USB CDC On Boot: Enabled** to see the Serial Monitor.)
5. At the top of the sketch:
   - `USE_WIFI`: **false** (default) = USB mode: no Wi-Fi, the messages go over the cable as
     text lines (`/keystone/K1/touch 1`, `/keystone/K1/value 0.420`), good for a first desk
     test. **true** = OSC over Wi-Fi (needs the two settings below).
   - Wi-Fi (only with `USE_WIFI = true`): copy `secrets.h.example` to **`secrets.h`** (same folder) and fill in
     `WIFI_SSID` / `WIFI_PASS`: a **phone hotspot or home router**, **2.4 GHz** (not
     eduroam). The Mac must be on the same network. Git ignores `secrets.h`, so the password
     stays out of the repo.
   - `TD_HOST`: the Mac's IP: in Terminal `ipconfig getifaddr en0` (set to 192.168.129.5 on
     26 Nov; it changes when the Mac joins another network, e.g. the phone hotspot).
   - `LEDS_PER_PAD`: LEDs per keystone (2 by default = 8 LEDs for K1–K4; 1 = one each).
6. ✓ **Verify**, then → **Upload**. Stuck on "Connecting…": hold **BOOT**, tap **RST**,
   release BOOT, upload again.
7. **Tools → Serial Monitor**, 115200 baud.

## TouchDesigner

- USB mode (`USE_WIFI = false`): `touch` COMP **Serial (USB)** on, **Serial Port** = the board's
  port (`ls /dev/cu.*`). Close the Arduino Serial Monitor first (one program per port); turn
  Serial off in TD before uploading from the Arduino IDE.
- Corridor on the strip: `leds` COMP, page **USB Strip**: USB Strip on (needs touch Serial on).
  LEDs 9–68 show the corridor (white, a dark signal now and then; Signal Now starts one).
- Wi-Fi mode: `touch` COMP: **Osc** on, **OSC Port** 7000 (both default).
- macOS asks whether TouchDesigner may accept incoming network connections: **Allow**.
- Test without the board: `python3 code/tools/osc_send.py /keystone/K1/touch 1`.

## Test, step by step

1. Board on, hands off the pads. Serial Monitor: the baselines, then "USB mode" (or the
   Wi-Fi status). On-board RGB LED: white = USB mode; blue = joining Wi-Fi, green =
   connected, red = no Wi-Fi.
2. The strip shows **dim white** (all keystones at rest).
3. Touch the **K1 foil** (or press the button): K1's LEDs turn **bright white**, the monitor prints
   `K1 TOUCHED` (USB mode also `/keystone/K1/touch 1`), and in TD (USB mode: Serial on) K1 lights up and its reaches grow.
4. **BOOT** = recalibrate (hands off) after moving pads or swapping materials.
5. **Stuck touch:** a stone touched for 60 s (`MAX_HOLD_MS`) releases and takes that level as its
   new baseline (bag, wet coating, pad squashed onto metal) and prints `K1 released (held 60s: …)`.
   A hand that is really still there just touches again. Touch at +0.15, release below +0.07,
   80 ms debounce (`TOUCH_ON`, `TOUCH_OFF`, `DEBOUNCE_MS`).

## Tuning per material

The monitor prints each pad's change every 0.25 s (`K1 +0.31*`: +31 %, `*` = touched).

- Touched above `TOUCH_ON` (0.20), released below `TOUCH_OFF` (0.12). A material that only
  reaches +0.12 when touched → lower both (e.g. 0.08 / 0.05). Triggers without a touch →
  raise them, shorten the pad wire.
- `VALUE_FULL` (0.60): the change that counts as value 1.0 (and full brightness).

## If something goes wrong

| Symptom | Likely cause |
| --- | --- |
| No port appears | charge-only USB cable, or try the other USB-C port |
| Upload stuck on "Connecting…" | BOOT + RST trick (step 6) |
| Serial Monitor empty | 115200 baud; or on the native USB port: USB CDC On Boot → Enabled |
| RGB stays red | Wi-Fi name / password, a 5 GHz-only network, or eduroam |
| Board runs, TD shows nothing | wrong Mac IP, different network, macOS firewall |
| Strip stays dark | DIN/DO swapped, 5V/GND not connected, or a 4-wire (non-addressable) strip |
| Strip flickers / wrong colours | missing common GND, long data wire, no 330 Ω / capacitor; try `NEO_RGB` instead of `NEO_GRB` if red and green are swapped |
| Pad triggers by itself | thresholds too low, long dangling pad wire |
