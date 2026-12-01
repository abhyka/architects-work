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

No LEDs for now: firmware `USE_LEDS = false`, `leds` COMP USB Strip off.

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
5. Projector: the main canvas window (see the projector notes; Non-Commercial max 1280 × 1280).

## 3. Mac B (interaction zone)

1. Copy the project folder (or pull the branch) and open `visual.toe`.
2. `tracking` COMP: Source **depth** (Kinect), Mount as rigged; capture the empty-room background.
   Keyboard Visitors (q w e r) still work for testing.
3. `touch` COMP: **Serial off** (no boards on this Mac).
4. Projector: the tracked-area output (`output/null_out_tracked_area`).
5. The main canvas still renders on this Mac too; switch `loop` Source to **off** there to save
   GPU if needed.
