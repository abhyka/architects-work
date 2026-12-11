# Organic Connections: setup, calibration and troubleshooting

*Operations manual for the client and future technicians. Version 10 December 2026 (proof of concept).*

This manual explains how to set up Organic Connections in a room, calibrate it, run it through a fair day, and find out what is wrong when something doesn't work. Where the venue, its zones and the stones go (placement, dimensions, rigging) is in the **Project Doc**. This manual starts once the stones, projectors and camera are in place.

> **Status.** This describes the proof of concept (December 2026). Parts marked *(PoC)* are how the test setup works today and may change in the show build: for example, the keystones connect over USB now, and over a closed network later (Section 9).

---

## 1. What the system is

A calm, hanging mycelium network is projected from above onto the floor. It grows between **keystones**: stones, 80–100 cm high, that visitors touch.

- **Touching a stone** lights its threads, sends a soft ripple through the network, and makes the threads grow toward the other stones.
- **Holding two stones at once** connects them.
- **Walking through the interaction zone** in front of the main canvas: a soft light follows each visitor's feet.
- **When everybody leaves**, the network settles back to its idle state.

The installation has three areas on the floor:

| Area | What happens there | Inputs and outputs |
|---|---|---|
| **Main canvas** | the network with the keystones | projector straight above; touch on the keystones |
| **Interaction zone** | in front of the canvas; visitors walking toward it | projector straight above; a depth camera tracks people from above |
| **Awareness zone** | around the installation, where people first see it | nothing of its own: the projection and the decorative hanging stones draw people in |

The **hanging stones** (hung from the ceiling, about 5 m up) are decoration only. They are not connected to the system.

![The main canvas (top) and the interaction zone (bottom) as they meet on the floor](../report/img/24_final_canvas_and_zone.jpg)

---

## 2. What you need

**Software**
- **TouchDesigner 2025** (the project was built on version 2025.33230).
- The project folder, with the working file **`polishing.toe`**. Keep the folder together: the file reads its settings, networks and calibration from the folders next to it.

**Hardware per main canvas + interaction zone**
- A computer (the PoC runs on Macs) with a dedicated graphics card.
- **Projectors**: at least one above the main canvas and one above the interaction zone, from the 5 m rig. For a 7 m wide image from 5 m, the lens needs a throw ratio of about **0.7** (distance ÷ image width).
- **A depth camera** above the interaction zone *(PoC: a Kinect)*.
- **Keystones**: at least four per zone, each with its own touch board (ESP32-S3) inside *(PoC: connected by USB-C cable)*.
- A **USB hub** for the keystone boards, if they connect over USB.

---

## 3. Placement (summary)

The full placement is in the Project Doc. The rules the software assumes:

- **Keystones:** 40 cm across, 80–100 cm high, with a 30 cm area around each one where people stand to touch it. At least **160 cm between stones, edge to edge** (200 cm centre to centre), so a wheelchair (150 cm) can pass.
- **At least four keystones per zone.**
- **Projectors** straight above each zone. Overlapping projectors, from different angles, reduce the shadows cast by visitors.
- **The interaction zone** sits directly in front of the main canvas, sharing one edge with it. The network runs across that shared edge, so the two projections must meet exactly there.

---

## 4. Setting up a room, step by step

Do these in order, once per room. Each step is explained in more detail in Section 5.

1. **Open the project.** Open `polishing.toe` in TouchDesigner. Select `/project1/controls` and press **P** to open the **control panel**. Everything in this manual is on that panel unless it says otherwise.
2. **Projectors.** Connect the projectors and open each projector window (Projectors page). Line up the images on the floor using the alignment grid (Section 5.1).
3. **Depth camera.** With the interaction zone empty, capture the background. Then run **Auto Calibrate** by standing on each corner marker in turn (Section 5.2).
4. **Keystones.** Plug in the boards, switch on their input and touch each stone once (Section 5.3).
5. **Stone positions.** Open **Place Keystones** and drag each stone to where it really stands. A new network grows around the stones in about four seconds (Section 5.4).
6. **Test.** Run **Dummy Run** for a few minutes without visitors, then switch it off and test with real people (Section 6).
7. **Save.** Press **Cmd+S** (Mac) or **Ctrl+S** (Windows). The calibration and window settings are stored in the file and in the `config/` folder.

---

## 5. Calibration

Calibration makes four things agree: the **projected image**, the **floor**, the **camera** and the **stones**. Each result is saved, so it is done once per room, not at every start.

**When to redo it:**

| What changed | Redo |
|---|---|
| A new room or venue | everything (5.1–5.4) |
| A projector was moved or bumped | 5.1, then check 5.2 |
| The depth camera was moved, or furniture in the zone changed | 5.2 |
| A stone was moved | 5.4 |
| A touch board was replaced, or a stone's surface changed | 5.3 (the board recalibrates itself when powered on) |

### 5.1 Projectors

**Page: Projectors**

1. **Display:** leave it at **-1**, which picks the first screen that isn't the computer's own. With more than one projector on one computer, set each number by hand. To list the screens, open the Textport (*Dialogs → Textport*) and type: `[(m.index, m.displayName) for m in monitors]`
2. **Open on Display** opens a borderless, full-screen window on the projector, with no cursor. **Esc** (with that window focused) or **Close** closes it.
3. Turn on the **Alignment Grid**: a frame, a half-size square and a centre cross are drawn on the image.
4. Move or zoom the projector until the grid's **frame sits on the edges of the zone** on the floor.
5. If a projector can't hang exactly straight above its zone, use **Corner Pin**: turn it on and move the four corners (*Top Left, Top Right, Bottom Left, Bottom Right*, as fractions of the image) until the frame sits on the real corners. **Flip Horizontal / Vertical** correct a projector that is mounted mirrored or upside down. *(PoC: the corner pin is only on the interaction-zone projector's page.)*
6. **Line up the two projections at the shared edge.** **Join Seam** (on by default) leaves that edge unfaded, so the threads run from the canvas into the zone. The two images must meet exactly there.
7. Turn the grids off and save.

Other settings on this page:
- **Edge Fade (main canvas)** and **Zone Vignette**: how softly the images fade out at their outer edges.
- **Brightness** and **White (projector colour fix)**: to match two projectors that differ in brightness or colour.
- **Info Panel**: adds live status text to the test view (Section 7.1). It never goes to the projectors.

### 5.2 Depth camera (where people are)

**Page: Inputs.** More settings are on the `tracking` component (`/project1/tracking`, pages *Depth* and *Calibrate*).

1. **Source: depth.** The camera image now feeds the tracking.
2. **Capture the background.** With **nobody in the zone**, press **Capture Background**. The camera remembers the depth of the empty room. From then on, a person is anything at least 20 cm closer to the camera than that background (*Height Threshold*). Walls, furniture and the stones are ignored. The background is saved to `config/depth_background.npy`.
3. **Auto Calibrate** (recommended). Press **Auto Calibrate (walk the corners)**. A ring appears on the floor in one corner of the zone. Stand still on it for **two seconds**: it records where the camera sees you and moves to the next corner. After four corners, the mapping from camera to floor is calculated and saved to `config/tracking_calibration.json`. The marker turns off by itself.
4. **By hand** (if needed): set **Show Corner** to 1, stand on the ring, press **Capture Corner**; repeat for corners 2–4, then set Show Corner back to **off**.
5. **Status** shows the result (for example "calibrated (corners 1 2 3 4)"). **Use Calibration** must be on.
6. **Check:** walk through the zone. The soft light should stay under your feet everywhere, including the corners.

Settings on the `tracking` component, Depth page (change only when needed):
- **Mount**: *overhead* (looking down) or *front* (looking across the room). *(PoC: tested at a desk in front mode.)*
- **Depth Min / Max (m)**: only what is between these distances from the camera counts (default 1.5–4 m).
- **Min Blob Size**: anything smaller is ignored (pets, bags).
- **Merge Distance**: two detections closer than this become one person.

### 5.3 Keystones (what counts as a touch)

**Page: Inputs.**

Each board calibrates its own sensor, so normally there is nothing to set:
- **At power-up** it waits 1.5 s, then measures the untouched level as its **baseline**. *Keep hands off the stones while the boards start.*
- **While running** the baseline follows slow drift (temperature, humidity) as long as nobody touches the stone.
- **A touch** has to last 80 ms and a **release** 250 ms before it counts, so a hand on an uneven surface doesn't flicker on and off.
- **Stuck touch:** a stone that reads "touched" for **60 s** releases and measures a new baseline. A *weak* touch (someone standing or leaning next to the stone rather than a hand on it) releases after **8 s**. A hand that is really still there simply touches again.
- **Recalibrate by hand:** press the **BOOT** button on the board, with hands off the stone.

**Connecting over USB** *(PoC)*:
1. Plug the boards into the hub. Each board reports its own stone (K1, K2, …), so it doesn't matter which port or socket it is in.
2. Turn on **Serial (USB)** and enter the boards' ports in **Serial Port** and **Serial Port 2**. On a Mac, list them in Terminal with `ls /dev/cu.usbmodem*`. Unplug one board to see which port disappears.
3. Touch each stone. It should light up in the projection. In the network, `touch/null_out_touch` shows `touched = 1` while a hand is on it.

**Connecting over the network (OSC):** turn on **OSC (ESP32)**. TouchDesigner listens on port **7000**. The first time, the operating system asks whether TouchDesigner may accept incoming connections: choose **Allow**.

### 5.4 Stone positions (where the network grows)

**Page: Main canvas v10 → Place Keystones (opens editor).**

![Keystone editor: drag a stone, release, and a new network grows around it](../report/img/25_keystone_editor.jpg)

1. A to-scale top view of the main canvas opens. The top is the back of the canvas and the bottom is the side facing the interaction zone and the visitors.
2. **Drag each stone** to where it really stands. Measure from a corner of the projected canvas, or use the alignment grid as a reference. Stones stay at least 0.3 m inside the edge and 0.6 m apart.
3. **On release** the positions are saved to `config/venue_poc.json` and a new network is baked around them. TouchDesigner pauses for about **four seconds** while it does this; that is normal.

---

## 6. Running a fair day

**Before opening**
1. Switch on the projectors, the computer and the keystone boards (hands off the stones while the boards start).
2. Open `polishing.toe`, open the projector windows (Projectors → **Open on Display**).
3. On the **Inputs** page check: **Dummy Run off**, Source **depth**, **Serial (USB)** or **OSC** on.
4. Walk through the zone and touch every stone once.
5. Check that the keyboard test keys are not needed (Section 7.2). Turn **Keyboard Visitors** and **Keyboard (touch)** off if anyone might type on the show computer.

**During the day**
- Nothing needs to be done. The network returns to idle by itself when the area is empty.
- **Reset state** (Main canvas v10 page) clears all lights, touches and ripples without changing the network.
- **Bake** grows a completely new network (about four seconds, the image pauses). Do this only when there are no visitors.

**After closing**
- Close the projector windows and TouchDesigner. Save only if something was changed on purpose.

---

## 7. Troubleshooting

### 7.1 Tools for finding a problem

| Tool | Where | What it tells you |
|---|---|---|
| **Test view** | `/project1/output/null_out_test` (view the node in TouchDesigner) | both areas to scale where they sit on the floor, with an **Info Panel** (Projectors page) showing the current state, how many people are tracked, which stones are touched and which are connected |
| **Dummy Run** | Inputs page | simulated visitors walk in, touch stones and leave, in a loop. If the projection reacts, the visuals and logic work, and any problem is in the real inputs. **Dummy: Visitors Only** simulates people but leaves touch to the real stones |
| **Test touch K1–K4** | Main canvas v10 page | touches a stone without the hardware |
| **Keyboard** | while TouchDesigner is focused | **1 2 3 4** (hold) touch K1–K4; **q w e r** add or remove a visitor at one of four spots in front of the canvas |
| **Touch output** | `/project1/touch/null_out_touch` | `touched` per stone, as the system sees it |
| **People output** | `/project1/tracking/null_out_people` | every tracked person with position in metres |
| **State output** | `/project1/state/null_out_state` | idle, approaching, interacting, network or leaving |
| **Errors** | red or yellow marks on nodes; *Dialogs → Textport* | operator errors (red), warnings (yellow), Python messages |
| **Frame rate** | TouchDesigner's top bar (FPS) | should stay at 60. Lower means the computer is overloaded |
| **Fake keystone message** | Terminal: `python3 code/tools/osc_send.py /keystone/K1/touch 1` | tests the OSC input without a board |
| **Board monitor** | Arduino IDE → Serial Monitor, 115200 baud | what the board itself measures (`K1 +0.31*` = 31 % above baseline, `*` = touched). Close TouchDesigner's serial input first: only one program can use a port |

**First question for any problem: does Dummy Run work?**
- **Yes:** the software works; the problem is a real input (camera or keystones).
- **No:** the problem is in the projection or the software (Section 7.3).

### 7.2 Keystones

| Symptom | Likely cause | Fix |
|---|---|---|
| A stone doesn't react at all | board not connected, or wrong port | check the cable (some USB-C cables only charge); check the port with `ls /dev/cu.usbmodem*`. Port names can change after replugging: re-enter them on the Inputs page |
| No stone reacts | input off | **Serial (USB)** or **OSC** on (Inputs page); **Touch Input (op.Touch)** on (Main canvas v10 page) |
| Serial input stopped after using the Arduino IDE | the port is held by the Serial Monitor | close the Serial Monitor, then turn **Serial (USB)** off and on |
| OSC: nothing arrives | different network, wrong address in the firmware, firewall | computer and boards on the same network; the board's `TD_HOST` must be the computer's IP; allow TouchDesigner in the firewall |
| A stone stays "touched" with no one on it | metal under the touch pad, a bag leaning on it, a wet surface, or it started while being touched | remove the cause and press **BOOT** on the board (hands off); otherwise it releases by itself after 8–60 s |
| A stone triggers by itself | pad wire too long or loose, sensitivity too high for the material | shorten and fix the wire; raise `TOUCH_ON` / `TOUCH_OFF` in the firmware (Section 8) |
| A touch flickers on and off | crumpled or uneven pad | a rigid, flat pad, away from metal |
| A touch is hard to trigger | material too thick or not conductive enough | lower `TOUCH_ON` / `TOUCH_OFF` in the firmware |

### 7.3 Projection

| Symptom | Likely cause | Fix |
|---|---|---|
| Projector shows nothing / the computer's desktop | window not open, or on the wrong screen | **Open on Display**; set **Display** by hand (Section 5.1) |
| Window opens on the laptop screen | no external screen found when it opened | connect the projector first, then **Close** and **Open on Display** again |
| Main canvas black | Loop Source not on v10, or brightness 0 | Main canvas v10 → **Loop Source: v10**, **Loop Brightness** above 0 |
| Interaction zone black | zone render off | Interaction zone → **Zone Render** on |
| Image mirrored or upside down | projector mounting | **Flip Horizontal / Vertical** |
| Threads don't line up where canvas and zone meet | projectors not aligned at the shared edge | redo 5.1 with both grids on; **Join Seam** on |
| Image looks soft or blocky | development licence: images are at most 1280 px wide *(PoC)* | expected in the PoC; the show build renders at the projector's own resolution |
| Image stutters, FPS below 60 | computer overloaded | close other programs; lower **Connections** or **Hyphae** and **Bake** (fewer threads) |
| The network looks different after a restart or Bake | a new network was grown | set **Seed** back to the previous number and **Bake** |
| Image pauses for a few seconds | a Bake is running (also after moving a stone in the editor) | normal; wait about four seconds |

### 7.4 Tracking (visitors)

| Symptom | Likely cause | Fix |
|---|---|---|
| Nobody is detected | Source not *depth*, camera not connected, people outside the depth range | Inputs → Source **depth**; check the cable; **Depth Min / Max** on the tracking component |
| A visitor light where nobody stands ("ghost") | a calibration marker still on, a new object in the zone, or the background was captured with people in it | **Show Corner: off**; remove the object or **Capture Background** again with the zone empty |
| Lights don't follow feet; they drift toward one side | calibration missing, old or turned off | **Use Calibration** on; redo **Auto Calibrate** (5.2) |
| Visitors appear while someone types | keyboard visitors (q w e r) are on | turn off **Keyboard Visitors** on the Inputs page |
| One person shows as two | two parts of the body detected separately | raise **Merge Distance** on the tracking component |
| Simulated people walk around during the show | Dummy Run left on | **Dummy Run** off |

### 7.5 After a crash or power cut

1. Restart the computer, open `polishing.toe`.
2. Open the projector windows again (they don't open by themselves).
3. Check the Inputs page (Section 6, *Before opening*).
4. Calibration is not lost: it is saved in `config/` and in the file.

---

## 8. Files and settings

| File | What it holds | Room-specific? |
|---|---|---|
| `polishing.toe` | the whole project, including projector windows, corner pins, the look and all settings | partly (corner pins, display numbers) |
| `config/venue_poc.json` | canvas and zone size, keystone positions | yes |
| `config/depth_background.npy` | the empty-room depth background | yes, redo per room |
| `config/tracking_calibration.json` | the camera-to-floor mapping | yes, redo per room |
| `firmware/keystone_esp32/` | the keystone board program; the touch thresholds are at the top (`TOUCH_ON`, `TOUCH_OFF`, `MAX_HOLD_MS`) | no |
| `docs/decisions.md` | why everything is the way it is | no |

- **Backups:** TouchDesigner may also save numbered copies (`polishing.1.toe`, `polishing.2.toe`, …). These are earlier versions; the one to open is always `polishing.toe`.
- **Before changing a venue:** copy the `config/` folder, so the previous room can be restored.
- **Changing the firmware** (for example the touch thresholds) needs the Arduino IDE; the steps are in `firmware/keystone_esp32/README.md`.

---

## 9. Known limits of the proof of concept

- **Four keystones per network** and **three stones in the interaction zone**. More stones need a software change.
- **Lights for four visitors at a time** in the interaction zone.
- **Two USB serial ports** for keystone boards. With more boards, use OSC over a network.
- **One main canvas and one interaction zone** per project file.
- **One depth camera.** A full 7 m zone likely needs about two overhead cameras.
- **USB-C cables** work up to about 4 m. Longer distances need the planned **closed network** (Ethernet, up to 100 m, with Power over Ethernet).
- Images are at most **1280 px wide** in the development licence.
- Hall 4, the corridor and Hall 5 each need their **own computer**; how they stay in sync is still open.

---

## 10. Words used in this manual

| Word | Meaning |
|---|---|
| **Keystone** | a stone visitors touch; it has a touch board inside |
| **Main canvas** | the projected floor area with the keystones |
| **Interaction zone** | the projected floor area in front of the canvas, where visitors are tracked |
| **Bake** | growing a new network (about four seconds) |
| **Seed** | the number that decides which network is grown; the same seed gives the same network |
| **Baseline** | a touch board's measurement of its untouched stone |
| **Corner pin** | stretching the image's four corners to fit the floor |
| **Join Seam** | leaving the shared edge between canvas and zone unfaded |
| **Dummy Run** | simulated visitors and touches, for testing without people |
| **Control panel** | `/project1/controls`: every setting in one place (select it, press **P**) |
| **OSC** | the network messages the keystone boards send (`/keystone/K1/touch 1`) |
