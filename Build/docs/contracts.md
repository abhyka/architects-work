# Data contracts

The fixed interfaces between features (see the A@W feature list, F1–F6). Every input
source (stub, prototype, show) writes exactly these formats, so nothing downstream
changes when the input does. Each feature is one COMP; its outputs are `null_out_*`
operators inside it, reached through the COMP's global shortcut (`op.Tracking`, ...).

## Space and units

- All positions in **metres**, never pixels. Pixels only appear inside output COMPs.
- **Floor space** (Hall 4 Baseline / Best Case): `x` across the 7 m width, parallel to
  the back wall; `y` depth from the back wall (0) toward the corridor. Origin = the
  back-left corner of the main canvas. The projected floor is `y` 0–7, the tracked
  area in drawing 03 is `y` 7–10 (see `config/venue_baseline.json`).
- **Canvas space** (Barebones wall, Hall 5): `x` along the canvas, `y` up from its
  bottom edge.
- Time in seconds.

```
  back wall (stands / green zone)
  y=0  +-----------------------------+   x ->  0 .. 7
       |  K1      main canvas        |
       |        K2     (floor 7x7)   |
       |   K4        K3              |
  y=7  +-----------------------------+
       |  tracked area (3 x 7)       |
  y=10 +-----------------------------+
          corridor (visitors arrive)
```

## Config (step 0) — `/project1/config`, `op.Config`

Loads `config/venue_<version>.json`. Custom par **Version** (barebones / baseline /
bestcase / hall5), **Reload**.

| Output | Columns |
| --- | --- |
| `null_out_venue` (table) | `key, value` — version, hall, space_width, space_depth, rig_height, led_corridor_m, ... |
| `null_out_surfaces` (table) | `name, kind, x, y, w, h, output_w, output_h, projectors` |
| `null_out_keystones` (table) | `id, x, y, height, label` — static keystone positions |
| `null_out_hanging` (table) | `id, x, y, drop` |
| `null_out_tracked` (table) | `x, y, w, h` — the tracked area |

## F1 Overhead tracking — `op.Tracking`

| Output | Columns |
| --- | --- |
| `null_out_people` (table) | `id, x, y, vx, vy, age` — one row per person, floor metres, velocity in m/s, age in s since first seen |

- `id` stays stable while a person is tracked; a new id after a loss.
- Source switch (stub / webcam / depth) inside the COMP; the table never changes shape.

## F2 Projection at feet — `op.Feet`

| Output | What |
| --- | --- |
| `null_out_feet` (TOP) | feet visuals layer, floor surface resolution, transparent background |

## F3 Touch detection — `op.Touch`

| Output | Columns |
| --- | --- |
| `null_out_touch` (table) | `id, touched, held` — one row per keystone in config order; `touched` 0/1; `held` = seconds since the current touch started (0 when not touched) |

- Keystone positions are NOT in this table: they come from `op.Config` (`null_out_keystones`), joined on `id`.
- Show input: ESP32 OSC `/keystone/<id>/touch` (0/1) and `/keystone/<id>/value` (0–1 raw level).

## F4 Networking — `op.Network`

| Output | Columns / what |
| --- | --- |
| `null_out_connections` (table) | `a, b, strength, age` — one row per active connection between keystones `a` and `b`; `strength` 0–1 (fades after release); `age` in s |
| `null_out_network` (TOP) | connection visual layer, floor surface resolution, transparent background |

Connection rules live in one place (a Python extension in this COMP) and are written down in `docs/decisions.md`.

## F5 Addressable LEDs — `op.Leds`

| Input / output | Columns / what |
| --- | --- |
| `led_map` (table, from config later) | `id, group, index, x, y` — every LED with its position (floor or corridor metres) |
| `null_out_pixels` (CHOP) | `r, g, b` channels, one sample per LED in `led_map` order → DMX/Art-Net |
| Mode | loop / reactive (reactive layers F3/F4 on top of the loop) |

## F6 Loop projection — `op.Loop`

| Output | What |
| --- | --- |
| `null_out_loop` (TOP) | background layer, floor surface resolution, opaque |

## Layer order (bottom → top)

`null_out_loop` (F6) → `null_out_network` (F4) → `null_out_feet` (F2), composited in the output COMP.
The loop stays darker / lower in contrast so the interactive layers read.
