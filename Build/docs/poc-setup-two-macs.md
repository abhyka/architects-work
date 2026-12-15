# PoC setup: two Macs, two keystones (1 Dec 2026)

The PoC runs on **two Macs that don't need to talk to each other**:

| | Mac A: main canvas | Mac B: interaction zone |
|---|---|---|
| Inputs | 2 keystones (one ESP32-S3 each) on a **USB hub** | **Kinect** (overhead / front) |
| Output | main canvas projection (`output/null_out_main_canvas`) | rings at people's feet (`output/null_out_tracked_area`) |
| File | `visual.toe` | `visual.toe` (same file) |

Why no link: on the main canvas *approaching* counts as idle (people in the zone don't change it),
and the feet rings don't depend on touches. If the two halves should react to each other later
(e.g. a touch shown at people's feet), add OSC between the Macs then.

No LEDs for now: the LED code is out of the firmware (15 Dec, in git history); the `leds` COMP is removed from `visual.toe` (3 Dec; still in `functionality.toe`).

## Projector setup (2 Dec, split 3 Dec)

Each projector has its **own page** on the `output` COMP, its own chain and its own window, so both can be set up (and even open) at the same time:

| Page | Shows | Chain | Mapping |
|---|---|---|---|
| **Overhead** (Mac A) | main canvas (`null_out_main_canvas`) | `select_overhead` → grid → `null_overhead` → `container_overhead` → `window_overhead` | none (straight down) |
| **Angled** (Mac B) | interaction zone (`null_out_tracked_area`) | `select_angled` → grid → `cornerpin_angled` → `null_angled` → `container_angled` → `window_angled` | Corner Pin |

Each page: **Display**, **Open on Display**, **Close**, **Alignment Grid**; Angled also has **Corner Pin** and the four corners. The test view (floor to scale) is for the laptop screen and recordings only, not a projector.

**Display numbers:** TD numbers displays in its own order, and the Mac's own screen isn't always 0 (on Mac A: 0 = the projector, 1 = the built-in screen). So Display defaults to **-1 = first external display**. With two projectors on one Mac, set the numbers by hand (TD Textport: `[(m.index, m.displayName) for m in monitors]` lists them).

## 1. Flash the two keystone boards

Same sketch (`firmware/keystone_esp32/keystone_esp32.ino`), one line different:

```
#define BOARD 1     // board for K1
#define BOARD 2     // board for K2
```

Each board reads **one** pad, on **GPIO 4**, and sends `/keystone/K1/...` or `/keystone/K2/...`
over USB (`USE_WIFI = false`). After a reset the Serial Monitor shows `Board 1 = keystone K1 (pad
on GPIO 4)`. Board settings as before: ESP32S3 Dev Module, 16 MB, OPI PSRAM, QIO.

From Terminal instead of the IDE (port from `ls /dev/cu.usbmodem*`):

```
arduino-cli compile --upload -p /dev/cu.usbmodemXXXX \
  --fqbn "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,FlashMode=qio" \
  --build-property "compiler.cpp.extra_flags=-DBOARD=2" firmware/keystone_esp32
```

Label the boards (K1 / K2) once they are flashed.

## 2. Mac A (main canvas)

1. Plug both boards into the hub. Find their ports: `ls /dev/cu.usbmodem*` (unplug one to see
   which is which). Close the Arduino Serial Monitor: only one program can hold a port.
2. In `visual.toe`, `touch` COMP, page Touch: **Serial** on, **Serial Port** = the K1 board,
   **Serial Port 2** = the K2 board. It doesn't matter which board is on which port: each board
   says which stone it is.
3. Check: `touch/null_out_touch` shows K1 / K2 touched while a hand is on the stone. Keys 1–4
   still work alongside.
4. Each board has its own 2 s timeout: unplugging one releases only its stone.
5. Projector (overhead, no mapping): `output` COMP, page **Overhead**: Display **-1** (default: the first display that isn't the Mac's main screen, i.e. the projector), **Open on Display**. A borderless window fills that display with the canvas, black around it, no cursor, nothing of TD visible; you keep editing on the laptop. **Esc** (with the projector window focused) or **Close** closes it. Non-Commercial max 1280 × 1280: the image is scaled up to the projector.

## 3. Mac B (interaction zone)

1. Copy the project folder (or pull the branch) and open `visual.toe`.
2. `tracking` COMP: Source **depth** (Kinect), Mount as rigged; capture the empty-room background.
   Keyboard Visitors (q w e r) still work for testing.
3. `touch` COMP: **Serial off** (no boards on this Mac).
4. Projector (angled, needs mapping): `output` COMP, page **Angled**: Display **-1** (the projector), **Open on Display**. Then:
   - **Alignment Grid** on: a frame, a half-size square and a centre cross on top of the image.
   - **Corner Pin** on (same page), and move **Top Left / Top Right / Bottom Left / Bottom Right** (fractions of the image: 0,1 / 1,1 / 0,0 / 1,0 = unchanged) until the frame's corners sit on the real corners of the zone on the floor. The settings save with the file.
   - Alignment Grid off again.
5. The main canvas still renders on this Mac too; switch `loop` Source to **off** there to save
   GPU if needed.
