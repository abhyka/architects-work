# Port plan: v2 Network and v4 Growing field → TouchDesigner

> Put this file in `docs/` and link it from CLAUDE.md (section 4, "The growth system"). Put `volumetric-mycelium.html` in `reference/`.
> Written 25 Nov 2026 from the web prototype ("Volumetric Mycelium Study", versions v2 and v4). The prototype is the reference spec: when this plan and the HTML disagree, the HTML wins. Read the JavaScript and shaders in it directly; don't work from memory.

> **Adapted to this project (25 Nov 2026, with Halim).** Where this section and the rest of the plan disagree, this section wins (the HTML still wins on maths and shaders).
> - **Structure and contracts stay as built** (`/project1`, `config`, `tracking`, `touch`, `network`, `state`, `leds`, `output`; formats in `docs/contracts.md`). The new core replaces only `growth` and `lines`. The touches table in section 2.3 is **ours**: `null_out_touch` `id, touched, held` with positions from `op.Config` keystones, and `null_out_connections` from `NetworkExt`.
> - **Keystones are config-driven** (position, `size`, any count) and become **fixed hubs** of the baked network; re-bake when the layout changes.
> - **Touch rules stay** (one stone → halfway to every other; two or more → pairs connect; release shrinks). Instead of the prototype's 4 touch slots: **bake a strand between every keystone pair**, each with its own growth clock driven by `NetworkExt` strengths (reach = one end to 0.5, pair = both ends to the middle, release runs back).
> - **Visitors:** feet visuals live in the **interaction zone only** (several pre-baked growth animations per person, rotated toward the canvas as they move). The v2 / v4 look is for the **main canvas**.
> - **Main canvas:** a long **pre-rendered idle loop** (rendered from the same baked network + renderer), with keystone (and visitor) strands live on top. Pre-baked data + live strands is being tried first; pre-rendered clips stay an option.
> - **PoC size:** `config/venue_poc.json`: main canvas 4 × 4 m, interaction zone 4 × 3 m (Kinect v1 at 5 m). The container comes from the venue config, not the prototype's fixed shapes.
> - **Parity note:** `traceEdge` can be vectorised (one random draw per link, before tracing), but `grow()` / `sprout()` draw a random number every step: keep them as plain loops to match the browser seed for seed (slow is fine, it's pre-baked).

---

## 0. Decision this closes

CLAUDE.md section 4 listed three options for the growth system. We're going with **option 3, the hybrid**:

- A **network skeleton** (nodes, links, side branches, a birth time on every point) is generated on the CPU, ahead of time.
- Everything that moves runs on the **GPU** from that skeleton: growing, signals, touches, particles.
- v2 and v4 are **two renderers on the same core**. Nothing in the core may know which renderer is active, the same rule as for the budget versions.

---

## 1. What we're porting

| | v2 · Network | v4 · Growing field |
|---|---|---|
| Structure | Nodes linked through a natural neighbour graph plus a share of loops; side branches and twigs | Same skeleton |
| Drawn as | Lines (links drawn 3× with a small offset for weight) + flower nodes | ~196k particles riding the strands + 262k free particles in a 3D flow field, with trails |
| Growth | Spreads from a root node along the links; two fronts meet to close a loop | Same: a strand's particles appear once the tip has passed them; near the tip they flow outward |
| Signal | A light wave travelling along the strands from a source node | Same, on the strand particles |
| Touch | New node that reaches out to the 1 to 3 nearest grown nodes and sends a signal | Same, into one of 4 preallocated slots |
| Scatter / gather | Noise displacement on the lines | Noise displacement on the strand particles + the free particles' pull switched off |

Shared constants (from the prototype):

| Name | Value | Meaning |
|---|---|---|
| `VEL0` | 0.55 m/s | Growth speed along links; birth time = distance ÷ 0.55 |
| Link step | 0.03 m | Spacing between skeleton points on links |
| Nodes | 40 (slider 10 to 120) | Number of hubs |
| Loops | 0.35 | Chance a non-tree neighbour link is added (only if shorter than 2.2 × the average spacing) |
| Field scale | 1.6 m | Curl-noise scale |
| Container | Wall 7 × 3 × 2 m, Cube 3 m, Floor 7 × 1.2 × 5 m | Half sizes `H` = (3.5, 1.5, 1), (1.5, 1.5, 1.5), (3.5, 0.6, 2.5); origin at the centre |
| Signal speed | 1.6 birth-units/s | Three wavefronts, 1.8 apart, fading as exp(-0.07 t) |
| Touch strand growth | 1.6 birth-units/s | Grows 10 s, then shrinks at 1.5/s |

Coordinates are metres in installation space, as in the CLAUDE.md contracts. The prototype centres the box on the origin; convert to the CLAUDE.md origin (canvas corner) only at the input/output edges.

---

## 2. Architecture in TouchDesigner

```
/OrganicConnections
├── growth/                 ← the core, renderer-agnostic
│   ├── generator           Python module (outside TD): builds a network → .npy
│   ├── network_loader      loads a network into float textures (Script TOPs)
│   ├── state (extension)   growth clock, mode machine, signal source, touch slots
│   └── null_out_*          skeleton textures + uniforms CHOP
├── render_v2/              lines + GLSL MAT
├── render_v4/              particle update (GLSL + feedback) + point render + trails + bloom
└── render/                 picks the active renderer, composites, accent colour
```

### 2.1 Generator: plain Python, outside TouchDesigner

File: `code/python/growth/network_gen.py`. Must run with `python network_gen.py --seed 123 --shape wall` and also be importable from TD.

Port these functions from the HTML, keeping the maths and order of random draws:

1. **Random generator:** Park–Miller, `seed = seed * 16807 % 2147483647`, value `(seed-1)/2147483646`. Same seed must give the same network as the browser; this is how we check the port.
2. **Noise:** the 3D simplex `sn()` with the permutation table shuffled by the seeded generator (`initNoise`), and `curl()` (potential offsets +31.4/12.7/5.3 and −17.9/41.2/−8.8, finite difference 0.05).
3. **`field(p, fm)`:** normalised curl at frequency `fm / fieldScale`, plus a push back from the walls inside a 0.35 m margin (strength 2.2).
4. **`buildNet()`:**
   - Node placement: best-candidate sampling, 14 candidates each, within 86% × 82% × 82% of the half sizes.
   - Gabriel graph: keep link a–b only if no other node lies inside the sphere with diameter a–b.
   - Spanning tree with Kruskal (union-find, shortest first), plus extra links with probability `Loops`.
   - `traceEdge(A, B)`: step 0.03, direction = 0.9 × previous + 0.055 × field(p, 0.9) + w × toward B, with w = 0.06 + 0.5 × max(0, 1 − dist/0.7) + i × 0.0006. Stop within 0.045 m of B. Per point `s` = arc length ÷ VEL0.
   - Dijkstra from a random root over traced link lengths → `dR[node]`.
   - Birth per link point = `min(dR[a] + s, dR[b] + T − s)`. This makes growth reach out from both ends and fronts meet in the middle.
   - `sprout()`: hyphae (prob 2.2 × Branching × 0.03 per step) and twigs (prob 20 × Twigs × 0.03), then `grow()` for those seeds (levels 1 to 3, the inertia/step/speed tables are in the HTML).
5. **Speed:** tracing point by point in Python is slow. Vectorise with numpy (step all links at once in one loop; vectorised simplex). A network can take a few seconds to build; that's fine because we pre-bake.
6. **Pre-bake:** `bake_bank.py` writes ~20 networks per container shape to `code/data/networks/<shape>/<seed>.npz`. At runtime "regrow" loads the next file. No heavy generation during the show, and we can remove networks we don't like.

`.npz` contents:

| Array | Shape | Content |
|---|---|---|
| `pts` | (N, 4) float32 | x, y, z, birth for every skeleton point: links first, then hyphae |
| `info` | (N, 4) float32 | path start index, path length, weight (1 link, 0.55 hypha), signal distance G (initially = birth) |
| `hubs` | (nodes, 3) | node positions |
| `dR` | (nodes,) | node birth times |
| `edges` | (E, 2) int + `edge_T` (E,) + `edge_offset` (E,) | link endpoints, traced length in birth units, start index into `pts` |
| `hy_anchor` | (paths, 2) | for each hypha path: nearest link point index, birth at its start (used to compute G) |
| `lines_v2` | (M, 2, 3) + attributes | v2 only: line segments incl. twigs and flower sprays, with birth / level / anchor per vertex (the prototype's `L`, `D`, `AN` arrays) |
| `max_birth` | scalar | end of growth |

### 2.2 Network loader: shared textures

Same layout as the prototype's `bakeBound()`:

- **`skel` TOP**, RGBA32F, width 1024: `pts`, then padding to a multiple of 1024 (`slot0`), then **4 touch slots × 3072 points**.
- **`skel_info` TOP**, same layout: `info`.
- Both via Script TOP + `copyNumpyArray`. Rewrite only the rows that changed (one touch slot = 3 rows; a new signal = the main rows).
- **v2 only:** the line geometry. Build it once per network with a Script SOP (or a POP if it fits better) with point attributes `birth`, `level`, `seed`, `kind` and the **skeleton index**. That index lets the GLSL MAT read G from `skel_info` rather than CPU-updating attributes each time a signal starts.

### 2.3 State extension (Python, `growth/state`)

Owns all timing; no per-frame Python apart from advancing the clocks.

- `growT`, the mode machine `grow → hold → scatter → gather → hold → shrink → regrow`, with the prototype timings: hold 7 s, scatter 6 s, gather 4 s, shrink at 2.2× speed; scatter amount eases with rate 0.9 going out and 1.4 coming back.
- Signal: `sig_t`, source (node id or touch slot), and recomputing G on a new signal with Dijkstra (`boundG` / `computeG` in the HTML) → writes `skel_info.a`.
- Touch slots: `touch(pt)` → nearest grown nodes (1 to 3, within 2.6 m) → trace links + a few hyphae into the next free slot → slot clock, slot length → signal from that slot. Same logic as `touch4()`.
- Output: one CHOP with the uniforms (`growT`, `scatter`, `sig` vec4, slot clocks vec4, slot lengths ivec4, `sigSlot`, `level` from audio).
- Inputs: the touches table from CLAUDE.md (`id, source, x, y, active, duration`), converted to the centred container coordinates; a touch on a 2D canvas needs a depth: use the depth of the nearest node, or the centre plane.

### 2.4 Renderer v2

- Lines rendered with a **GLSL MAT**. Port the prototype's vertex shader `VS`:
  - visible when `growT − birth > 0` (soft edge −0.02 to 0.06)
  - tip glow `exp(-3·age) × 1.2`
  - brightness by level (0.75 / 0.55 / 0.34 / 0.5 / 0.3)
  - signal: three Gaussian fronts on G, colour mixed towards the accent (0.31, 0.55, 1.0)
  - scatter: 3D simplex displacement; depth fade.
- Flower nodes and hub dots: point sprites from the same data.
- Touch strands come from the slots in `skel` (draw them as instanced line strips or a fixed pool of line points) instead of the prototype's per-touch meshes.
- Particles riding the links (the prototype's CPU particles): drop them in TD, or reuse the v4 strand-particle pass at a low count.
- Post: additive blending, Bloom TOP, then tone mapping `1 − exp(−1.15·c)`.

### 2.5 Renderer v4

1. **Strand particles:** a 512 × 384 RGBA32F state `(u, offset.xyz)`, where `u` is a skeleton index plus a fraction. Update in a GLSL TOP with a Feedback TOP, or a GLSL POP. Port `BUPD`:
   - 85% of particles live on the main network, 15% are spread over the 4 slots.
   - Speed 5 to 19 points/s, both directions; near a young tip (age < 1.6) 60% are forced outward. Wrap within the path.
   - The offset does a noise walk and is clamped to `Thickness × (0.45 + 0.55 × weight)`.
2. **Strand particle render:** port `BVS`. Position = lerp of two skeleton points + offset; visible after the tip passes; tip boost `exp(-5·age)`; signal on G; scatter displacement.
3. **Free particles:** 512 × 512 state `(xyz, life)`. They need the **3D field** from `bakeField()`: a 6.5 cm grid storing the vector to the nearest strand, its birth (A) and the flow direction plus weight (B). Bake it in the generator and save it in the `.npz`. Port `PUPD`:
   - tube pull `clamp(r − 0.6·th, 0, 0.22) × 3.6`, flow along the strand, curl noise
   - capture share `Captured × 0.45`, only 1.4 s after the strand was born (`uDelay`)
   - respawn uniformly in the box.
4. **Trails:** a Feedback TOP that multiplies by `Trails` (0.82) each frame before the new points are added; scale the particle gain by `(1 − Trails)`.
5. **Glow:** Bloom TOP, or the prototype's own chain (mipmapped downsample, two blur levels, composite). Keep the mipmap downsample: without it, single very bright pixels bloom into vertical streaks.

---

## 3. Phases and checks

Each phase ends with a check Claude Code can run itself: `get_errors`, sample the values, then a screenshot next to the web reference with the **same seed and container shape**.

| # | Phase | Done when |
|---|---|---|
| P0 | Set up: copy `reference/volumetric-mycelium.html`, add this plan, folders `code/python/growth`, `code/data/networks` | Files in place, CLAUDE.md links here |
| P1 | Generator port (no TD) | For 3 seeds the node positions, link count and `max_birth` match the browser (in the console: `__dbg.buildSeed(123)`, then read `__dbg.net`); top-view plot looks the same |
| P2 | Bake bank + loader | Script TOPs show the expected sizes; sampled texels match the `.npz` |
| P3 | State extension | The mode machine runs on its own with simulated touches; uniforms CHOP shows sensible values |
| P4 | v2 renderer | Growth, loops closing, signals and touches look like the web v2 in a side-by-side screenshot |
| P5 | v4 strand particles | Growth reaches out from node to node; no clumps at the tips |
| P6 | v4 free particles, trails, glow | Matches the web v4; frame time logged |
| P7 | Hook up inputs | `input_sim` and touchscreen touches create nodes in both renderers; a renderer switch on `Project` |
| P8 | Performance pass | 60 fps at the target resolution on the show PC (or note what had to drop) |

Order matters: **v2 first**. It proves the generator, data layout, clocks, signals and touch slots. v4 then only adds the particle renderer.

---

## 4. Things to check early in your TD build

- **3D textures:** can a Script TOP upload a 3D array for the v4 flow field, or do we need a 2D atlas of slices (z slices side by side, sampled manually in GLSL)? Check before P6.
- **POPs:** are the POP operators available and stable in your build? If not, use GLSL TOP + Feedback TOP for state and instancing/point sprites for drawing.
- **Licence limit:** Non-Commercial is capped at 1280 × 1280. The state textures fit (512 × 512, 512 × 384, skeleton 1024 × ~30); keep the trail and bloom buffers within the cap until the licence question is settled.
- **GLSL dialect:** TD uses its own wrappers (`TDOutputSwizzle`, `sTD2DInputs`, …). The maths ports one-to-one; the inputs and outputs need adapting. Load `td-glsl-shaders` before writing shaders.

---

## 5. How to work with Claude Code on this

- Load `td-general`, then `td-build-planning` before P2, and the family skill for each phase (`td-python-extension` for state, `td-glsl-shaders` and `td-pop-family` / `td-top-family` for the renderers).
- Halim is learning TD: Claude explains each operator choice, builds one small piece at a time, and keeps code on disk (`code/python/…`, `code/glsl/…`).
- Never port from memory: open the matching function in `reference/volumetric-mycelium.html` (`buildNet`, `traceEdge`, `sprout`, `grow`, `bakeField`, `bakeBound`, `touch4`, `boundG`, shaders `VS`, `BUPD`, `BVS`, `PUPD`, `PVS`).
- Log decisions in `docs/decisions.md` (for example "chose GLSL TOP over POPs because …").
- Useful browser hooks while comparing: open the reference with `#v2` or `#v4`, then in the console use `__dbg.buildSeed(n)` (same network as the generator's seed n), `__dbg.seed`, `__dbg.net`, `__dbg.setGrow(t)`, `__dbg.setMode('hold')`, `__dbg.step(1/30)` (fixed time steps), `__dbg.setView('top')`, `__dbg.setOrtho(true)`.
