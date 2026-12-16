# Organic Connections — TouchDesigner build brief (CLAUDE.md)

> Put this file in the root of the TouchDesigner project folder (next to the `.toe`). Claude Code reads it at the start of every session.
> Last updated: 9 Dec 2026 (**finished stage from 13 Dec 2026: working file `finished.toe`** (Halim saved polishing.toe as finished.toe to mark the stage; `polishing.toe` stays in git as the last polishing-stage file), control panel `op.Controls`; **v10 · hanging mycelium is the show visual since 8 Dec** (study `reference/mycelium-3d.html`, plan `docs/td-port-plan-v10.md`), driving both the main canvas and the interaction zone; v9 / render_feet / growth removed from `polishing.toe` 9 Dec, still in `visual.toe` and git). Source of truth for concept and venue details: the project docs `project-state-2026-11-17.md` and `technical-plan-draft.md`, the **A@W Feature List (F1–F6)** and the **Hall 4/5 Placement Blueprint** (drawings 01–07). Data formats: `docs/contracts.md`.

---

## 1. What we're building

**Organic Connections** is an interactive installation for **ARCHITECT@WORK Kortrijk** (Kortrijk Xpo, Hall 4 & 5, 29–30 April 2027). DEVINE bachelor thesis by Halim (tech) and Irina (materials/visual). Client contact: Isabeau.

A generative, rule-based **branching network** (organic, mycelium-like: grow, split, turn, connect) that reacts to people:
- Visitors approaching → branches grow from their position toward the main canvas.
- Touching a keystone (or the canvas, in Barebones) → ripple + LEDs pulse; network grows halfway toward every other keystone (when nobody else is touching). In v9 (30 Nov): every network has a **direct link between every pair of keystones** (grown only by touch). **One stone held** → blue ripple + its keystone links grow **halfway toward every other stone**, shrinking back on release; **several stones held at the same time** → their keystone link grows **from both stones until they meet**, then lights and is reinforced.
- Two or more touch points active → branches connect between them.
- Visitors leave → network **shrinks** back to idle.

Visual language: black background, white branches, **one small accent colour (blue)** for the signal waves (back with v9, 28 Nov 2026; dropped 25 Nov for v2/v4). Idle mode matters as much as interaction.

### What this repo delivers (by end of Dec 2026)
A **proof of concept** + the technical blueprint, not the final show build. The PoC must:
1. Run the full experience loop (idle → approaching → interacting → network → leaving) using **simulated input**.
2. Accept at least one **real input** (touch on a vertical canvas / touchscreen, and ideally one ESP32 keystone over OSC).
3. Output a projector-ready image and a test **LED/Art-Net** output.
4. Be easy to demo and record for the thesis and the client.

### Budget versions (shape the architecture, not just the hardware)
| Version | Hall 4 | Hall 5 | Inputs |
|---|---|---|---|
| **Barebones** | Vertical canvas, max 7 × 3 m, rear projection to explore | Twin of Hall 4 (same interaction) | Touch on the canvas |
| **Baseline** | Floor: main canvas 7 × 7 m (keystones, hanging stones) + tracked area 3 × 7 m (feet); 25 m corridor LEDs | Vertical canvas 7 × 2 m | Overhead tracking + keystone touch |
| **Best Case** | **Functionally the same as Baseline**; differs in materials and hardware (camera/tracker count); 42 m corridor LEDs | Vertical canvas(es) | Same as Baseline |

**Rule:** the core growth system must not care which version it runs in. Inputs and outputs are swappable modules around one shared core.

---

## 2. How Claude works in this project

- **Thinking partner first.** Halim is still learning TouchDesigner. Explain what an operator does and why, propose small steps, and build one small thing at a time. Don't auto-build whole networks. If he says "just build it", build fast and say what's unverified.
- **Load the `tdmcp-skills` before acting**: `td-general` first on any TD task, then the family skill for what you're about to touch (`td-top-family`, `td-pop-family`, `td-glsl-shaders`, `td-python-extension`, …). `td-build-planning` before any multi-operator build, `td-review-network` + `td-network-cleanup` before calling something done.
- **TD nodes first (Halim, 28 Nov).** Build with TouchDesigner operators as much as possible (CHOPs for timing and data, TOPs for image work, POPs / SOPs and instancing for geometry); write new code (GLSL, Python extensions) only where nodes can't do the job, and say why. Code that exists stays synced on disk (`code/...`). Keep networks laid out and annotated (cleanup pass: `td-network-cleanup`).
- **Close every loop by looking:** `get_errors`, then `inspect_values` / `get_dat_content`. Never claim "it works" without sampling the output.
- `get_help(optype)` before setting parameters; `get_docs` before unfamiliar Python API calls.
- Explain in plain English; Halim's background is UX, animation, games and project management, not TD internals.
- **Functionality before visuals** (from 23 Nov): build the features step by step, stub first. **Commit each major step, never push** unless Halim asks. Work happens on `feature/functionality` (no upstream set on purpose).
- `get_errors` doesn't report Python script errors: also check `op.scriptErrors()` on DATs. Parameter callbacks run after an `execute_code` call returns, so read results in a separate call.

---

## 3. Project structure

### Folder layout
```
/ (project root)
├── CLAUDE.md
├── polishing.toe                        # working file from 3 Dec (polishing stage; saved from visual.toe)
├── visual.toe                           # v9 visual work 28 Nov - 3 Dec (copied from functionality.toe)
├── functionality.toe                    # functionality phase (inputs, LEDs, states); start.toe = earlier look tests
├── reference/
│   ├── mycelium-3d.html                 # **v10 study, the source of truth** (canvas + interaction zone; `#zone` opens the zone view)
│   └── volumetric-mycelium.html         # older web study (v1–v9; open with #v9)
├── code/
│   ├── glsl/<comp-path>/<dat>.glsl      # shaders, mirrored on the op hierarchy
│   ├── python/<comp-path>/<dat>.py      # extensions, callbacks
│   ├── python/growth/network_v10.py     # THE generator: v10 canvas + zone networks, bit for bit with mycelium-3d.html (check both after every change); the older generators (network_gen, network_v9, bake_bank, ClockExt, GrowthExt, export_v9_bank) were removed 11 Dec 2026 (git history; visual.toe's v9 / growth parts no longer load without them)
│   └── data/networks/v10/               # baked v10 networks (poc_seed7.npz); poc/ and v9/ are old banks, git-ignored
├── config/
│   ├── venue_poc.json                   # THE venue: canvas 4 x 2.29 m + interaction zone 4 x 1.71 m = the approved 7 x 7 m layout at 4/7 scale, keystones in the client document's zigzag (since 16 Dec; was 4 x 2.5 + 4 x 3)
│   ├── depth_background.npy, tracking_calibration.json   # room-specific (Kinect), redo per room
│   └── (venue_barebones / _baseline / _bestcase.json, hall5.json removed 9 Dec 2026; in git history)
├── firmware/keystone_esp32/             # ESP32-S3 keystone sketch (USB serial / OSC); Wi-Fi only in git-ignored secrets.h
├── media/                               # test footage, stills, recordings (renders/ git-ignored: 60 s TD renders, e.g. v10_cleanup_60s)
└── docs/                                # decisions log, wiring diagrams, test notes
```
Always pass an explicit `file_path` when saving a DAT to disk (`code/<lang>/<comp-path>/<datname>.<ext>`). Set the DAT `language` yourself.

### Component architecture (inside the `.toe`)
Root `/project1` (parent shortcut **`Project`**). One COMP per feature, each with a global shortcut and `null_out_*` outputs. **The formats are fixed in `docs/contracts.md`**; read it before touching a feature.

| COMP (shortcut) | Feature | Status | Outputs |
|---|---|---|---|
| `controls` (`op.Controls`) | control panel (3 Dec): pages Main canvas v10 (8 Dec) / Interaction zone / Projectors / Inputs (v9 and render_feet pages removed 9 Dec); every value is **bound** to the real parameter (stored there), pulses forwarded by `parexec_controls` via `table_pulses`; **Dummy Run** toggle (Inputs page, 3 Dec): simulated visitors (tracking stub) + random keystone touches run the whole loop empty → arrive → touch → leave from `table_dummy` (length, walkers, touches/min, hold per phase) via `timer_dummy` → `null_dummy`; off restores the real inputs | built | — |
| `config` (`op.Config`) | Step 0: venue JSON (`config/venue_poc.json` only since 9 Dec; Version menu removed); **keystone editor** `container_stones` (9 Dec): drag the stones on a to-scale top view (Place Keystones on the control panel), release writes the JSON + rebakes v10 | built | `null_out_venue`, `_surfaces`, `_keystones`, `_tracked` (hanging stones and LED settings removed 11 Dec 2026) |
| `loop` (`op.Loop`) | F6 loop projection (Source: **v10** live render (default since 8 Dec) / off; the noise and movie sources were removed 11 Dec 2026) | v9 live in the output (28 Nov); each renderer only renders while selected (v4 / v5 removed 28 Nov, v2 main canvas removed from `polishing.toe` 3 Dec) | `null_out_loop` (TOP) |
| `tracking` (`op.Tracking`) | F1 overhead tracking (Source: stub walkers + mouse / **Kinect depth** (the webcam source was removed 11 Dec 2026) via `freenect_kinect` → `renderselect_kinect_depth` inside the COMP, Mount overhead / front); **Keyboard Visitors** on top of any Source (29 Nov): keys q w e r toggle a person at one of four spots 0.6 m in front of the canvas | stub built; Kinect depth tested at the desk (front, no background yet); webcam untested | `null_out_people` `id, x, y, vx, vy, age` |
| ~~`feet`~~ | F2 stub (ring + heading pointer) **removed from `polishing.toe` 3 Dec**; the feet projection is `render_feet` | removed | — |
| `touch` (`op.Touch`) | F3 touch detection (Keyboard / Random / OSC from ESP32 / Serial over USB, combined) | OSC tested with `code/tools/osc_send.py`; **real keystone tested 26 Nov**: ESP32-S3 + foil pad K1 + WS2812B strip, USB mode (`USE_WIFI = false`) → `serial_keystones` (Serial toggle, Serial Port) → K1 touched, reaches grow, state interacting. Firmware (3 Dec): a release has to last 250 ms (`RELEASE_MS`; touch still 80 ms), so a hand on crumpled foil no longer flickers off mid-hold | `null_out_touch` `id, touched, held` |
| ~~`network`~~ (`op.Network`) | **Removed 11 Dec 2026** (render_v10 has its own connection logic and never read it; code in git history). Was: F4 connections between keystones (rules in NetworkExt); render_v10 draws them (debug visual removed 9 Dec) | built, rules confirmed | `null_out_connections` `a, b, kind, strength, age` |
| `leds` (`op.Leds`) | F5 addressable LEDs: **removed from `visual.toe` on 3 Dec 2026** (LEDs are out of the PoC); code deleted 3 Dec (in git history before commit "Delete render_v4, render_v5 and LED code") | removed from visual.toe | — |
| ~~`state`~~ (`op.State`) | **Removed 11 Dec 2026** (nothing visual read it; the states stay in the concept and the client docs; code in git history). Was: experience states idle / approaching / interacting / network / leaving (rules in StateExt) | built | `null_out_state` `key, value` (state, index, previous, since, counts) |
| `growth` (`op.Growth`) | **Removed from `polishing.toe` 9 Dec** (only fed `render_feet`; its code was deleted 11 Dec, `code/python/growth/` now holds only `network_v10.py`). Was **new core (to build, P2–P3):** loads a pre-baked network (`network_gen.py` → `.npz`), growth clock, keystone strand clocks, signals | P2–P3 built: bank of 20 PoC networks loaded as textures; clocks (idle cycle: grow, then each part fades out after its Lifetime; keystone strand clocks from `NetworkExt`, visitor strands + mycelium rings at people's feet) in `ClockExt`, drawn by `render_feet` | `null_out_strand_*`, `_ring_*`, `_ring_dots_*` (TOPs; the v2 main-canvas lines / dots / pts / parts textures were removed 3 Dec), `null_out_net`, `null_out_clock`, `null_out_strands` (CHOPs) |
| `render_feet` (`op.RenderFeet`, was `render_v2` until 3 Dec) | **Removed from `polishing.toe` 9 Dec, with `growth`** (the v10 interaction zone replaced it; code deleted 11 Dec 2026, in git history). Was **the feet projection (F2):** branches streaming from people's feet toward the canvas (+ optional rings) for the tracked area, v9 look without glow, shaders in `code/glsl/render_feet/`. Its main-canvas renderer (lines + flower nodes + dust) was removed from `polishing.toe` on 3 Dec (its old shaders `code/glsl/render_v2/` were deleted 3 Dec; in git history); v4 / v5 removed 28 Nov | built | `null_out_zone` (TOP, tracked area) |
| `render_v9` (`op.RenderV9`) | **Removed from `polishing.toe` 9 Dec** (v10 replaced it; its code was deleted 11 Dec 2026, in git history; `visual.toe` no longer loads it). Was **the chosen visual (28 Nov):** v9 · Adaptive network: baked network geometry (`.npz`) drawn as instanced quads with one GLSL MAT; per-link state (grown, strength, hyphae, lifetime / die-back, signals) from a small numpy state extension; plan `docs/td-port-plan-v9.md` (phases P0–P8) | P0 done (study, plan, networks, Python generator for any size); **P1 done** (28 Nov): `V9Ext` loads a network `.npz` (par Network, pulse Load) into 8 float data textures, every texel checked against the file; **P2 done** (28 Nov): `geo_lines` / `geo_dots` instance a 1 × 1 Rectangle SOP per segment / dot, `mat_lines` / `mat_dots` (GLSL, only because a quad must be stretched between two ends from the data textures) draw everything fully grown, ortho `cam_top` as wide as the floor, 60 fps with the 7 m network (220k segments); in the output via `loop` Source v9. **Look matched to the study** (28 Nov): line gain / height fog / dot sizes as the study's V8S, glow + tone curve with TD nodes (Post box); Look page: Line Width 2, Gain 1, Dot Size 1, Fog .65, Glow .55, Resolution (1 = the study). **P3 done** (28 Nov): `V9StateExt` (second extension, numpy-free Python, ticked by `execute_tick`) ports the study's sim8 / explore8 / signal8: links grow from the keystones, strengthen with simulated visitor routes, decay (Memory), shrink, live Lifetime × U(.6, 1.4) and die back root to tip; writes `null_edge_state` / `null_edge_signal` / `null_node_state` every frame, the shaders follow it (State page: Running, Speed, Memory, Lifetime, Traffic, Reset). **P4** (29 Nov): blue signal waves on lines and dots (fronts from `table_signal`), keystone touch from `op.Touch` (K1… = the network's keystones in config order: flash, flood, or the route between two stones touched within 5 s), Touch Input and Touch Hold (s: simulated visitors pause so a touch wave can finish; 0 = study). **29 Nov:** demo network (poc seed 1, 4 × 4 m, K1–K4) loaded; flicker fixed (eased strength, signal cross-fade); Memory / Traffic / Explore follow the experience states via the Mood table (main canvas: approaching = idle); **P5 look chosen: C veins first** (Look page: Line Width 3, Gain 1.2, Dot Size .8, Fog .65, Glow .5, Signal 1.3, Hyphae .75). **P7 done** (regrow: die back → next network of the bank → grow; Regrow pulse, Regrow Every 5 min of idle). **P8 logged** on the dev laptop (`docs/performance.md`: demo 60 fps with half the budget free; 7 m network over budget here; re-check on the show PC in Perform mode). **Real inputs wired (29 Nov):** keystones from keyboard 1–4 + USB board + OSC all reach v9 (checked: USB line and OSC each start a flood from their stone); tracked people drive the state and the feet rings only (main canvas: approaching = idle), testable with keyboard visitors q w e r. Next: board test at the desk, interaction zone in the v9 look | data TOPs `null_seg_*`, `null_pt_*`, `null_nodes`, `null_edges` (layout in `code/python/render_v9/V9Ext.py`); `null_out_v9` (TOP) |
| `render_v10` (`op.RenderV10`) | **v10 · hanging mycelium (8 Dec), the study `reference/mycelium-3d.html` with Halim's defaults:** network baked by `code/python/growth/network_v10.py` (identical to the study) into data textures; instanced quads + GLSL MAT `code/glsl/render_v10/`; state (lights, touch, ripples, growth) in `V10Ext.Tick` → Script CHOPs → MAT Arrays; the study's UnrealBloom matched by one tuned Bloom TOP per image (11 Dec 2026; was 18 hand-built nodes each) + linear→sRGB lookup; line width .67 (= the study's 1 px at 1920); View: projector (top, default) or the study's orbit view (8 Dec); **Edge reach** (8 Dec): side branches from the bands out to the canvas border (V10 page, on Bake; 0 = old network); **interaction zone** (9 Dec, study step 8): three zone stones whose network runs to the canvas edge, baked with the canvas (Zone network par), drawn by `geo_zone` / `mat_zone` from the same textures, lit by breathing visitor lights from `op.Tracking`, rendered by `cam_zone` → `null_out_zone` (always the tracked-area output since 9 Dec). **Zone tuning (9 Dec):** every zone strand is one route stone → knot → dock (no loose ends), each dock is also reached from the next-nearest stone (cross routes, coverage), 20 longer explorers per stone; **one network across the seam**: front edge reaches cross the border low (≈10 cm, so the two perspective projections agree) and unfaded, zone routes land exactly on their ends, `op.Output` **Join Seam** keeps both vignettes open on the shared edge; plan `docs/td-port-plan-v10.md` **One camera (16 Dec):** `render_v10` draws canvas + zone in one image of the whole floor, `crop_canvas` / `crop_zone` cut it into the two outputs (`render_zone` / `cam_zone` are gone), so there is no seam; zone depth, zone stones and Seam blend (how far branches meet scattered around the border) come from `tracked_area` in the venue JSON; Zone network .55 | P1–P6 built 8 Dec, zone 9 Dec, 60 fps (frame ≈11 ms, zone render ≈1.9 ms GPU); control panel pages "Main canvas v10" + "Interaction zone"; zone visitors tested with stub walkers only; 60 s render `media/renders/v10_cleanup_60s/` | `null_out_v10`, `null_out_zone` (TOPs) |
| `venue` (`op.Venue`) | **Venue preview (13 Dec 2026), not a show output:** the Kortrijk Xpo model from Blender (`Blender/venue_walkthrough.blend` since 15 Dec 2026 (Hall 5 three canvases saved in; the curving corridor branches were rolled back to the original ones on 15 Dec, copy in `venue_walkthrough_curvy_branches_15dec.blend`; the three.js viewer rebaked from it; same day, Halim-approved look: Hall 4 stand walk after an A@W photo (globes every 3 m, lamp rows, dark carpet), installation area dimmer, projection surfaces matte near-black, script `tools/blender/corridor_look.py`; then `layout_7x7.py`: projection 7 x 7 m in all (canvas 7 x 4 + zone 7 x 3), keystones 40 cm at the placement drawing's positions, low flower beds across the corridor instead of plant walls, near-black floors, 20 cm gaps between the Hall 5 canvases; the TD preview and `venue_poc.json` don't have this look / layout yet) → `tools/blender/export_venue_td.py` → `../Blender/td/venue.fbx`) loaded by `fbx_venue` (FBX COMP, Merge Geometry off so every object keeps its name, e.g. `projection_canvas`, `projection_zone`, `keystone_01`). Metres, Y up, TD z = minus Blender y. Keystone placement in the model is provisional until Halim's blueprint | step 1 built: imported, scale and positions checked. **Step 2 (13 Dec):** own rectangles `geo_canvas` / `geo_zone` / `geo_hall5` with Constant MATs carry the live `op.Output` images (`null_out_main_canvas`, `null_out_tracked_area`, canvas middle band on the Hall 5 screen); orientation checked with a test card (image top = back of the canvas, seen from above); `render_venue` with `cam_visitor` (eye height in the zone) / `cam_top` (ortho), about 1.7 ms, cooks only when viewed. **Lighting (13 Dec):** 11 lights after Blender's `light_venue.py` (dim ambient, a pin spot per keystone that follows the stone, four on the green walls, a soft top light, one on the hanging stones; no shadows); the leaves (geometry-nodes instances in Blender) are realized in the export (~650k faces in all); `fbx_venue_callbacks` (`code/python/venue/`) re-applies the import fixes (FBX projection planes hidden, ambient on, leaf green) after every Import; render ≈ 4 ms GPU. **Render quality (13 Dec):** HDR render (16-bit float, 8x AA) → `ssao_venue` (ambient occlusion) → `bloom_venue` → `lookup_tone` (highlight roll-off from `table_tonecurve` → `ramp_tonecurve`) → `null_out_venue`; projection MATs brighter (1.8) with 16x anisotropic filtering; ≈ 7.8 ms GPU while viewed. **Corridor + Hall 5 (13 Dec):** 13 more lights after Blender's rig (`light_corr_0..7` downlights, `light_hall5_screen`, `_fill_a/b`, `_up_a/b`); **corridor signal** on the two LED branches (`geo_led` re-uses the FBX strip geometry, whose u = metres from the entrance end; `table_led_pulse` → `ramp_led_pulse` → `transform_led` slid by `lfo_led` → `level_led` → `null_led_signal` → `mat_led`): one wave every 6 s from the entrance (x 44.2) out toward each hall; whole preview ≈ 12 ms GPU. **PBR materials (13 Dec):** `fbx_venue_callbacks` builds a PBR MAT per imported material from `config/venue_materials.json` (Blender's Principled values, written by `tools/blender/export_materials_td.py`) and re-applies it after every Import; `envlight_venue` (soft gradient environment light), lights ×3 for PBR, soft shadows on the plant-wall lights, warm point lights at the 8 floor globes, a wash on the entrance wall, exposure +20 % (`lookup_tone` index range); records at ≈ 59 fps. **Walkthrough (13 Dec, in `finished.toe`):** `table_walk` (one row per move: name, seconds, camera tx ty tz, look-at lx ly lz; a repeated row = a pause) → `timer_walk` (Timer CHOP, Segments DAT, Ease In-Out) → `cam_walk` looking at `null_walk_target`; 14 stops in 123 s (corridor, zone edge, zone side, stones close, hanging stones, behind the canvas, overview, corridor entrance: facing the door, toward Hall 4, toward Hall 5, corridor to Hall 5, Hall 5 screen, back); Venue page: Camera (Visitor / Top / Walkthrough), Walk Play, Walk Loop, Walk Start, Previous / Next Stop (`parexec_venue`, `timer_walk_callbacks` in `code/python/venue/`) | `null_out_venue` (TOP, preview) |
| `output` (`op.Output`) | combines everything: one image per surface + the joined image `null_out_joined` (the test view and its info panel were removed 11 Dec 2026); Join Seam (9 Dec, default on): no vignette on the canvas/zone shared edge. **One projector** (11 Dec 2026; the jury projects canvas + zone as one image from one projector straight above the scale model): component `output/projector`, pars Show (Canvas + zone = `null_out_joined` / Canvas only / Zone only), Display, Resolution, Grid (+ seam), Rotate, Flip, Corner Pin, Brightness, Open / Close; on the control panel's Projectors page. A second projector later = copy it and pick another Show | built | `null_out_main_canvas`, `null_out_tracked_area`, `null_out_joined`, `null_out_test` |

### Shared contracts (summary; details in `docs/contracts.md`)
- **Coordinates:** metres. Floor space: `x` across the 7 m width, `y` depth from the back wall (0) toward the corridor. Two projected zones: **main canvas** `y` 0–7 (keystones, hanging stones, loop + network) and **tracked area** `y` 7–10 (people tracked, visuals at their feet). Canvas space for walls: `x` along, `y` up. Pixels only in output COMPs.
- **People (F1):** `id, x, y, vx, vy, age`. **Touch (F3):** `id, touched, held` (positions come from config, joined on `id`). **Connections (F4):** `a, b, kind, strength, age` (kind = pair | reach).
- **Keystone OSC:** `/keystone/<id>/touch` (0/1), `/keystone/<id>/value` (0–1, raw capacitive level). ESP32-PoE on the separate show network, static IPs.
- **States:** idle / approaching / interacting / network / leaving (concept; the `state` COMP and `null_out_state` were removed 11 Dec 2026).
- **Layers per surface:** main canvas = loop (F6: render_v10) → edge vignette; tracked area = render_v10 zone → vignette (Join Seam keeps the shared edge open).

---

## 4. The growth system

**Update 8 Dec 2026: the show visual is now v10 · hanging mycelium** (`render_v10`, study `reference/mycelium-3d.html`, plan `docs/td-port-plan-v10.md`; network from `code/python/growth/network_v10.py`, kept bit-identical to the study). The v9 notes below are background.

**Update 28 Nov 2026: the chosen visual is v9 · Adaptive network** (v2's look on the 7 × 7 m floor, with keystones, links that strengthen with use, fade, have a lifetime and die back from root to head, blue signal waves). **Active plan: `docs/td-port-plan-v9.md`** (when it and the study disagree, the study wins). Example networks: `code/data/networks/v9/` (seeds 1201, 2402, 3603: 40 nodes, 6 keystones, ~120 links, ~190–235k segments, floor ±3.5 m, 2 m deep); more with `tools/export_v9_bank.py` or `__dbg.export9()` in the study. Split: network geometry baked outside TD (changes only on regrow), per-link / per-node state in a small numpy extension (every frame), the look in one GLSL MAT on instanced quads. **Adjustable size (28 Nov):** `code/python/growth/network_v9.py` generates v9 networks for any floor from the venue config: node count = density × floor area (same spacing as the study), keystones = fixed nodes at the config positions (`--venue poc` → 8 nodes on 4 × 2.5 m since 3 Dec (13 on the old 4 × 4 m), K1–K4 = nodes 0–3). **Density** (render_v9 page V9 / control panel Main canvas, 3 Dec) multiplies that node density for the next **Bake** (`--density-scale`); ×3 = 24 nodes, ~75 links. **Fill** (.96) places the nodes up to the canvas edges (the study kept them within .86 / .82); `table_mood` explore is ×4 (4 / leaving 2) so the live network reaches them with Lifetime 1 s. v5 (particle sculpture) and v4 are parked alternatives; everything below is background for the generator, the bank and the clocks.

### Background: pre-baked network, two renderers (25 Nov 2026)

**Direction:** the web prototype `reference/volumetric-mycelium.html` (open with `#v2` / `#v4`; browser hooks `__dbg.buildSeed(n)`, `__dbg.net`, `__dbg.setGrow(t)`, `__dbg.setMode('hold')`, `__dbg.setView('top')`, `__dbg.setOrtho(true)`). A **network skeleton** (hubs, traced links with loops, side hyphae, twigs, flower nodes, a birth time on every point) is **generated on the CPU and pre-baked** (`code/python/growth/network_gen.py` → `code/data/networks/<venue>/<seed>.npz`); growing, signals and particles run on the **GPU** from that data. Two renderers on the same core: **v2 · Network** (lines + flower nodes) and **v4 · Growing field** (particles). **Plan, data layout and phases P0–P8: `docs/td-port-plan-v2-v4.md`** (its "Adapted to this project" section wins over the rest of the plan).

Project-specific rules (Halim, 25 Nov):
- **Keystones are config-driven** (position, `size`, any count) and are fixed hubs of the baked network.
- **Touch rules stay** (`NetworkExt`): a strand is baked between every keystone pair, each with its own growth clock driven by the connection strengths.
- **Main canvas:** a long **pre-rendered idle loop** + live keystone / visitor strands on top, from the same baked network. **Interaction zone:** a baked ring of mycelium grows around each visitor's feet, turned toward the canvas, and their branch grows from it across the edge into the web (25 Nov).
- PoC size: `venue_poc.json` (canvas 4 × 2.5 m = 16:10 like the overhead projector, 1280 × 800, edges fade out; zone 4 × 3 m).

**Clean slate (25 Nov):** the old visuals (live space colonization `growth` with reactive mode, back layers, visitor branches; `lines` with glowing lines and flowing dust) are removed from the project and parked in git tag **`visuals-v1`**. The new visuals are built from scratch along the port plan.

Requirements:
- Branches must **grow toward targets** (keystones), **connect** between active points, and **shrink back** on release.
- Idle mode loops forever without drifting into mush or going blank.
- Resolution-independent; runs at 60 fps on one show machine.
- During development we're on **TD Non-Commercial (max 1280 × 1280)**. Build at that size; nothing should assume a final resolution.

---

## 5. Build steps (A@W Feature List)

Each feature goes **stub → prototype → show** behind its fixed contract. One commit per step.

- [x] **Step 0 — Config + contracts:** `config` COMP, venue JSONs from the placement blueprint, `docs/contracts.md`.
- [x] **Step 1 — F6 loop (stub):** `loop` COMP with one output TOP; growth as the placeholder.
- [x] **Step 2 — F1 tracking (stub):** `tracking` COMP with a source switch (mouse + random walkers / webcam + Blob Track) → `null_out_people`.
- [x] **Step 3 — F2 feet (stub):** one fading visual per person, instanced from the people table.
- [x] **Step 4 — F3 touch (stub):** keyboard keys as keystones → `null_out_touch`.
- [x] **Step 5 — F4 networking:** connection rules in one extension → `null_out_connections` + visual (growth).
- [x] **Step 6 — States:** `state` COMP, a Python extension turning people / touch / connections into idle → approaching → interacting → network → leaving, timings as custom pars.
- [x] **Step 7 — F5 LEDs:** LED map from config (corridor only for now), corridor = white with running dark signals, Art-Net out (6 universes on Baseline, GRB). Tested on localhost; corridor tested on a real WS2812B strip over USB (26 Nov); a real Art-Net node still to test.
- Each feature's tests and "done when" live in the feature list.

Keep a short dated log of decisions in `docs/decisions.md` (what we chose, why, what we rejected).

---

## 6. Hardware context (for when inputs/outputs become real)

- **Touch (keystones):** MPR121 + ESP32(-PoE) → OSC → TD. Coating/material still under test by Irina (ISOMO foam vs 3D print).
- **Tracking (later):** overhead only; Orbbec Femto Bolt/Mega class, ~2 cameras for a 7 m zone from a 5 m truss.
- **Projection:** Barebones = vertical canvas, rear projection to explore. Baseline = 2 floor projectors from the 5 m truss (short-throw needed), Hall 5 vertical.
- **LEDs:** addressable (WS2815 12 V), Art-Net node, driven from a 1-px-high texture.
- **Network:** dedicated show switch (PoE), separate from venue network, static IPs, two synced machines (Hall 4 + Hall 5).

---

## 7. Open questions that affect the code

- How Hall 4 and Hall 5 sync: each runs its own sim with shared input over the network, or Hall 4 streams state (Touch Out/In, OSC) to Hall 5?
- Rear projection on the vertical canvas: how does touch get detected through/on it (IR frame, depth camera behind, capacitive film)?
- Performance budget on the chosen show PC.
- ~~Which renderer is the show default.~~ Decided 28 Nov 2026: v9 (adaptive network); replaced 8 Dec 2026 by v10 (calm, hanging mycelium).
- Pre-baked data + live strands vs fully pre-rendered clips for interactions (try the first, decide on the results).
- 3D textures from a Script TOP (v4 free-particle field) and POP availability in our TD build (port plan section 4).
