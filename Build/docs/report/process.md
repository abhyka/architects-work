# Organic Connections: how we made it

*How we made the technology and the design of the projected network: a chapter for the final report, shared with ARCHITECT@WORK. Halim, DEVINE bachelor thesis (with Irina, who works on the materials and the physical stones), for ARCHITECT@WORK Kortrijk 2027. Written 9 December 2026 at the end of the proof-of-concept phase, updated 15 December 2026. "We" in this chapter is Halim working with an AI coding assistant (Section 6). Images are in `img/`, numbered in the order they appear.*

---

## 1. In short

Organic Connections is a living network projected onto the floor of Kortrijk Xpo. It looks like mycelium hanging in the dark between a set of standing stones. When a visitor touches a stone (a **keystone**), its threads light up and a soft ripple runs out around it, while the other stones softly invite a second person. When two people hold two stones at the same time, the threads between them grow toward each other, meet, turn blue and carry light. Walking through the interaction zone in front of the canvas brings a light that follows your feet. When everyone leaves, the network slowly settles back to rest.

It took us about five weeks, from the first TouchDesigner sketches on 2 November to a working proof of concept on 9 December. In that time we built and rejected **ten visual directions** before arriving at the final one, *v10 · hanging mycelium*. In the same period we built the full interaction loop, with real touch stones, a depth camera and projection. In the week after, we made the connections clearer after client feedback, prepared the jury setup, and placed the installation in a 3D model of the venue to show the client what it will look like. This chapter tells that story: what we tried, what each attempt taught us, why we chose what we chose, and how the final system works.

---

## 2. The brief

ARCHITECT@WORK is a trade fair for architects and interior designers. Our client, Isabeau, asked for an installation for Hall 4 and Hall 5 (29–30 April 2027) that shows *connection*: between people, between materials, between the visitor and the space.

We chose a **branching network** as the central image, inspired by mycelium: the underground fungal network that connects trees and shares resources between them. A network that grows, splits, turns and connects is a direct picture of the theme, and it gives the visitor a clear role: your presence and your touch make it grow.

### 2.1 From three budget tiers to a minimum area with rules

We started with **three budget versions**, each a fixed design:

| Version | Hall 4 | Inputs |
|---|---|---|
| Barebones | a vertical canvas, up to 7 × 3 m | touch on the canvas |
| Baseline | a 7 × 7 m floor canvas with keystones and hanging stones, a 3 × 7 m tracked area, an LED corridor | overhead tracking + keystone touch |
| Best case | the same experience as Baseline, with better materials and hardware | same |

Because we didn't know which version would be funded, we made one rule early: **the core of the artwork must not care which version it runs in.** Inputs (touch, tracking) and outputs (projectors, LEDs) are swappable modules around one shared core.

**Why we changed it (28 November).** When the client gave us the real dimensions of the area in Hall 4, three fixed tiers stopped making sense:
- **Three sizes don't fit every floor.** ARCHITECT@WORK runs the same fair in more than 30 countries, each with a different hall, floor and budget. A tier designed for Kortrijk's floor would have to be redesigned for every other venue.
- **The real question is how small it can be and still work,** not which of three packages to buy. Below a certain size the stones are too close to use, people in wheelchairs can't pass, and the network has no room to connect anything.
- **A budget should buy more of the same experience, not a different one.** In the tiers, Barebones was a different installation (a wall instead of a floor). We wanted every budget to give visitors the same artwork.

**The new system: a minimum area that grows by rules.** We designed the smallest area in which the installation works, plus a set of rules. The client can extend that area to any size and shape, for any budget and any venue, as long as the rules are kept.

![Drawing 03 (concept, being redrawn): the main canvas is built from zones, each one projector image; the installation starts with one zone and grows](img/brief_a_zones_top_view.jpg)

**The three zones** stay as before:
- the **awareness zone**, the space around the installation where visitors first see it. It has nothing in it of its own: the hanging stones (decorative, hung 5 m up) and the projection have to catch people's attention from that distance;
- the **interaction zone** in front of the canvas, a projected floor with overhead (IR / depth) tracking, where the network responds to people's feet;
- the **main canvas**, the projected floor with the keystones, where touch grows the network.

**The rules for the minimum area:**

| Rule | Value | Why |
|---|---|---|
| Stone size | Ø 40 cm at the base | |
| Stone height | 80–100 cm | reachable standing up or sitting in a wheelchair |
| Interaction area around each stone | 30 cm on every side | someone touching a stone doesn't block the way for others |
| Space between stones | at least 160 cm edge to edge (30 + 100 + 30 cm), 200 cm centre to centre | a wheelchair needs about 150 cm to turn, so 160 cm leaves room to manoeuvre between stones |
| Keystones per zone | at least 4 | enough stones for the network to connect between them |
| One zone of the main canvas | 7 m wide, about 4.4 m deep (16:10): one projector image from a 5 m rig with a throw ratio of about 0.7 (throw ratio = distance ÷ image width: 5 m ÷ 7 m ≈ 0.71) | the smallest projected floor that holds at least four stones with their spacing |
| Projectors per zone | at least one; more if the budget allows | a second projector from another angle fills in the shadows that visitors and stones cast |
| Extending | add zones (each with at least one projector); when the main canvas is extended along the interaction zone, the interaction zone is extended with it | every part of the canvas keeps an interaction zone in front of it |
| Interaction zone | the same projection specification as a canvas zone, plus overhead IR tracking | |

![Drawing 05 (concept, being redrawn): the keystone, its touch area, its interaction area and the spacing between stones](img/brief_b_keystone_detail.jpg)

The software was already built for this: the venue is a file (canvas size, keystone positions and sizes), the network is generated for whatever floor and stones it is given, and the keystone editor (Section 4.8) places the stones where they really stand. Changing the budget system didn't change the core; it made the "one core" rule the product.

**The goal of this phase** was a *proof of concept*, not the show build. It had to:

1. run the full experience loop (idle → approaching → interacting → network → leaving) with simulated input;
2. accept real input: at least one touch stone and the tracking camera;
3. output a projector-ready image;
4. be easy to demo and record.

For the proof of concept we scaled the venue down to what we could set up in a room: a **4 × 2.5 m main canvas** projected from above (16:10, the projector's own aspect ratio), four keystones standing on it, and a **4 × 3 m interaction zone** in front of it with its own projector and a Kinect depth camera. In our test room the zone's projector had to stand at an angle; in the real installation both are projected from overhead (Section 7.1).

---

## 3. The experience we designed

The installation runs through five **states**:

| State | What happens |
|---|---|
| **Idle** | Nobody there. The network breathes: a few soft lights drift slowly through it and reveal parts of it, then let it fall back into the dark. |
| **Approaching** | Someone enters the interaction zone. A light follows their feet, and the threads of the zone light up around them. |
| **Interacting** | Someone touches a keystone. The stone's threads swell with light, a ripple runs out around it, and its threads reach a little way toward the other stones. The other stones pulse softly, inviting a second person. |
| **Network** | Two or more stones are held at the same time. The threads between them grow from both stones until they meet, turn blue and carry light back and forth; the rest of the network dims. |
| **Leaving** | People walk away. The network releases slowly and returns to idle. |

The emotion we aimed for, decided on 7 December, is **calm**: "even at its highest moments calm, with enough movement that it reads alive". That one word ended up steering most of the late decisions (Section 4.7).

---

## 4. The process, milestone by milestone

### 4.1 Early November: first sketches (MVP)

We started with quick TouchDesigner sketches to find out what "a living network" could look like at all: a *physarum* (slime mould) simulation over the 7 × 3 m canvas, 3D growth studies, and a mycelium render with ASCII and frosted-glass variations.

![Physarum simulation on the 7 × 3 m canvas](img/01_mvp_physarum.jpg)
![Early mycelium render](img/02_mvp_mycelium_render.jpg)

**What we learned:** simulations like physarum look organic, but they are hard to direct. You can't tell them "grow from this stone to that one". We needed a network we could *steer* with touch.

### 4.2 19 November: searching for the growth algorithm

In one intensive day we tried every family of growth we could think of, in TouchDesigner:

- **A particle flow field** driven by a growth skeleton (particles drift along the branches like dust in a current).
- **Reaction-diffusion** (the labyrinth patterns of animal skins and corals, after a teamLab-like reference). It matched the reference closely, but we decided to use its *movement* as a reference only: a dense core that keeps reaching out to the edges and pulling back.
- **Two growth algorithms side by side:** *hyphal tips* (wandering tips, like real fungal hyphae) and *space colonization* (branches grow toward scattered "food" points, used for trees and leaf veins).
- **A fluid background** with the network cutting through it.
- **Four stones connected by feathery veins**, our first test with keystones.
- **"The network grows into you":** a webcam image as food, so the network fills a visitor's silhouette.

![Top: hyphal tips. Bottom: space colonization. At 20, 40 and 60 s](img/03_growth_hyphae_vs_colonization.jpg)
![Four keystones connected by feathery veins (space colonization with placed food)](img/04_keystones_feathery_veins.jpg)
![Offline test: the network fills a walking silhouette and dissolves after it leaves](img/05_webcam_network_grows_into_you.jpg)

**Decision:** focus on **space colonization**. It gave a clear tree-like hierarchy (trunks thinning into branches) and it can be *aimed*: put food between two stones and the network grows between them. We saved a snapshot of everything else in git and removed it from the project.

### 4.3 23–26 November: functionality first

Before polishing any look, we built the **whole interaction loop with placeholders**. Each feature from the A@W feature list (F1–F6) became one component in TouchDesigner with a fixed data format between them:

- **config:** the venue as a file (canvas size, keystone positions, tracked area), so the same project runs on any floor plan;
- **tracking (F1):** people as positions in metres, from simulated walkers, the mouse, the keyboard, a webcam or the **Kinect depth camera**;
- **feet (F2):** a visual at each visitor's feet;
- **touch (F3):** keystone touches from the keyboard, random tests, OSC over the network or **USB**;
- **network (F4):** the rules for which stones grow toward each other;
- **leds (F5):** an LED corridor over Art-Net (later dropped from the proof of concept);
- **loop (F6):** the projected image;
- **state:** idle / approaching / interacting / network / leaving, derived from all of the above.

The **first real keystone** worked on 26 November: an ESP32-S3 microcontroller with a foil pad as a capacitive touch sensor and an LED strip. It sent its touches over USB to TouchDesigner, which switched to *interacting*. The Kinect tracked a person at the desk on 24 November.

The touch rules were set here; only how far a single touch reaches changed later (Section 4.10):
- **one stone touched** → it reaches **halfway** toward every other stone;
- **two or more stones touched** → the network forms **between** them;
- **released** → the growth shrinks back.

**Why this order:** visuals change quickly, but the plumbing (inputs, states, outputs) is the part that fails at a fair. With everything stubbed and swappable, every later visual could drop into a working installation.

### 4.4 25 November: a network that is baked, not simulated

Halim built a browser study (`volumetric-mycelium.html`) with a new idea: **generate the whole network in advance** (nodes, curved links with loops, feathery side branches, seed heads, a birth time on every point), then on the GPU only decide *how much of it is visible and lit*. Growing becomes playback, so it is smooth, cheap and fully directable. The keystones are fixed hubs of the baked network, read from the venue file.

We ported the generator to Python (identical to the browser, seed for seed) and built two renderers on the same baked network: **v2 · Network** (lines and flower-like nodes) and **v4 · Growing field** (the same network as particle dust). At the visitors' feet, a **ring of mycelium** grew around each person and sent a branch toward the canvas.

![v2: the baked network in TouchDesigner, matching the browser study](img/06_v2_baked_network.jpg)
![Interaction zone test: mycelium rings follow two tracked visitors](img/07_feet_rings.jpg)

**What stayed from here to the end:** generate outside the frame loop, store the network as data textures, draw it with one shader, and drive only the *state* live. v10 still works exactly like this.

### 4.5 25–27 November: particle fields and sculptures (rejected)

We pushed the particle version far, after references by Refik Anadol: millions of particles flowing around the network (**v4 calm**), the network carved out as black corridors in a flow, and finally **v5**, the mycelium as a solid, lit sculpture of 1.6 million particles.

![v4: particles drifting in currents around the mycelium](img/08_v4_growing_field.jpg)
![v4 corridors: the network as dark channels through a flow](img/09_v4_corridors.jpg)
![v5: the mycelium as a particle sculpture](img/10_v5_particle_sculpture.jpg)

**Why we stopped:** the network itself (the thing visitors are supposed to grow and connect) dissolved into smoke and fur. The interaction became hard to read, and the look drifted away from the brief's black background with white branches.

### 4.6 28 November – 4 December: v9 · Adaptive network (chosen, then replaced)

We chose **v9**: a line network on the floor where links **strengthen with use** (more strands, more branches), **fade when unused**, live a few seconds and **die back from root to tip**, so the network never stops turning over. Blue signal waves (our one accent colour) travel along the links when a stone is touched.

We ported it step by step (plan with phases P0–P8): loading the network, drawing it at 60 fps, the adaptive state, signals and touch, look variants, regrowing a new network every few minutes, and a performance check.

![v9 fully grown, look matched to the browser study](img/11_v9_fully_grown.jpg)
![v9 running: sparse, adaptive, always changing](img/12_v9_adaptive_running.jpg)
![v9: touching K1 floods the network with a blue signal](img/13_v9_touch_flood_K1.jpg)
![v9 look variants (A study, B fine, C veins first, D bold glow); we picked C](img/14_v9_look_variants.jpg)

In the same period the installation became real hardware:
- **one ESP32 board per keystone**, each telling TouchDesigner which stone it is;
- **two projectors and two Macs:** Mac A projects the main canvas from overhead and reads the keystones. Mac B drives the interaction-zone projector and the Kinect. In the test room that projector stood at an angle and needed corner-pin mapping; at the venue it hangs overhead like the canvas projector;
- **Kinect calibration** with four corners (later automatic: you stand on a marker as it moves), so a tracked person's light lands under their feet;
- a **Dummy Run** switch that plays a whole visit (people arriving, touching, leaving) with no hardware, for demos and testing.

**Why we replaced it (7 December):** v9 *worked*, but touching a stone didn't carry enough **weight**. The fast turnover (links lived only about a second before dying back) made the network feel busy rather than meaningful, and a touch was one flicker among many.

### 4.7 7 December: v10, a hanging mycelium revealed by light (browser study)

We kept two things (the mycelium-network idea and black and white) and allowed everything else to change. Again we worked in the browser first (`mycelium-3d.html`, three.js), because there an idea takes minutes instead of hours.

The new idea: a **semi-realistic 3D mycelium**, fully formed, kept in the dark and **revealed by slowly breathing lights**. A touch is then not a new thing appearing but *light flowing into what was already there*. The study went through several passes in one day, each driven by one piece of feedback:

| Pass | Feedback | Change |
|---|---|---|
| 1 | first try | a network between the stones on the floor, revealed by breathing lights |
| 2 | "too sparse, too stringy, top view too flat"; "the stones hang from the ceiling"; **"the emotion is calm"** | the network **hangs** under the stones in a 0.95 m volume; braided cords; a softer touch (a swell, not a flash); a slight draft sway; a slowly drifting camera to show depth from above |
| 3 | "kind of creepy for our audience; remove the spider-like webbing" | the webbing, sagging cords and tufts are gone. Every pair of stones is joined by a **band of strands** that parts and merges like a river delta |
| 4 | "use the whole volume for better depth" | strands rise and fall through the whole height instead of dropping to one level |

![Pass 1: the network on the floor, between the stones (orbit view)](img/15_v10_pass1_floor.jpg)
![Pass 2: hanging under the stones](img/16_v10_pass2_hanging.jpg)

*Later the stone design changed: the keystones now stand on the floor, 80–100 cm high (drawing 05), and the network hangs between their tops, in the same 0.95 m deep volume. The stones hanging from the ceiling stayed as decoration only; they are not part of the system.*
![Pass 3: bands of strands between every pair of stones; the webbing is gone](img/17_v10_pass3_bands.jpg)
![Pass 4: strands use the whole volume](img/18_v10_whole_volume.jpg)
![The same network from the projector's point of view (top)](img/19_v10_top_view.jpg)

We also tried and set aside several drawing styles (dashes, a vector-field plot, flowing particles, pixels). Colour came back carefully: optional, one soft colour per keystone that fades to white with distance. The client's feedback was that colour is good, **"not disco"**, so we made it softer and slower.

![Touching K1: light swells into its threads and a ripple runs out](img/20_v10_touch_ripple_K1.jpg)
![K1 and K4 held together: the band between them grows from both sides and lights up](img/21_v10_two_stones_K1_K4.jpg)
![Optional colour per keystone](img/22_v10_colour_per_keystone.jpg)

**Decision:** v10 replaces v9 as the show visual. It answers the problem of weight. The network is always there, so each touch visibly *changes* it, and the calm pacing gives every touch time to be seen.

### 4.8 8–9 December: v10 in TouchDesigner, one network across two projections

We ported v10 the same way as v9, keeping the network **identical to the browser study down to the last value** (checked after every change). That way the study stays the place to design and TouchDesigner the place to perform.

Then we designed the **interaction zone** as part of the same network rather than a separate effect. Three stones in the zone send routes toward the canvas. Every route runs from a stone through a knot to a point on the canvas's edge, and the canvas sends side branches out to meet them (*edge reach*). Where the two projections meet on the floor, the threads cross the seam at a low height, so both projectors agree on where they are. The edge fade is switched off on that shared edge (*Join Seam*), so **canvas and zone read as one continuous network**. Visitor lights breathe in the zone and follow the tracked feet.

![Edge reach: before (left) and after (right), side branches run out to the border](img/23_v10_edge_reach_before_after.jpg)
![The final result: the main canvas (top) and the interaction zone (bottom) meeting on the floor](img/24_final_canvas_and_zone.jpg)

We finished the phase with a clean-up: the older renderers (v9, the feet projection, the growth core) were removed from the working file (they stay in git), and debug code was removed (one debug preview alone cost 4 ms of CPU per frame). We added a README, annotations and a control panel. The last addition was a **keystone editor**: drag the stones on a to-scale top view, and the network is rebuilt around their new positions in about four seconds, so the installation adapts to where the stones really stand.

![Keystone editor: drag a stone, release, and a new network is grown around it](img/25_keystone_editor.jpg)

### 4.9 10 December: preparing the jury presentation on a scale model

At the final jury (17 December) we show the installation on a **scale model of Hall 4**: the main canvas and the interaction zone, projected by **one projector straight above the model**. The model's size isn't fixed yet, so the setup had to adapt to it in the room, not in advance.

What we show, and how:
- **The real keystones:** the touch boards are connected as in the proof of concept, so the jury can touch the stones on the model and see the network answer (keys 1–4 on the laptop as a backup).
- **Simulated visitors:** a scale model has no room for people to walk in, so visitors in the zone are simulated. Dummy Run got a **Visitors Only** option: simulated people walk into the zone, wander and leave, while touch stays real.
- **One image for one projector:** in the test room the canvas and the zone each had a projector. For the model, the canvas and the zone are joined into **one image** at the same scale (canvas on top of the zone, the network running across the seam), so a single projector covers both.

The **Projectors** page in the control panel fits that image to the model. Since 11 December this is one projector component for every case: its **Show** setting picks canvas and zone joined (the jury), the canvas only, or the zone only, so a second projector later is a copy with another Show setting.
- **Projector resolution:** the image is fitted into the projector's own resolution, with black around it.
- **Rotate 90°:** canvas plus zone (4 × 5.5 m) is deeper than it is wide, so it is turned to use more of a widescreen projector. It can be switched off if the model stands the other way.
- **Flip:** horizontal and vertical, for however the projector is mounted.
- **Alignment grid:** a frame, a centre cross and a line on the seam, to line up with the model's edges.
- **Corner pin and brightness:** for small corrections when the projector isn't exactly above the model.

![Model projector output with the alignment grid: rotated, the main canvas on the left, the interaction zone on the right; the line just left of the centre cross is the seam](img/26_model_projector_grid.jpg)

**Setting up on the day:**
1. Open the projector window on the projector and switch on the grid.
2. Set rotate, flip and the corner pin until the grid's frame sits on the model's edges.
3. Drag the stones in the keystone editor to where they stand on the model, so the network grows around them.
4. Turn on Dummy Run with Visitors Only, plug in the keystone boards and touch each stone once.

The image keeps the PoC's proportions (canvas 4 × 2.5 m, zone 4 × 3 m). If the model has other proportions, only the venue file changes: the network is generated for whatever size it is given.

### 4.10 11 December: clear connections (client feedback)

The client's feedback after seeing v10: *"the connection between stones needs to be more obvious: right now it looks like all 4 stones connect when I press one."* They were right. One held stone lit all of its routes, grew halfway along every one of them, and its ripple ran through the whole network. A real connection was the same white light, only brighter.

We changed the touch, again in the browser study first, without changing the network itself:
- **One touch stays local.** A single held stone reaches only a quarter of the way toward the others, and its glow and ripple fade within about a metre.
- **The other stones invite.** While one stone is held, the untouched stones pulse softly at their base: a hint that a second person is needed. We kept this subtle; when the invitation was as bright as the touch, it repeated the original problem.
- **A connection is a different event.** Both fronts grow and meet in the middle, a wave runs out from the meeting point, the route turns **blue** and carries small packets of light both ways, and the rest of the network dims.

Measured from the projector's view, a connected route now stands out about 2.5 times more from the rest of the network than before, plus the colour. The same day it was ported to TouchDesigner.

![Before and after: one touch with the old rule (left) lights the whole network; one touch now (middle) stays local; two stones held (right): the connection meets, turns blue and carries light](img/27_v10_clear_connections.jpg)

### 4.11 11 December: one projector, fewer parts

With the look settled, we removed everything the proof of concept no longer used, so the project is easier to hand over and to understand:
- **One projector component** instead of separate canvas, zone and model windows (Section 4.9).
- **The state and network components** were removed. The touch and connection rules now live where the light is computed, so nothing read them any more. The experience states stay part of the concept (Section 3).
- **The webcam tracking source and the angled test-room projector** were removed: the Kinect or simulated walkers cover tracking, and every projector hangs straight down.
- **The glow:** 18 hand-built nodes per image were replaced by one TouchDesigner Bloom TOP, after an automatic search found settings that match the old glow to within about 1/255 per pixel.

### 4.12 12–15 December: the installation in the venue

To show the client what the installation will look like at the fair, we placed it in a **3D model of Kortrijk Xpo** in Blender: Hall 4, the corridor and Hall 5, with the hall heights from the venue's datasheets and lighting after earlier editions of the fair. The keystones stand at the positions from the TouchDesigner venue file, and the recorded network plays on the projected floor.

We then used that model in three ways:
- **Live in TouchDesigner:** the model is imported into the project as a **venue preview**, with the live network projected onto its floor. Touching a stone or starting a Dummy Run shows the result in the hall right away, and a camera tour records a walkthrough video.
- **In the browser:** a three.js viewer with the light baked in at high quality. It runs the live browser study on the floor, so you can click a keystone in the hall and watch the network answer.
- **As renders:** high-quality still images (Blender's Cycles renderer) for the client document, including the corridor's LED branches (redrawn as simple, curving branches in the network's own line style), the three raised canvases in Hall 5, and simple figures as visitors.

![The venue preview in TouchDesigner: a stone touched during a Dummy Run](img/28_venue_preview_td.jpg)
![A render of Hall 4 from the edge of the interaction zone](img/29_venue_render_hall4.jpg)
![The corridor: LED branches carry a signal from the main entrance toward Hall 4](img/30_venue_render_corridor.jpg)

The model is a presentation tool, not part of the show: the show outputs are unchanged. The keystone positions in it are provisional until the final placement blueprint.

---

## 5. Key decisions

| Decision | Why | What we rejected |
|---|---|---|
| One core, swappable inputs and outputs | the size, venue and budget change from fair to fair; the core shouldn't care | a separate build per version |
| A minimum area with rules instead of three budget tiers (28 Nov) | the same fair runs in 30+ countries on different floors and budgets; a budget should buy more of the same experience, not a different one | three fixed tiers (Barebones / Baseline / Best case) |
| Functionality before visuals | the plumbing is what fails at a fair; every later look drops into a working loop | polishing a look first |
| Bake the network, animate only light and state | smooth, directable, cheap at 60 fps; the network can be checked before the show | live simulation (physarum, live space colonization), which is hard to direct and can drift into mush or go blank |
| Browser study first, then TouchDesigner | ideas in minutes instead of hours; the study stays the reference | designing directly in TouchDesigner |
| Generator identical to the study | what we approve in the browser is exactly what is projected | "close enough" ports |
| Black and white, at most a soft colour per stone | the brief's visual language; the client said "not disco" | multicolour, fluid backgrounds |
| Calm as the target emotion | the network should invite touch, not overwhelm; it gives touches weight | fast, busy turnover (v9) |
| A network hanging between the stones, in a volume up to their height | joins the tops of the standing stones, and the threads sagging toward the floor give depth from above | a flat floor network |
| Canvas and zone as one network | visitors should feel they walk *into* the same organism | a separate effect at people's feet (rings, streaming branches) |
| One board and one cable per stone | a stone's touch can never be mistaken for another's | one board reading several stones |
| Keystones on a closed network with Ethernet and Power over Ethernet for the show (14 Dec) | USB-C reaches only about 4 m; the venue network is off limits and guest Wi-Fi is too unreliable; Ethernet runs 100 m and PoE powers the board over the same cable | USB at venue distances, venue or guest networks |
| Touch over USB for the proof of concept | reliable at the desk | Wi-Fi first |
| A single touch stays local; a connection is a different event (11 Dec) | the client saw "all 4 stones connect when I press one"; a connection has to look different from a touch | one touch lighting the whole network |
| One projector component with a Show setting (11 Dec) | the jury projects canvas and zone as one image; any other setup is a copy with another Show setting | separate windows per surface |
| The venue as a 3D model for presentation only (13 Dec) | the client needs to see the installation in the hall; the show outputs stay untouched | building the show inside the venue model |
| TouchDesigner nodes first, code only where needed | easier to read and change for the team; code only where nodes can't (the network generator, the line shader, the touch rules) | writing everything in code |

---

## 6. How we used AI

The technical build was done together with an AI coding assistant: **Claude Code** (Anthropic, the Claude Opus model), running in the Claude desktop app. The assistant was connected directly to TouchDesigner through an **MCP server** (TDMCP), a bridge that lets it create and wire operators, set parameters, read errors and look at the images the network produces. It could also run code, use git and open the browser studies.

### 6.1 How we worked

- **A written brief the assistant reads every session.** `CLAUDE.md` in the project folder holds the concept, the venue, the component architecture, the data formats and the working rules. Because of it, every new session started from the same understanding instead of from scratch.
- **Rules for the collaboration**, written into that brief:
  - *thinking partner first:* explain what an operator does and why, propose small steps, and don't build whole networks on its own;
  - *TouchDesigner nodes first:* write code (GLSL, Python) only where nodes can't do the job, and say why;
  - *close every loop by looking:* after every change, check errors and sample the actual output image or values before calling something done;
  - *one commit per step, never push without asking*, and every change logged with its reason in `docs/decisions.md`.
- **Halim directed, the assistant built and checked.** Halim set the direction, brought the references, judged every look and made every design decision. His feedback is quoted throughout the decisions log ("the emotion is calm", "kind of creepy for our audience", "make it read as one network"). The assistant turned that feedback into code and nodes, then showed the result as a still, a contact sheet or a side-by-side comparison.
- **Halim did everything physical:** wiring and flashing the boards, the Kinect, the projectors, and testing in the room. He reported what he saw back ("it is one step behind me", "they get stuck again") and the assistant traced the cause.

### 6.2 What the assistant did

- **Browser studies:** wrote and changed the three.js studies after each round of feedback. Four passes of v10 happened in one day this way.
- **Exact ports:** ported the network generators from JavaScript to Python and proved they match value for value, by running the study's own code next to the Python version and comparing every number.
- **Code where nodes couldn't do the job:** the GLSL line shaders, the Python extensions (touch rules, states, the per-frame light and touch state), the keystone firmware, the keystone editor's drag logic.
- **Nodes for everything else:** glow, tone curve, edge fades, projector mapping, recorders, the control panel.
- **Measuring instead of guessing:** frame times, which operator costs what, how far tracked feet land from the projected marker, how bright a thread is at a given point.
- **Debugging:** for example a flicker in v9 (found by measuring frame-to-frame differences), touches that got stuck on crumpled foil, and the whole network going black after an hour of idle (tiny numbers that the shader read as invalid).
- **The venue:** the Blender scripts that trim and light the venue model, place the stones and grow the corridor branches; the venue preview in TouchDesigner; the three.js viewer; the renders and diagrams in the client document.
- **Documentation:** the decisions log, the port plans, the README, the annotations inside the TouchDesigner project, the client document, and the first draft of this chapter.

### 6.3 What it couldn't do, and how we handled it

- **It can't see the room or touch a stone.** Anything physical (does the light land under your feet, does a touch feel responsive) was judged by Halim.
- **It is weak at laying out nodes it can't see.** Node positions and annotations were checked with a separate cleanup pass, and code was kept in files on disk where it is easy to read and compare.
- **It makes mistakes, so nothing counted until it was checked.** Some examples: a control that pointed at the wrong image and showed an empty window; a menu that ran the wrong camera source; a mapping that was 14–17 cm off at the edges. Each was caught by looking at the actual output, not by trusting the code.
- **Taste stays human.** The assistant proposed variants, and Halim chose. Every rejected direction in Section 4 was rejected on his call.

The full record is in the git history (one commit per step) and in `docs/decisions.md`, where every change lists who asked for it and why.

---

## 7. How it works now

### 7.1 The physical setup (proof of concept)

- **Main canvas:** 4 × 2.5 m of floor, projected straight down by projector 1 (1280 × 800). Four keystones (K1–K4) stand on it at their positions from the venue file.
- **Interaction zone:** 4 × 3 m of floor in front of the canvas, projected by projector 2. A Kinect depth camera tracks people there.
- **Test room versus venue:** in our test room, projector 2 could only stand at an angle, so its image is corner-pin mapped. This is for testing only. In the real installation (Hall 4) every zone, including the interaction zone, is projected straight down from the 5 m rig, with overhead tracking added for the interaction zone.
- **Keystones:** each stone gets an ESP32-S3 board with a capacitive pad (the physical stones aren't made yet; the boards are tested with foil pads). A touch has to last 80 ms and a release 250 ms before it counts, so a hand on crumpled foil doesn't flicker. In the proof of concept the boards connect over USB (OSC over Wi-Fi is also supported); for the show they move to Ethernet with Power over Ethernet (Section 7.7).
- **Hanging stones:** decorative stones hung from the ceiling (5 m). They are not connected to TouchDesigner or to the visuals.
- **Computers:** in the test room, Mac A ran the main canvas and the keystones and Mac B the zone and the Kinect. For the jury, one computer drives one projector above the scale model, with canvas and zone joined into one image (Section 4.9).
- **Keystone connection:** each stone has its own ESP32 board on its own USB-C cable, so the signals of different stones can never be confused. This works at the desk, but USB-C is only specified for short runs (Section 7.7).

### 7.2 The software

Everything runs in one TouchDesigner project (`finished.toe`), made of components with fixed data formats between them:

```
inputs                        visuals                              outputs
tracking  (people)   ──┐      render_v10                           output → projector
touch     (keystones) ─┼────▶   main canvas → loop ──────────────▶   Show: canvas + zone (jury),
config    (venue)    ──┘        interaction zone ────────────────▶         canvas only, zone only
                              venue (preview only: the installation in the 3D hall)
```

- **config** reads the venue file: canvas size, keystone positions and sizes, tracked area.
- **tracking** turns the Kinect (or simulated walkers, the mouse or keys) into people with a position in metres.
- **touch** turns the boards (or keys, or random test touches) into "stone K1 is held".
- **render_v10** draws the mycelium and applies the touch rules: how far a touch reaches, which stones invite, when two stones connect (below).
- **output** makes one image per surface with an edge fade, and the **projector** component shows the chosen image with its alignment grid, rotation, flip and corner pin.
- **venue** is the preview of the installation in the 3D model of the hall (Section 4.12); it is not a show output.
- **controls** is a single control panel for everything: look, network, projectors, inputs, calibration, Dummy Run.

### 7.3 The network

The network is **generated once** from the venue file (this is "Bake"):
- for every pair of stones, a band of 7 strands leaves from under one stone, sinks into the volume, flows across and rises to the other stone. The strands part and merge along the way;
- vein-like side branches fan out from the strands, and root-like explorers reach toward the edges;
- the zone stones' routes and the canvas's edge branches meet at the seam.

That is about 210,000 thread segments for the canvas and about 210,000 for the zone. Every point stores its height and its **network distance** to each keystone, which the touch effects use. The result is saved as a file and loaded as data textures.

### 7.4 Drawing and light

- Every thread segment is drawn as a thin quad by one shader. Nothing is drawn brightly by default: the network sits in near-darkness and is **revealed by light**.
- **Idle:** ten soft lights drift slowly through the volume and breathe (about a 7-second cycle). Lower threads are dimmer, so depth reads even from straight above. The threads sway slightly as in a draft, and the camera drifts very slowly.
- **Touch:** the stone's light swells; a ripple runs outward and fades within about a metre; its threads reach a quarter of the way toward the other stones, which pulse softly to invite a second person.
- **Two stones held:** the band between them grows from both ends until the fronts meet; a wave runs out from the meeting point, the band turns blue and carries packets of light both ways, and the rest of the network dims.
- **Visitors in the zone:** each brings a breathing light that follows their feet and lights the zone's threads around them.
- **Glow** is TouchDesigner's Bloom TOP, tuned until it matches the study's bloom (first rebuilt by hand from 18 nodes, then matched with one Bloom TOP: 11 Dec).

### 7.5 Performance

Both projections render at **60 fps** on the development laptop (about 11 ms per frame; the zone render about 2 ms on the GPU). The project is built within the TouchDesigner Non-Commercial limit of 1280 pixels and assumes no final resolution.

### 7.6 Calibration: fitting it to a room

Every room is different: where the projectors hang, where the camera looks from, where the stones stand. Calibration makes four things agree: the **projected image**, the **floor**, the **camera** and the **stones**. Each step has its own panel in the control panel, and each result is saved, so it is done once per room and not on every start.

**1. Projectors: the image on the floor.**
- **Overhead projector (main canvas):** it looks straight down, so it needs no mapping. The window opens by itself on the first screen that isn't the laptop's.
- **Main canvas in the projector's own shape:** the canvas uses the projector's aspect ratio (16:10), so no part of the image is cropped or wasted.
- **Angled projector (test room only):** in the real installation every projector hangs overhead, but in our test room the zone's projector had to stand to the side, so its image lands on the floor as a stretched, slanted shape. We switch on an **alignment grid** (a frame, a square and a centre cross) and move the four corners of a **corner pin** until the grid's frame sits on the real corners of the zone. A flip setting corrects a projector that hangs upside down. *(Removed on 11 Dec 2026: the canvas and the zone each get their own overhead projector.)*
- **Edges:** both images fade out softly at their borders (a vignette), so the projection doesn't stop at a hard line. On the edge where the canvas and the zone meet, **Join Seam** leaves the fade off, and the two projections are lined up so the threads run across.

**2. The depth camera: where people are.** We use a Kinect (depth camera); in the show this would be overhead IR / depth tracking.
- **Empty room:** with nobody in the zone, we capture a **background**: the depth of every point in the empty room. A person is anything at least 20 cm closer to the camera than that background, so walls and furniture are never mistaken for people.
- **Distance range:** only what is between 1.5 and 4 m from the camera counts. Nothing too close to the lens or beyond the zone is counted.
- **Four corners:** the camera sees the zone from its own position, and the projection itself may be stretched or mapped (in our test room, by the angled projector), so a simple scale doesn't line them up (the light drifted off people's feet). Instead, the system shows a ring on the floor in each corner of the zone. A person stands on it, the system records where the camera sees them, and after four corners it calculates a perspective mapping from camera to floor. Camera and projector then agree through the rings themselves, with no measuring tape.
- **Auto Calibrate:** the first manual run was "one step behind": each corner was captured while Halim was already walking back to the laptop to press the button. Now the ring moves from corner to corner by itself and captures each one only when someone has stood still on it for two seconds. Result in the room: precise.
- **At the venue:** the tracking cameras hang straight down over the zone, like the projectors, so the four-corner step was needed for our test room rather than for the hall.
- **Saved per room:** the background and the corner mapping are saved as files that belong to that room, and are redone in every new space. When calibration is finished, the marker ring switches itself off. (We once found a "ghost visitor" that had been standing in a corner for 74 minutes: the marker from an unfinished calibration.)

**3. Keystones: what counts as a touch.** Each board calibrates its own sensor.
- **At power-up:** the sensor reads far too high for its first moments, so the board waits 1.5 s, then measures the untouched level as its baseline.
- **While running:** the baseline follows slow drift (temperature, humidity) as long as nobody touches the stone.
- **Thresholds:** a touch has to last 80 ms and a release 250 ms before it counts, so a hand on an uneven surface doesn't flicker on and off.
- **Stuck touch:** if a stone reads "touched" for 60 seconds, the board releases it and measures a new baseline. A hand that is really still there simply touches again.
- **Which stone is which:** each board reports its own stone (K1, K2…), so it doesn't matter which port or socket it is plugged into.
- **Learned on the way:** the touch pad must be rigid and away from metal. A crumpled foil pad on a metal table stayed "touched" after the first press.

**4. Stone positions: where the network grows.** In the keystone editor we drag each stone on a to-scale top view to where it really stands. The positions are saved in the venue file, and a new network is grown around them in about four seconds.

**In short, setting up a room:**
1. Open both projector windows. Check each image against the floor with the alignment grid (and correct with the corner pin if a projector can't hang straight overhead), and line up the two projections at the seam.
2. With the zone empty, capture the camera background, then run Auto Calibrate by standing on each corner ring in turn.
3. Plug in the keystone boards and touch each stone once to check it.
4. Drag the stones in the editor to their real positions.
5. Test without visitors using Dummy Run, then with real people.

---

### 7.7 Scaling up: keystone connections and several computers

**Keystones over USB-C only work over short distances.**
- A passive USB-C cable is specified up to about **4 m** (USB 2.0 Type-C; plain USB 2.0 cables up to 5 m).
- Longer runs need active cables or hubs. Each hub repeats the signal, and USB allows at most five in a chain, which gives about **20–30 m** in theory. Every extra active part is another point of failure at a fair.
- In the venue, the cable from a stone has to run to the computer on the rig or at the edge of the floor: 5 m up to the rig plus several metres across. That is already past what a passive cable allows.

**The plan for the show: a closed network just for the installation** (decided 14 December).
- We are not allowed on the venue network, and a guest network is too unreliable for touch signals that must arrive within a fraction of a second.
- So the installation gets its own network: a dedicated switch, cables to every stone and computer, and fixed addresses (static IPs).
- Each stone's board sends its touches as OSC messages over that network. The firmware already sends OSC over Wi-Fi, and TouchDesigner already receives it, so only the transport changes: the board program still needs Ethernet support.
- An Ethernet cable runs up to **100 m**. With **Power over Ethernet (PoE)** the same cable also powers the board and its LEDs, so each stone needs one cable.
- Hardware note: the ESP32-S3 has no built-in Ethernet. It would need an Ethernet module (for example a W5500), or a board with Ethernet and PoE built in (for example ESP32-PoE boards based on the original ESP32).

**One computer can't drive the whole fair.** The full installation has three areas, about **90 m apart** in a straight line (the cable runs will be longer):
- **Hall 4:** the main installation (main canvas, interaction zone, keystones);
- **the corridor:** LED lights shaped as branches, starting at the main entrance and pulsing toward each hall;
- **Hall 5:** projection onto raised canvases.

For this phase we kept the three areas apart:
- **the corridor's** light pattern is generated by a show computer and sent to an Art-Net node, which drives the LED strips, over the closed network;
- **Hall 5** shows a recorded video of the network in the proof of concept: it does not react to Hall 4.

A live link, so that a touch in Hall 4 pulses down the corridor and reaches Hall 5, can be added later: each computer could run its own network with the touches shared over the network, or one computer could send its state to the others.

The cabling (routes, lengths, switches, possibly fibre for the longest runs) will be decided if the project is built.

### 7.8 Scaling the software if the project is approved

The proof of concept was built so that size and place are data, not code. The venue is a file, the network is generated for any canvas size and any stone positions, every input and output is a swappable module, and all positions are in metres. That makes the first steps cheap. The proof of concept also has fixed limits, though, which we chose to keep it small and fast. Scaling up means removing them one by one.

**What scales already (changes in the venue file only):**
- **Canvas and zone size:** the network is generated for whatever size the file gives, for example the 7 × 4.4 m minimum zone instead of 4 × 2.5 m.
- **Stone positions:** dragged in the keystone editor, or typed in the file.
- **Stone identity:** each board reports its own stone (K1, K2…), and the OSC addresses work for any number of stones.
- **Projector shape:** the canvas follows the projector's aspect ratio, and each output window has its own mapping.

**Fixed limits in the proof of concept:**

| Limit | Where | What it takes to change |
|---|---|---|
| **4 keystones per network** (6 pairs) | network generator, live state, shader | make the stone count a setting; the shader reads stones from a data texture instead of fixed lists of 4. Generator and browser study change together, because they must stay identical |
| **3 stones in the interaction zone** | same places | the same change as above |
| **4 visitors at a time** with a light (21 lights in total) | live state, shader | more light slots; check the cost per light |
| **One canvas and one zone per file** | venue file, output | a list of zones in the venue file, each with its own canvas, stones and projector; one network per zone, joined at the shared edges the way canvas and zone are joined now |
| **One depth camera** | tracking | one camera per zone (about two cameras for a 7 m zone from a 5 m rig), each calibrated with the four-corner method and merged into one list of people in floor metres |
| **One projector per zone** | output | more projectors per zone with overlapping images and soft edge blending, against shadows from visitors |
| **1280 px per image** | TouchDesigner Non-Commercial, used for development | the show machines render at the projectors' own resolution; nothing in the project assumes a final size |

**If the project is approved with a limited budget**, the order we would scale in:
1. **The minimum area only:** one main canvas plus its interaction zone, at least four keystones, one projector each. This is the proof of concept at full size: mostly a change of the venue file, plus the tracking cameras and the keystone connection (Section 7.7). The software limits above don't have to change.
2. **More stones or a wider zone:** make the stone count a setting (the first two rows of the table). This is the biggest software change, because generator, study and shader change together.
3. **More zones side by side:** the list of zones, with one network per zone.
4. **More projectors per zone:** edge blending, only where shadows turn out to be a problem.
5. **Corridor and Hall 5 live:** driven by touches shared from Hall 4 (the live link in Section 7.7).

Each step works on its own, so the installation can stop at any step and still be complete.

## 8. Status and what is still open

**Working in the proof of concept:**
- the full loop (idle → approaching → interacting → network → leaving), with simulated and real input;
- keystones over USB, tested with real boards;
- Kinect tracking, tested at the desk;
- clear connections: a single touch stays local, two held stones connect in blue;
- one projector output for the jury, with grid, rotation, flip and corner pin;
- 60 fps on the development laptop;
- the installation in a 3D model of the venue: a live preview in TouchDesigner, a browser viewer, and renders for the client document.

**Still to test or decide:**
- the full setup in one room: both projectors, the Kinect and all four stones together, with visitors who don't know the system;
- touch through the real stones: the stones aren't made yet, so touch is tested with foil pads on the boards;
- the show PC's performance, at the final resolution;
- a live link between Hall 4, the corridor and Hall 5 (Section 7.7); in the proof of concept Hall 5 plays a recorded video;
- the minimum area on the real floor: confirm the projection size per zone with the client and facility manager;
- Ethernet with PoE for the keystones: decided for the show, but the board program doesn't support the Ethernet module yet; cabling to be decided if the project is built (Section 7.7);
- the scale model for the jury (17 December): its size, and the projector set up and aligned on the day (Section 4.9);
- the keystone positions in the venue model follow the placement rules (15 December), but haven't been tried on a real floor yet;
- the software limits for a larger build: 4 keystones and 3 zone stones per network, one zone per file, one camera (Section 7.8).

---

## 9. What we learned

- **Make it work before making it pretty.** Building every input and output as a stub first meant that each of the ten visual directions could be tested in the real loop on the day it was made.
- **Prototype where it is fast.** The browser studies let us try four passes of v10 in one day. TouchDesigner then only had to perform a design we had already approved.
- **A rich image is not yet an interaction.** We dropped v4 and v5 because the network, and with it the visitor's effect, was no longer readable. v9 was readable but too busy. v10 works because the network is always there and touch *changes* it.
- **One word can steer a design.** Choosing "calm" settled many small questions (speed of the ripple, length of the release, how bright a touch gets, whether colour is allowed).
- **An AI assistant speeds up building, not deciding.** It made it possible to try ten directions in five weeks, but only because the brief, the rules and the checks were written down, and every design call stayed with us.
- **Calibrate the way people actually behave.** The first corner calibration was off because it measured where Halim was walking, not where he stood. Waiting until someone stands still fixed it.
- **Small details make it feel like one organism**, like a thread crossing the seam between two projectors at the right height.
- **Let the client see it early.** The client's first look at v10 showed that a touch and a connection looked too alike, something we had stopped noticing. Seeing the installation in the venue model did the same for its scale and place in the hall.

---

## Image list

| # | Image | Date |
|---|---|---|
| A | Drawing 03, top view: zones along the green area (being redrawn; replace with the new version) | 28 Nov |
| B | Drawing 05, keystone form, touch area and spacing (being redrawn; replace with the new version) | Nov |
| 01 | Physarum simulation, MVP | early Nov |
| 02 | Mycelium render, MVP | early Nov |
| 03 | Hyphal tips vs space colonization | 19 Nov |
| 04 | Four keystones, feathery veins | 19 Nov |
| 05 | The network grows into a silhouette (offline test) | 19 Nov |
| 06 | v2 baked network in TouchDesigner | 25 Nov |
| 07 | Mycelium rings following visitors | 25 Nov |
| 08 | v4 growing field (calm) | 26 Nov |
| 09 | v4 corridors | 25 Nov |
| 10 | v5 particle sculpture | 26 Nov |
| 11 | v9 fully grown | 28 Nov |
| 12 | v9 adaptive, running | 28 Nov |
| 13 | v9 touch flood from K1 | 29 Nov |
| 14 | v9 look variants | 29 Nov |
| 15–19 | v10 study passes 1–4 and the top view | 7 Dec |
| 20–22 | v10 touch, two stones held, colour per keystone | 7 Dec |
| 23 | Edge reach, before and after | 8 Dec |
| 24 | Final canvas and interaction zone | 9 Dec |
| 25 | Keystone editor | 9 Dec |
| 26 | Model projector output with the alignment grid | 10 Dec |
| 27 | Clear connections: before, one touch now, two stones connected | 11 Dec |
| 28 | The venue preview in TouchDesigner | 13 Dec |
| 29 | Render of Hall 4 from the interaction zone | 15 Dec |
| 30 | Render of the corridor with the LED branches | 15 Dec |

