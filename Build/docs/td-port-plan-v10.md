# TD port plan — v10 · hanging mycelium (8 Dec 2026)

Halim, 8 Dec: "Let's build this in TD, using these settings. No need to build the alternative versions (dashes, field, flow and pixels) for now. Use these settings as default."

Source: the browser study `reference/mycelium-3d.html` at commit dc4ef55 (growth fourth take + Halim's defaults). **When this plan and the study disagree, the study wins.** Working file: `polishing.toe`. It sits next to `render_v9` and becomes a new `loop` Source, `v10`, so v9 stays available.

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
| Bloom, output | Render TOP → Bloom TOP → `null_out_v10` | TD nodes. |

### Data textures (per segment, from the .npz)

| Texture | r g b a |
|---|---|
| `seg_p0` | start x y z, weight at start |
| `seg_p1` | end x y z, weight at end |
| `seg_d0` | network distance to K1–K4 at start |
| `seg_d1` | network distance to K1–K4 at end |
| `seg_da` | distance where a hypha hangs off its strand (mains: unused; the shader uses d0 / d1) |
| `seg_g` | growth clock, u at start, u at end, kind + 2 × rnd |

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

## 5. Phases (one commit each)

- **P0 — network in Python, checked:** done 8 Dec (`network_v10.py`, seed 7 identical to the study).
- **P1 — loader:** `render_v10` COMP, `V10Ext` loads the .npz into the 6 textures; check every texel against the file. Bake pulse (TD's Python runs `network_v10.py`).
- **P2 — draw:**
  - `geo_lines` + `mat_lines` with all segments fully lit, MAX blending, top camera as the study (fov 30, height so the 4 × 2.5 m canvas fills 1280 × 800).
  - Compare with a study screenshot.
- **P3 — lights:**
  - `V10StateExt` idle lights, breathing and deep-dark relocation, plus stone glow.
  - Arrays into the MAT.
  - Compare idle with the study.
- **P4 — touch:**
  - Hold, flash, ripples, pairs / routes.
  - Inputs from `op.Touch`, visitors from `op.Tracking`.
- **P5 — growth:**
  - Growth uniforms and touch fronts / band weights.
  - Compare the 20 s clip script with `media/renders/v10_compare_20s/15_growth_fourth_take.mp4`.
- **P6 — look:**
  - Colour per keystone, Bloom TOP, spores, sway, camera drift.
  - `loop` Source v10.
  - Control panel page.
- **P7 — performance:** at 60 fps at 1280 × 800 with 230k segments (the shader loops over 18 lights and 8 ripples per vertex: watch the GPU time).
