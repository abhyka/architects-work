# Organic Connections

An interactive installation for **ARCHITECT@WORK Kortrijk** (Kortrijk Xpo, Hall 4 & 5, 29–30 April 2027), and the DEVINE bachelor thesis of Halim (tech) and Irina (materials / visual).

A calm, hanging mycelium network is projected from above onto the floor. It grows between **keystones**, stones that visitors touch:
- **Touch a stone:** its threads light up, a ripple runs through the network, and the threads grow toward the other stones.
- **Hold two stones at once:** they connect.
- **Walk through the interaction zone** in front of the canvas: a soft light follows your feet.
- **Everybody leaves:** the network settles back to idle.

This folder is the **proof of concept**: the TouchDesigner project, the browser study it is built from, the keystone firmware and the docs.

![The main canvas (top) and the interaction zone (bottom) as they meet on the floor](media/stills/v10/README_canvas_zone.jpg)

## What you need

- **TouchDesigner 2025** (built on 2025.33230). The Non-Commercial licence is enough: everything renders at most 1280 px wide.
- A Mac. The PoC runs on two: Mac A for the main canvas and keystones, Mac B for the interaction zone and the Kinect (see [docs/poc-setup-two-macs.md](docs/poc-setup-two-macs.md)).
- **Optional hardware:**
  - ESP32-S3 keystone boards over USB ([firmware/keystone_esp32/README.md](firmware/keystone_esp32/README.md));
  - a Kinect (v1, via the Freenect TOP);
  - two projectors.

Everything also runs without hardware (see Quick start below).

## Quick start (no hardware)

1. Open **`polishing.toe`**, the working file.
2. Open the parameters of **`/project1/controls`**, the control panel (select it and press P).
3. Page **Inputs** → turn on **Dummy Run**. Simulated visitors walk in, touch stones and leave, in a loop.
4. Watch `output/null_out_test` (both surfaces to scale, with a live info panel), or the two projector images: `output/null_out_main_canvas` and `output/null_out_tracked_area`.

Testing by hand:

| Keys | What |
|---|---|
| **1 2 3 4** (hold) | touch keystone K1–K4 |
| **q w e r** | a visitor appears / leaves at one of four spots in front of the canvas |

On the control panel, page Main canvas v10 also has **Test touch K1–K4** buttons.

## The control panel (`op.Controls`)

Every setting you need during setup and the show lives on one COMP. The values are *bound*: each one is stored in the component it belongs to, so editing either place changes both.

| Page | What's on it |
|---|---|
| **Main canvas v10** | Look (darkness, glow, exposure, line width, colour per keystone), growth, touch and ripples, view (projector top view or orbit). Network (seed, connections, hyphae, bottom branches, edge reach, zone network), then **Bake** for a new network (~4 s); **Place Keystones** opens the drag editor for the stone positions. |
| **Interaction zone** | Zone render on/off, zone colour, visitor light, its reach and breathing speed |
| **Projectors** | Edge fades, **Join Seam**, both projector windows (Display, Open, Close, Alignment Grid). For the angled projector: **Corner Pin** and its four corners, flips, brightness and a white fix. |
| **Inputs** | Dummy Run, tracking source and Kinect background, **Kinect calibration**, keystone inputs (keyboard, USB serial ports, OSC) |

## Setting up the room (calibration)

1. **Projectors:**
   - **Overhead projector (main canvas):** Projectors → Display (-1 = the first external screen) → **Open on Display**. No mapping is needed: it looks straight down.
   - **Angled projector (interaction zone):**
     - Open it the same way, then turn on **Alignment Grid**.
     - Turn on **Corner Pin** and move the four corners until the grid's frame sits on the real corners of the zone on the floor.
     - Turn the grid off again. The corners are saved with the file.
   - **Join Seam** (on by default) leaves the edge where the two images meet unfaded, so threads run across from the canvas into the zone. Line up the two projections at that edge.
2. **Kinect** (Inputs page):
   - Source **depth**. With the zone empty, press **Capture Background** (saved to `config/depth_background.npy`).
   - Calibrate so tracked feet land under the projected lights:
     - **Auto Calibrate**: stand still on each corner marker as it moves around the four corners.
     - Or by hand: **Show Corner** 1–4, stand on the marker, **Capture Corner**.
   - The marker shows up as a visitor light in the zone. The mapping is saved to `config/tracking_calibration.json`.
   - Both files belong to the room: redo them in every new space.
3. **Keystones:**
   - Inputs → **Serial (USB)** on, and pick the boards' ports.
   - Each board says which stone it is, so the port order doesn't matter.
   - Check `touch/null_out_touch` while touching a stone.
4. **Keystone positions** (where the stones hang over the canvas):
   - Main canvas v10 → **Place Keystones** opens a top view of the canvas, to scale (top = back wall, bottom = the visitors).
   - Drag a stone to where it really hangs. They stay 0.3 m inside the edge and 0.6 m apart.
   - On release the positions are written to `config/venue_poc.json` and a new network is baked around them (~4 s, TD pauses).

## How it works

```
inputs                      logic                     visuals                       outputs
tracking  (people)   ──┐    state   (idle → ...)  ─┐   render_v10                    output
touch     (keystones) ─┼──▶ network (connections) ─┼─▶  main canvas  → loop ───────▶ main canvas projector
config    (venue)    ──┘                            └─▶  zone         ─────────────▶ interaction zone projector
```

- **Inputs:**
  - `config` reads the venue (`config/venue_*.json`: canvas size, keystone positions, tracked area).
  - `tracking` turns the Kinect (or simulated walkers, mouse, keyboard) into people in floor metres.
  - `touch` turns the boards (USB serial or OSC), the keyboard or random touches into keystone touches.
- **Logic:**
  - `network` decides which keystones grow toward each other.
  - `state` derives the mood: idle, approaching, interacting, network or leaving.
- **Visuals:**
  - `render_v10` is the hanging mycelium. The network is generated once (**Bake**) by `code/python/growth/network_v10.py` and stored as data textures.
  - Every thread is an instanced quad drawn by one GLSL material (`code/glsl/render_v10/`).
  - Lights, touches, ripples and growth are updated every frame in `V10Ext`.
  - The glow is TouchDesigner nodes.
  - The canvas and the zone are **one network**: the zone's routes end exactly where the canvas's edge branches end.
- **Outputs:** `output` makes one image per projector, plus the test view, and opens the projector windows.

The data formats between components are fixed in [docs/contracts.md](docs/contracts.md).

## The browser study

`reference/mycelium-3d.html` is the **source of truth** for the look and the network. TouchDesigner follows it.

To open it, serve the folder and browse to the page:

```bash
cd reference && python3 -m http.server 8765
```

Then go to `http://localhost:8765/mycelium-3d.html`, or add `#zone` to the address for the interaction zone view.

`network_v10.py` generates exactly the same network as the study, value for value. After any change to either, check that they still match: the steps are in [docs/td-port-plan-v10.md](docs/td-port-plan-v10.md).

## Folders

| Folder | What |
|---|---|
| `polishing.toe` | the working file (v10). `visual.toe` = the v9 version, `functionality.toe` = the functionality phase, kept for reference |
| `code/python/<comp>/`, `code/glsl/<comp>/` | every extension, callback and shader, synced with the operators in TouchDesigner |
| `code/python/growth/` | the network generators (`network_v10.py`, `network_v9.py`), runnable outside TouchDesigner |
| `config/` | the venue (`venue_poc.json`: canvas 4 × 2.5 m, interaction zone 4 × 3 m) and room-specific calibration |
| `reference/` | the browser studies (`mycelium-3d.html` = v10, `volumetric-mycelium.html` = v1–v9) |
| `firmware/keystone_esp32/` | the keystone sketch. Wi-Fi details go in `secrets.h` (git-ignored; copy `secrets.h.example`) |
| `docs/` | decisions log, port plans, contracts, two-Mac setup, performance |
| `media/` | stills and test footage. `media/renders/` (git-ignored) holds the 60 s recordings; the recorders are in the root's Tools box |
| `tools/`, `code/tools/` | helper scripts: v9 network export, visual test collection, `osc_send.py` (fake keystone OSC for testing) |

## Recording

In `/project1` (Tools box): set the files on `moviefileout_loop` (main canvas) and `moviefileout_zone` (interaction zone), then turn **Record** on for both. They stop after Length (60 s) and write ProRes at 60 fps to `media/renders/`.

To stack the two clips into one video:

```bash
ffmpeg -i canvas.mov -i zone.mov -filter_complex "[0:v][1:v]vstack=inputs=2,scale=960:-2,format=yuv420p" -c:v libx264 -crf 20 canvas_zone_stacked.mp4
```

## Status (9 Dec 2026)

- **Built:**
  - The full loop (idle → approaching → interacting → network → leaving), with simulated and real input.
  - Keystones over USB, tested with real boards.
  - Kinect tracking, tested at the desk.
  - Both projector outputs with mapping.
  - 60 fps on the development laptop.
- **Still to test in the room:**
  - Keystones with the v10 zone.
  - Kinect calibration on the real rig.
  - Lining up the two projections at the seam.
- **Open:**
  - How Hall 4 and Hall 5 sync.
  - Touch on the vertical canvas (Barebones).
  - The show PC's performance.
  - The TouchDesigner licence tier.

Why things are the way they are: [docs/decisions.md](docs/decisions.md).
