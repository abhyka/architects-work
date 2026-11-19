# Organic Connections — TouchDesigner build brief (CLAUDE.md)

> Put this file in the root of the TouchDesigner project folder (next to the `.toe`). Claude Code reads it at the start of every session.
> Last updated: 19 Nov 2026. Source of truth for concept and venue details: the project docs `project-state-2026-11-17.md` and `technical-plan-draft.md`.

---

## 1. What we're building

**Organic Connections** is an interactive installation for **ARCHITECT@WORK Kortrijk** (Kortrijk Xpo, Hall 4 & 5, 29–30 April 2027). DEVINE bachelor thesis by Halim (tech) and Irina (materials/visual). Client contact: Isabeau.

A generative, rule-based **branching network** (organic, mycelium-like: grow, split, turn, connect) that reacts to people:
- Visitors approaching → branches grow from their position toward the main canvas.
- Touching a keystone (or the canvas, in Barebones) → ripple + LEDs pulse; network grows halfway toward the nearest keystone.
- Two or more touch points active → branches connect between them.
- Visitors leave → network **shrinks** back to idle.

Visual language: black background, white branches, **one small accent colour** (blue). Idle mode matters as much as interaction.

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
| **Baseline** | Floor projection + keystones | Vertical canvas | Overhead tracking + keystone touch |
| **Best Case** | Floor + keystones + hanging stones + corridor LEDs | Vertical canvas(es) | Tracking, keystones, LEDs |

**Rule:** the core growth system must not care which version it runs in. Inputs and outputs are swappable modules around one shared core.

---

## 2. How Claude works in this project

- **Thinking partner first.** Halim is still learning TouchDesigner. Explain what an operator does and why, propose small steps, and build one small thing at a time. Don't auto-build whole networks. If he says "just build it", build fast and say what's unverified.
- **Load the `tdmcp-skills` before acting**: `td-general` first on any TD task, then the family skill for what you're about to touch (`td-top-family`, `td-pop-family`, `td-glsl-shaders`, `td-python-extension`, …). `td-build-planning` before any multi-operator build, `td-review-network` + `td-network-cleanup` before calling something done.
- **Code on disk over node spaghetti.** Behaviour, logic and data live in files (GLSL, Python extensions, DAT tables) synced into TD. Keep node graphs short and readable; leave spatial layout to Halim or a deliberate cleanup pass.
- **Close every loop by looking:** `get_errors`, then `inspect_values` / `get_dat_content`. Never claim "it works" without sampling the output.
- `get_help(optype)` before setting parameters; `get_docs` before unfamiliar Python API calls.
- Explain in plain English; Halim's background is UX, animation, games and project management, not TD internals.

---

## 3. Project structure

### Folder layout
```
/ (project root)
├── CLAUDE.md
├── OrganicConnections.toe
├── code/
│   ├── glsl/<comp-path>/<dat>.glsl      # shaders, mirrored on the op hierarchy
│   ├── python/<comp-path>/<dat>.py      # extensions, callbacks
│   └── data/                            # json/tsv config (venue layout, keystones, presets)
├── config/
│   ├── venue_barebones.json
│   ├── venue_baseline.json
│   └── venue_bestcase.json
├── firmware/keystone_esp32/             # MPR121 + ESP32 → OSC sketch
├── media/                               # test footage, recordings for the thesis
└── docs/                                # decisions log, wiring diagrams, test notes
```
Always pass an explicit `file_path` when saving a DAT to disk (`code/<lang>/<comp-path>/<datname>.<ext>`). Set the DAT `language` yourself.

### Component architecture (inside the `.toe`)
One root baseCOMP `/OrganicConnections` with parent shortcut **`Project`**. Child COMPs, each with a clear in/out contract:

| COMP | Job | Outputs (via `null_out*`) |
|---|---|---|
| `config` | Loads the active venue JSON (version, canvas size in metres, keystone positions, output resolutions) | DAT tables + custom pars on `Project` |
| `input_sim` | Fake visitors and fake touches (mouse, LFO-driven walkers, key presses) so everything works without hardware | Same format as real inputs |
| `input_touch` | Touchscreen / canvas touch (Barebones) | Touch points table |
| `input_keystones` | OSC In from ESP32 keystones | Keystone states table/CHOP |
| `input_tracking` | Overhead depth cameras → blobs (Baseline/Best Case, later) | Visitors table |
| `inputs` | Merges whichever inputs are active into **one** stream | `visitors`, `touches` |
| `state` | Experience state machine (Python extension) | Current state + per-touch/per-visitor data |
| `growth` | The branching system (the heart of the project) | Branch texture(s) |
| `render` | Composite, ripple, accent colour, idle look | `null_out_canvas` |
| `out_projection` | Window COMPs, warping/blending per projector, Hall 5 mirror | Projector windows |
| `out_leds` | 1-px-high texture → Art-Net for keystones, hanging stones, corridor | DMX/Art-Net |

### Shared contracts
- **Coordinates:** everything in **metres** in installation space, origin at the canvas/floor corner. Conversion to pixels happens only in `render`/`out_*`. This lets the same core run on a 7 × 3 m wall or a 7 × 7 m floor.
- **Visitors table:** `id, x, y, vx, vy, age`
- **Touches table:** `id, source (touch|keystone|sim), x, y, active, duration`
- **Keystone OSC:** `/keystone/<id>/touch` (0/1), `/keystone/<id>/value` (0–1, raw capacitive level). ESP32-PoE on the separate show network, static IPs.
- **State values:** `idle`, `approaching`, `interacting`, `network`, `leaving`.

---

## 4. The growth system — options to decide together

Decide with Halim before building; prototype small, compare, then commit.

1. **GPU agents in a feedback loop** (GLSL compute or POPs): agents walk from seeds toward attractors (touch points, keystones), leave a trail in a feedback TOP that slowly decays. Fast, organic, scales to many branches. Hard to get crisp, deliberate "connections".
2. **Space colonization** (attractor points + growing nodes): classic for roots/trees; gives clean branching and natural connections between two touch points. Can run on CPU (Python/numpy in a Script TOP/SOP) for a few thousand nodes, or GPU later.
3. **Hybrid:** space colonization for the "skeleton" (the network between touches), GPU trail/feedback for the living texture and idle shimmer.

Requirements whatever we choose:
- Branches must **grow toward targets** (nearest keystone/touch), **connect** between active points, and **shrink back** (reverse growth or decay) on release.
- Idle mode loops forever without drifting into mush or going blank.
- Resolution-independent; runs at 60 fps on one show machine.
- During development we're on **TD Non-Commercial (max 1280 × 1280)**. Build at that size; nothing should assume a final resolution. Licence question (Educational vs Commercial) is pending with Derivative.

---

## 5. Milestones toward the December PoC

- [ ] **M0 — Setup:** folder structure, root COMP + `Project` shortcut, `config` loading `venue_barebones.json`, `/` grid preview of the canvas in metres.
- [ ] **M1 — Fake input:** `input_sim` with mouse touches + 2–3 simulated walkers, feeding the merged `inputs` tables.
- [ ] **M2 — First growth:** one branch grows from a seed to a target and shrinks back. Compare option 1 vs 2 in small prototypes.
- [ ] **M3 — Network:** two active touches → branches connect; solo touch → grows halfway to the nearest target.
- [ ] **M4 — States:** state machine extension driving idle / approaching / interacting / network / leaving, with timings as custom pars.
- [ ] **M5 — Look:** ripple on touch, accent colour, idle animation, fades. Visual pass with Irina.
- [ ] **M6 — Real touch:** touchscreen / canvas touch in `input_touch` (Barebones path).
- [ ] **M7 — Keystone prototype:** ESP32 + MPR121 → OSC → one keystone lights and triggers growth.
- [ ] **M8 — Outputs:** Hall 5 twin/mirror output, Art-Net test on an LED strip from the 1-px texture.
- [ ] **M9 — Demo:** record a clean run for the thesis, client and blog; write up performance numbers.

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

- Final growth approach (section 4).
- How Hall 4 and Hall 5 sync: each runs its own sim with shared input over the network, or Hall 4 streams state (Touch Out/In, OSC) to Hall 5?
- Rear projection on the vertical canvas: how does touch get detected through/on it (IR frame, depth camera behind, capacitive film)?
- Performance budget on the chosen show PC.
- TouchDesigner licence tier (pending Derivative's reply).
