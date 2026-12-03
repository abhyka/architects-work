"""collect_visual_tests.py - gather every saved visual test image into media/visual_tests/.

  all/NN_<file>     copies in date order (git-ignored: the originals are in media/stills, docs)
  sheet_<phase>.png  one labelled contact sheet per phase
  README.md          index: phase, file, what it tested

Run with a Python that has numpy + OpenCV, e.g. TouchDesigner's:
  /Applications/TouchDesigner.app/Contents/Frameworks/Python.framework/Versions/3.11/bin/python3.11 tools/collect_visual_tests.py
"""
import os
import shutil
import subprocess

import cv2
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.join(ROOT, 'media', 'visual_tests')

# (phase, source path relative to Build/, caption)
PHASES = [
    ('01 First growth tests (19 Nov)', [
        ('docs/2026-11-19_growth_compare.png', 'Growth: first space-colonization variants compared'),
        ('docs/2026-11-19_keystones_v6.png', 'Keystones as growth targets (v6)'),
        ('docs/2026-11-19_webcam_offline_v2.png', 'Webcam tracking test (offline footage)'),
    ]),
    ('02 Baked network, v2 and v4 port, feet rings (25 Nov)', [
        ('media/stills/tuning/2026-11-25_sheet1_density_loops.png', 'Contact sheet 1: density and loops (picked B: 20 nodes, loops .35)'),
        ('media/stills/tuning/2026-11-25_sheet2_detail.png', 'Contact sheet 2: detail (picked H: cleaner)'),
        ('media/stills/tuning/2026-11-25_poc_picked_3seeds.png', 'Picked settings on three seeds'),
        ('media/stills/2026-11-25_p1_poc_network_top.png', 'P1: PoC network from the top (bank loaded in TD)'),
        ('media/stills/2026-11-25_p4_web_seed123_floor.jpg', 'Web study, seed 123, floor view'),
        ('media/stills/2026-11-25_p4_td_seed123_floor.png', 'TD port of the same seed (v2)'),
        ('media/stills/2026-11-25_v2_lifetime_full.png', 'v2: idle cycle, fully grown'),
        ('media/stills/2026-11-25_v2_lifetime_midfade.png', 'v2: idle cycle, parts fading after their lifetime'),
        ('media/stills/tuning/2026-11-25_depth_cues.png', 'Depth cues: perspective, drift, depth blur, fog'),
        ('media/stills/2026-11-25_v4_web_seed123_floor.jpg', 'v4 growing field: web study'),
        ('media/stills/2026-11-25_v4_td_seed123_floor.png', 'v4 growing field: TD port'),
        ('media/stills/tuning/2026-11-25_v4_mycelium_options.png', 'v4: mycelium options'),
        ('media/stills/tuning/2026-11-25_v4_flow_grain.png', 'v4: flow-field grain'),
        ('media/stills/tuning/2026-11-25_v4_flow_obstacles.png', 'v4: flow around obstacles (tuning)'),
        ('media/stills/2026-11-25_v4_flow_obstacles.png', 'v4: flow around obstacles'),
        ('media/stills/tuning/2026-11-25_v4_corridors_mask.png', 'v4: corridor mask'),
        ('media/stills/tuning/2026-11-25_v4_corridors_lines.png', 'v4: corridor lines'),
        ('media/stills/tuning/2026-11-25_v4_corridors.png', 'v4: corridors (tuning)'),
        ('media/stills/2026-11-25_v4_corridors.png', 'v4: corridors'),
        ('media/stills/2026-11-25_v4_currents.png', 'v4: currents'),
        ('media/stills/tuning/2026-11-25_feet_ring_variants.png', 'Feet rings: variants'),
        ('media/stills/2026-11-25_feet_ring_test_view.png', 'Feet rings in the test view'),
        ('media/stills/2026-11-25_feet_rings_follow.png', 'Feet rings following people'),
        ('media/stills/2026-11-25_visitor_strands_from_feet.png', 'Visitor strands growing from the feet rings'),
        ('media/stills/2026-11-25_visitor_strands_only.png', 'Visitor strands only'),
    ]),
    ('03 v4 calm (flow field + mycelium) and v5 sculpture (26 Nov)', [
        ('media/stills/tuning/2026-11-26_v4_calm_lines_diffuse.png', 'v4 calm: lines vs diffuse'),
        ('media/stills/2026-11-26_v4_calm.png', 'v4 calm: first monochrome, slow swirls'),
        ('media/stills/2026-11-26_v4_calm_mycelium.png', 'v4 calm: mycelium reads stronger'),
        ('media/stills/2026-11-26_v4_calm_sharper.png', 'v4 calm: brighter lines, smaller aura'),
        ('media/stills/2026-11-26_v4_calm_no_streak.png', 'v4 calm: bright streaks fixed'),
        ('media/stills/2026-11-26_v4_calm_no_hubspots.png', 'v4 calm: no hot spots at hubs'),
        ('media/stills/2026-11-26_v4_calm_flow_only.png', 'v4 calm: flow field only (web hidden)'),
        ('media/stills/2026-11-26_v4_calm_faint_web.png', 'v4 calm: web back, fainter'),
        ('media/stills/2026-11-26_v4_calm_network.png', 'v4 calm: network + field'),
        ('media/stills/2026-11-26_v4_calm_currents.png', 'v4 calm: currents'),
        ('media/stills/2026-11-26_v4_calm_depth.png', 'v4 calm: floor view with depth'),
        ('media/stills/2026-11-26_v4_calm_tall_filled.png', 'v4 calm: taller network, filled container'),
        ('media/stills/2026-11-26_v4_calm_dense_wave.png', 'v4 calm: denser field, mycelium as a wave through it'),
        ('media/stills/2026-11-26_v4_calm_dense_big.png', 'v4 calm: denser, bigger particles'),
        ('media/stills/2026-11-26_v4_every_particle.png', 'v4: every particle visible'),
        ('media/stills/2026-11-26_v5_solid_step1.png', 'v5 sculpture step 1: opaque lit particles'),
        ('media/stills/2026-11-26_v5_tubes_step2.png', 'v5 step 2: tubes along branches'),
        ('media/stills/2026-11-26_v5_slabs_step3.png', 'v5 step 3: chips / slabs'),
        ('media/stills/2026-11-26_v5_shaded.png', 'v5: lower key light, more shading'),
        ('media/stills/2026-11-26_v5_dense_small.png', 'v5: smaller, denser chips'),
        ('media/stills/2026-11-26_v5_dense_spheres.png', 'v5: spheres instead of chips'),
        ('media/stills/2026-11-26_v5_dark_fill.png', 'v5: darker fill'),
    ]),
    ('04 v9 adaptive network: port and match (28 Nov)', [
        ('media/stills/2026-11-28_v9_P2_floor7_seed1201.png', 'v9 P2: static render, study network 7 x 7 m'),
        ('media/stills/2026-11-28_v9_P2_poc_seed1.png', 'v9 P2: demo network 4 x 4 m'),
        ('media/stills/compare/2026-11-28_v9_P2_overlay_study_red_td_cyan.png', 'Geometry check: study (red) over TD (cyan)'),
        ('media/stills/compare/2026-11-28_study_v9_seed1201_top.png', 'Look match: the study'),
        ('media/stills/compare/2026-11-28_td_v9_seed1201_look_matched.png', 'Look match: TD'),
        ('media/stills/2026-11-28_v9_P3_seed1201_127s.png', 'v9 P3: adaptive state running, 127 s'),
    ]),
    ('05 v9 touch and look (29 Nov)', [
        ('media/stills/2026-11-29_v9_P4_touch_flood_K1.png', 'P4: blue flood from a touched keystone'),
        ('media/stills/look/2026-11-29_v9_P5_variants.png', 'P5 look variants A-D (side by side)'),
        ('media/stills/look/2026-11-29_v9_P5_A_study.png', 'P5 A: study'),
        ('media/stills/look/2026-11-29_v9_P5_B_fine.png', 'P5 B: fine'),
        ('media/stills/look/2026-11-29_v9_P5_C_veins_first.png', 'P5 C: veins first (chosen)'),
        ('media/stills/look/2026-11-29_v9_P5_D_bold_glow.png', 'P5 D: bold glow'),
        ('media/stills/look/2026-11-29_v9_P5_hyphae_levels.png', 'Hyphae .25 / .5 / .75 / 1 (chose .75)'),
        ('media/stills/look/2026-11-29_v9_branches_seed5.png', 'No bold lines: strands fan out as branches'),
        ('media/stills/look/2026-11-29_v9_connect_K1_K4.png', 'Two stones: route grows between them'),
        ('media/stills/look/2026-11-29_v9_reach_connect_release.png', 'Reach halfway, connect, release'),
    ]),
    ('06 v9 keystone connections (30 Nov)', [
        ('media/stills/look/2026-11-30_v9_reach_along_K1.png', 'Reach along existing links (before / held / added)'),
        ('media/stills/look/2026-11-30_v9_keystone_links.png', 'Direct keystone links: halfway, meet, release'),
        ('media/stills/look/2026-11-30_v9_keystone_width.png', 'Keystone connections thicker: 1x / 2.5x / 4x'),
        ('media/stills/look/2026-11-30_v9_keystone_dense.png', 'Keystone connections dense, forming and dissolving'),
    ]),
]
LIVE = ('08 Current state, live from TD (2 Dec)', [
    ('media/visual_tests/live/2026-12-02_live_main_canvas.png', 'Main canvas output (v9, look C, demo network)'),
    ('media/visual_tests/live/2026-12-02_live_K1_K2_connected.png', 'K1 + K2 held: dense keystone connection'),
    ('media/visual_tests/live/2026-12-02_live_tracked_area.png', 'Tracked area output (feet rings; nobody there)'),
    ('media/visual_tests/live/2026-12-02_live_test_view.png', 'Combined test view with the live panel'),
])
RENDER = ('07 Loop render (1 Dec)', 'media/renders/2026-12-01_v9_loop_20s.mp4', (0.0, 6.7, 13.3, 19.9))


def label(img, text, w):
    h, iw = img.shape[:2]
    img = cv2.resize(img, (w, int(h * w / iw)), interpolation=cv2.INTER_AREA)
    bar = np.zeros((34, w, 3), np.uint8)
    cv2.putText(bar, text[:70], (8, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (210, 210, 210), 1, cv2.LINE_AA)
    return np.vstack([img, bar])


def sheet(items, cols=4, w=420):
    tiles = [label(img, cap, w) for img, cap in items]
    th = max(t.shape[0] for t in tiles)
    tiles = [np.vstack([t, np.zeros((th - t.shape[0], w, 3), np.uint8)]) for t in tiles]
    while len(tiles) % cols:
        tiles.append(np.zeros((th, w, 3), np.uint8))
    rows = [np.hstack([np.pad(t, ((6, 6), (6, 6), (0, 0)), constant_values=40) for t in tiles[i:i + cols]])
            for i in range(0, len(tiles), cols)]
    return np.vstack(rows)


def main():
    os.makedirs(os.path.join(OUT, 'all'), exist_ok=True)
    lines = ['# Visual tests so far', '',
             'Every saved visual test of Organic Connections, in date order (collected 1 Dec 2026 by',
             '`tools/collect_visual_tests.py`). One contact sheet per phase; the numbered copies are in',
             '`all/` (git-ignored, the originals stay in `media/stills/` and `docs/`).', '']
    n = 0
    for phase, items in PHASES:
        loaded = []
        lines += ['## %s' % phase, '', '![](sheet_%s.png)' % phase[:2], '', '| # | Image | What it tested |', '|---|---|---|']
        for src, cap in items:
            path = os.path.join(ROOT, src)
            if not os.path.exists(path):
                print('missing', src)
                continue
            n += 1
            dst = '%02d_%s' % (n, os.path.basename(src))
            shutil.copy2(path, os.path.join(OUT, 'all', dst))
            img = cv2.imread(path)
            loaded.append((img, '%02d  %s' % (n, cap)))
            lines.append('| %02d | `%s` | %s |' % (n, src, cap))
        cv2.imwrite(os.path.join(OUT, 'sheet_%s.png' % phase[:2]), sheet(loaded))
        lines.append('')
    phase, src, times = RENDER
    path = os.path.join(ROOT, src)
    if os.path.exists(path):
        loaded = []
        lines += ['## %s' % phase, '', '![](sheet_%s.png)' % phase[:2], '',
                  'Frames from `%s` (20 s, 1280 x 1280, 60 fps; ProRes master next to it).' % src, '',
                  '| # | Frame | What it shows |', '|---|---|---|']
        for t in times:
            n += 1
            dst = os.path.join(OUT, 'all', '%02d_loop_render_%04.1fs.png' % (n, t))
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', path, '-frames:v', '1', dst], check=True)
            loaded.append((cv2.imread(dst), '%02d  loop render at %.1f s' % (n, t)))
            lines.append('| %02d | %.1f s | The idle loop running on its own (no touches) |' % (n, t))
        cv2.imwrite(os.path.join(OUT, 'sheet_%s.png' % phase[:2]), sheet(loaded))
        lines.append('')
    phase, items = LIVE
    loaded = []
    lines += ['## %s' % phase, '', '![](sheet_%s.png)' % phase[:2], '', '| # | Image | What it shows |', '|---|---|---|']
    for src, cap in items:
        path = os.path.join(ROOT, src)
        if not os.path.exists(path):
            continue
        n += 1
        shutil.copy2(path, os.path.join(OUT, 'all', '%02d_%s' % (n, os.path.basename(src))))
        loaded.append((cv2.imread(path), '%02d  %s' % (n, cap)))
        lines.append('| %02d | `%s` | %s |' % (n, src, cap))
    if loaded:
        cv2.imwrite(os.path.join(OUT, 'sheet_%s.png' % phase[:2]), sheet(loaded))
    lines.append('')
    open(os.path.join(OUT, 'README.md'), 'w').write('\n'.join(lines))
    print('collected', n, 'images into', OUT)


if __name__ == '__main__':
    main()
