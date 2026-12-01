# Build plan: v9 · Adaptive network → TouchDesigner

> Put this file in `docs/` and link it from CLAUDE.md (section 4). It replaces `td-port-plan-v2-v4.md` as the active plan; that file stays as background for the generator and for v4.
> Written 28 Nov 2026 from the web study ("Volumetric Mycelium Study", version v9). The study is the reference: when this plan and the HTML disagree, the HTML wins. Open `reference/volumetric-mycelium.html#v9`.

---

## 0. What we're building

v9 is v2's network (organic links traced through a flow field, hyphae, twigs, flower nodes, blue signal waves) on the 7 × 7 m floor, with an adaptive layer on top:

- **Keystones:** 6 of the ~40 nodes are keystones (the physical pedestals).
- **Learning:** signals travel between nodes along the best route; every link they pass gets stronger. Strong links show more strands (up to 5), more brightness, hyphae and flowers.
- **Fading:** unused links lose their hyphae, thin to one faint strand and retract into their nodes.
- **Lifetime:** a fully grown link lives `Lifetime × U(0.6, 1.4)` seconds, then dies back from the node it grew out of to its far end; its hyphae die from base to tip as the front passes.
- **Exploration:** new links keep growing out from living nodes.
- **Touch:** keystone → blue signal through the whole network; two keystones within 5 s → the route between them lights and is strongly reinforced.

The key split that makes this easy in TD:

| Layer | Where | Size | Changes |
|---|---|---|---|
| **Network geometry** (all candidate links, hyphae, flowers, per-vertex anchor data) | Baked **outside TD**, loaded from `.npz` | ~400k line vertices, ~5k points | Only on "regrow" (load next file) |
| **Network state** (per link / per node: grown, strength, hyphae clock, death front, signal distances) | **Python extension** in TD, numpy | ~120 links × 4 floats, ~40 nodes × 4 floats | Every frame (tiny) |
| **Look** (visibility, strands, glow, signal wave, width) | **GLSL MAT** on instanced geometry | GPU | Every frame |

Nothing about growth, fading or signals touches the geometry: the shader decides what is visible from the small state textures.

---

## 1. The network files (`code/data/networks/v9/*.npz`)

Three example networks come with this plan (`v9_floor7_seed1201/2402/3603.npz`). More can be exported from the study (section 5). Later, the generator can be ported to Python (old plan, phase P1) to bake banks without a browser.

Coordinates: **metres, origin at the floor centre, y up**. The floor spans x, z ∈ [−3.5, 3.5]; nodes sit in y ∈ [−1, 1] (a 2 m volume; the projection flattens it). Convert to the CLAUDE.md corner-origin convention only at input/output edges.

| Array | Shape | Meaning |
|---|---|---|
| `line_pos` | (N, 3) float32 | Line vertices; every 2 consecutive vertices = one segment (GL_LINES) |
| `line_attr` | (N, 4) | `birth` (unused for links), `level` (0 link · 1 hypha · 2 sub-hypha · 2.5 flower ray · 3 twig), `seed` (0–1, per branch), `kind` (0 = line) |
| `line_edge` | (N, 4) | `id`, `s`, `del`, `copy` — see below |
| `pt_pos`, `pt_attr`, `pt_edge` | (M, 3/4/4) | Flower dots and node dots; `kind` = 1, `level` = dot size (2.4 node, 3.4 keystone, ~0.7–1.6 flower) |
| `nodes` | (40, 3) | Node positions |
| `keystones` | (6,) int | Node indices that are keystones |
| `edges` | (E, 2) int | Link endpoints `a`, `b` (node indices) |
| `edge_T` | (E,) | Link length in **birth units** (seconds at growth speed 1; 1 unit ≈ 0.55 m) |
| `edge_maxdel` | (E,) | Furthest hypha delay on that link (so the death front knows when it has reached every tip) |
| `meta` | json string | seed, container half-size `H`, generator params |

`line_edge` / `pt_edge` per vertex:
- `id ≥ 0` → belongs to link `id`. `id < 0` → belongs to node `−id − 1` (node dots, flowers around a node).
- `s` → position along the link where this vertex (or its hypha's anchor) sits, in birth units from end `a`.
- `del` → `−1` for the link strands themselves; `≥ 0` for hyphae, twigs and flowers = how long after the anchor point is reached this vertex appears (its distance along the hypha in birth units).
- `copy` → strand 0–4 of a link: 0 centre, 1–2 inner pair (±6 mm), 3–4 outer pair (±13 mm). Hyphae always 0.

---

## 2. State extension (`growth/state`, Python + numpy)

Port `sim8`, `explore8`, `signal8`, `touch8`, `dijk8` from the HTML. Constants (defaults = the study's):

| Thing | Rule |
|---|---|
| Link states | `off → grow → on → (shrink │ die) → off` |
| Growth | grows from the living end at `speed` birth units/s (default 1); `ga`/`gb` = grown length from end a/b; `on` when `ga + gb ≥ T` |
| Strength `w` | starts 0.2; decays with half-life **Memory** (45 s); `on` link with `w < 0.07` → `shrink` |
| Hyphae clock `h` | `on`: `h += speed·dt` (max 8). `shrink`: `h −= 3·dt`, then `ga`, `gb` −= 1.4·speed·dt until 0 |
| Lifetime | on entering `on`: `life = Lifetime × U(0.6, 1.4)` (Lifetime default 45 s); `age > life` → `die` |
| Die-back | `df += 1.1·speed·dt` from the end the link grew from; `off` when `df > T + maxdel + 0.3` |
| Exploration | every 0.5 s while live links < 1.1 × nodes, else every U(1.5, 3) s: pick a random `off` link with a living end, start `grow` from that end |
| Node alive | keystone, or has an `on`/`die` link, or a link growing out of it; clock `x` += dt (max 10) when alive, −2·dt when not |
| Visitors (simulated) | every U(1.1, 2.2)/**Traffic** s: route between two nodes (60 % keystones), route cost `T / (0.15 + w)` |
| Reinforcement | when the signal front passes a link's midpoint: visitor route +0.24, touch route +0.35, flood +0.03 |
| Signal | one active wave; distances per link end `Ga`, `Gb` (route: along the route only; flood: Dijkstra over `on` links); fronts at `1.6·t`, `1.6·t − 1.8`, `1.6·t − 3.6`; amplitude `exp(−0.07 t)·gain` |
| Touch | keystone within 0.6 m → flood from it; a second keystone within 5 s → route between the two (gain 1) |

Every frame it writes three tiny float textures (Script TOP, RGBA32F, 1 pixel high) and a CHOP of uniforms:

| Texture | Width | RGBA |
|---|---|---|
| `edge_state` | E | `ga, gb, w, h` |
| `edge_signal` | E | `Ga, Gb, T, df` (`df` signed: + from end a, − from end b, 0 = not dying) |
| `node_state` | nodes | `x, isKeystone, hit (1→0 over 2 s), G` |

Uniforms: `time`, `sig` (vec4: three fronts + amplitude), `scatter`.

This is per-frame Python, which CLAUDE.md normally avoids, but the arrays are tiny (a few hundred floats). Keep it vectorised numpy and one Script TOP cook per texture. If it ever shows up in the profiler, move the timers to CHOPs.

---

## 3. Renderer (`render_v9`)

**Geometry: instance, don't build SOPs.** 400k line vertices as SOP primitives is slow to build and edit. Instead:
1. Pack the `.npz` arrays into data textures once per network (Script TOP, RGBA32F, width 2048): segment start, segment end, attrs, edge data.
2. Instance a single **quad** (2 triangles) once per segment with a Geometry COMP (instance count = segments), and a small quad per point.
3. In the GLSL MAT vertex shader, use `TDInstanceID()` to fetch the segment's two endpoints and attributes, and expand the quad sideways in screen space. That gives real **line width** (the study's "Line width" slider) in one pass, instead of the study's draw-it-9-times trick.

**GLSL MAT:** port the vertex shader `V8S` from the HTML:
- Visibility for link strands: `fr = max(ga − s, gb − (T − s))`, visible when `fr > 0`, soft over 0.05; tip glow `exp(−3·max(fr, 0))·1.2`.
- Hyphae: anchor visible (`fr ≥ 0`) and `h − del > 0`, and faded by link strength `smoothstep(0.08, 0.3, w)`.
- Die-back: with `sa` = distance from the root end, hidden once `df > sa + max(del, 0)`.
- Strand copies: copy 0 always, 1–2 by `smoothstep(0.22, 0.5, w)`, 3–4 by `smoothstep(0.55, 0.85, w)`.
- Brightness by level (`0.3 + 0.55·w` for links; 0.55 / 0.34 / 0.5 / 0.3 for hyphae, sub-hyphae, flowers, twigs).
- Signal: `G = min(Ga + s, Gb + T − s) + max(del, 0)`; three Gaussian fronts (width 0.35), colour mixed to the accent (0.31, 0.55, 1.0).
- Optional: scatter displacement (3D simplex), height fog.

Blending additive. Write the GLSL safely: no `pow(x, 2.)` on values that can be negative (use `x*x`) and guard against NaN; on real GPUs that caused black blocks in the study.

**Camera and output:** a Camera COMP looking straight down, **orthographic, width 7 m** → exactly the floor. Post: Bloom TOP (moderate), tone map `1 − exp(−1.15·c)`, no vignette (it's a projection). The previs camera (perspective, eye level) is optional for demos.

---

## 4. Phases and checks

Each phase ends with a check Claude Code can run itself: `get_errors`, sample values, then a screenshot next to the reference (`#v9`, same seed via `__dbg.buildSeed(seed)`, top view, Flat on).

| # | Phase | Done when |
|---|---|---|
| P0 | Copy `reference/volumetric-mycelium.html`, this plan, the 3 `.npz` files into `code/data/networks/v9/` | Files in place, CLAUDE.md links here |
| P1 | **Loader:** `.npz` → data textures (Script TOP) | Texture sizes match the arrays; sampled texels equal the file — **done 28 Nov**: `render_v9/V9Ext` (1024 wide, not 2048: Non-Commercial cap 1280), 8 textures per segment / point / node / link (layout in `code/python/render_v9/V9Ext.py`), all texels equal the file (poc seed 1: 64,306 segments; study seed 1201: 220,183) |
| P2 | **Static render:** instanced quads + GLSL MAT, with every link forced fully grown (`ga = T`, `w = 1`, `h = 8`) | Top view looks like the study's fully grown network for the same seed — **done 28 Nov** (TD nodes: Geometry COMPs + Rectangle SOP instancing, ortho Camera, Render TOP; GLSL only to stretch each quad between its two ends; instance counts and camera width read `table_info` cells so a new network updates them; 60 fps at 220k segments; stills `media/stills/2026-11-28_v9_P2_*.png`; no tone map / bloom yet, P5) |
| P3 | **State extension:** growth, strength, exploration, lifetime, die-back, simulated visitors | The network grows from the keystones, main veins form within ~2 min, links die back root-to-head — **done 28 Nov**: `render_v9/V9StateExt` + per-vertex state in `mat_lines` / `mat_dots` (the study's V8S rules); 27 s after reset (7 m seed 1201): 45 links on, strongest .57, 27 of 40 nodes alive; 60 fps |
| P4 | **Signals and touch:** flood, two-keystone route; mouse touches from `input_sim` | Blue waves match the study; reinforcement visible — **done 29 Nov** with touches from the existing `touch` COMP (keyboard 1–4, USB keystone board, OSC) instead of `input_sim`; Touch Hold added (not in the study) |
| P5 | **Look pass:** line width, bloom, accent; custom pars Memory / Traffic / Lifetime / Line width on `Project` | Side-by-side with the study approved by Halim and Irina — **look chosen 29 Nov (Halim): C veins first** (Line Width 3, Gain 1.2, Dot Size .8, Fog .65, Glow .5, Signal 1.3, Hyphae .75; new Look pars Signal / Hyphae); Memory / Traffic / Explore follow the experience states (Mood table) instead of pars on `Project`; Irina to confirm on the projected floor |
| P6 | **Real inputs:** keystone OSC (`/keystone/<id>/touch`) → touch; later tracking → simulated-visitor replacement | A physical touch lights the network |
| P7 | **Bank + regrow:** several networks, regrow = load next file with a cross-fade | No hitch on regrow — **done 29 Nov**, without a cross-fade: the old network dies back (every living link uses its normal root-to-tip die-back, ~6 s), the next file loads while the floor is empty (8.6 ms load + 1.2 ms upload on the 4 m network, under one frame) and grows from the keystones. Bank folder + Bank Index (Folder DAT), Regrow pulse, Regrow Every (min of idle time, Timer CHOP); a touch cancels a die-back |
| P8 | **Performance:** 60 fps at projector resolution | Frame time logged — **logged 29 Nov on the dev laptop** (`docs/performance.md`, monitor `perform_frame` → `null_perf`): demo network 60 fps, frame 8.9 ms median / 13.2 ms p99; the 7 m network is over budget here (28 % late frames); rare 30–80 ms hitches not from any operator. Still to do on the show PC, in Perform mode |

**Order matters:** P2 proves the shader and data before any simulation exists.

---

## 5. Making more networks

- **In Python, any size (28 Nov, the default):** `code/python/growth/network_v9.py` is a port of the study's v9 build on top of `network_gen.Gen`, bit for bit (seed 1201 at 7 × 7 × 2 m with 40 nodes gives exactly the exported file). The floor size and keystones come from the venue config, and the **node count follows the floor area** (density 0.816 nodes / m² = the study's 40 on 49 m²), so a new floor gets the same spacing: `python3 code/python/growth/network_v9.py --venue poc --seeds 1-10` (TD's Python, needs numpy) → `code/data/networks/v9/poc/poc_seed<n>.npz`. Height and density: `network.v9` in the venue JSON. Keystones are fixed nodes at the pedestal positions (placed first, so their indices are 0..k−1).

- In the study, open `#v9`, set the sliders (Nodes, Branching, Twigs, Generations, Hyphae length), then in the browser console: `__dbg.buildSeed(1234)` and `copy(JSON.stringify(__dbg.export9()))`. The arrays come base64-encoded (float32).
- Or run `tools/export_v9_bank.py` (headless Chrome + Playwright), which writes the `.npz` files directly for a list of seeds.
- **Keystone positions:** the study picks keystones as the six nodes furthest apart. In the real installation the pedestals are fixed, so before the event the generator must place the six keystone nodes at the positions from `config/venue_*.json`. Until then, place the pedestals from each network's `keystones` (fine for the PoC).

---

## 6. Things to check early in your TD build

- **Instancing from TOPs** with ~200k instances and `TDInstanceID()` in a GLSL MAT (expected fine; verify frame time in P2).
- **Script TOP float upload** every frame for the three small state textures (expected negligible).
- **Licence cap:** Non-Commercial is 1280 × 1280; render the 7 × 7 m floor at 1280 × 1280 until the licence is settled.
- **POPs:** not needed for v9; instanced quads cover it.
