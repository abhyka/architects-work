# Performance log (v9 P8)

Frame budget at 60 fps: **16.7 ms**. Monitor: TouchDesigner's Performance Monitor (Dialogs menu) or a Perform CHOP (the `perform_frame` → `null_perf` readout was removed from `polishing.toe` 11 Dec 2026)
(Tools box): `msec` (frame time), `cpumsec` (CPU frame time), `fps`, `dropped_frames`, `gpu_mem_used`.
To log a run: record `null_perf` (e.g. a Trail CHOP, or TDMCP `inspect_values` with `record_seconds`).

## 29 Nov 2026, development laptop (macOS, TD Non-Commercial, editing mode, network editor open)

Full project running: v9 on the main canvas (look C, 1280 × 1280), v2 zone render (rings at people's
feet), LEDs (Art-Net to localhost + USB strip output), state, touch (serial on, board unplugged),
tracking (Kinect selected, not plugged in).

| Run | Network | fps mean / min | Frame ms median / p95 / p99 | CPU ms median / p95 | Frames over 16.7 ms |
|---|---|---|---|---|---|
| 60 s, normal idle | demo, poc seed 1 (4 × 4 m, 64k segments) | 60.5 / 56 | 8.9 / 13.0 / 13.2 | 8.3 / 9.5 | 7 of 3600 (one hitch) |
| 30 s, touch flood running | study, floor7 seed 1201 (7 × 7 m, 220k segments) | 59.0 / 51 | 13.6 / 19.7 / 21.8 | 12.5 / 18.3 | 512 of 1800 |

GPU memory ~1.25 GB. Render of the 220k-segment network: ~2.4 ms GPU, ~0.7 ms CPU; the state textures
~0.4 ms each.

**Verdict:** the **demo (4 m) runs at 60 fps with half the frame budget free**. The 7 m network is over
budget on this laptop (28 % of frames late). The extra CPU time doesn't sit in any single operator
(probably waiting on the GPU/driver for 220k instanced quads), so it has to be measured on the show PC.
If it's still over there: a sparser network (the hyphae, twigs and flowers are 85 % of the segments,
the 5 strands per link only 15 %; settings `twigs` / `branch` / `gens` in `network_v9.py`), a lower
Resolution, or turning the v2 zone render off when nobody is in the tracked area.

**Occasional hitches:** about one every 1–3 minutes, 30–80 ms (one to four frames). Not an operator
cook (every op < 2 ms in those frames), not Python garbage collection (no gen-2 collections over
3 min), not the serial port or the Kinect (hitches stayed with each turned off), and the per-frame
Python ticks are all < 0.5 ms except `LedsExt` (1.4 ms average, one 65 ms peak in ~6 min, inside its
forced Script operator cooks; its GPU readback is already asynchronous). Calls from Claude Code over
the TDMCP bridge also cost a frame. To re-check on the show PC in **Perform mode** (no network editor
or viewers drawing) before tuning further.
