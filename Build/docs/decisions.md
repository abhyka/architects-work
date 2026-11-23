# Decisions log

## 2026-11-19 — Visual direction: growth drives a particle flow field
- **Chose:** the hybrid approach (option 3). A growth skeleton (later space colonization, in metres) is turned into a *guide field* texture (vector to the nearest strand + strand direction). GPU particles move through a flow field made of curl noise (dust), a pull toward the strands, and a push along them.
- **Why:** matches the reference clip (dense glowing ribbons inside loose dust). It also maps onto the experience: idle = dust, interaction = dust gathers into strands, leaving = strands break up into dust. The growth core only produces the skeleton, so inputs and venue versions stay swappable.
- **First step:** a look test (`sketch_flow`) with hand-placed fake strands (`code/glsl/sketch_flow/glsl_guide_pixel.glsl`) and the particle shader (`code/glsl/sketch_flow/geo_particles/glsl_advect_compute.glsl`). Neither has been compiled in TD yet.
- **Not yet decided:** POPs vs a TOP-based particle sim (starting with POPs), the particle count budget, and how the strands look when they grow and shrink.

## 2026-11-19 — sketch_flow built in start.toe (POPs)
- **Built:** `/project1/sketch_flow` — `glsl_guide` → `null_guide` (1280 × 549, 32-bit float); `geo_particles` = `seed_points` (200k random points on 7 × 3 m) → `feedback_particles` → `glsl_advect` → `null_particles`; ortho `cam_main` (width 7 m, centred at 3.5, 1.5) → `render_particles` (16-bit float) → `null_out`. Shader DATs sync from the files on disk.
- **Measured:** 60 fps; advect ≈ 0.05 ms GPU. After ~10 s, 57 % of particles sit within 10 cm of a strand (13 % if spread randomly) and 37 % within 2 cm.
- **Look problem found (fixed below):** the pull is too strong relative to the noise, so strands collapse into hard 1-px lines with very bright dots at the tips (up to ~400 particles per pixel), and the dust is very faint. Needs tuning (strand width/falloff, tip handling, tone mapping) before it reads as ribbons.

## 2026-11-19 — sketch_flow look pass: from "moving lines" to a network
- **Problem:** particles collapsed onto 3 thin lines, piled up at the tips, dust was barely visible. Read as "a couple of moving lines", not mycelium or a flow field.
- **Changes:**
  - *Guide* (`glsl_guide_pixel.glsl`): each main strand now grows 9 side branches, each with 3 short hairs (hash-generated, `uSeed` picks a layout). B/A store direction × strength (main 1, branch 0.7, hair 0.45), fading to 0 over the last 35 % of every strand so particles let go at tips.
  - *Particles* (`glsl_advect_compute.glsl`): inside a strand's band particles flow along it and keep their sideways offset (parallel fibres); the band tapers with strength; pull only beyond the band edge. 60 % of respawns are dropped onto a nearby strand so strands stay full. Uses `TDIndex()/TDNumElements()`; noise clock from a Speed CHOP (`null_clock`) instead of frame/60. ASCII only.
  - *Trails* (`glsl_trail_pixel.glsl`, feedback TOP, decay 0.94) make motion readable as streamlines.
  - *Look* (`glsl_look_pixel.glsl`): tone map `1 - exp(-v·exposure)`; faint trails take the blue accent, dense cores go white.
- **Rejected:** strong pull to the centre line (collapses to 1-px lines); capturing dust only (strands drain their surroundings and go dark).
- **Open:** bright specks at some branch tips; strand density vs dust balance is a taste call for the visual pass with Irina; guide shader costs ~24 ms GPU per cook (fine while static, too slow to recompute every frame once growth is live).

## 2026-11-19 — sketch_flow tuning: strands fill up, hot spots gone
- **Measured before:** main-strand root band 5.6× brighter than mid-strand; hot spots (top 0.1 %) sat 2–10 cm from strands on weak branches/tips; strand cores only 1.2× brighter than dust, so strands read as dark channels with bright rims.
- **Changes (`glsl_advect_compute.glsl`):**
  - On-strand respawn tries up to 6 random spots and keeps the first within `uSnap` (0.12 m) of a strand with strength > 0.3. Spreads supply evenly along strands instead of funnelling empty areas onto strand ends.
  - Pull toward a strand is scaled by strength, so fading hairs and tips no longer draw particles in to stall at the band edge.
- **Measured after:** strands ≈ 6× dust (0.18 vs 0.03), root 2× mid, max pixel 18 (was 28), 60 fps.
- **Open:** a few short hard white edges where branch bands meet; taste calls (fibre thickness, dust amount, trail length) for the visual pass.

## 2026-11-19 — growth COMP: two idle prototypes (hyphal tips vs space colonization)
- **Built:** `/project1/growth` (parent + global shortcut `Growth`). Python on disk in `code/python/growth/`:
  `network.py` (shared nodes/parents/fusions, spatial grid, die-back from the tips, pipe-model thickness, segment export),
  `algo_hyphae.py`, `algo_colonize.py`, `GrowthExt.py` (extension: steps at `Steprate` Hz, exports segments).
  `script_segments` (4096 × 2 float texture) → `glsl_field` (`code/glsl/growth/glsl_field_pixel.glsl`, 448 × 192) → `null_out_field`,
  same format as the fake guide. `sketch_flow` has a **Guide Field** menu (fake / grown) feeding `switch_guide`.
  Custom pars on growth: Algorithm, Play, Reset, Speed, Steprate, Maxnodes, Seed, Canvasw, Canvash.
- **Measured:** both run under ~2 ms Python per step (20 Hz), field shader < 1 ms GPU at ~1500 segments, 60 fps.
  Both reach the 1500-node budget in 15–40 s and then keep cycling (die-back vs regrowth) without going blank.
- **Bugs fixed on the way:** tips were keyed by node, so a fork overwrote the continuing tip (no real branching) → tips now have their own ids. Fresh side branches fused with their own sibling (tiny loops) → a branch must grow 4 pieces before it may fuse.
- **Comparison** (`docs/2026-11-19_growth_compare.png`, top = hyphae, bottom = colonization, at 20/40/60 s):
  - Hyphae: long winding rope-like lines filling the canvas, few visible branches, small curls. Doesn't read as branching yet.
  - Colonization: clear dendritic structure (trunks thinning into side branches), patchy spread. Closer to "grow, split, turn". Some comb-like rows of parallel stubs next to food clusters.
- **Open:** pick a direction; particle settings (`uWidth`, `uCapture`) were tuned for the sparse fake network and smear on the denser grown one; full-res field cost once segments go above a few thousand (jump flood).
- **Fix (same day):** `script_segments_callbacks` threw "Cannot use an extension during its initialization" on every re-init (project load, code edit): the scriptTOP cooked while GrowthExt was still being created. First network is now built in `onInitTD`, and the callback (now on disk, `code/python/growth/script_segments_callbacks.py`) skips quietly while the extension re-initializes. Note: `get_errors` doesn't report Python script errors; check `op.scriptErrors()` too.
- **UX (same day):** sketch_flow's **Sketch** page is now the one place to drive the test: Guide Field, plus Growth Algorithm / Play / Speed / Seed **bound** to the growth COMP (change either, both follow), and a Reset Growth button that also clears particles and trails (`code/python/sketch_flow/parexec_sketch.py`). The sketch_flow tile in /project1 shows the live output (`opviewer = ./null_out`).

## 2026-11-19 — growth drives the flow field as vectors (not masks)
- **Feedback (Halim):** keep both algorithms; both too wiggly; too many swirls (neither algorithm makes swirls); particles looked glued to / masked by the branches instead of the network driving a flow field.
- **Changes:**
  - *Calmer growth:* hyphae `WANDER` 0.55 → 0.18, `AVOID` 2.5 → 1.2; colonization `JITTER` 0.25 → 0.05 plus `MOMENTUM` 0.6 (blend with the branch's current direction, no zig-zag toward each food point).
  - *Field* (`glsl_field_pixel.glsl`): every segment pushes the flow along its direction (root → tip); each pixel blends all pushes weighted by `thickness × exp(-distance / uReach) × length`. Output RG = flow vector (length ~1 near branches, fading far away), BA = vector to the nearest branch.
  - *Particles* (`glsl_advect_compute.glsl`): follow the field (`uFlow`), gentle gather toward the nearest branch (`uGather`, `uGatherR`), faint large-scale drift (`uDrift` 0.03) instead of curl-noise swirls. Removed bands, capture, pull and on-strand respawn.
  - *Fake guide retired:* its format no longer matches. `glsl_guide` and the Guide switch are removed from sketch_flow; the shader stays in git (`code/glsl/sketch_flow/glsl_guide_pixel.glsl`).
- **Rejected:** capture bands around branches (reads as masking); strong curl noise (swirls the network doesn't have).
- **Result:** both algorithms now read as a flow field shaped by the network (long smooth flow lines, no masking, almost no swirls), 60 fps. Branches show only as faint brighter seams, so the network itself reads weakly; balance to tune with Irina.
- **Controls on sketch_flow's Sketch page:** Flow Speed, Gather to Branches, Gather Reach, Background Drift (drive `glsl_advect`), and Field Reach (bound to `growth.par.Reach` → `glsl_field` `uReach`).

## 2026-11-19 — white look + field visualisation
- **White:** `glsl_look`'s accent colour (`uAccent`) set to white, so faint trails and cores are both white. The accent mechanism stays for later.
- **Field view:** new `glsl_view` (`code/glsl/sketch_flow/glsl_view_pixel.glsl`) is the last step before `null_out`. sketch_flow's **View** menu: Particles / Flow field / Field over particles. Field view = faint grey backdrop (flow strength), grid of short lines (direction, dot = head, longer/brighter = stronger), white lines = branches.
- **First finding from the view:** the direction lines barely follow the branch next to them; they show broad averaged directions. Each pixel blends every segment within ~`uReach` (0.35 m, exponential falloff, weighted by length), so many segments outvote the closest one. Likely why branches read so faintly in the particles. Next: a sharper kernel (e.g. inverse-square or gaussian) and/or lower Field Reach.

## 2026-11-19 — reaction-diffusion prototype (target look: teamLab-style RD reference)
- **Why:** Halim shared a reference (white outlined labyrinth stripes breaking into ring-spots at patch edges, black voids) and said its placement, movement and style are what we want. Particles read as fur/smoke; the network barely showed.
- **Built:** `/project1/rd` (shortcut `RD`): `constant_init` → `feedback_rd` → `glsl_rd_sim` (Gray-Scott, `Steps` passes per frame, 1280 × 549, 32-bit) → `null_rd_state` → `glsl_rd_draw` (outlines) → `null_out_rd`. Shaders in `code/glsl/rd/`.
  - The growth field sets feed/kill per pixel: near branches → stripes, edge of `Spread` → spots, far → dies out. So the pattern spreads where the network grows and retreats where it dies back.
  - Diffusion is anisotropic along the flow (`Aniso`, "Comb Along Flow") so stripes line up with the flow; `Drift` moves the pattern slowly along it. Sparse seeding where the pattern can live.
  - Outlines: a constant-pixel-width line where B crosses `Level` → stripes become double-lined tubes, spots become rings.
  - sketch_flow View menu: + Reaction-diffusion, + Field over reaction-diffusion. RD controls bound onto the Sketch page; Reset Growth also resets RD.
- **Measured:** 12 steps/frame = 3.4 ms GPU, 60 fps, stable (no NaNs).
- **First look:** very close to the reference (labyrinth core, spot fringe, voids). Artefact: solid grey bands along main branches at `Aniso` 0.6 (cross-flow diffusion too low there) → trying 0.3.
- **Debugging the flat grey bands along trunks (same day):** not the anisotropy amount, not the core feed/kill (tried 0.0545/0.062 → 0.037/0.060), not the zone width. Cause: diffusion was sampled along/across the flow with **bilinear** reads, which blends the centre pixel in for diagonal directions and quietly weakens diffusion there; the pattern fell into a solid B-rich state. Fix: classic 3×3 Gray-Scott Laplacian with exact pixel reads, plus combing as a zero-sum correction built from the same reads (`0.25·a·(∂²along − ∂²across)`). Bands gone at Aniso 0 and 0.5.
- Also: single-pixel seeds died out → seed ~3 px discs (A 0.5, B 0.25) on an 8 px grid. Zones: stripes above life 0.55, spots 0.12–0.35 → nothing.
- **Current defaults:** Steps 12, Spread 0.35 m, Aniso 0.5, **Drift 0** (drift reads the state off-centre → bilinear blur again; needs a different method), Level 0.22, Width 1.3 px.
- **Open:** combing is subtle (mostly free labyrinth); stripe direction vs flow not clearly confirmed; slow motion without drift; pattern covers most of the canvas while the network is dense.

## 2026-11-19 — RD as movement reference only: core + explorers, canvas-relative
- **Feedback (Halim):** don't implement reaction-diffusion; use its *movement* as reference. The mycelium network should live in the middle and constantly reach out toward the edges to "check", then pull back. Canvas isn't uniform: respect the aspect ratio.
- **Changes (shared base `network.py`):** canvas-relative space `rnorm()` (an ellipse fitted to the canvas: 0 centre, 1 edge in every direction); `lifespan(r)`: still branch ends live `LIFE_CORE` 60 s in the core and `LIFE_EDGE` 2.5 s near the edge, so explorers touch the edge and retract; `edge_point()` picks goals evenly by length along the reach oval (more to the long top/bottom edges); `RETRACT_RATE` 80/s.
  - *Colonization:* core food appears inside the core oval (`CORE_FOOD_RATE`), capped at `CORE_SHARE` 55 % of Max Nodes; explorer **trails** of food run from the core rim to an edge goal, widening and fanning into fingers at the end, and rot after 12 s.
  - *Hyphae:* core tips wander inside the core and turn back at its rim; explorers start from the core node facing their goal, steer to it, fan into fingers further out, stop at the reach oval.
  - *Live controls* on growth and the Sketch page: **Core Size**, **Edge Reach**, **Explorers per Second** (canvas-relative 0–1). GrowthExt pushes them every tick.
- **Result (offline time-strips):** colonization does what was asked: dense middle, radial branches reaching the reach oval with fingers, outline changing every few seconds (95th-percentile reach breathes 0.87–0.93). Hyphae doesn't yet: explorers wander in long loops; stronger goal steering made straight spokes with hairpin loops (reverted). Hyphae needs a rethink of explorer branching.
- **RD COMP:** kept in place for comparison, not developed further.

## 2026-11-19 — branches drawn as lines
- **Decision (Halim):** draw the network itself as lines (instead of only through the particle flow).
- **Built:** `/project1/lines` (shortcut `Lines`): `script_lines` (Script CHOP, `code/python/lines/script_lines_callbacks.py`) turns GrowthExt's segment array into one instance per segment (centre, angle, length + width, width, brightness) → `null_lines` → `geo_lines` instances a unit rectangle (white constantMAT, instance colour = brightness) → ortho `cam_lines` matching the canvas → `render_lines` (1280 × 549, 8× anti-alias) → `null_out_lines`.
  - Width and brightness follow branch strength: **Trunk Width** 0.022 m (~4 px) → **Tip Width** 0.004 m, **Taper** shapes the falloff, **Trunk/Tip Brightness** 1.0 / 0.45. Segments are drawn `width` longer than they are so joints overlap without gaps.
  - sketch_flow View menu: + **Branches** (now the default) and **Field over branches**; line controls bound onto the Sketch page.
- **Soft glow (same day):** chose glow over hollow tubes / growing-tip highlight / rounder joints. `bloom_glow` (Bloom TOP, output input + bloom) sits between `render_lines` (now 16-bit float) and `null_out_lines`. **Glow** → bloom intensity (0.6), **Glow Size** → max bloom radius (0.5, min radius tied to half of it), pre-black level 0.2 so thin grey tips glow too. Both bound on the Sketch page. Side effect: tips get almost as bright as trunks; lower Glow or Tip Brightness to bring the contrast back.

## 2026-11-19 — fluid background (brief palette), network cuts through it
- **Idea (Halim):** a fluid background with the network growing on top, cutting through it (reference: glossy, iridescent GPU fluid driven by body tracking). Chose the **brief palette first** (black, deep blue, white highlights); colourful version only with Irina/client sign-off.
- **Built:** `/project1/fluid` (shortcut `Fluid`), shaders in `code/glsl/fluid/`. Stable-fluids solver at 640 × 275:
  `feedback_vel` → `glsl_fl_vel` (advect, network push along branches = **Network Push**, 4 drifting **stirrers** = **Stirrer Push**, branches as walls) → `glsl_fl_div` → `glsl_fl_pressure` (Jacobi, **Pressure Passes** 30, warm-started from `feedback_pressure`) → `glsl_fl_project` (subtract pressure slope, walls, speed cap) → `null_vel`.
  Dye at 1280 × 549: `glsl_fl_dye` (R body dye from stirrers, G wake dye along branches, carved to zero right at branches → dark channels, **Dye Keep** decay) → `glsl_fl_shade` (dye as a surface: deep-blue body, white specular, blue rim; **Surface Relief**, **Gloss**, **Base Colour**).
  sketch_flow View: + **Fluid + branches** (lines added on top), **Fluid only**. Fluid controls + Fluid Reset bound on the Sketch page.
- **Measured at start:** stable (no NaNs), median speed 0.08 px/frame, ~3.9 ms GPU (pressure 3.3 ms).
- **First tuning:** at the start values the background stayed nearly empty (faint stirrer dye, 0.08 px/frame). Stirrer Push 0.004 → 0.012, Stirrer Dye 0.02 → 0.05, Dye Keep 0.994 → 0.997 (now the defaults). Result: deep-blue glossy fluid fills the canvas, the network sits on top with dark channels along the branches. Stable (p99 speed 0.47 px/frame), 60 fps, fluid ≈ 3 ms GPU.
- **Open:** fluid motion is still gentle and smooth (no fine filaments like the reference); dye mostly gathers around the network; visitors / touches don't push the fluid yet.

## 2026-11-19 — focus on space colonization; cleanup
- **Decision (Halim):** focus on space colonization. The fluid background isn't good enough yet. Remove everything else.
- **Snapshot first:** commit `7f9fc97` holds everything explored up to here (particles/sketch_flow, flow field, reaction-diffusion, hyphae, fluid), so any of it can be brought back.
- **Removed:** `/project1/fluid`, `/project1/rd`, `/project1/sketch_flow` (particles, trails, look, field view, View menu, Sketch page), the hyphae algorithm, the flow-field shader and segment texture (`script_segments` → `glsl_field`). Their code files are deleted from `code/`.
- **Kept:** `/project1/growth` = shared network base + `algo_colonize` (core + explorers, canvas-relative) and `/project1/lines` (instanced branch lines + bloom). `lines` reads `GrowthExt.segs` directly.
- **One control panel:** the `growth` COMP. Page **Growth**: Play, Reset, Speed, Step Rate, Max Nodes, Seed, Canvas Width/Height, Core Size, Edge Reach, Explorers per Second. Page **Lines**: Trunk/Tip Width, Taper, Trunk/Tip Brightness, Glow, Glow Size (bound to `/lines`). The growth tile in `/project1` shows the lines output.
- Parameter handling moved to disk: `code/python/growth/parexec_growth.py`.

## 2026-11-19 — experiment: four keystones connected by feathery veins
- **Ask (Halim):** small experiment, connections like a dense hierarchical mycelium reference (thick veins, fern-like fronds, fine rootlets), any algorithm, with 4 food locations standing in for keystones.
- **Built:** `code/python/growth/algo_keystones.py` (space colonization with food placed on purpose), selectable with growth's new **Mode** menu (Core + explorers / Keystone connections). Keystones drawn as small rings.
  - Each keystone is one root with a food halo; curved food **corridors** between neighbouring keystones (5 links); **fronds** = short lines of food leaning out from each corridor every ~7 cm (with tiny sub-fronds); sparse **rootlet** food everywhere. Branches from both ends meet and **fuse** (max 3 joins per pair).
  - Finer than the main mode: 2 cm pieces, 16 cm reach; pipe-model thickness up to 500 descendants so only trunks get thick. Node budget at least 12 000; segment limit raised to 16 384. No die-back (the experiment is about connections).
  - Nearest-food search uses a numpy grid (no scipy in TD): 210 ms → ~20 ms worst step.
- **Iterations (offline renders):** v1 parallel bundles, 2/5 links; v2 one root per keystone + thicker trunks only → hierarchy, 4/5 links; v3 narrower corridors still bundles (continuous side food makes runners); v4 discrete fronds → single veins with pinnate side branches; v5 denser fronds + sub-fronds + bigger fuse radius → fans of bridge lines; v6 capped joins → clean.
- **Open:** still sparser and coarser than the reference (1280 px wide canvas limits hair detail); one link (0–3) usually stays unconnected; growth stops when food runs out (no idle loop yet).
- **In TD:** grows in ~5 s and then holds (5 071 nodes, 4 of 5 links connected, 60 fps; Python step ~20 ms worst while growing, ~0 once done). Lines retuned for fine hairs: Tip Width 0.0015 m, Taper 1.5, Glow 0.35 (shared with the main mode). Offline render: `docs/2026-11-19_keystones_v6.png`.

## 2026-11-19 — experiment: the network grows into what the webcam sees
- **Ask (Halim):** draw the webcam feed with the mycelium network instead of pixels (references: a figure made of tangled white lines). Chose "network grows into you" over live hatching lines.
- **Built (on disk, TD connection was down):** `code/python/growth/algo_webcam.py`, growth Mode `webcam`. Space colonization fed by a small 0..1 **density image** (`set_density`, row 0 = bottom): food appears where the image is bright and rots after 2 s; only recent nodes compete; a new root sprouts where the image lights up far from any network; branch ends die fast on empty image (0.8 s) and slowly where you are (6 s); **any node on empty image > 1.2 s is cut, even mid-branch** (its children become roots), so no trails are left behind. 2.5 cm pieces, more wobble for a tangled look. `GrowthExt` reads `/growth/null_density` ~10× a second in this mode.
  - The shared grid search moved into `network.py` (`nearest_within`), used by keystones and webcam.
- **Offline test** (fake 96 × 41 silhouette walking in, raising an arm, leaving; `docs/2026-11-19_webcam_offline_v2.png`): v1 left long trails across empty space (die-back only removed branch ends); v2 with mid-branch cutting fills the figure (100 % of nodes inside while standing), picks up the arm, dissolves within a few seconds of leaving. Worst step 10 ms.
- **Still to do in TD:** webcam → person/brightness mask (brightness, or difference from a captured empty-room frame; no built-in person cutout on Mac) → shrink to ~96 × 41 → `null_density`; add `algo_webcam` DAT and the Mode menu entry; test live.

## 2026-11-23 — functionality first: step 0, config + contracts
- **Direction (Halim):** focus on functionality, not visuals; follow the A@W Feature List (F1–F6: tracking, feet projection, touch, networking, LEDs, loop) step by step, stub first. Commit each major step, don't push. Working file: `functionality.toe`, branch `feature/functionality` (no upstream, so nothing can be pushed to main by accident).
- **Built:** `/project1/config` (shortcut `Config`): `ConfigExt` loads `config/<version>.json` (Version menu: barebones / baseline / bestcase / hall5) into `null_out_venue`, `_surfaces`, `_keystones`, `_hanging`, `_tracked`. Promoted `Reload()`, `Data`, `Get(key)`.
- **Venue numbers** from the Hall 4/5 Placement Blueprint (drawings 01–07, approximate): Barebones wall 7 × 3 m + tracked area; Baseline/Best Case floor 7 × 7 m + tracked 3 × 7 m (10 m deep), keystones K1–K4 (positions read off the 1 m grid, marked indicative), Best Case hanging stones H1–H5; Hall 5 canvases 7 × 2 m, 1 m up; corridor LEDs 10 / 25 / 45 m.
- **Contracts:** `docs/contracts.md` fixes the floor coordinate system (x across 7 m, y depth from the back wall) and every feature's output format: people `id, x, y, vx, vy, age`; touch `id, touched, held` (positions from config, joined on id); connections `a, b, strength, age`; layer TOPs; LED map + pixels. Layer order loop → network → feet.
- **Open (flagged):** drawing 03 has the tracked area beside the projected floor, but F2 needs projection at the feet; experience states and Hall 5 sync aren't in the feature list.
- CLAUDE.md updated to match (component table, contracts summary, build steps, open questions). Removed the unused duplicate Script CHOP callbacks DAT in `lines`.

## 2026-11-23 — venue clarified (latest blueprint), states stay
- **Halim:** Baseline and Best Case are **functionally the same** (both have keystones and hanging stones); they differ in type/amount of materials and hardware. The **tracked area** is where people are tracked *and* visuals are projected at their feet; the **main canvas** is where the keystones live and also gets the looped visual. Experience states are still wanted.
- **Latest blueprint changes:** corridor LEDs now start either side of a ~3 m emergency exit in the middle: 5 / 12.5 / 21 m per side (Barebones / Baseline / Best Case = 10 / 25 / 42 m). Hall 5 gets a single-canvas variant (05B), same 7 × 2 m area.
- **Config:** floor versions now have two surfaces, `main_canvas` (layers: loop, network) and `tracked_area` (layers: feet); Baseline gets hanging stones H1–H5; LED fields `corridor_each_side_m` and `corridor_exit_gap_m` added; `ConfigExt` passes every LED field through as `led_*` and adds a `layers` column to surfaces.
- **Contracts:** layers per surface (main canvas: loop → network; tracked area: feet); new `op.State` contract (`null_out_state`: state, previous, since, people, touched, connections). States become build step 6, LEDs step 7.

## 2026-11-23 — step 1: F6 loop stub
- **Built:** `/project1/loop` (shortcut `Loop`) with one output, `null_out_loop`, sized from config (`op.Config.Surface(par Surface)`, default `main_canvas`: 1280 × 1280 on the floor versions). Custom pars: **Source** (Noise stub / Growth lines / Movie file), **Movie File**, **Loop Length** (s), **Brightness** (0.6, keeps the loop darker), **Surface**.
  - Noise stub loops seamlessly: simplex 4D noise moved on a circle through z and w, one turn per Loop Length, so the end frame equals the start frame.
  - Chain: sources → `switch_source` → `fit_loop` (fit outside, config resolution) → `level_loop` → `null_out_loop`. Movie source defaults to a TD sample image until a file is set.
- **Config helper:** `op.Config.Surface(name)` returns one surface as a dict (falls back to the first surface, e.g. Barebones `canvas`).
- **Growth follows the config:** `growth` Canvas Width/Height and the `lines` render resolution now come from `main_canvas` (7 × 7 m, 1280 × 1280 on Baseline) instead of a fixed 7 × 3 m. Growth Mode set back to Core + explorers for the loop.

## 2026-11-23 — step 2: F1 tracking stub
- **Built:** `/project1/tracking` (shortcut `Tracking`), output `null_out_people` (`id, x, y, vx, vy, age`, floor metres in the config's tracked area). Logic in `code/python/tracking/TrackingExt.py`, stepped every frame by `execute_tick`.
  - **Source = Stub:** random walkers (count = **Walkers**) enter at the corridor edge of the tracked area, wander to 1–4 spots, pause, and walk back out; new ones keep arriving. **Mouse Person**: off / while left button held / always (mouse In CHOP, whole screen mapped onto the tracked area).
  - **Source = Webcam:** `videodevicein_cam` (only active in this mode) → `blobtrack_people` with background subtraction against `null_bg` (a locked null; **Capture Background** grabs the empty floor) → `info_blobs` → mapped onto the tracked area (**Flip X / Flip Y / Swap X/Y**, **Blob Threshold**, **Min Blob Size**). Not tested with a camera yet. **TD Non-Commercial tracks max 2 blobs** — another reason for the licence decision.
  - Same treatment for every source: stable id per source key, position **Smoothing** (s), velocity from the smoothed movement, **Lost Grace** (s) before a lost person is removed, so ids don't pop.
- **Verified (stub, 40 s):** 10 people came and went, 2–3 present at a time (Walkers = 3), lifetimes 5–17 s; nobody outside the tracked area; no id reappeared after vanishing; speeds up to 1.19 m/s (avg 0.55 incl. pauses). Mouse person maps the screen centre to the area centre (3.5, 8.5); following real mouse movement not checked by me.
- **Top-down preview (same day):** `tracking/script_preview` → `null_preview` (also shown on the `tracking` tile): floor to scale from config, back wall at the top, main canvas blue-tinted with keystones (squares) and hanging stones (rings), tracked area grey, 1 m grid; each person a white dot, a blue heading line (velocity × 1 s) and a fading 3 s trail. Code: `code/python/tracking/script_preview_callbacks.py`.
  - **Crash and fix:** the first version made TouchDesigner crash. `copyNumpyArray` was handed `np.flipud(img)`, a reversed *view* of memory; it needs one plain contiguous block. Now `np.ascontiguousarray(...)`. Tested with a stand-in object (contiguous float32, positive strides) before adding the real Script TOP, with the project saved first.
  - **Cost:** drawing everything every frame took 14 ms; the fixed map is now cached until the venue changes and only people are drawn per frame: ~1.8 ms (1.2–4.5) at 60 fps.

## 2026-11-23 — step 3: F2 feet stub
- **Built:** `/project1/feet` (shortcut `Feet`), output `null_out_feet`: the feet layer for the **tracked_area** surface (from config: 1280 × 549 on Baseline), transparent background (premultiplied). Image orientation: left = x 0, top = the main-canvas side (y 7), bottom = corridor side (y 10), same as the tracking preview.
  - `FeetExt` (`code/python/feet/FeetExt.py`) reads `op.Tracking`'s people every frame; per id: heading = walking direction above **Min Speed** (0.15 m/s), otherwise the last heading is held; **Fade In** 0.4 s on spawn; after a person is lost they stay as a ghost at their last spot and **Fade Out** over 0.8 s, so ids don't pop. Packed into a 64 × 2 float data image (`script_feetdata`).
  - `glsl_feet` (`code/glsl/feet/glsl_feet_pixel.glsl`) draws everyone in floor metres: a **ring** (Radius 0.45 m, Ring Width 0.05 m) plus a **heading pointer** wedge, multiplied by the fade; **Colour** white.
  - One shader loop instead of geometry instancing (feature list suggestion): simpler for ≤ 64 people, same output contract.
- **Verified:** rings land on the people (alpha 1 on the ring at radius, 0 at centre, background 0).
- **Not decided yet (feature list):** what happens when people stand close together (merge / link / separate); shadow offset for a 5 m overhead projector.
- **Verified over 20 s:** fade-in 0.40–0.42 s (setting 0.4); lost people faded out as ghosts in ~0.8 s (setting 0.8); largest fade change between samples 0.084 = the smooth rate (no pops); heading held while standing still in 563 of 566 samples (the 3 changes are at the Min Speed threshold). 60 fps.

## 2026-11-23 — step 4: F3 touch stub
- **Built:** `/project1/touch` (shortcut `Touch`), output `null_out_touch` (`id, touched, held`), one row per keystone in config order. `TouchExt` (`code/python/touch/TouchExt.py`) combines three sources, any of them counts:
  - **Keyboard** (keys in **Keys**, default `1 2 3 4` = K1–K4, mapped by position). Listens to the whole TD app: typing a number in a parameter field also counts as a touch.
  - **Random** (off by default): **Random Touches / min**, **Random Hold** s — for testing F4 combinations without anyone.
  - **OSC** from the ESP32s on **OSC Port** 7000: any channel ending in `<id>/touch` > 0.5 (contract `/keystone/<id>/touch`).
- **Test tool:** `code/tools/osc_send.py` fakes an ESP32 keystone from the terminal (`python3 code/tools/osc_send.py /keystone/K2/touch 1`).
- **Tracking preview:** touched keystones now light up white.
- **Verified:** real OSC messages from the terminal: K2 touched with held counting, release back to 0, K1 + K4 together; a touch shows in the table within ~2–3 frames. Random over 30 s: 6 touches, 2+ keystones together in 184 samples, `held` within 0.05 s of real elapsed time in all 806 touched samples. 60 fps, preview 1.6 ms.

## 2026-11-23 — step 5: F4 networking (first rule set)
- **Built:** `/project1/network` (shortcut `Network`). `NetworkExt` (`code/python/network/NetworkExt.py`) holds ALL connection rules and writes `null_out_connections` (`a, b, kind, strength, age`; contract extended with `kind` = pair | reach). `glsl_network` (`code/glsl/network/glsl_network_pixel.glsl`) draws a stub visual on the main canvas (`null_out_network`, 1280 × 1280, transparent): keystone rings (filled while touched), connection lines growing out of their stones. The real look (growth) comes later.
- **First rule set (all are pars on the Network page):**
  1. One keystone touched → a **reach** toward the nearest keystone, stopping at **Single Reach** (0.5 = halfway).
  2. Two or more touched → every touched **pair** connects, growing from both stones until they meet (strength 1). **Pairs**: all touched pairs, or each stone's **Neighbours** nearest.
  3. Growth at **Grow Speed** (0.6 /s → ~1.7 s to join), so a tap only starts a small reach.
  4. Release → shrinks at **Shrink Speed** (0.33 /s → ~3 s), removed at 0; touching again regrows from where it is.
- **Verified (scripted OSC scenario, 18 s):** K1 alone → reach K1→K2 (nearest) up to 0.50 in ~1 s, holds; + K3 → pair K1–K3 grows to 1.00 in ~2 s while the reach shrinks away; release K1 → pair shrinks 0.99 → 0 over ~3 s and K3 alone reaches toward K4 (its nearest) to 0.50; release K3 → reach gone ~1.5 s later. Stub visual checked (pair drawn between the touched stones). No errors.
- **2026-11-23, confirmed by Halim:** the rule set matches what was designed before (single touch reaches halfway to the nearest keystone, touched pairs connect, release shrinks back). Closes the feature list's open decision "F4: connection rules".

## 2026-11-23 — step 6: experience states
- **Built:** `/project1/state` (shortcut `State`). `StateExt` (`code/python/state/StateExt.py`) holds ALL state rules and writes `null_out_state` (`key, value`: state, index 0–4, previous, since, people, touched, connections). Ticks every frame from `execute_tick`; ~0.1 ms.
- **Rules (checked in order, first match wins):** `network` a pair has joined (strength ≥ **Join Level** 0.95) → `interacting` any keystone touched → `leaving` connections still shrinking, or quiet for less than **Idle Delay** (3 s) after activity → `approaching` people in the tracked area → `idle`. A new state must hold **Debounce** (0.3 s) before it counts, so a lifted hand or a tracking dropout doesn't flicker. **Reset** pulse back to idle.
- **Rejected:** a timer-only "leaving" (fixed duration). Tying it to the shrinking connections keeps the state in step with what's visible.
- **Verified (scripted 26 s scenario, real OSC touches, stub walkers):** idle → approaching (0.5 s after people) → interacting (K1 touched) → network at 10.0 s (K1 + K3 pair joined, ~2 s after the second touch) → leaving on release while the pair shrank (13.5–16.25 s) → approaching while a walker was still there → leaving when the last walker left (22.25 s) → idle ~3.3 s later (Idle Delay + Debounce). No errors, 60 fps.
- **Note:** lowering the stub's Walkers count doesn't remove people at once; they walk out of the area first.

## 2026-11-23 — step 7: F5 LEDs stub
- **Built:** `/project1/leds` (shortcut `Leds`). `LedsExt` (`code/python/leds/LedsExt.py`) builds `led_map` (`id, group, index, x, y`) from the venue config and rebuilds it by itself when the venue or the Layout pars change. Baseline at **LEDs Per Metre** 30: 894 LEDs = 750 corridor + 4 × 16 keystone ring + 5 × 16 hanging-stone ring.
  - **Sampling:** the main canvas (`null_out_network` over `null_out_loop`, `comp_canvas`) is sampled at every LED's position by `glsl_leds` (`code/glsl/leds/glsl_leds_pixel.glsl`) into an LED-colour texture (max 1024 wide, extra rows beyond that, so it stays inside the Non-Commercial limit). A Script CHOP turns it into `null_out_pixels` (`r, g, b`, one sample per LED). One frame of latency (GPU read-back without stalling).
  - **Mode:** `loop` = just the sampled canvas; `reactive` (default) = touched keystones' rings pulse in the **Accent** blue at **Pulse Rate** (1 Hz), and brightness fades to **Idle Brightness** (0.4) while the state is idle.
  - **Preview:** `null_preview`, a top-down floor view of every LED in its colour.
- **Assumed (indicative):** corridor strips run along the corridor edge (y = 10) either side of the 3 m exit gap, centred on the space; they show a band of the canvas near its corridor edge (Corridor Band), stretched along the whole corridor. Stone rings 0.3 m (keystone) / 0.2 m (hanging), 16 LEDs. To replace with the real strip route once it's drawn.
- **Rejected:** sampling on the CPU (reading back the whole 1280² canvas every frame costs milliseconds); one 1-px-high texture (Best Case at 60 LEDs/m is > 1280 px, over the Non-Commercial limit).
- **Verified:** with a horizontal gradient as the canvas, all 894 LEDs matched the canvas at their position (error < 0.01). Real OSC touch on K2 → only K2's ring pulsed blue (0.14 ↔ 0.86 at ~1 Hz), other stones unchanged, back to 0 after release. Idle → brightness 1.0 → 0.4 in ~1.5 s, people back → 1.0 again. 59–60 fps; LED scripts ~0.4–0.9 ms each.
- **Next for F5:** Art-Net out (DMX Out CHOP fed from `null_out_pixels`, universes per strip), real strip routing in the venue JSON, what the corridor should do per state.
- **2026-11-23, Halim:** skip the keystone and hanging-stone LEDs for now. Their rings stay in the code behind two Layout switches (**Keystone LEDs**, **Hanging LEDs**, off by default); the map is corridor only (Baseline: 750 LEDs). With them off, Reactive mode only does the idle dimming (the touch pulse lived on the keystone rings).
- **LED preview (Halim: "still shows the top view"):** with only the corridor left, `null_preview` is now a strip view (1240 × 64): the corridor left to right with the exit gap in the middle, each column showing the LED under it, unlit LEDs dim grey. The top-down floor view only returns when a stone switch is on. 59–61 fps with the preview on or off (~0.5 ms measured; TD's cook time for the Script TOP reports ~10 ms, which is GPU wait, not frame cost).

## 2026-11-23 — F5: corridor look + Art-Net output
- **Corridor look (Halim):** the corridor LEDs are mostly white, with a dark signal running along them now and then. New **Corridor** page: Corridor Look `signal` (default) / `canvas` (the old canvas band), **White Level** 1.0, a new signal every **Signal Min–Max** (6–15 s, random) or **Signal Now**, **Signal Speed** 4 m/s (~3 s along a 12.5 m side), **Signal Width** 1.5 m (soft cosine edge), **Signal Depth** 1 (fully off at the centre), **Signal Direction** inward (far ends → exit gap / installation) or outward. Both strips run the same signal, mirrored. Computed in `LedsExt` per LED; the shader uses it directly (data image `a = 2`). Idle dimming doesn't touch the corridor (it stays mostly white).
- **Art-Net:** `null_out_pixels` → `script_dmx` (one channel per universe, 170 RGB LEDs = 510 slots, 0–255) → `dmxout_artnet` (Art-Net, Packet Per Channel, routing in `dmx_routing`). Each strip starts on a fresh universe (left: u0–u2, right: u3–u5 on Baseline); keystone/hanging rings would follow. **Art-Net** page: Send Art-Net, Node IP (127.0.0.1 until the show network's static IPs are known), Start Universe 0, Rate 40 Hz (DMX limit 44), Colour Order (RGB at first; set to GRB on 23 Nov, the usual WS2815 order: still check on the real strip), Max Level 1 (power/brightness cap).
- **Verified:** a signal ran from 14.0 m to the gap at 4.0 m/s, fully dark at its centre, the rest of the strip at 1.0. Art-Net captured with a UDP socket on localhost (test port 6455, set back to 6454 after): 6 universes of ArtDmx packets at ~40/s, every byte equal to `null_dmx`, partly filled universes zero after the last LED; during a signal the outer universes went dark while the ones by the gap were still white. Works on the Non-Commercial licence. 60 fps. (A DMX In CHOP on the same machine received nothing: it competes with DMX Out for port 6454. Test with a second machine or an Art-Net viewer.)
- **Open:** where data enters each physical strip (gap end or far end: flips the index order), the node's IP / universes, colour order and power budget of the real strip.

## 2026-11-23 — checkup before push
- **Errors:** none (cook errors and Python script errors, whole project). No leftover test ops or stored values.
- **Contracts:** every `null_out_*` table header and TOP size matches `docs/contracts.md` on Baseline.
- **Venue versions:** Barebones / Best Case / Hall 5 / Baseline switch without errors; outputs follow (LEDs 300 / 1260 / 0 / 750, universes 2 / 8 / 0 / 6; loop 1280 × 549 / 1280² / 1280 × 366 / 1280²; touch rows 0 / 4 / 0 / 4).
- **Code on disk:** all 29 file-synced DATs identical to their files. Removed two unused auto-created shader DATs in `leds` (`glsl_leds_pixel1`, `glsl_leds_compute`).
- **Full loop (scripted, 30 s):** idle → approaching → interacting → network → leaving → approaching with a corridor signal running at the same time; all transitions as designed.
- **Performance:** at rest 59–61 fps with everything on, LED preview off, or feet bypassed (no single part is the cost). During the scripted run it dipped to 49–55 fps while ~120 probes, OSC and the MCP bridge were busy; re-measure on the show PC without the bridge. Cook times that report 10–240 ms on single ops (LED preview, feet shader) are GPU waits / one-offs, not frame cost.
- **Git:** `origin/main` has nothing new beyond PR #3 (local `main` was only not fast-forwarded), so this branch merges cleanly.

## 2026-11-23 — output: combined test visual
- **Built:** `/project1/output` (shortcut `Output`), the "output COMP" the contracts planned. Per surface: `null_out_main_canvas` (network over loop, 1280²) and `null_out_tracked_area` (feet on black, 1280 × 549): the images projectors will get. Plus `null_out_test` (1280 × 1280), one view for demos and recordings: the floor to scale from the venue config (main canvas above the tracked area, outlined), the corridor LED strip along the bottom, and a text panel (`OutputExt.PanelText()`) with state, time in state, people / touched / connections, each keystone, each connection with kind and strength, LED count, universes, Art-Net status and running corridor signals.
- **How:** layout maths in `OutputExt` (`code/python/output/OutputExt.py`), drawing in one shader (`code/glsl/output/glsl_testview_pixel.glsl`) that places each layer in its rect; adapts to the venue version (no tracked area / no LEDs → not drawn).
- **Verified:** no errors; scripted run captured approaching → interacting (K1 reach) → K1 + K3 growing → network (pair 1.00) with a corridor signal running, all readable in the one view.

## 2026-11-23 — F4 rule change: one touch reaches toward every stone
- **Halim:** instead of growing to the closest keystone, a touched stone grows halfway toward **all** the other stones when nobody else is touching. Pairs (2+ touched) unchanged.
- **Built:** `NetworkExt` rule 1 now makes one `reach` per other keystone (capped at Single Reach 0.5). New par **Reach To** (All Stones default / Nearest Stone = the first rule set) on the Network page.
- **Verified (OSC scenario, 15 s):** K1 alone → K1→K2, K1→K3, K1→K4 all at 0.50 within 1 s; + K3 → the three reaches shrink away while pair K1–K3 joins (1.00 at 6 s); release K1 → pair shrinks and K3 (now alone) reaches toward K1, K2, K4 at 0.50; release K3 → all gone ~2 s later. Visible in `op.Output`'s test view (three lines fanning out from K1). No errors.
- **Note:** right after a release, the shrinking pair and the new reach back along the same line overlap for ~2–3 s (e.g. K1–K3 pair 0.72 while K3→K1 reach is 0.50); fine for the stub, worth a look when the real growth visual replaces the lines.

## 2026-11-23 — reactive growth (step 1): the growth follows the F4 connections
- **Decided with Halim:** the growth becomes the **network layer** (F4 visual, over the loop); **F4 slows down to match organic growth** (Grow Speed 0.6 → 0.15 /s, Shrink Speed 0.33 → 0.25 /s: a reach takes ~3.3 s to halfway, a pair ~6.7 s to join, release ~2–4 s); the **idle core keeps living** underneath while people touch.
- **Built:** `growth` Mode **reactive** (`code/python/growth/algo_reactive.py`, new default): the idle network of `algo_colonize` plus one food **corridor** per F4 connection (gently bent path stone → stone, same curve for the same pair). Food is laid only up to the connection's strength (reach: from A; pair: from both stones, each half a little past the middle), a root is planted on the stone(s), and corridor food only calls nodes of its own corridor (idle food only idle nodes), so the drawn length matches the data and the core can't steal it. On release, food past the strength is removed and corridor nodes past it are pulled back leaf by leaf (300 leaves/s), so the growth visibly reverses into the stone. A full-strength pair fuses its two fronts (closest nodes within 0.3 m: each side tends to eat the other's last food near the middle). `GrowthExt._feedLinks()` hands `null_out_connections` over every frame, converting floor metres to growth metres.
- **Network visual:** `network` par **Visual** = Growth (default) / Stub Lines. Growth mode draws `op.Lines`' render (brightness → alpha, premultiplied) plus the keystone rings, over the loop. **Loop** source back to noise (placeholder until the looped video exists) at Brightness 0.25 so the growth reads.
- **Verified:** offline test with TD's Python (no TD risk first), then live OSC scenario in TD: K1 alone → three reaches grow to 0.50 by ~4 s; + K3 → reaches retract, pair K1–K3 grows to 1.0 (~14 s); release → retracts in ~4 s. Growth step 0.6–1.6 ms with ~1300 nodes. First run found the pair never fused (fronts stopped 0.126 m apart, > fuse distance 0.10 m) → gap join added; re-run: pair joined at full strength and stayed joined, state NETWORK. Corridor branches are still thin single lines next to the busy core: look work for later (e.g. fronds like the keystone experiment).

## 2026-11-23 — reactive growth (step 2): people grow branches
- **Decided with Halim:** each visitor's branch grows **toward the core** (linking them to the living network), and **keeps growing while they stay** (up to a maximum), retracting when they leave.
- **Built:** `GrowthExt._visitorLinks()` turns every tracked person into a `visit` corridor: from the canvas edge in front of them (growth y = 0 is the corridor side) toward the canvas centre. Strength grows at **Visitor Grow** 0.06 /s up to **Visitor Reach** 0.7 (~12 s, which reaches into the core), and the branch **fuses into the idle network** when it gets there. Walking more than **Follow Distance** 1 m sideways starts a new branch in front of the person and lets the old one retract; leaving retracts it at **Visitor Shrink** 0.25 /s. All on a new **Visitors** page of `growth` (Visitor Branches on/off). `algo_reactive` only needed the new kind (`visit`: grows like a reach, joins the core).
- **Verified:** offline (TD's Python): front follows the strength (0.46 at 0.48, 0.68 at 0.70), fused into the core at ~10 s, gone ~4 s after leaving. In TD with 3 stub walkers: branches rise from the bottom edge in front of them, a visitor who stood still reached 0.53, wandering walkers restart their branch when they move on; no errors.
- **Note:** stub walkers wander constantly (0.5–1.2 m/s, short stops), so branches restart often; real visitors standing at the installation will grow longer ones. Visitor and connection branches are still thin single lines next to the core: look work for later.

## 2026-11-23 — reactive growth (step 3): feathery branches
- **Halim:** make the connection and visitor branches feathery (they were thin single lines next to the busy core).
- **Built (`algo_reactive`):** **fronds** like the keystone experiment: behind each growing front (0.25 m back, so the trunk leads), short lines of food lean forward off both sides of the corridor (25–55°, like feather barbs, 0.08–0.26 m long), some with tiny sub-fronds. Frond food belongs to its corridor and carries the corridor fraction of its base, so release and retraction work unchanged. **Frond Density** and **Frond Length** on the growth Visitors page (Density 0 = bare lines).
- **Node budget:** corridors get their own 3000 nodes on top of Max Nodes, and the idle core's budget, die-back and core-size checks only count idle nodes, so the idle look is unchanged.
- **Cost fix:** first version took 28 ms per growth step (worst 116 ms): every corridor node within 0.45 m of any frond food was pulled each iteration, and most couldn't grow. Corridor food now only calls nodes within 0.2 m that are young (< 4 s sim) or branch tips (as in the keystone experiment): 3 ms average, 5 ms worst offline; 1.6 ms in TD with ~1850 nodes (750 in corridors).
- **Verified:** offline: fronts still track strength (0.48–0.50 at 0.50), pair joins, everything retracts to 0. In TD: K1's three reaches grow as bushy feathered branches, visitor branches as small sprigs, the K1–K4 pair joins as one feathery vein (state NETWORK); no errors.

## 2026-11-23 — reactive growth: faster branches, growth starts at people's feet
- **Halim:** branches grew too slowly, and visitor branches started at the edge of the main canvas instead of at people's feet.
- **Speed:** corridors (connections + visitors) now grow faster than the idle network: **Branch Speed** 2.5× (extra corridor-only iterations, ~1.8 m/s) while the core keeps its calm pace. F4 back up to Grow 0.4 /s, Shrink 0.5 /s (reach halfway ~1.25 s, pair joins ~2.5–3 s, release ~1–2 s); visitors Grow 0.15 /s (~5 s to full), Shrink 0.4 /s. Retraction now peels several layers per step (it used to remove only the leaves that existed at the start of a step, so a feathery 5 m branch took ~6 s to retract; now it follows the strength, ~2 s).
- **Feet:** the growth area reaches below the canvas into the tracked area (growth y down to −tracked depth; the idle network stays on the canvas). Each visitor branch starts at the person's actual position and grows up across the boundary toward the core; Follow is now a 2D distance. `lines` renders that strip with a second camera (`cam_lines_tracked` → `render_lines_tracked` → `null_out_lines_tracked`, tracked-area resolution), and `output` composites the feet rings over it in `null_out_tracked_area`.
- **Cost:** corridor-only passes only look at corridor nodes. Offline, 3 visitors + touches (~2000 corridor nodes): 4.3 ms average per growth step, 95% under 6.6 ms. In TD 4.7 ms with ~2300 nodes.
- **Verified:** test view: visitor branches start inside the people's rings and grow seamlessly across into the canvas; K1–K3 pair joined ~2 s after K3 was touched; no errors.
