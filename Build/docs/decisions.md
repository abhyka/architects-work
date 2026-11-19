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
