# Keystone firmware (ESP32-S3 → OSC → TouchDesigner)

Prototype for **F3 touch**: up to 4 touch pads on one ESP32-S3 act as keystones K1–K4 and
send the OSC messages TouchDesigner already listens for (`docs/contracts.md`):

| Message | Type | When |
| --- | --- | --- |
| `/keystone/<id>/touch` | int 0 / 1 | on every change, and every 0.5 s as a heartbeat |
| `/keystone/<id>/value` | float 0–1 | 20 × per second (how strongly it is touched) |

Board used: **XH-S3E N16R8** (a clone of Espressif's ESP32-S3-DevKitC-1: ESP32-S3, 16 MB
flash, 8 MB PSRAM, two USB-C, RGB LED). The ESP32-S3 has capacitive touch built in on
**GPIO 1–14**, so no MPR121 is needed for this prototype (the show version may still use
one: more pads, longer cables, thicker materials).

## Wiring (breadboard)

All on the left header of the board.

| What | Board pin | Note |
| --- | --- | --- |
| K1 pad | GPIO 4 | wire → foil / copper tape / material sample |
| K2 pad | GPIO 5 | |
| K3 pad | GPIO 6 | |
| K4 pad | GPIO 7 | |
| K1 LED | GPIO 15 → LED long leg; short leg → 220 Ω → GND | 220 Ω or 330 Ω from the kit |
| K2 LED | GPIO 16 → LED → 220 Ω → GND | |
| K3 LED | GPIO 17 → LED → 220 Ω → GND | |
| K4 LED | GPIO 18 → LED → 220 Ω → GND | |
| Test button | GPIO 21 → button → GND | pressing it = touching K1 (no resistor needed) |

- **Pads:** a Dupont wire to a palm-sized piece of aluminium foil (or copper tape, or one of
  Irina's samples) is enough. Keep the pad wires short and apart from each other; long wires
  are touch sensors too.
- Don't use GPIO 0, 3, 45, 46 for pads: the board uses them at start-up.
- **BOOT** button = recalibrate (hands off the pads while pressing it).
- On-board **RGB LED**: blue = joining Wi-Fi, green = connected, red = no Wi-Fi.
- Attach the **antenna** from the box to the small connector on the module.

## Arduino IDE

1. Arduino IDE 2 with **esp32 by Espressif Systems** (Boards Manager; installed here: 3.3.8).
2. Open `firmware/keystone_esp32/keystone_esp32.ino`.
3. **Tools → Board → esp32 → ESP32S3 Dev Module.**
   Tools → Flash Size: **16MB**, PSRAM: **OPI PSRAM** (not needed by the sketch, but correct for N16R8).
4. Plug the USB-C port marked **COM / UART** into the Mac (the other one is the chip's own USB).
   Tools → Port: the `/dev/cu.usbserial…` or `/dev/cu.wchusbserial…` one.
   If you use the other port instead, set Tools → **USB CDC On Boot: Enabled** to see the Serial Monitor.
5. At the top of the sketch, fill in:
   - `WIFI_SSID` / `WIFI_PASS`: a **phone hotspot or home router**. The ESP32 can't join
     eduroam-style (WPA2-Enterprise) networks. The Mac must be on the same network.
   - `TD_HOST`: the Mac's IP on that network. In Terminal: `ipconfig getifaddr en0`
     (or System Settings → Wi-Fi → Details → IP address).
6. ✓ **Verify**, then → **Upload**. If uploading doesn't start: hold **BOOT**, tap **RST**,
   release BOOT, upload again.
7. **Tools → Serial Monitor**, 115200 baud: baselines, Wi-Fi status, then a line every
   0.25 s like `K1 +0.03   K2 +0.41*` (change per pad; `*` = touched).

## TouchDesigner

- `touch` COMP: **Osc** on (it is by default), **OSC Port** 7000.
- macOS may ask whether TouchDesigner may accept incoming network connections: **Allow**.
- Test without the board: `python3 code/tools/osc_send.py /keystone/K1/touch 1`.

## Test, step by step

1. Board on, Serial Monitor open, hands off: it prints the baselines, then the RGB LED turns green.
2. Press the **test button**: K1's LED lights, the monitor prints `K1 TOUCHED`, and in TD
   `touch/null_out_touch` shows K1 touched (the test view lights K1 and its reaches grow).
3. Touch the **K1 pad**: same as the button.
4. Touch two pads: the pair connects in TD.

## Tuning per material

The monitor shows how far each pad moves from its baseline (+0.20 = 20 %).

- Touched when the change goes over `TOUCH_ON` (0.20), released below `TOUCH_OFF` (0.12).
  If a material only reaches, say, +0.12 when touched, lower both (e.g. 0.08 / 0.05).
  If pads trigger without touching (a hand hovering, cables moving), raise them.
- `VALUE_FULL` (0.60): the change that counts as value 1.0 in `/keystone/<id>/value`.
- Press **BOOT** to recalibrate after moving the pads or swapping materials.
