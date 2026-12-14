# TD port plan — v10 · hanging mycelium (8 Dec 2026)

Halim, 8 Dec: "Let's build this in TD, using these settings. No need to build the alternative versions (dashes, field, flow and pixels) for now. Use these settings as default."

Source: the browser study `reference/mycelium-3d.html` at commit dc4ef55 (growth fourth take + Halim's defaults). **When this plan and the study disagree, the study wins.** Working file: `finished.toe` (`polishing.toe` until 13 Dec). It sits next to `render_v9` and becomes a new `loop` Source, `v10`, so v9 stays available.

---

## 1. What gets built, and what does not

**Built (the study's default look):**
- **Lines style:** the network as fine lines with MAX blending, so each pixel shows its brightest strand.
- **Lighting:**
  - 10 breathing idle lights, placed at random spots in the volume for deep dark.
  - A stone glow under each stone.
  - A visitor light per tracked person.
- **Touch:**
  - Hold swell and flash.
  - One ripple through the volume per touch.
  - Routes between held stones.
- **Growth, fourth take:**
  - Main strands and roots grow out and draw back.
  - Hyphae fade in and out with them.
  - Touch grows the bands between held stones.
- **Colour per keystone:** soft palette, strength .7.
- **Projector (top) camera** with a slow drift.
- **Look:** bloom (Glow), depth fade, sway.
- **Spores:** dust in the air.

**Not built for now:**
- The styles Dashes, Field, Flow and Pixels.
- Background flow field.
- Gradient light.
- Light cores.
- Orbit camera: the projector needs only the top view.
- Auto demo: `controls` already has **Dummy Run**.

## 2. Split (same pattern as v9)

| Part | Where | Why |
|---|---|---|
| Network geometry (230k segments) | `code/python/growth/network_v10.py` → `code/data/networks/v10/<venue>_seed<n>.npz`, baked outside the frame loop | Changes only on Bake / New network. Pure Python, the study's generate() line for line. **Checked 8 Dec:** seed 7 is identical to the study (every attribute, max difference 0.0). Bakes in ~3.4 s with TD's Python. |
| Data textures | `V10Ext` → Script TOPs, RGBA32F, 1024 wide, texel i = segment i | Loaded once per network, as V9Ext. |
| Drawing | `geo_lines`: one 1 × 1 Rectangle SOP instanced per segment; `mat_lines` GLSL MAT | GLSL is needed: a quad has to be stretched between the two ends that live in textures, with a fixed pixel width (same reason as v9). The study's line vertex shader is ported almost as is. |
| Per-frame state (lights, touch, ripples, pairs, growth fronts) | `V10StateExt`, ticked by an Execute DAT; writes CHOPs | Small: 18 lights, 8 ripples, 4 stones, 6 pairs. Numbers only, no geometry. |
| Uniform arrays | GLSL MAT **Arrays** page, fed from those CHOPs (one sample = one array element, channels r g b a) | Node-based, no Python per uniform. |
| Bloom, output | Render TOP → Bloom TOP tuned to the study's UnrealBloom (11 Dec; was threshold + 5 half-size blur levels + weighted add) → sRGB lookup → `null_out_v10` | TD nodes. |

### Data textures (per segment, from the .npz)

| Texture | r g b a |
|---|---|
| `seg_p0` | start x y z, weight at start |
| `seg_p1` | end x y z, weight at end |
| `seg_d0` | network distance to K1–K4 at start |
| `seg_d1` | network distance to K1–K4 at end |
| `seg_da` | distance where a hypha hangs off its strand (mains: unused; the shader uses d0 / d1) |
| `seg_g` | growth clock, u at start, u at end, 2 × kind + rnd |

### State CHOPs → MAT uniforms (names as in the study)

- **Arrays:**
  - `uL[18]` (xyz + intensity) and `uLC[18]` (light colour): 10 idle lights, then 4 stones, then 4 visitors.
  - `uRip0[8]` / `uRipA[8]`: ripples.
  - `uPair[6]`, `uPD[6]`, `uBandW[6]`: one per stone pair.
  - `uKCol[4]`: colour per stone.
- **Vectors and scalars:**
  - Per stone (vec4): `uHold`, `uAge`, `uRip`, `uGT`.
  - The rest: `uTime`, `uR`, `uAmb`, `uTail`, `uDepthR`, `uExp`, `uFog`, `uSway`, `uTW`, `uColor`, `uCReach`, `uGrow`, `uGCyc`, `uGAmt`, `uGSpd`, `uGGlow`, `uRipV`, `uRipW`, `uRipPush`, `uVH`.

## 3. Inputs

- **Keystones:** `op.Touch` `null_out_touch` (`touched` per K1–K4) → press / release, as in render_v9.
- **Visitors:** `op.Tracking` `null_out_people`. In the main canvas, approaching = idle (memory). The study's visitor lights pull the idle lights toward people near the canvas edge. That behaviour is kept, but it only runs while someone is in the tracked area.

## 4. Defaults (custom parameters, pages V10 / Look / Growth / Lights)

| Group | Parameter | Default |
|---|---|---|
| Network | Seed | 7 |
| Network | Connections | 7 |
| Network | Hyphae | 1 |
| Network | Bottom branches | 1 |
| Lights | Idle lights | 10 |
| Lights | Breath | 7 s |
| Lights | Light reach | .36 |
| Lights | Darkness | .02 |
| Lights | Stone glow | .18 |
| Deep dark | Deep dark | on |
| Deep dark | Depth cue | 0 |
| Deep dark | Low lights | 1 |
| Touch | Touch weight | 1 |
| Touch | Ripple | 1 |
| Touch | Ripple speed | .7 |
| Touch | Ripple push | 3 cm |
| Look | Exposure | 1.4 |
| Look | Glow | .45 |
| Look | Depth fade | .55 |
| Look | Sway | 8 mm |
| Look | View drift | .2 |
| Look | Spores | on |
| Growth | Growth | on |
| Growth | Branch life | 125 s |
| Growth | Growing strands | 1 |
| Growth | Growth speed | 2.7 |
| Growth | Growth glow | 1.8 |
| Growth | Touch growth | .6 m/s |
| Colour | Colour per keystone | on |
| Colour | Colour reach | 1.2 m |
| Colour | Colour strength | .7 |

The most-used values also go on the `controls` panel (bound, as for v9).

## 5. Phases

- **P0 — network in Python, checked:** done 8 Dec (`network_v10.py`, seed 7 identical to the study).
- **P1–P6 built 8 Dec** in `polishing.toe` (`/project1/render_v10`, `op.RenderV10`), one pass:
  - **Loader:** `V10Ext` loads `code/data/networks/v10/poc_seed7.npz` into the 6 data textures + spores. Every texel was checked against the file (difference 0.0). **Bake** regenerates from the Seed / Connections / Hyphae / Bottom branches pars.
  - **Draw:** `geo_lines` (230,415 instanced quads) + `mat_lines` (the study's line shader), MAX blending, Render TOP 1280 × 800, 4× antialias, 16-bit float. `cam_top` is the study's projector view (perspective 30° vertical, height so the canvas fills the frame, View drift).
  - **State:** `V10Ext.Tick` (execute_tick) ports the study's tick: touch, ripples, routes, idle lights with deep dark, stone glow, visitor lights, colours, growth fronts. It writes 5 Script CHOPs → the MATs' Arrays page.
  - **Look:**
    - Bloom (11 Dec): one Bloom TOP per image (`bloom_v10`, `bloom_zone`), tuned to match the 18-node version below within ~1 / 255 on average: Pre-Black Level .353, Pre-Gamma .841, radius .112–.8, Threshold 0, S-Curve .438, Fill .625, Intensity = Glow × 1.411. The first Bloom TOP (8 Dec) failed because its Pre-Black Level stayed at .6.
    - Before (8–11 Dec), the study's UnrealBloom from TD nodes: half resolution, luminance > .35, 5 levels each half the size (Level TOP + Gaussian Blur sizes 4 / 8 / 11 / 14 / 18), weights .72 / .66 / .6 / .54 / .48 × Glow, added onto the render. Replaced a Bloom TOP, which gave no glow around small bright points (growing heads).
    - Line width .67 px at 1280 = the study's 1 px at 1920.
    - Orbit view (8 Dec): `cam_orbit` circling (0, .3, 0) like the study's auto-rotating orbit camera, canvas outline `geo_frame`; Look page View / Orbit speed / distance / height.
    - Edge reach (8 Dec): generator step 7 adds side branches from the bands out to the canvas border so the edges are not empty from the top; V10 par Edge reach (0–2, default 1, on Bake); 0 = the old network.
    - The study's output step, linear → sRGB, as a lookup ramp (pattern + expression CHOP → Lookup TOP), within .0016 of the exact curve. A plain gamma 2.2 was tried first and lifted the darkest lines 2× too much.
    - Spores (`geo_spores`).
    - Keystone rings (`geo_rings`, Circle SOP instanced from the stones CHOP).
  - **Output:** `loop` Source **v10** (now the default); `render_v10` only renders while selected.
  - **Checked:**
    - Idle looks like the study's (dark, soft coloured tufts under the stones).
    - K1 + K4 held → their band grows and lights.
    - K2 / K3 → swell, glow and ring.
    - 60 fps; render ~9 ms GPU + bloom ~2 ms on the dev laptop, with v9 off.
- **Controls panel (8 Dec):** page "Main canvas v10" on `op.Controls`, bound to every render_v10 setting.
- **Interaction zone (9 Dec), the study's step 8 in TD:**
  - **Generator:** `network_v10.py` step 8, identical to the study (seed 7: canvas 298,394 + zone 272,432 segments, every value equal; cross routes from the next-nearest stone since 9 Dec); every zone strand is one route stone → knot → dock and lands on the end of a canvas front reach (one network across the seam); `op.Output` Join Seam keeps both vignettes open on the shared edge. Saved Z-prefixed in the same `.npz`. V10 par **Zone network** (on Bake).
  - **Data:** the zone's segments follow the canvas's in the same 6 data textures (`table_info` rows `segments` / `zone`), so no new Script TOPs.
  - **Draw:** `geo_zone` + `mat_zone` (copies of `geo_lines` / `mat_lines`, same shader file): vector `uZone` = first segment, tint on, count. Arrays `uZS` / `uZC` (zone stones from `null_zstones`), zone rings `geo_zrings`. `cam_zone` = the projector view over the 4 × 3 m zone (canvas edge at the top of the image). `render_zone` + a copy of the bloom / sRGB post → `null_out_zone` (1280 × 960, the tracked_area surface).
  - **Lights:** 21 (10 idle, 4 stones, 4 visitors, 3 zone stones) with a reach per light (`uLK`, the lights CHOP's channel `k`; visitors × Visitor reach), also in `mat_spores`.
  - **Visitors:** the study's zoneUpdate in `V10Ext._zoneVisitors`: each tracked person in the zone keeps a light slot (by id) that follows their feet, breathes and eases out after they leave. Zone page: Render Zone, Zone colour, Visitor light / reach / breath.
  - **Output:** `op.Output` par **Tracked Area Source** (v10 zone network, default / render_feet); only the selected one renders. Controls: Feet page (source + zone settings), Main canvas v10 page (Zone network).
  - **Checked:** zone renders like the study's lit view; stub walkers light their patches; 60 fps with both renders (zone ~1.2 ms GPU, canvas ~1.8 ms).
- **Still open:**
  - The zone with real people (Kinect), through the single projector (`output/projector`, Show: Canvas + zone; 11 Dec).
  - Visitor lights with real tracking (the code reads `op.Tracking` `null_out_people`, not yet tested with people in the zone).
  - Side-by-side check against the study's 20 s clip.
  - Performance on the show Macs.

## Clear connections (11 Dec 2026, client feedback)
Ported from the study (switch **clear connections**): `V10Ext` (touch growth rules, invitation, meeting points per pair `_meetPoints`, ripple reach, meeting ripple) and `mat_v10_lines.glsl` (`uRipL`, `uMeet`, `uInv`, `uG[6..7]`: clear, link light, focus, link colour). Parameters on render_v10's Touch page and the control panel's Main canvas v10 page. Off = the old behaviour.
