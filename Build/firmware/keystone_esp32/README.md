# Keystone firmware (ESP32-S3 → TouchDesigner)

Firmware for **F3 touch**. One ESP32-S3 board per keystone, with one touch pad. It sends the
messages TouchDesigner listens for (`docs/contracts.md`):

| Message | Type | When |
| --- | --- | --- |
| `/keystone/<id>/touch` | int 0 / 1 | on every change, and every 0.5 s as a heartbeat |
| `/keystone/<id>/value` | float 0–1 | up to 20 × per second (how strongly it is touched); over USB only when it changes |

Board: **XH-S3E N16R8** (clone of Espressif's ESP32-S3-DevKitC-1: ESP32-S3, 16 MB flash,
8 MB PSRAM, two USB-C). The ESP32-S3 has capacitive touch built in on **GPIO 1–14**, so no
MPR121 is needed for this prototype.

The LED strip code was removed on 15 Dec 2026 (LEDs are not part of the proof of concept); it is
in the git history, together with its wiring notes and the `led_pin_test` sketch.

## Wiring (USB unplugged)

One wire: **GPIO 4** → the pad (foil, copper tape or a material sample; tape the metal pin of the
wire flat onto it). Keep the wire short, and the pad on something rigid, away from other metal.

## Which board is which

| Board (Mac port) | Flashed as | TouchDesigner `touch` COMP |
| --- | --- | --- |
| `/dev/cu.usbmodem5B420128491` | K1 (`BOARD 1`) | Serial Port 2 |
| `/dev/cu.usbmodem5B420129111` | K4 (`BOARD 4`) | Serial Port |

As of 3 Dec 2026. TouchDesigner goes by the id the board sends, not by the port. It reads **two**
boards over USB; more need extra serial inputs in the `touch` COMP, or Wi-Fi.

## Flashing (Arduino IDE)

1. Arduino IDE 2 with **esp32 by Espressif Systems** (installed: 3.3.12). No extra libraries.
2. Open `firmware/keystone_esp32/keystone_esp32.ino`.
3. **Tools → Board → esp32 → ESP32S3 Dev Module** (not an auto-picked "4D Systems gen4":
   wrong flash settings = endless reset loop). Flash Size **16MB**, PSRAM **OPI PSRAM**, Flash
   Mode **QIO 80MHz**.
4. Plug the USB-C port marked **COM / UART** into the Mac and pick its port under Tools → Port.
   The other USB-C port can flash the board too, but its messages don't arrive there.
5. At the top of the sketch:
   - `BOARD`: which keystone this board is (1 = K1 … 4 = K4). **Set it before every flash.**
   - `USE_WIFI`: **false** (default) = text lines over the USB cable
     (`/keystone/K1/touch 1`). **true** = OSC over Wi-Fi, which also needs:
     - `secrets.h`: copy `secrets.h.example` and fill in a phone hotspot or home router, 2.4 GHz
       (not eduroam). Git ignores `secrets.h`, so the password stays out of the repo.
     - `TD_HOST`: the Mac's IP address (`ipconfig getifaddr en0`). It changes per network.
6. In TouchDesigner, turn **Serial** off in the `touch` COMP first (one program per port).
7. ✓ **Verify**, then → **Upload**. Stuck on "Connecting…": hold **BOOT**, tap **RST**,
   release BOOT, upload again.

From a terminal, with the id on the command line:
`arduino-cli compile --upload -p <port> --build-property "compiler.cpp.extra_flags=-DBOARD=4"
--fqbn "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,FlashMode=qio" .`

## TouchDesigner

- USB: `touch` COMP **Serial** on, **Serial Port** / **Serial Port 2** = the boards' ports
  (`ls /dev/cu.*`). Close the Arduino Serial Monitor first.
- Wi-Fi: `touch` COMP **Osc** on, **OSC Port** 7000. If macOS asks whether TouchDesigner may
  accept incoming connections: **Allow**.
- Without a board: `python3 code/tools/osc_send.py /keystone/K1/touch 1`.

## Test

1. Power the board with hands off the pad: it measures the untouched level (about 2 s).
2. Serial Monitor at 115200 baud: `Board 1 = keystone K1`, the baseline, then `K1 +0.00` lines.
3. Touch the pad: `K1 TOUCHED` and `/keystone/K1/touch 1`. Let go: `K1 released`.
4. **BOOT** button = measure the untouched level again (hands off), after moving a pad or
   changing the material.

## How a touch is decided

The reading is compared with the untouched level: +0.15 means 15 % higher. The monitor prints it
four times a second (`K1 +0.31*`, `*` = touched).

| Setting | Value | What it does |
| --- | --- | --- |
| `TOUCH_ON` | 0.15 | touched above this, for at least `DEBOUNCE_MS` (80 ms) |
| `RELEASE_SHARE` | 0.30 | released below 30 % of the touch's highest reading … |
| `TOUCH_OFF` | 0.07 | … or below this, for light touches |
| `RELEASE_MS` | 250 | a release has to last this long (crumpled foil flickers) |
| `WEAK_PEAK` / `WEAK_HOLD_MS` | 0.60 / 8 s | a touch that never gets above 0.60 counts as someone standing close and lets go after 8 s |
| `MAX_HOLD_MS` | 60 s | any touch lets go after this (a bag leaning on the stone) |
| `VALUE_FULL` | 0.60 | the reading that counts as value 1.0 |

After an 8 s or 60 s release the current level becomes the new untouched level, so a hand that is
still there has to lift and touch again.

**Tuning for a new material (do this for the coated stone):** these values come from bare foil,
where a hand reads about +3.7, a light touch +0.2 and someone standing close +0.07 to +0.16.
Through a coating a hand may read much less. Note the reading for a hand on the stone and for
someone standing next to it, then:

- `WEAK_PEAK` well below the hand's reading, or real touches let go after 8 s;
- `TOUCH_ON` between the two readings, `TOUCH_OFF` about half of it;
- `VALUE_FULL` around a firm hand's reading.

## If something goes wrong

| Symptom | Likely cause |
| --- | --- |
| No port appears | charge-only USB cable, or the other USB-C port |
| Upload stuck on "Connecting…" | BOOT + RST trick (step 7) |
| Serial Monitor empty | not 115200 baud, or the cable is in the native USB port instead of COM |
| Wrong stone reacts | `BOARD` was not set before flashing |
| USB: TouchDesigner shows nothing | Serial off, wrong port, or the Serial Monitor still holds it |
| Wi-Fi: TouchDesigner shows nothing | wrong Mac IP, different network, macOS firewall |
| Touch lets go after 8 s | `WEAK_PEAK` too high for this material |
| Pad triggers by itself | `TOUCH_ON` too low, long dangling pad wire |
