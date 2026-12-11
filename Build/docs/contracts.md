# Data contracts

The fixed interfaces between features (see the A@W feature list, F1–F6). Every input
source (stub, prototype, show) writes exactly these formats, so nothing downstream
changes when the input does. Each feature is one COMP; its outputs are `null_out_*`
operators inside it, reached through the COMP's global shortcut (`op.Tracking`, ...).

## Space and units

- All positions in **metres**, never pixels. Pixels only appear inside output COMPs.
- **Floor space** (Hall 4 Baseline / Best Case — functionally identical): `x` across the
  7 m width, parallel to the back wall; `y` depth from the back wall (0) toward the
  corridor. Origin = the back-left corner of the main canvas. Two projected zones:
  - **main canvas** `y` 0–7: keystones and hanging stones live here; loop + network.
  - **tracked area** `y` 7–10: people are tracked here; visuals at their feet.
- **Canvas space** (Barebones wall, Hall 5): `x` along the canvas, `y` up from its
  bottom edge.
- Time in seconds.

```
  back wall (stands / green zone)
  y=0  +-----------------------------+   x ->  0 .. 7
       |  K1   H1   main canvas      |   projected: loop + network
       |        K2     (floor 7x7)   |   keystones K1-K4, hanging stones H1-H5
       |   K4        K3              |
  y=7  +-----------------------------+
       |  tracked area (3 x 7)       |   projected: feet visuals
  y=10 +-----------------------------+   people tracked here
          corridor (visitors arrive)
```

## Config (step 0) — `/project1/config`, `op.Config`

Loads `config/venue_<version>.json`. Custom par **Version** (poc / barebones / baseline /
bestcase / hall5), **Reload**. **poc** = the proof-of-concept floor: main canvas 4 × 4 m,
interaction zone 4 × 3 m in front of it (set by one Kinect v1 at 5 m tracking at 4 m).

| Output | Columns |
| --- | --- |
| `null_out_venue` (table) | `key, value` — version, hall, units, space_width, space_depth, rig_height, coordinates (the `led_*` keys were removed 11 Dec 2026, with LEDs out of the PoC) |
| `null_out_surfaces` (table) | `name, kind, x, y, w, h, output_w, output_h, projectors, layers` — floor versions: `main_canvas` (loop, network) and `tracked_area` (feet) |
| `null_out_keystones` (table) | `id, x, y, height, size, label` — static keystone positions; any number of keystones; `size` = radius in m (default 0.25) |
| `null_out_tracked` (table) | `x, y, w, h` — the tracked area |

## F1 Overhead tracking — `op.Tracking`

| Output | Columns |
| --- | --- |
| `null_out_people` (table) | `id, x, y, vx, vy, age` — one row per person, floor metres, velocity in m/s, age in s since first seen |

- `id` stays stable while a person is tracked; a new id after a loss.
- Source switch (stub / depth; the webcam source was removed 11 Dec 2026) inside the COMP; the table never changes shape.
- **Kinect (depth)** source: reads a depth image in **metres** through the `Depth TOP` par (now `/project1/renderselect1`: Render Select, buffer 1, of the Freenect TOP `Freenect1` with Depth Output = Meters). Empty-room background in `config/depth_background.npy` (Capture Background). Mount = overhead (show) or front (desk test).

## F2 Projection at feet — `op.Feet`

| Output | What |
| --- | --- |
| `null_out_feet` (TOP) | feet visuals layer for the **tracked_area** surface (its output resolution), transparent background |

## F3 Touch detection — `op.Touch`

| Output | Columns |
| --- | --- |
| `null_out_touch` (table) | `id, touched, held` — one row per keystone in config order; `touched` 0/1; `held` = seconds since the current touch started (0 when not touched) |

- Keystone positions are NOT in this table: they come from `op.Config` (`null_out_keystones`), joined on `id`.
- Show input: ESP32 OSC `/keystone/<id>/touch` (0/1) and `/keystone/<id>/value` (0–1 raw level).
- Desk input (26 Nov): the same addresses as text lines over USB serial, 115200 (`/keystone/K1/touch 1`), read by `touch/serial_keystones`. Back over the same cable: corridor LED frames `0xA5 0x5A n (r g b)×n checksum` from `leds` (USB Strip).

## F4 Networking — `op.Network` (removed 11 Dec 2026: render_v10 has its own connection logic; kept here as the original contract)

| Output | Columns / what |
| --- | --- |
| `null_out_connections` (table) | `a, b, kind, strength, age` — one row per active connection between keystones `a` and `b`; `kind` = `pair` (both touched, grows from both stones) or `reach` (only one stone touched: grows from `a` toward `b` only, one reach toward every other keystone, or only the nearest with Reach To = Nearest); `strength` 0–1 = how far it has grown (1 = joined; shrinks after release); `age` in s |
| `null_out_network` (TOP) | connection visual layer for the **main_canvas** surface, transparent background. Visual = **off** (default, transparent: the keystone strands are drawn by `op.RenderV2` in the loop layer for now) or **stub** (debug lines + keystone rings) |

Connection rules live in one place (a Python extension in this COMP) and are written down in `docs/decisions.md`.

## F5 Addressable LEDs — `op.Leds`

| Input / output | Columns / what |
| --- | --- |
| `led_map` (table) | `id, group, index, x, y` — every LED with its position in floor metres; `group` = `corridor` / `keystone` / `hanging`, `index` counts within the group. Built from the venue config (`led_*` keys, keystones, hanging stones) + the Layout pars |
| `null_out_pixels` (CHOP) | `r, g, b` channels 0–1, one sample per LED in `led_map` order |
| `dmxout_artnet` (Art-Net) | `null_out_pixels` packed as one channel per universe (`null_dmx`: `u<universe>`, 510 slots = 170 RGB LEDs, 0–255, Colour Order), Packet Per Channel; `dmx_routing` (`channel, net, subnet, universe`). Blocks never share a universe, in order: corridor left, corridor right (each from the gap outward), keystone rings, hanging rings. Universes count up from Start Universe; Node IP, Rate (≤ 44 Hz), Max Level on the Art-Net page |
| `null_preview` (TOP) | testing only: corridor-only map → a strip view (corridor left to right, exit gap in the middle, one band per LED); with stone rings on → a top-down floor view |
| Corridor | `signal` (default) = White Level, with a dark signal now and then (every Signal Min–Max s or Signal Now) running along both strips, mirrored, inward toward the gap or outward; `canvas` = a band of the main canvas (the first stub) |
| Mode (canvas-sampled LEDs) | `loop` = the main canvas (loop + network) sampled at each LED; `reactive` = + touched keystones pulse to white (no accent colour), brightness drops to Idle Brightness when the state is idle |

- Corridor strips (indicative until the strip route is drawn): along the corridor edge (`y` = space depth), either side of the exit gap, centred on the space width. `index` runs from the gap outward, left side first. Baseline at 30 LEDs/m: 2 × 375 LEDs = 6 universes (170 + 170 + 35 per side).
- Keystone / hanging-stone LEDs: a ring around each stone, sampling the canvas under it. **Skipped for now** (Layout switches Keystone LEDs / Hanging LEDs, off): the map is corridor only.

## F6 Loop projection — `op.Loop`

| Output | What |
| --- | --- |
| `null_out_loop` (TOP) | background layer for the **main_canvas** surface, opaque. Source: **v10** (default: `op.RenderV10` `null_out_v10` live) or off (black). The noise and movie sources were removed 11 Dec 2026. Brightness 1 |

## Experience states — `op.State` (removed 11 Dec 2026: nothing visual read it; kept here as the original contract)

The installation's mood, read by visuals and LEDs. Computed from people (F1), touch (F3)
and connections (F4); rules and timings live in one Python extension with custom pars.

| Output | Columns |
| --- | --- |
| `null_out_state` (table) | `key, value` — `state` (one of `idle`, `approaching`, `interacting`, `network`, `leaving`), `index` (0–4 in that order, handy for Switch ops), `previous`, `since` (s in this state), `people`, `touched`, `connections` |

Rules (checked in order, first match wins; a new state must hold for **Debounce** s):
`network` a pair has joined (strength ≥ **Join Level**) → `interacting` any keystone touched →
`leaving` connections still shrinking, or quiet for less than **Idle Delay** s after activity →
`approaching` people in the tracked area → `idle`.

## Growth core — `op.Growth` (P2: pre-baked network as textures)

Loads one pre-baked network `code/data/networks/<Venue>/<Seed>.npz` (written by
`code/python/growth/bake_bank.py`, deterministic, git-ignored: rebuild with the Bake pulse).
Pars: Venue (follows `op.Config` Version), Seed, Load, Next (next file in the bank), Bake.

Every texture is `rgba32float`, **1024 texels wide**, one row per 1024 items; item `i` is at
`texelFetch(tex, ivec2(i % 1024, i / 1024), 0)`. Padding after the last item is 0, except the
birth / sA column (w) = 1e9, so padding never becomes visible. Positions are in the
**generator frame** (metres, canvas centred on the origin, x across, y up = thickness,
z = depth from the back wall); floor x = cx + w/2 + X, floor y = cy + h/2 + Z (canvas from `null_out_net`).

| Output | Texel (r, g, b, a) |
| --- | --- |
| `null_out_lines_a` / `_b` | v2 line segment start / end: x, y, z, birth |
| `null_out_lines_c` | level (0 link … 2.5 flower stem), seed, kind, anchor |
| `null_out_dots_a` / `_c` | flower + hub dots: x, y, z, birth / size, seed, kind, 0 |
| `null_out_pts` / `null_out_info` | skeleton for v4 (links, then hyphae): x, y, z, birth / path start, path length, weight, G |
| `null_out_part_a` / `_b` | v2 dust specks riding the links (made on load): path start, path length, u0, speed / offset x, y, z, seed |
| `null_out_strand_a` / `_b` | strand segments (keystone pairs, then visitor strands): x, y, z, sA (birth units from end a) at start / end. The main strand (level 0) is stored 3× per segment (offsets 0, ±6 mm), drawn like the web's links |
| `null_out_strand_c` | sB at start, sB at end, strand index (row in `strand_pairs`), level (0 strand, 1 hypha) |
| `null_out_field_a` / `_b` | v4 attraction field, (nz, ny, nx) cells of 6.5 cm over the container; the ny horizontal slices tiled in a grid of ceil(√ny) columns (cell (x, y, z) at texel ((y mod cols)·nx + x, (y div cols)·nz + z)): vector to the nearest skeleton point + its birth / flow direction (one way per link, random per link; hyphae outward) + weight (links 1, hyphae 0.6) |
| `null_out_net` (table) | `key, value`: file, seed, venue, max_birth, counts, `strand_pairs` (e.g. `K1-K2 …`, strand index order), `strand_T`, H, canvas |

**Clocks (P3, `ClockExt`, Clock page).** No Python per frame in the renderers: they read these.

| Output | Channels |
| --- | --- |
| `null_out_clock` (CHOP, 1 sample) | `grow_t` (a point shows once grow_t ≥ its birth), `max_birth`, `mode` (0 grow, 1 hold, 2 fade), `mode_time`, `scatter` 0–1 (v4), `seed`, `time` (s, wraps hourly), `hx`, `hy`, `hz` (container half size), `visitors` (claimed visitor anchors), `ring_seg`, `ring_dot` (feet ring block sizes), `fx`, `fy`, `fz` (v4 field cells), `npts` (skeleton points), `life`, `fade_len` (birth units: a part of the idle web fades out between age life and life + fade_len) |
| `null_out_strands` (CHOP, 1 sample per strand, `strand_pairs` order) | `ga`, `gb` (birth units grown from end a / b; a strand point shows where sA ≤ ga or sB ≤ gb; −1 = nothing), `fade` (opacity 0–1; always 1 for keystone strands), `hide` (birth units hidden from end a: the part inside a feet ring; 0 for keystone strands), `T`, `strength`. The renderers read the first four as a vec4 texture buffer |
| `null_out_rings_a` / `_b` (CHOP, 12 samples, newest first) | feet ring slots, one per person: `x`, `y`, `z` (the person's smoothed position, generator frame), `angle` (radians: the ring's front, local −z, turned along the branch) / `variant`, `g` (ring clock, birth units), `fade`, `active` |
| `null_out_ring_a` / `_b` / `_c`, `null_out_ring_dots_a` / `_c` (TOPs) | feet ring variants in local coordinates (visitor at 0, front −z): x y z birth / level, seed, kind, variant; variant v at v × `ring_seg` segments (v × `ring_dot` dots), padding birth 1e9 |
| `null_out_strandoff` (CHOP, 1 sample per strand) | `ox`, `oz` (m: how far a visitor branch's base is pulled toward its person's ring), `drag` (birth units along the branch over which that pull fades out), `pad` |
| `null_out_dust` (CHOP, 16 samples) | dust slots for the strands that are grown now (most grown first): `start` (first main-strand segment), `nseg` (segment j is at start + 3j), `strand`, `active` |

- Idle cycle (25 Nov: **fade, don't shrink**): the growth clock just keeps running at Speed. Every part of the web shows once the clock passes its birth and fades out **Lifetime** (16 s) after it, over **Fade Length** (4 s), so the fade sweeps through the network in the order it grew (root first). When the last tip has faded the next network of the bank grows (Auto Cycle, Cycle Bank). Fade Now skips ahead to the fade; Scatter / Gather is a manual v4 effect. Auto off: it grows and stays. Keystone / visitor strands and rings keep their own clocks (not faded by this).
- Strands from `op.Network` connections: reach a→b at strength s → ga = s·T; pair → ga = gb = s·T/2. A growing pair never pulls a side back; otherwise a side slides back at most at Network Shrink Speed.
- **Visitor strands** (Visitors page): after the keystone pairs, `strand_pairs` holds `('V000', 'H<hub>')` …, one per point of a grid across the **interaction zone** (`visitor_anchors`, every `network.visitor_spacing` m = 0.33 on the PoC: 12 × 9 = 108; at the top of the volume, at the visitors' feet). Each runs from that point across the canvas edge to the hub nearest to where it enters the canvas, at least `network.visitor_reach` m inside (PoC 1.2). Every person in `op.Tracking` `null_out_people` claims the grid point under their feet (switches only when another is **Follow Margin** 0.35 m closer). A claimed strand grows from the feet at **Visitor Speed** 1.2 birth units/s and keeps growing while they stay, up to its hub; unclaimed it keeps its length and **fades out** over **Fade Time** 3 s, then resets (claimed again while fading: fades back in and grows on). ga = grown length, gb = −1, strength = ga / T. `null_out_clock` `visitors` = claimed points. Drawn by `op.RenderV2` on both surfaces (canvas part in `null_out_v2`, zone part in `null_out_zone`).
- **Feet rings** (Halim, 25 Nov): every visitor gets a **ring of mycelium around their feet** (one of `network.feet_rings` = 6 baked variants, radius 0.27–0.34 m, `network_gen.feet_ring`). It **follows them smoothly** (**Ring Follow** 8 /s; ≤ 0.15 m lag while walking) and turns so its front points along their branch. It grows once, from the back around both sides at **Ring Speed** 1.5 birth units/s; when the halves meet at the front (~1.3 s) their branch starts there (its part inside the ring is hidden). The branch's base is **dragged along** with the person (`null_out_strandoff`: offset person − grid point, fading out over **Drag Length** 0.9 m along the branch), so ring and branch stay joined while they walk. Once they're **Follow Margin** 0.5 m closer to another grid point, a new branch grows from the ring and the old one fades. When they leave, their ring fades where they were. Drawn by `op.RenderV2` (`geo_rings`, `geo_ringdots`). The old stub rings + heading pointer are `op.Feet` Visual **stub** (default **off**).

## v2 renderer — `op.RenderV2` (P4)

Draws the baked network from `op.Growth` (textures + clocks; no Python per frame). Top view,
orthographic, covering the main canvas (back wall at the top of the image).

| Output | What |
| --- | --- |
| `null_out_v2` (TOP, main canvas output resolution) | idle network (lines, flower + hub dots, dust riding the links) + live keystone strands, all white (no accent colour, no signal waves), with the prototype's glow (blur at 1/4 and 1/8), tone curve (1 − e^−x), vignette, gamma 0.9; opaque black background |

- V2 page: Idle Network (lines / dots / dust on or off), Keystone Strands (on / off: all strands and their dust), Gain 0.5, Depth Fog 0.85 (over the volume's thickness), Dust 0.5 (web and strands), Strand Gain 1, Glow 0.55, Vignette 1, Resolution (from the main canvas surface).
- Depth (25 Nov): **Perspective** 0.6 (0 = orthographic; the camera comes closer and widens its angle so the mid plane still fills the canvas), **Camera Drift** 2.5° at **Drift Speed** 2 cycles/min (parallax), **Depth Blur** 12 px (the deep half of the volume is rendered separately at half size and blurred, blended smoothly by height; 0 = off).
- The two toggles are there to render the **idle loop** (idle only) and the **live strands** (strands only) separately.
- `null_out_zone` (TOP, tracked area output resolution): the same strands seen over the interaction zone, so visitor branches start at people's feet. `cam_zone` has the **same eye** as the canvas camera (height, lens, drift) with its view window shifted down onto the zone (Window Y = −(zone centre − canvas centre) / zone depth), so a branch crossing the boundary lines up between the two projectors. Same near/deep layers and glow as the canvas; draws only the strands. Vignette is 0 by default (it would darken both surfaces along the seam).

## v4 renderer — `op.RenderV4` (P5–P6)

The prototype's v4 "Growing field" on the same core: the idle network as particles with
trails. Uses `op.Growth` textures + clocks and `op.RenderV2`'s cameras (perspective, drift).

| Output | What |
| --- | --- |
| `null_out_v4` (TOP, main canvas output resolution) | **free particles** drifting through the volume and flowing in **currents** along the grown branches (baked field `null_out_field_a` / `_b`), optionally **bound particles** riding the skeleton (`null_out_pts` / `_info`; off by default), both as 1–2 px point sprites into a fading **trail** buffer; keystone / visitor strands and feet rings drawn on top with `op.RenderV2`'s layers (no trails); same glow + tone curve as v2 |

- V4 page: Bound particles (off by default since 25 Nov), Free particles, Keystone / Visitor Strands (on / off), Trails 0.82, Particles 0.5, Strand Thickness 0.12 m, Depth Fog 0.85, Noise Scale 1.6, Glow 0.55, Vignette 0, **Particle Density** 0.6 (1 = the prototype's 196 608 bound + 262 144 free; gain is divided by it), **Current Speed** 0.45 m/s, **Current Width** 0.35 m, **Seeding** 0.35.
- **Currents** (25 Nov, Halim: don't clump the particles onto the branches): free particles drift on noise; inside a lane of Current Width around a grown, living branch they are carried along it at Current Speed (each link flows one way along its whole length, hyphae outward; baked in `field_b`), with only a gentle drift toward the middle of the lane. At a branch end the current runs out and particles disperse. A share of respawns (Seeding) starts on a living branch. Faded parts of the web stop carrying.
- **Mode** (V4 page): **currents** (above) or **corridors** (25 Nov, Halim: a full flow field the mycelium cuts through, particles flowing around it; reference teamLab's flowing particle water). In corridors mode a laminar stream crosses the canvas (**Flow Angle**, 180° = from the visitors toward the back wall; **Meander** 20° of gentle bending; **Flow Speed** 0.35 m/s), entering at the upstream edge and leaving at the other side. Every grown, living branch is an obstacle of **Corridor Width** (0.08 m, distance measured from above): near it **Corridor Deflect** (0.85) of the motion into it is turned along it, so the streamlines bend and crowd along the mycelium like wood grain around a knot; the rest carries the particle across, invisibly (the network's closed loops would otherwise trap the flow). **Corridor Rim** brightens the crowded streamlines along the walls. Obstacles appear with growth and dissolve with the lifetime fade. **Haze** = the field's brightness (≈ 2 here: with long trails an even flow is faint).
- Particle state lives in float textures updated each frame by GLSL TOPs with feedback (`glsl_bound_update`: u along the skeleton + offset; `glsl_free_update`: position + life, plus a second buffer with each particle's brightness on a strand). A new network resets the bound particles (they index the skeleton).
- Only the renderer chosen in `op.Loop` Source draws (Render TOPs' Render switch), so the other costs nothing. The interaction zone stays the v2 zone image (`op.RenderV2` `null_out_zone`).

## Layers per surface (bottom → top)

- **main_canvas:** `null_out_loop` (F6) → `null_out_network` (F4)
- **tracked_area:** `op.RenderV2` `null_out_zone` (feet rings + visitor strands) → `null_out_feet` (F2: Visual off by default, stub rings for debugging)

Composited in the output COMP (`/project1/output`, `op.Output`), one output TOP per surface.
The loop stays darker / lower in contrast so the network reads.

| Output | What |
| --- | --- |
| `null_out_main_canvas` (TOP) | projector image for the main canvas: `null_out_network` over `null_out_loop` |
| `null_out_tracked_area` (TOP) | projector image for the tracked area: `null_out_feet` over the zone strands (`op.RenderV2` `null_out_zone`) |
| `null_out_test` (TOP, 1280 × 1280) | test / demo view: every surface to scale where it sits on the floor, the corridor LED strip (`op.Leds` preview) along the bottom, and a panel with the live state, counts, touched keystones, connections and LED / Art-Net status. Not for projection (removed 11 Dec 2026, with its info panel) |
