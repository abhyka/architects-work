# Visual progress: from the flat network to the 3D mycelium, 2 – 15 Dec 2026

We had a working visual, tested it, and replaced it. This is how the look went from the flat, adaptive network (v9) to the hanging 3D mycelium we have now (v10).

![Five moments, with nobody touching (top) and with stones touched (bottom)](img/visual_progress/00_overview.jpg)

*The images with nobody touching are brightened, because the network is very dark at rest. Sources: git history, `docs/decisions.md`, `docs/report/process.md`.*

## Until 4 December: the flat, adaptive network (v9)

A line network on the floor. Links got stronger with use, faded when unused and died back after a few seconds. Touching stones grew bundles of strands between them.

| Nobody touches | K1 and K2 connected |
|---|---|
| ![](img/visual_progress/v9_idle.jpg) | ![](img/visual_progress/v9_connected.jpg) |

**Why we moved on:** it worked, but a touch had no **weight**. The network changed so fast that it felt busy, and a touch was one flicker among many.

## 7 December: a new direction, in one day

The new idea: a 3D mycelium that is **already there in the dark**, revealed by slowly breathing lights. A touch brings light into it. The emotion we aimed for became **calm**. Each version answered the feedback on the one before:

| 1. First try | 2. Hanging |
|---|---|
| ![](img/visual_progress/p1_orbit.jpg) | ![](img/visual_progress/p2_orbit.jpg) |
| On the floor, around the stones. *"Too sparse, too stringy, top view too flat."* | It hangs under the stones, with thicker cords. *"Kind of creepy for our audience; remove the spider-like webbing."* |
| **3. Bands of strands** | **4. The whole volume** |
| ![](img/visual_progress/p3_orbit.jpg) | ![](img/visual_progress/p4_orbit.jpg) |
| No more web: strands part and merge between every pair of stones. *"Use the whole volume for better depth."* | Strands rise and fall through the full height. **This shape stayed.** |

Seen from above, as the projector shows it:

| 1. First try | 2. Hanging | 3. Bands | 4. Whole volume |
|---|---|---|---|
| ![](img/visual_progress/p1_top.jpg) | ![](img/visual_progress/p2_top.jpg) | ![](img/visual_progress/p3_top.jpg) | ![](img/visual_progress/p4_top.jpg) |

We also tried other drawing styles and set them aside:

| Dashes | Flowing particles | Pixels |
|---|---|---|
| ![](img/visual_progress/s_dashes.jpg) | ![](img/visual_progress/s_flow.jpg) | ![](img/visual_progress/s_pixels.jpg) |

By the end of the day, touch was a swell of light with a ripple, and each stone could have its own soft colour:

| One stone touched | Two stones held | Colour per stone |
|---|---|---|
| ![](img/visual_progress/p4_touch.jpg) | ![](img/visual_progress/p4_connected.jpg) | ![](img/visual_progress/p4_colour.jpg) |

## 8 – 9 December: into TouchDesigner, one network across the floor

The 3D mycelium replaced v9 as the show visual. Side branches now reach the edge of the canvas, and the interaction zone got its own part of the network, so canvas and zone read as one.

![Branches reach the edge of the canvas: before (left) and after (right)](img/visual_progress/edge_reach.jpg)

## 11 December: clear connections

Client feedback: *"right now it looks like all 4 stones connect when I press one."* So one touch now stays close to its stone, and a real connection became its own event: it meets in the middle and turns blue.

| One touch, before | One touch, after | Two stones connected |
|---|---|---|
| ![](img/visual_progress/c_old.jpg) | ![](img/visual_progress/c_one.jpg) | ![](img/visual_progress/c_connected.jpg) |

## 13 – 15 December: the same network in the venue

The look stayed; its surroundings changed. We placed it in a 3D model of the Kortrijk venue, and on 15 December the network was grown again for the final stone positions and a 7 × 7 m floor (canvas 7 × 4 m, interaction zone 7 × 3 m).

| Canvas (top) and interaction zone, 9 Dec | The same, 15 Dec: new stone positions, visitors in the zone |
|---|---|
| ![](img/visual_progress/canvas_zone_9dec.jpg) | ![](img/visual_progress/n_whole.jpg) |

| Two stones connected | Visitors in the interaction zone |
|---|---|
| ![](img/visual_progress/venue_hero.jpg) | ![](img/visual_progress/venue_zone_visitors.jpg) |

## What changed

| | Flat network (v9) | 3D mycelium (now) |
|---|---|---|
| **Shape** | flat lines on the floor | strands hanging through a 3D volume |
| **At rest** | grows and dies back every few seconds | calm and mostly dark; slow light reveals it, strands grow and draw back gently |
| **Touch** | one flicker among many | light swells into the threads around the stone |
| **Connection** | a white bundle of strands | meets in the middle, turns blue |
| **Colour** | white, with blue signals | a soft tint per stone, blue only for a connection |
| **Feeling** | busy | calm |
