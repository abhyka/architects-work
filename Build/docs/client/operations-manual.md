# Organic Connections: operations manual

*For ARCHITECT@WORK and future technicians. Draft, 14 December 2026, at the end of the proof-of-concept phase. Items marked **[to confirm]** are not decided yet. The 3D mockups come from the venue model of Kortrijk Xpo (Hall 4, the corridor and Hall 5), with the live network projected in it; materials, lighting and stone positions in the model are provisional.*

**Companion documents:** the [Keystone blueprint](keystone-blueprint.md) (the touch electronics inside each stone) and the [Project Doc](project-doc.md).

---

## Contents

1. [Intro](#1-intro)
2. [Context](#2-context)
3. [Installation](#3-installation)
   - 3.1 [Hall 4](#31-hall-4): zones, stones, tech, scaling
   - 3.2 [Corridor](#32-corridor)
   - 3.3 [Hall 5](#33-hall-5)
   - 3.4 [Final visual](#34-final-visual)
4. [Setup, calibration, troubleshooting](#4-setup-calibration-troubleshooting)
5. [Words used in this manual](#5-words-used-in-this-manual)

---

## 1. Intro

**Organic Connections** is an interactive floor installation about *connection*: between people, between materials, between the visitor and the space.

A calm network, inspired by mycelium (the underground fungal network that connects trees), is projected from above onto the floor. It hangs in the dark between a set of standing stones, the **keystones**. When a visitor touches a stone, its threads light up and reach toward the other stones. When two people hold two stones at the same time, the stones connect. Visitors walking toward the installation are met by a soft light at their feet. When everyone leaves, the network settles back to rest.

This manual describes the whole installation: what it is, where everything goes and why (Sections 2–3), and how to set it up, calibrate it, run it through a fair day and fix it when something goes wrong (Section 4).

> **Status.** This describes the proof of concept (December 2026). Parts marked *(PoC)* are how the test setup works today and may change in the show build: for example, the keystones connect over USB now, and over a closed network later (Section 3.1.4).

---

## 2. Context

### 2.1 The whole installation

![Site plan from the venue model: Hall 4 on the left with the installation, the corridor (the Transit) with the LED branches, Hall 5 on the right with the projection screen](img/mockups/site_plan.jpg)

The installation runs through three spaces of Kortrijk Xpo, and visitors meet it in this order:

| Area | What | Computer |
|---|---|---|
| **Hall 4** | the main installation: main canvas with the keystones, interaction zone, hanging stones | its own |
| **Corridor** | LED lights in the shape of branches, starting in front of the main entrance and pulsing toward each hall | its own |
| **Hall 5** | the network projected on a raised canvas | its own |

The three areas are about **90 m apart** in a straight line (cable runs will be longer). How they react to each other, for example a touch in Hall 4 pulsing down the corridor into Hall 5, is still open **[to confirm: how the areas are linked]**.

![Hall 4: the installation seen from the interaction zone](img/mockups/hall4_overview.jpg)

![The corridor: LED branches carry a signal from the entrance toward each hall](img/mockups/corridor_to_hall5.jpg)

![Hall 5: the network on the raised canvas](img/mockups/hall5_screen.jpg)

### 2.2 Brief

| | |
|---|---|
| **Event** | ARCHITECT@WORK Kortrijk, Kortrijk Xpo |
| **Dates** | 29–30 April 2027 |
| **Location** | Hall 4 (main installation), the corridor (LED branches), Hall 5 (projection on a raised canvas) |
| **Made by** | Halim (technology, interaction, visuals) and Irina (materials, physical stones), DEVINE bachelor thesis |
| **Client contact** | Isabeau |
| **Current stage** | proof of concept working (December 2026); stones, venue hardware and cabling still to be made and decided |

**The question behind it.** ARCHITECT@WORK is a fair about materials and connection between the people who make buildings. The installation turns that into something you can feel: a living network that only grows when people touch it, and that connects most strongly when several people act together.

**The intended feeling is calm.** Even at its most active, the installation stays slow and quiet, with enough movement to read as alive. Visual language: **white threads on a black floor**, with a soft colour per stone when it is touched.

**Not one fixed size.** ARCHITECT@WORK runs in more than 30 countries, each with a different hall and budget. So the installation is a **minimum area that works on its own, plus rules for extending it** (Section 3.1.5). Any size and shape that keeps the rules gives visitors the same experience.

---

## 3. Installation

### 3.1 Hall 4

![Hall 4 from the visitors' side: interaction zone in front, main canvas with the keystones behind it, the hanging stones above](img/mockups/hall4_zone_edge.jpg)

![Hall 4 seen from the side of the interaction zone](img/mockups/hall4_zone_side.jpg)

![Behind the main canvas, looking toward the corridor](img/mockups/hall4_behind.jpg)

#### 3.1.1 Three zones

![Top view of Hall 4 in the venue model: the installation sits between the stands, the corridor starts on the right](img/mockups/hall4_plan.jpg)

| Zone | What it is | What is in it |
|---|---|---|
| **Awareness zone** | the space around the installation, where visitors first notice it | nothing of its own: the projection and the hanging stones draw people in |
| **Interaction zone** | the floor directly in front of the main canvas, sharing one long edge with it | projection from above; visitors are tracked from above, and a light follows their feet |
| **Main canvas** | the floor with the keystones | projection from above; the keystones, which visitors touch |

The network runs across the shared edge between the interaction zone and the main canvas, so the two projections must meet exactly there (Section 4.3.1, *Join Seam*).

The **hanging stones** (hung from the ceiling, about 5 m up) are **decoration only**: they attract attention from a distance and are not connected to the system.

![The hanging stones above the main canvas](img/mockups/hall4_hanging.jpg)

#### 3.1.2 Stones

![The keystones on the main canvas, with the network growing from them](img/mockups/hall4_stones.jpg)

**Materials.** The material and finish are being developed by Irina; the candidates under test are **ISOMO foam** and **3D print**. Whatever the outer material, the touch area needs a conductive **electrode** just under the surface (see the [Keystone blueprint](keystone-blueprint.md), Section 8) **[to confirm: material, finish, weight, how the electrode is built in]**.

**Placement.**
- At least **four keystones per zone** (enough stones for the network to connect between them).
- At least **160 cm between stones, edge to edge** (200 cm centre to centre).
- At least **30 cm** from the edge of the projected canvas, so the network has room to grow around every stone.
- Positions are free within these rules. The software grows the network around wherever the stones really stand (Section 4.3.4). The positions in the mockups are provisional **[to confirm: final positions in the placement blueprint]**.

**Accessibility.**
- **Wheelchair access:** 160 cm between stones leaves a 150 cm turning circle.
- **Height:** 80–100 cm, so the top can be reached standing up and from a wheelchair.
- **Clear paths:** a 30 cm interaction area around each stone, so someone touching a stone doesn't block others.
- **Cables** to the stones cross the floor **[to confirm: cable ducts or ramps, routing under the floor covering]**.
- **Low light:** the area is dim; edges and steps must stay visible **[to confirm: guidance lighting that doesn't reach the projection]**.

**Dimensions and shape.**

| | |
|---|---|
| Diameter | Ø 40 cm at the base |
| Height | 80–100 cm |
| Shape | an organic, egg-like form with a relief on the outside and a touch area on top (as in the mockups) **[to confirm: final shape by Irina]** |
| Touch area | the top of the stone |
| Inside | the touch board, Ethernet module and PoE splitter (Section 3.1.4), reachable for service |

**Interaction.**

| What a visitor does | What happens |
|---|---|
| Touches one stone | its threads light up and swell, a soft ripple runs through the network, and its threads grow halfway toward every other stone; they draw back when the hand is lifted |
| Holds two (or more) stones at the same time, with someone else | the threads between those stones grow from both sides until they meet, then light up and pulse between them |
| Stands next to a stone without touching it | nothing: the stone ignores people who only stand or lean close (Section 4.3.3) |
| Lets go | the network releases slowly and returns to rest |

#### 3.1.3 Tech: tracking and projection

| | Per zone | Notes |
|---|---|---|
| **Projector** | at least 1 above each zone, from the rig at about **5 m**, looking straight down | for a 7 m wide image from 5 m the lens needs a **throw ratio of about 0.7** (distance ÷ image width). A second projector from another angle fills in the shadows of visitors and stones **[to confirm: model, brightness, lens]** |
| **Tracking camera** | above the interaction zone | an overhead depth (IR) camera sees people as anything standing above the floor; a 7 m zone likely needs **about two cameras** from 5 m *(PoC: one Kinect)* **[to confirm: model and count]** |
| **Computer** | one for Hall 4 | with a dedicated graphics card, running TouchDesigner **[to confirm: model]** |

**How the image is made.** One computer renders the main canvas and the interaction zone as one network and sends it to the projector(s). The projected image is aligned with the floor once per venue (Section 4.3.1), and the camera is calibrated to the same floor (Section 4.3.2), so the light under a visitor's feet lands where they actually stand.

**From the venue:**

| Need | Detail |
|---|---|
| **Rigging** | a rig at about **5 m** for projectors and cameras; ceiling points for the hanging stones **[to confirm: rig type, load per point, who rigs]** |
| **Light** | the projection is white on black, so the area must be **dim**: daylight or hall lighting on the floor washes out the image **[to confirm: lighting in Hall 4 and Hall 5]** |
| **Floor** | a flat, matte surface takes the projection best **[to confirm: floor surface, or a projection floor laid on top]** |
| **Power** | for projectors, computers, the network switch and the LED corridor **[to confirm: circuits and load]** |
| **Network** | **none from the venue.** The installation runs on its own closed network; it must not connect to the venue or guest networks |

#### 3.1.4 Tech: ESP32 blueprint (keystones)

Every keystone has its own small computer board, an **ESP32-S3**, inside. It measures the touch area many times a second, decides whether a hand is on it, and sends a short message ("K1 touched", "K1 released") to the computer. Stones are independent: one failing never affects the others.

![Keystone schematic: the ESP32-S3 board, the touch electrode on GPIO 4, the W5500 Ethernet module and the PoE splitter](img/keystone-schematic.svg)

| | Tested in the PoC | Proposed for the show |
|---|---|---|
| Board | ESP32-S3 DevKitC-1 | the same board |
| Touch | the board's own touch sensor, one wire to the electrode | the same |
| Connection | USB cable, up to about 4 m | **Ethernet** (W5500 module), up to 100 m per cable, on the installation's own network |
| Power | from the USB cable | **Power over Ethernet**: one cable per stone carries data and power |

The full parts list, wiring, network settings, touch tuning, mounting and test procedure are in the **[Keystone blueprint](keystone-blueprint.md)**.

#### 3.1.5 Scaling

**The minimum zone**

| | Size | Contents |
|---|---|---|
| **Main canvas (one zone)** | **7 m wide × 4 m deep** | at least 4 keystones; at least 1 projector above |
| **Interaction zone** | 7 m wide × about 4 m deep, in front of the main canvas and sharing one long edge with it | at least 1 projector above; overhead tracking |
| **Together** | about **7 × 8 m** of floor | plus the awareness zone around it **[to confirm: how much free space around it]** |

The zone size comes from one projector image: from a rig at 5 m, a lens with a throw ratio of 0.7 projects an image 7 m wide; at 16:9 that is 4 m deep **[to confirm: the exact depth with the chosen projector and lens]**. *(PoC: the test setup is a scale model of 4 × 2.5 m; the software takes any size from its venue settings.)*

**Rules**

| Rule | Value | Why |
|---|---|---|
| Keystone size | Ø 40 cm, 80–100 cm high | reachable standing up and from a wheelchair |
| Interaction area around each keystone | 30 cm on every side | someone touching a stone doesn't block others |
| Space between keystones | at least **160 cm edge to edge** | a wheelchair needs about 150 cm to turn |
| Keystones per zone | at least **4** | enough stones for the network to connect between them |
| Projectors per zone | at least **1**; more if the budget allows | a second projector from another angle fills in shadows |
| Projection | from above, from the 5 m rig | the image lands on the floor around the stones |
| Interaction zone | in front of the canvas, the same width | every part of the canvas has an interaction zone in front of it |

**Extending the installation**
- **Add zones** to the main canvas, each with its own projector(s) and at least four keystones.
- **When the main canvas grows wider, the interaction zone grows with it.**
- **More budget buys more of the same experience**: more zones, more projectors per zone (fewer shadows), better materials. It does not change what visitors experience.

---

### 3.2 Corridor

![The corridor seen from Hall 4: the LED branches run along the walls toward the main entrance](img/mockups/corridor_from_hall4.jpg)

![At the main entrance: the branches start here and carry a signal toward each hall](img/mockups/corridor_to_hall5.jpg)

The corridor (the Transit, 4 m clear height) connects the two halls past the main entrance. **LED lights in the shape of branches** run along it. They start **in the middle, in front of the main entrance**, and grow toward Hall 4 and toward Hall 5, about 17 m each way.

**What visitors see:** the branches glow softly all the time. Every few seconds a signal of light leaves the entrance and runs out along both branches toward each hall, inviting visitors to follow it *(mockup: one wave every 6 s)*. Later, a touch in Hall 4 could send its own signal down the corridor **[to confirm: how the areas are linked]**.

| | |
|---|---|
| **LEDs** | addressable LED strip (WS2815, 12 V) mounted as branches **[to confirm: length, type, mounting]** |
| **Driver** | an Art-Net node, driven by the corridor computer from a one-pixel-high image **[to confirm: controller]** |
| **Computer** | its own, or shared with Hall 4 if the cable run allows **[to confirm]** |

---

### 3.3 Hall 5

![Hall 5: the network on the raised canvas, framed by plants](img/mockups/hall5_screen.jpg)

#### Projection

Hall 5 shows the network **on a raised canvas** (a vertical screen), so visitors see it from across the hall. It shows the same calm network as the main canvas in Hall 4: the middle band of the main canvas, sized to the screen.

| | |
|---|---|
| **Surface** | a raised canvas **[to confirm: size, front or rear projection, material]** |
| **Projector** | one, in front of or behind the canvas **[to confirm: model, position]** |
| **Computer** | its own |
| **Interaction** | none of its own in the current plan; it can follow what happens in Hall 4 once the halls are linked **[to confirm]** |

---

### 3.4 Final visual

![From above: the main canvas (top, with the four keystones) and the interaction zone (bottom), as the projector draws them](img/mockups/visual_top.jpg)

The network is white threads on a black floor. It **hangs**: the threads bundle into bands between the stones and droop like mycelium, with fine side branches reaching out to the edges of the canvas. Each stone has its own soft colour that shows when it is touched.

#### Idle

![Idle: nobody there; the network breathes in the dark](img/mockups/visual_idle.jpg)

Nobody there. The network breathes: soft lights drift slowly through it, reveal parts of it, and let them fall back into the dark. Strands slowly grow out from the stones and draw back again, so the network never looks the same twice but never goes blank or turns into noise.

#### Interacted

![One stone touched: its threads light up and a ripple runs through the network](img/mockups/visual_touch_one.jpg)

![Two stones held at the same time: the threads between them connect and light up](img/mockups/visual_touch_two.jpg)

- **One stone touched:** the stone's threads swell with light in its colour, a ripple runs outward through the network, and its threads grow halfway toward the other stones.
- **Two or more stones held together:** the threads between them grow from both stones until they meet, then light up and pulse between the stones.
- **Released:** everything slowly returns to idle.

#### Tracking area

![Visitors in the interaction zone: a soft light follows each person's feet and the threads around them light up](img/mockups/visual_tracking.jpg)

In the interaction zone, the network continues from the main canvas across the shared edge, with three smaller stones of its own. A **soft, breathing light follows each visitor's feet**, and the threads around them light up, drawing them toward the keystones. When they leave, the light fades.

---

## 4. Setup, calibration, troubleshooting

This part starts once the stones, projectors and camera are in place.

### 4.1 What you need

**Software**
- **TouchDesigner 2025** (the project was built on version 2025.33230).
- The project folder, with the working file **`polishing.toe`**. Keep the folder together: the file reads its settings, networks and calibration from the folders next to it.

**Hardware per main canvas + interaction zone**
- A computer (the PoC runs on Macs) with a dedicated graphics card.
- **Projectors**: at least one above the main canvas and one above the interaction zone, from the 5 m rig (Section 3.1.3).
- **A depth camera** above the interaction zone *(PoC: a Kinect)*.
- **Keystones**: at least four per zone, each with its own touch board (ESP32-S3) inside *(PoC: connected by USB-C cable)*.
- A **USB hub** for the keystone boards, if they connect over USB; a **PoE network switch** once they connect over Ethernet.

### 4.2 Setting up a room, step by step

Do these in order, once per room. Each step is explained in more detail in Section 4.3.

1. **Open the project.** Open `polishing.toe` in TouchDesigner. Select `/project1/controls` and press **P** to open the **control panel**. Everything in this manual is on that panel unless it says otherwise.
2. **Projectors.** Connect the projector and open the projector window (Projectors page). Line up the image on the floor using the alignment grid (4.3.1).
3. **Depth camera.** With the interaction zone empty, capture the background. Then run **Auto Calibrate** by standing on each corner marker in turn (4.3.2).
4. **Keystones.** Plug in the boards, switch on their input and touch each stone once (4.3.3).
5. **Stone positions.** Open **Place Keystones** and drag each stone to where it really stands. A new network grows around the stones in about four seconds (4.3.4).
6. **Test.** Run **Dummy Run** for a few minutes without visitors, then switch it off and test with real people (4.4).
7. **Save.** Press **Cmd+S** (Mac) or **Ctrl+S** (Windows). The calibration and window settings are stored in the file and in the `config/` folder.

### 4.3 Calibration

Calibration makes four things agree: the **projected image**, the **floor**, the **camera** and the **stones**. Each result is saved, so it is done once per room, not at every start.

**When to redo it:**

| What changed | Redo |
|---|---|
| A new room or venue | everything (4.3.1–4.3.4) |
| A projector was moved or bumped | 4.3.1, then check 4.3.2 |
| The depth camera was moved, or furniture in the zone changed | 4.3.2 |
| A stone was moved | 4.3.4 |
| A touch board was replaced, or a stone's surface changed | 4.3.3 (the board recalibrates itself when powered on) |

#### 4.3.1 Projectors

**Page: Projectors**

There is one projector window. It hangs straight above the model and shows the main canvas and the interaction zone **as one image** (**Show: Canvas + zone**). Show can also be set to Canvas only or Zone only.

1. **Display:** leave it at **-1**: the window opens on the first screen that isn't the computer's own. If it lands on the wrong screen, set the number by hand. To list the screens, open the Textport (*Dialogs → Textport*) and type: `[(m.index, m.displayName) for m in monitors]`
2. **Projector Resolution:** the projector's own pixels (default 1280 × 800). The image is fitted into it, with black around.
3. **Open on Display** opens a borderless, full-screen window on the projector, with no cursor. **Esc** (with that window focused) or **Close** closes it.
4. Turn on the **Alignment Grid**: a frame, a half-size square, a centre cross and the **seam** (the line where the canvas meets the zone) are drawn on the image.
5. **Rotate 90** (on by default) turns the image so the long side (canvas + zone) runs across the projector. **Flip X / Flip Y** if the image comes out mirrored.
6. Move or zoom the projector until the grid's frame sits on the edges of the floor area. If the projector can't hang exactly straight, turn on **Corner Pin** and move the four corners (0–1) until the frame fits.
7. **Brightness** dims or brightens the whole image. Turn the grid off and save.

Other settings on this page:
- **Edge Fade (main canvas)** and **Zone Vignette**: how softly the images fade out at their outer edges.
- **Join Seam** (on by default): no fade on the shared edge, so the network runs unbroken from the zone into the canvas.

#### 4.3.2 Depth camera (where people are)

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

#### 4.3.3 Keystones (what counts as a touch)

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

**Connecting over the network (OSC):** turn on **OSC (ESP32)**. TouchDesigner listens on port **7000**. The first time, the operating system asks whether TouchDesigner may accept incoming connections: choose **Allow**. Network settings for the boards are in the [Keystone blueprint](keystone-blueprint.md), Section 6.

#### 4.3.4 Stone positions (where the network grows)

**Page: Main canvas v10 → Place Keystones (opens editor).**

![Keystone editor: drag a stone, release, and a new network grows around it](../report/img/25_keystone_editor.jpg)

1. A to-scale top view of the main canvas opens. The top is the back of the canvas and the bottom is the side facing the interaction zone and the visitors.
2. **Drag each stone** to where it really stands. Measure from a corner of the projected canvas, or use the alignment grid as a reference. Stones stay at least 0.3 m inside the edge and 0.6 m apart.
3. **On release** the positions are saved to `config/venue_poc.json` and a new network is baked around them. TouchDesigner pauses for about **four seconds** while it does this; that is normal.

### 4.4 Running a fair day

**Before opening**
1. Switch on the projectors, the computer and the keystone boards (hands off the stones while the boards start).
2. Open `polishing.toe`, open the projector windows (Projectors → **Open on Display**).
3. On the **Inputs** page check: **Dummy Run off**, Source **depth**, **Serial (USB)** or **OSC** on.
4. Walk through the zone and touch every stone once.
5. Turn **Keyboard Visitors** and **Keyboard (touch)** off if anyone might type on the show computer (4.5.1).

**During the day**
- Nothing needs to be done. The network returns to idle by itself when the area is empty.
- **Reset state** (Main canvas v10 page) clears all lights, touches and ripples without changing the network.
- **Bake** grows a completely new network (about four seconds, the image pauses). Do this only when there are no visitors.

**After closing**
- Close the projector windows and TouchDesigner. Save only if something was changed on purpose.

### 4.5 Troubleshooting

#### 4.5.1 Tools for finding a problem

| Tool | Where | What it tells you |
|---|---|---|
| **Projector image** | `/project1/output/null_out_joined` (view the node in TouchDesigner) | the canvas and the zone as one image, exactly what the projector gets |
| **Dummy Run** | Inputs page | simulated visitors walk in, touch stones and leave, in a loop. If the projection reacts, the visuals and logic work, and any problem is in the real inputs. **Dummy: Visitors Only** simulates people but leaves touch to the real stones |
| **Test touch K1–K4** | Main canvas v10 page | touches a stone without the hardware |
| **Keyboard** | while TouchDesigner is focused | **1 2 3 4** (hold) touch K1–K4; **q w e r** add or remove a visitor at one of four spots in front of the canvas |
| **Touch output** | `/project1/touch/null_out_touch` | `touched` per stone, as the system sees it |
| **People output** | `/project1/tracking/null_out_people` | every tracked person with position in metres |
| **Errors** | red or yellow marks on nodes; *Dialogs → Textport* | operator errors (red), warnings (yellow), Python messages |
| **Frame rate** | TouchDesigner's top bar (FPS) | should stay at 60. Lower means the computer is overloaded |
| **Fake keystone message** | Terminal: `python3 code/tools/osc_send.py /keystone/K1/touch 1` | tests the OSC input without a board |
| **Board monitor** | Arduino IDE → Serial Monitor, 115200 baud | what the board itself measures (`K1 +0.31*` = 31 % above baseline, `*` = touched). Close TouchDesigner's serial input first: only one program can use a port |

**First question for any problem: does Dummy Run work?**
- **Yes:** the software works; the problem is a real input (camera or keystones).
- **No:** the problem is in the projection or the software (4.5.3).

#### 4.5.2 Keystones

| Symptom | Likely cause | Fix |
|---|---|---|
| A stone doesn't react at all | board not connected, or wrong port | check the cable (some USB-C cables only charge); check the port with `ls /dev/cu.usbmodem*`. Port names can change after replugging: re-enter them on the Inputs page |
| No stone reacts | input off | **Serial (USB)** or **OSC** on (Inputs page); **Touch Input (op.Touch)** on (Main canvas v10 page) |
| Serial input stopped after using the Arduino IDE | the port is held by the Serial Monitor | close the Serial Monitor, then turn **Serial (USB)** off and on |
| OSC: nothing arrives | different network, wrong address in the firmware, firewall | computer and boards on the same network; the board's `TD_HOST` must be the computer's IP; allow TouchDesigner in the firewall |
| A stone stays "touched" with no one on it | metal under the touch pad, a bag leaning on it, a wet surface, or it started while being touched | remove the cause and press **BOOT** on the board (hands off); otherwise it releases by itself after 8–60 s |
| A stone triggers by itself | pad wire too long or loose, sensitivity too high for the material | shorten and fix the wire; raise `TOUCH_ON` / `TOUCH_OFF` in the firmware (4.6) |
| A touch flickers on and off | crumpled or uneven pad | a rigid, flat pad, away from metal |
| A touch is hard to trigger | material too thick or not conductive enough | lower `TOUCH_ON` / `TOUCH_OFF` in the firmware |

#### 4.5.3 Projection

| Symptom | Likely cause | Fix |
|---|---|---|
| Projector shows nothing / the computer's desktop | window not open, or on the wrong screen | **Open on Display**; set **Display** by hand (4.3.1) |
| Window opens on the laptop screen | no external screen found when it opened | connect the projector first, then **Close** and **Open on Display** again |
| Main canvas black | Loop Source not on v10, or brightness 0 | Main canvas v10 → **Loop Source: v10**, **Loop Brightness** above 0 |
| Interaction zone black | zone render off | Interaction zone → **Zone Render** on |
| Image mirrored or upside down | projector mounting | **Flip X / Flip Y** or **Rotate 90** (Projectors page), or the projector's own ceiling / rear mode |
| Threads don't line up where canvas and zone meet | **Join Seam** off | turn **Join Seam** on (Projectors page) |
| Image looks soft or blocky | development licence: images are at most 1280 px wide *(PoC)* | expected in the PoC; the show build renders at the projector's own resolution |
| Image stutters, FPS below 60 | computer overloaded | close other programs; lower **Connections** or **Hyphae** and **Bake** (fewer threads) |
| The network looks different after a restart or Bake | a new network was grown | set **Seed** back to the previous number and **Bake** |
| Image pauses for a few seconds | a Bake is running (also after moving a stone in the editor) | normal; wait about four seconds |

#### 4.5.4 Tracking (visitors)

| Symptom | Likely cause | Fix |
|---|---|---|
| Nobody is detected | Source not *depth*, camera not connected, people outside the depth range | Inputs → Source **depth**; check the cable; **Depth Min / Max** on the tracking component |
| A visitor light where nobody stands ("ghost") | a calibration marker still on, a new object in the zone, or the background was captured with people in it | **Show Corner: off**; remove the object or **Capture Background** again with the zone empty |
| Lights don't follow feet; they drift toward one side | calibration missing, old or turned off | **Use Calibration** on; redo **Auto Calibrate** (4.3.2) |
| Visitors appear while someone types | keyboard visitors (q w e r) are on | turn off **Keyboard Visitors** on the Inputs page |
| One person shows as two | two parts of the body detected separately | raise **Merge Distance** on the tracking component |
| Simulated people walk around during the show | Dummy Run left on | **Dummy Run** off |

#### 4.5.5 After a crash or power cut

1. Restart the computer, open `polishing.toe`.
2. Open the projector windows again (they don't open by themselves).
3. Check the Inputs page (4.4, *Before opening*).
4. Calibration is not lost: it is saved in `config/` and in the file.

### 4.6 Files and settings

| File | What it holds | Room-specific? |
|---|---|---|
| `polishing.toe` | the whole project, including projector windows, the look and all settings | partly (display numbers) |
| `config/venue_poc.json` | canvas and zone size, keystone positions | yes |
| `config/depth_background.npy` | the empty-room depth background | yes, redo per room |
| `config/tracking_calibration.json` | the camera-to-floor mapping | yes, redo per room |
| `firmware/keystone_esp32/` | the keystone board program; the touch thresholds are at the top (`TOUCH_ON`, `TOUCH_OFF`, `MAX_HOLD_MS`) | no |
| `docs/decisions.md` | why everything is the way it is | no |

- **Backups:** TouchDesigner may also save numbered copies (`polishing.1.toe`, `polishing.2.toe`, …). These are earlier versions; the one to open is always `polishing.toe`.
- **Before changing a venue:** copy the `config/` folder, so the previous room can be restored.
- **Changing the firmware** (for example the touch thresholds) needs the Arduino IDE; the steps are in `firmware/keystone_esp32/README.md`.

### 4.7 Known limits of the proof of concept

- **Four keystones per network** and **three stones in the interaction zone**. More stones need a software change.
- **Lights for four visitors at a time** in the interaction zone.
- **Two USB serial ports** for keystone boards. With more boards, use OSC over a network.
- **One main canvas and one interaction zone** per project file.
- **One depth camera.** A full 7 m zone likely needs about two overhead cameras.
- **USB-C cables** work up to about 4 m. Longer distances need the planned **closed network** (Ethernet, up to 100 m, with Power over Ethernet).
- Images are at most **1280 px wide** in the development licence.
- Hall 4, the corridor and Hall 5 each need their **own computer**; how they stay in sync is still open.

---

## 5. Words used in this manual

| Word | Meaning |
|---|---|
| **Keystone** | a standing stone that visitors touch; it has a touch board inside |
| **Hanging stone** | a decorative stone hung from the ceiling; not connected to the system |
| **Main canvas** | the projected floor area with the keystones |
| **Interaction zone** | the projected floor area in front of the canvas, where visitors are tracked |
| **Awareness zone** | the space around the installation where visitors first see it |
| **Zone** | one projector image on the floor, 7 m wide |
| **Throw ratio** | projector distance ÷ image width; 0.7 gives a 7 m image from 5 m |
| **Bake** | growing a new network (about four seconds) |
| **Seed** | the number that decides which network is grown; the same seed gives the same network |
| **Baseline** | a touch board's measurement of its untouched stone |
| **Corner pin** | stretching the image's four corners to fit the floor |
| **Join Seam** | leaving the shared edge between canvas and zone unfaded |
| **Dummy Run** | simulated visitors and touches, for testing without people |
| **Control panel** | `/project1/controls`: every setting in one place (select it, press **P**) |
| **OSC** | the network messages the keystone boards send (`/keystone/K1/touch 1`) |
| **Closed network** | a network only for the installation, separate from the venue's |
| **Power over Ethernet (PoE)** | power and data over one network cable |
