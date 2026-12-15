"""Diagrams for the client document (docs/client/installation-document.md).

    python3 tools/docs/make_client_diagrams.py

Writes SVGs to docs/client/img/diagrams/. Plain SVG, no dependencies; sizes in metres are drawn to scale
where the drawing says so. Edit the numbers here and re-run.
"""
import base64, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'docs', 'client', 'img', 'diagrams')
RENDERS = os.environ.get('RENDERS', os.path.join(ROOT, 'docs', 'client', 'img', 'renders'))

INK = '#1d1d1f'; MUTED = '#6e6e73'; LINE = '#c7c7cc'
CANVAS = '#2b2b2e'; ZONE = '#4a4a50'; AWARE = '#eef0f3'
STONE = '#f4f1ea'; ACCENT = '#3a7bd5'; LED = '#e0a030'
ZONE_D = 3        # depth of the interaction zone in m (15 Dec 2026: canvas 4 + zone 3 = 7 x 7 m of projection)
FONT = "font-family='Helvetica Neue, Helvetica, Arial, sans-serif'"


def svg(w, h, body, bg='#ffffff'):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='{w}' height='{h}' {FONT}>"
            f"<rect width='{w}' height='{h}' fill='{bg}'/>"
            "<defs><marker id='arr' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto-start-reverse'>"
            f"<path d='M0,0 L10,5 L0,10 z' fill='{INK}'/></marker>"
            "<marker id='arrA' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto-start-reverse'>"
            f"<path d='M0,0 L10,5 L0,10 z' fill='{ACCENT}'/></marker>"
            "<marker id='tick' viewBox='0 0 10 10' refX='5' refY='5' markerWidth='8' markerHeight='8' orient='auto'>"
            f"<path d='M5,0 L5,10' stroke='{INK}' stroke-width='1.5'/></marker></defs>"
            f"{body}</svg>")


def text(x, y, s, size=14, fill=INK, anchor='middle', weight='normal', italic=False):
    st = " font-style='italic'" if italic else ''
    return f"<text x='{x:.1f}' y='{y:.1f}' font-size='{size}' fill='{fill}' text-anchor='{anchor}' font-weight='{weight}'{st}>{s}</text>"


def rect(x, y, w, h, fill='none', stroke=INK, sw=1.5, dash=None, rx=0):
    d = f" stroke-dasharray='{dash}'" if dash else ''
    return f"<rect x='{x:.1f}' y='{y:.1f}' width='{w:.1f}' height='{h:.1f}' rx='{rx}' fill='{fill}' stroke='{stroke}' stroke-width='{sw}'{d}/>"


def line(x1, y1, x2, y2, stroke=INK, sw=1.5, dash=None, marker=None, marker_start=None):
    d = f" stroke-dasharray='{dash}'" if dash else ''
    m = f" marker-end='url(#{marker})'" if marker else ''
    ms = f" marker-start='url(#{marker_start})'" if marker_start else ''
    return f"<line x1='{x1:.1f}' y1='{y1:.1f}' x2='{x2:.1f}' y2='{y2:.1f}' stroke='{stroke}' stroke-width='{sw}'{d}{m}{ms}/>"


def circle(x, y, r, fill=STONE, stroke=INK, sw=1.5, dash=None):
    d = f" stroke-dasharray='{dash}'" if dash else ''
    return f"<circle cx='{x:.1f}' cy='{y:.1f}' r='{r:.1f}' fill='{fill}' stroke='{stroke}' stroke-width='{sw}'{d}/>"


def dim(x1, y1, x2, y2, label, off=0, size=13, side=-1):
    """Dimension line with ticks and a label in the middle (side: -1 above / left, +1 below / right)."""
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    vertical = abs(x2 - x1) < abs(y2 - y1)
    out = line(x1, y1, x2, y2, sw=1, marker='tick', marker_start='tick')
    if vertical:
        out += f"<text x='{mx + side * 8:.1f}' y='{my + 4:.1f}' font-size='{size}' fill='{INK}' text-anchor='{'end' if side < 0 else 'start'}'>{label}</text>"
    else:
        out += text(mx, my + (side * 7 if side < 0 else 17), label, size)
    return out


def write(name, content):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), 'w') as f:
        f.write(content)
    print('wrote', name)


# ---------------------------------------------------------------------------------------------- site map
def site_map():
    # venue model coordinates in metres (x east, z south), see viewer/venue/index.html ROOMS
    s, ox, oy = 8.0, 220, 110          # px per metre, origin offset
    X = lambda x: ox + x * s
    Y = lambda z: oy + (z + 23) * s
    b = ''
    rooms = [('Hall 4', -24, 24.9, -12, 17), ('Hall 5', 63.2, 86, -23, 20), ('', 36.9, 51.3, 5.0, 32.3)]
    for name, x0, x1, z0, z1 in rooms:
        b += rect(X(x0), Y(z0), (x1 - x0) * s, (z1 - z0) * s, fill='#f2f2f4', stroke=MUTED, sw=1.5)
    b += rect(X(24.9), Y(0.2), (63.2 - 24.9) * s, 4.8 * s, fill='#f2f2f4', stroke=MUTED, sw=1.5)
    b += rect(X(24.0), Y(0.6), 1.8 * s, 4.0 * s, fill='#f2f2f4', stroke='none')    # open doorways
    b += rect(X(62.4), Y(0.6), 1.6 * s, 4.0 * s, fill='#f2f2f4', stroke='none')
    b += rect(X(37.4), Y(4.6), 13.4 * s, 1.0 * s, fill='#f2f2f4', stroke='none')
    # installation in Hall 4: main canvas 4 m deep (x -9.36..-5.36), zone in front, 7 m wide around z 2.3
    b += rect(X(-9.36), Y(-1.2), 4 * s, 7 * s, fill=CANVAS, stroke='none')
    b += rect(X(-5.36), Y(-1.2), ZONE_D * s, 7 * s, fill=ZONE, stroke='none')
    for zx, zz in [(-9.36 + y, 5.8 - x) for x, y in STONES]:
        b += circle(X(zx), Y(zz), 3.2, fill=STONE, stroke='none')
    # LED branches from the entrance (x 44.2) toward each hall
    b += line(X(44.2), Y(0.6), X(27.3), Y(0.6), stroke=LED, sw=4)
    b += line(X(44.2), Y(0.6), X(61.1), Y(0.6), stroke=LED, sw=4)
    b += line(X(36), Y(0.6), X(34), Y(1.8), stroke=LED, sw=2.5) + line(X(52), Y(0.6), X(54), Y(1.8), stroke=LED, sw=2.5)
    # Hall 5 raised canvas
    b += line(X(73.27), Y(-0.5), X(73.27), Y(5.5), stroke=ACCENT, sw=5)
    # entrance
    b += f"<path d='M{X(44.2) - 9},{Y(0.2) - 22} h18 l-9,14 z' fill='{INK}'/>"
    b += text(X(44.2), Y(0.2) - 46, 'Main entrance', 15, weight='bold')
    # labels
    b += text(X(0.45), Y(-12) + 26, 'Hall 4', 20, weight='bold')
    b += text(X(74.6), Y(-23) + 26, 'Hall 5', 20, weight='bold')
    b += text(X(44.1), Y(32.3) - 14, 'side hall', 14, MUTED)
    b += text(X(44.2), Y(5.0) + 22, 'Corridor', 15, weight='bold')
    b += line(X(-7.4), Y(5.8), X(-7.4), Y(11), stroke=INK, sw=1)
    b += text(X(-7.4), Y(11) + 16, 'the installation', 14)
    b += text(X(-7.4), Y(11) + 33, 'main canvas + interaction zone', 12, MUTED)
    b += line(X(73.27), Y(5.5), X(73.27), Y(11), stroke=INK, sw=1)
    b += text(X(73.27), Y(11) + 16, 'raised canvas', 14)
    b += line(X(52), Y(0.6), X(56), Y(-7), stroke=INK, sw=1)
    b += text(X(56), Y(-7) - 6, 'LED branches', 14)
    # legend
    lx, ly = 40, Y(32.3) + 70
    b += rect(lx, ly - 12, 20, 14, fill=CANVAS, stroke='none') + text(lx + 28, ly, 'main canvas (keystones)', 13, anchor='start')
    b += rect(lx + 230, ly - 12, 20, 14, fill=ZONE, stroke='none') + text(lx + 258, ly, 'interaction zone', 13, anchor='start')
    b += line(lx + 410, ly - 5, lx + 440, ly - 5, stroke=LED, sw=4) + text(lx + 448, ly, 'LED branches', 13, anchor='start')
    b += line(lx + 590, ly - 5, lx + 620, ly - 5, stroke=ACCENT, sw=5) + text(lx + 628, ly, 'raised canvas (Hall 5)', 13, anchor='start')
    # scale bar
    b += line(lx, ly + 30, lx + 10 * s, ly + 30, sw=2, marker='tick', marker_start='tick') + text(lx + 5 * s, ly + 48, '10 m', 12)
    w, h = int(X(86) + 60), int(ly + 64)
    return svg(w, h, b)


# ---------------------------------------------------------------------------------------------- Hall 4 zones
def zones():
    s = 60.0
    W, cw, cd, zd = 1000, 7, 4, ZONE_D
    ox = (W - cw * s) / 2
    top = 150
    b = ''
    # awareness zone: dashed boundary well around the installation, empty
    b += rect(ox - 2.6 * s, top - 1.4 * s, (cw + 5.2) * s, (cd + zd + 4.4) * s, fill=AWARE, stroke=MUTED, sw=1.2, dash='8 6', rx=24)
    b += rect(ox, top, cw * s, cd * s, fill=CANVAS, stroke='none')
    b += rect(ox, top + cd * s, cw * s, zd * s, fill=ZONE, stroke='none')
    for (x, y) in STONES:
        b += circle(ox + x * s, top + y * s, 0.2 * s + 3)
    b += text(ox + cw * s / 2, top + 34, 'MAIN CANVAS', 17, '#ffffff', weight='bold')
    b += text(ox + cw * s / 2, top + 54, 'keystones, projection', 13, '#d0d0d4')
    b += text(ox + cw * s / 2, top + cd * s + 34, 'INTERACTION ZONE', 17, '#ffffff', weight='bold')
    b += text(ox + cw * s / 2, top + cd * s + 54, 'projection, overhead tracking', 13, '#d0d0d4')
    ay = top + (cd + zd) * s + 2.6 * s
    b += text(ox - 2.6 * s + 22, ay, 'AWARENESS ZONE', 17, MUTED, anchor='start', weight='bold')
    b += text(ox - 2.6 * s + 22, ay + 20, 'nothing placed here: the distance from', 13, MUTED, anchor='start')
    b += text(ox - 2.6 * s + 22, ay + 37, 'which visitors first notice the installation', 13, MUTED, anchor='start')
    # visitors and flow
    fy = top + (cd + zd) * s
    for vx in (0.9, 2.0, 2.9):
        b += circle(ox + cw * s / 2 + vx * s, fy + 2.2 * s, 7, fill=ACCENT, stroke='none')
    b += line(ox + cw * s / 2, fy + 2.0 * s, ox + cw * s / 2, fy + 0.35 * s, stroke=ACCENT, sw=3, marker='arrA')
    b += text(ox + cw * s / 2 + 16, fy + 1.4 * s, 'visitor flow', 14, ACCENT, anchor='start')
    b += dim(ox, top - 14, ox + cw * s, top - 14, '7 m', side=-1)
    b += dim(ox + cw * s + 16, top, ox + cw * s + 16, top + cd * s, '4 m', side=1)
    b += dim(ox + cw * s + 16, top + cd * s, ox + cw * s + 16, fy, f'{ZONE_D} m', side=1)
    h = int(top - 1.4 * s + (cd + zd + 4.4) * s + 40)
    return svg(W, h, b)


# keystone centres on the 7 x 4 m canvas (x across, y from the back): zigzag, two each side of the open corridor
STONES = [(1.5, 0.9), (5.3, 1.45), (1.6, 2.95), (5.55, 3.45)]


def placement():
    s = 110.0
    cw, cd = 7, 4
    ox, top = 90, 90
    b = rect(ox, top, cw * s, cd * s, fill=CANVAS, stroke='none')
    # open corridor 1.6 m in the middle, along the visitor flow
    cx0 = ox + (cw / 2 - 0.8) * s
    b += rect(cx0, top, 1.6 * s, cd * s, fill='#3a3a3e', stroke='#9a9aa0', sw=1.2, dash='6 5')
    b += text(ox + cw / 2 * s, top + cd * s / 2 - 8, 'OPEN CORRIDOR', 14, '#ffffff', weight='bold')
    b += text(ox + cw / 2 * s, top + cd * s / 2 + 12, 'no stones', 12, '#d0d0d4')
    # 30 cm edge margin (stone edge >= 30 cm from the canvas edge)
    m = 0.3 * s
    b += rect(ox + m, top + m, (cw - 0.6) * s, (cd - 0.6) * s, stroke='#9a9aa0', sw=1, dash='3 4')
    pts = [(ox + x * s, top + y * s) for x, y in STONES]
    b += f"<polyline points='{' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)}' fill='none' stroke='{ACCENT}' stroke-width='2' stroke-dasharray='7 5'/>"
    for i, (x, y) in enumerate(pts):
        b += circle(x, y, 0.5 * s, fill='none', stroke='#8a8a90', sw=1, dash='3 3')     # 30 cm interaction area
        b += circle(x, y, 0.2 * s)
        b += text(x, y + 5, f'K{i + 1}', 13, INK, weight='bold')
    # 160 cm edge to edge between K1 and K3
    (x1, y1), (x3, y3) = pts[0], pts[2]
    a = math.atan2(y3 - y1, x3 - x1)
    ex1, ey1 = x1 + 0.2 * s * math.cos(a), y1 + 0.2 * s * math.sin(a)
    ex3, ey3 = x3 - 0.2 * s * math.cos(a), y3 - 0.2 * s * math.sin(a)
    b += line(ex1 - 30, ey1, ex3 - 30, ey3, stroke='#ffffff', sw=1, marker='tick', marker_start='tick')
    b += f"<text x='{(ex1 + ex3) / 2 - 40:.1f}' y='{(ey1 + ey3) / 2 + 5:.1f}' font-size='13' fill='#ffffff' text-anchor='end'>≥ 160 cm</text>"
    b += dim(cx0, top + cd * s + 22, cx0 + 1.6 * s, top + cd * s + 22, '160 cm', side=1)
    b += dim(ox, top - 18, ox + cw * s, top - 18, '7 m', side=-1)
    b += dim(ox - 18, top, ox - 18, top + cd * s, '4 m', side=-1)
    # legend
    ly = top + cd * s + 80
    b += circle(ox + 10, ly - 5, 8) + text(ox + 26, ly, 'keystone, Ø 40 cm', 13, anchor='start')
    b += circle(ox + 220, ly - 5, 10, fill='none', stroke='#8a8a90', sw=1, dash='3 3') + text(ox + 238, ly, '30 cm interaction area', 13, anchor='start')
    b += line(ox + 430, ly - 5, ox + 470, ly - 5, stroke=ACCENT, sw=2, dash='7 5') + text(ox + 478, ly, 'zigzag', 13, anchor='start')
    b += line(ox + 560, ly - 5, ox + 600, ly - 5, stroke='#9a9aa0', sw=1, dash='3 4') + text(ox + 608, ly, '30 cm from the edge', 13, anchor='start')
    b += text(ox + cw * s / 2, ly + 34, 'visitors enter from the bottom (interaction zone side)', 13, MUTED)
    return svg(int(ox + cw * s + 60), int(ly + 52), b)


def accessibility():
    s = 120.0
    b = ''
    gy = 260
    x1, x2 = 220, 220 + (0.4 + 1.6) * s
    for x in (x1, x2):
        b += circle(x, gy, 0.5 * s, fill='none', stroke='#8a8a90', sw=1, dash='3 3')
        b += circle(x, gy, 0.2 * s)
    b += circle((x1 + x2) / 2, gy, 0.75 * s, fill='rgba(58,123,213,0.08)', stroke=ACCENT, sw=1.5, dash='6 4')
    b += text((x1 + x2) / 2, gy + 5, 'Ø 150 cm', 13, ACCENT, weight='bold')
    b += text((x1 + x2) / 2, gy + 22, 'wheelchair turning circle', 12, ACCENT)
    b += dim(x1 + 0.2 * s, gy - 0.95 * s, x2 - 0.2 * s, gy - 0.95 * s, '160 cm edge to edge', side=-1)
    b += dim(x1 - 0.2 * s, gy + 0.75 * s, x1 + 0.2 * s, gy + 0.75 * s, 'Ø 40', side=1, size=12)
    b += line(x2 + 0.2 * s, gy + 0.62 * s, x2 + 0.5 * s, gy + 0.62 * s, sw=1, marker='tick', marker_start='tick')
    b += text(x2 + 0.35 * s, gy + 0.62 * s + 17, '30 cm', 12)
    b += text(160, 60, 'TOP VIEW', 13, MUTED, anchor='start', weight='bold')
    # side view, to scale (hs px per cm): stone 100 cm, wheelchair user reaching the angled top
    sx, fy, hs = 640, 400, 2.4
    b += text(sx - 120, 60, 'SIDE VIEW (to scale)', 13, MUTED, anchor='start', weight='bold')
    b += line(sx - 140, fy, sx + 360, fy, stroke=MUTED, sw=1.5)
    b += egg(sx, fy, 40 * hs, 100 * hs, drop=TILT * hs) + touch_top(sx, fy, 40 * hs, 100 * hs, TILT * hs)
    b += dim(sx - 36 * hs, fy, sx - 36 * hs, fy - 100 * hs, '100 cm', side=-1)
    b += text(sx - 20, fy - 100 * hs - 14, 'angled touch surface', 12, ACCENT, anchor='end')
    # wheelchair user facing the stone (left); typical sizes: wheel Ø 60 cm, seat 50 cm, shoulder 105 cm, head 125 cm
    cm = lambda v: v * hs
    wx = sx + cm(95)                                   # rear wheel centre, 95 cm from the stone's axis
    W = lambda dx, y: (wx + cm(dx), fy - cm(y))
    def seg(a, c, sw=4):
        return line(*W(*a), *W(*c), sw=sw)
    b += circle(*W(0, 30), cm(30), fill='none', stroke=INK, sw=2.5)                  # rear wheel
    b += circle(*W(-40, 7), cm(7), fill='none', stroke=INK, sw=2)                    # caster
    b += seg((-40, 14), (-40, 50), 2) + seg((-40, 50), (8, 50), 3) + seg((8, 50), (12, 92), 3)    # frame, seat, backrest
    b += seg((4, 54), (-38, 56)) + seg((-38, 56), (-44, 14)) + seg((-44, 14), (-56, 12))         # thigh, shin, foot
    b += seg((4, 54), (0, 104), 5)                                                    # torso
    b += circle(*W(-3, 124), cm(10), fill=INK, stroke='none')                         # head
    hand = (sx + cm(14 * 0.36 * 2.0), fy - cm(100 - TILT * 0.75))
    b += line(*W(0, 102), *W(-22, 88), sw=4) + line(*W(-22, 88), *hand, sw=4)       # arm to the top
    b += dim(wx + cm(45), fy, wx + cm(45), fy - cm(125), 'about 125 cm', side=1, size=12)
    b += text(wx - cm(10), fy + 22, 'wheelchair user, same scale', 12, MUTED)
    return svg(1150, 450, b)


def egg(cx, base, w, h, fill=STONE, drop=0.0):
    """Keystone outline standing on `base` (y), wider in the middle. The top slopes down by `drop` px
    toward +x (the side the visitor stands on); `h` is the highest point."""
    bw, mw, tw = w / 2, w * 0.62, w * 0.36
    p = (f"M{cx - bw:.1f},{base:.1f} C{cx - mw * 1.05:.1f},{base - h * 0.35:.1f} {cx - mw:.1f},{base - h * 0.7:.1f} {cx - tw:.1f},{base - h:.1f} "
         f"L{cx + tw:.1f},{base - h + drop:.1f} C{cx + mw:.1f},{base - h * 0.7:.1f} {cx + mw * 1.05:.1f},{base - h * 0.35:.1f} {cx + bw:.1f},{base:.1f} Z")
    return f"<path d='{p}' fill='{fill}' stroke='{INK}' stroke-width='1.8'/>"


def touch_top(cx, base, w, h, drop):
    """The conductive top surface (accent line along the sloped top)."""
    tw = w * 0.36
    return line(cx - tw, base - h, cx + tw, base - h + drop, stroke=ACCENT, sw=6)


TILT = 8          # cm the top drops from back to front (slightly angled toward the visitor)


def keystone_dims():
    hs = 3.2
    fy = 400
    cx = 230
    b = text(cx, 40, 'SIDE VIEW', 13, MUTED, weight='bold')
    b += line(cx - 150, fy, cx + 190, fy, stroke=MUTED)
    b += egg(cx, fy, 40 * hs, 100 * hs, drop=TILT * hs) + touch_top(cx, fy, 40 * hs, 100 * hs, TILT * hs)
    b += dim(cx - 20 * hs, fy + 24, cx + 20 * hs, fy + 24, 'Ø 40 cm', side=1)
    b += dim(cx - 95, fy, cx - 95, fy - 100 * hs, '100 cm', side=-1)
    b += line(cx + 30, fy - 100 * hs + 18, cx + 80, fy - 100 * hs - 26, sw=1)
    b += text(cx + 84, fy - 100 * hs - 34, 'conductive touch surface,', 12, ACCENT, anchor='start')
    b += text(cx + 84, fy - 100 * hs - 18, 'slightly angled toward the visitor', 12, ACCENT, anchor='start')
    b += line(cx + 175, fy - 40, cx + 110, fy - 40, stroke=ACCENT, sw=2.5, marker='arrA')
    b += text(cx + 150, fy - 52, 'visitor', 12, ACCENT)
    tx = 660
    b += text(tx, 40, 'TOP VIEW', 13, MUTED, weight='bold')
    b += circle(tx, 230, 0.62 * 40 * hs, fill=STONE)
    b += circle(tx, 230, 20 * hs, fill='none', stroke='#8a8a90', sw=1, dash='4 4')
    b += f"<ellipse cx='{tx}' cy='230' rx='{0.36 * 40 * hs:.1f}' ry='{0.36 * 40 * hs * 0.97:.1f}' fill='{ACCENT}'/>"
    b += text(tx, 235, 'touch', 13, '#ffffff', weight='bold')
    b += line(tx + 0.62 * 40 * hs + 70, 230, tx + 0.62 * 40 * hs + 12, 230, stroke=ACCENT, sw=2.5, marker='arrA')
    b += text(tx + 0.62 * 40 * hs + 35, 218, 'visitor', 12, ACCENT)
    b += text(tx, 230 + 0.62 * 40 * hs + 26, 'dashed: Ø 40 cm base', 12, MUTED)
    b += text(tx, 230 + 0.62 * 40 * hs + 44, 'wider in the middle', 12, MUTED)
    return svg(900, 450, b)


# ---------------------------------------------------------------------------------------------- tech
def rig_section():
    s = 70.0
    ox, fy = 80, 460
    b = ''
    cd, zd = 4, ZONE_D
    b += line(ox - 40, fy, ox + (cd + zd + 2.2) * s, fy, stroke=MUTED, sw=2)
    b += rect(ox, fy, cd * s, 8, fill=CANVAS, stroke='none') + rect(ox + cd * s, fy, zd * s, 8, fill=ZONE, stroke='none')
    b += text(ox + cd * s / 2, fy + 30, 'main canvas (4 m)', 13) + text(ox + (cd + zd / 2) * s, fy + 30, f'interaction zone ({zd} m)', 13)
    ry = fy - 5 * s
    b += rect(ox - 20, ry - 10, (cd + zd) * s + 40, 12, fill='#e5e5ea', stroke=MUTED, sw=1)
    b += text(ox - 26, ry - 14, 'rig, about 5 m', 13, anchor='start', weight='bold')
    b += dim(ox - 30, fy, ox - 30, ry, '5 m', side=-1)
    for cx in (ox + cd * s / 2, ox + (cd + zd / 2) * s):          # projectors + light cones
        b += f"<path d='M{cx - 6},{ry + 18} L{ox if cx < ox + cd * s else ox + cd * s},{fy} L{(ox + cd * s) if cx < ox + cd * s else ox + (cd + zd) * s},{fy} L{cx + 6},{ry + 18} Z' fill='rgba(58,123,213,0.07)' stroke='{ACCENT}' stroke-width='1' stroke-dasharray='5 4'/>"
        b += rect(cx - 22, ry + 2, 44, 18, fill=INK, stroke='none', rx=3) + text(cx, ry + 15, 'projector', 10, '#ffffff')
    cx = ox + (cd + zd / 2) * s + 60
    b += rect(cx - 14, ry + 2, 28, 14, fill=ACCENT, stroke='none', rx=3) + text(cx + 22, ry + 32, 'depth / IR camera', 12, ACCENT, anchor='start')
    hs = 0.7
    for kx in (ox + 1.2 * s, ox + 2.9 * s):
        b += egg(kx, fy, 40 * hs, 100 * hs, drop=TILT * hs)
    b += text(ox + 2.05 * s, fy - 100 * hs - 12, 'keystones (1 m)', 12)
    px = ox + (cd + 1.9) * s     # visitor
    b += circle(px, fy - 160 * hs - 10, 10, fill=INK, stroke='none') + line(px, fy - 160 * hs, px, fy - 80 * hs, sw=4) + line(px, fy - 80 * hs, px - 8, fy, sw=3) + line(px, fy - 80 * hs, px + 8, fy, sw=3)
    b += f"<ellipse cx='{px}' cy='{fy - 2}' rx='26' ry='5' fill='{ACCENT}' opacity='0.5'/>"
    b += text(px, fy - 160 * hs - 46, 'visitor, light', 12) + text(px, fy - 160 * hs - 30, 'at the feet', 12)
    # computer + switch at the side
    bx = ox + (cd + zd) * s + 1.0 * s
    b += rect(bx, fy - 120, 110, 40, fill='#ffffff', stroke=INK, rx=4) + text(bx + 55, fy - 95, 'show computer', 12)
    b += rect(bx, fy - 60, 110, 34, fill='#ffffff', stroke=INK, rx=4) + text(bx + 55, fy - 38, 'PoE switch', 12)
    b += text(ox + (cd + zd) / 2 * s, 40, 'SIDE SECTION, HALL 4', 13, MUTED, weight='bold')
    return svg(int(bx + 150), fy + 60, b)


def box(x, y, w, h, t, sub=None, fill='#ffffff', stroke=INK, color=INK):
    b = rect(x, y, w, h, fill=fill, stroke=stroke, rx=8)
    if sub:
        b += text(x + w / 2, y + h / 2 - 3, t, 14, color, weight='bold') + text(x + w / 2, y + h / 2 + 15, sub, 11, MUTED)
    else:
        b += text(x + w / 2, y + h / 2 + 5, t, 14, color, weight='bold')
    return b


def system_hall4():
    b = ''
    b += box(40, 40, 170, 56, 'Keystones K1…K4', 'touch, ESP32-S3')
    b += box(40, 170, 170, 56, 'Depth / IR cameras', 'above the zone')
    b += box(300, 40, 170, 56, 'PoE switch', 'data + power')
    b += box(560, 100, 190, 70, 'Show computer', 'TouchDesigner, live network', fill='#f2f6fd', stroke=ACCENT)
    b += box(840, 40, 170, 56, 'Projector(s)', 'main canvas')
    b += box(840, 170, 170, 56, 'Projector(s)', 'interaction zone')
    b += line(210, 68, 298, 68, marker='arr') + text(254, 58, 'Ethernet + PoE', 11, MUTED)
    b += line(470, 68, 560, 118, marker='arr') + text(530, 74, 'touches (OSC)', 11, MUTED, anchor='start')
    b += line(210, 198, 560, 152, marker='arr') + text(385, 192, 'depth images', 11, MUTED)
    b += line(750, 120, 838, 68, marker='arr') + line(750, 150, 838, 198, marker='arr')
    b += text(776, 82, 'video', 11, MUTED, anchor='end') + text(776, 200, 'video', 11, MUTED, anchor='end')
    b += rect(20, 20, 480, 226, stroke=LINE, sw=1, dash='5 5', rx=12)
    b += text(260, 268, 'closed installation network', 12, MUTED)
    return svg(1040, 290, b)


def system_corridor():
    b = box(40, 50, 180, 56, 'Show computer', 'light pattern, live', fill='#f2f6fd', stroke=ACCENT)
    b += box(300, 50, 160, 56, 'Network switch')
    b += box(540, 50, 160, 56, 'Art-Net node', 'drives the strips')
    b += box(780, 50, 180, 56, 'LED branches', 'addressable, 12 V', stroke=LED)
    b += line(220, 78, 298, 78, marker='arr') + line(460, 78, 538, 78, marker='arr') + line(700, 78, 778, 78, marker='arr')
    b += text(379, 136, 'closed installation network', 12, MUTED)
    return svg(1000, 160, b)


# ---------------------------------------------------------------------------------------------- scaling
def area_plan(areas, zones_, title, cols=1, rows=1):
    """areas: list of (col, row) main canvas areas (row 0 = back); zones_: list of cols with an interaction zone."""
    s = 40.0
    cw, cd, zd = 7, 4, ZONE_D
    W = max(120 + cols * cw * s, 680)
    ox, top = (W - cols * cw * s) / 2, 70
    b = text(W / 2, 40, title, 15, INK, weight='bold')
    for c, r in areas:
        x, y = ox + c * cw * s, top + r * cd * s
        b += rect(x, y, cw * s, cd * s, fill=CANVAS, stroke='#ffffff', sw=2)
        for kx, ky in STONES:
            b += circle(x + kx * s, y + ky * s, 0.2 * s + 2, stroke='none')
        b += f"<path d='M{x + cw * s / 2 - 10},{y + 10} l20,0 l-10,14 z' fill='#8a8a90'/>"
        b += text(x + cw * s - 8, y + 18, 'projector', 10, '#b0b0b5', anchor='end')
    zy = top + rows * cd * s
    for c in zones_:
        x = ox + c * cw * s
        b += rect(x, zy, cw * s, zd * s, fill=ZONE, stroke='#ffffff', sw=2)
        b += text(x + cw * s / 2, zy + zd * s / 2 + 5, 'interaction zone', 12, '#ffffff')
    fy = zy + zd * s
    b += line(ox + cols * cw * s / 2, fy + 52, ox + cols * cw * s / 2, fy + 12, stroke=ACCENT, sw=3, marker='arrA')
    b += text(ox + cols * cw * s / 2 + 12, fy + 42, 'visitor flow', 12, ACCENT, anchor='start')
    return svg(int(W), int(fy + 70), b)


# ---------------------------------------------------------------------------------------------- Hall 5
def hall5_front():
    s = 80.0
    ox, fy = 90, 520
    cw, ch, el = 7, 4, 1
    b = text(ox + cw * s / 2, 36, 'FRONT VIEW', 13, MUTED, weight='bold')
    b += line(ox - 50, fy, ox + cw * s + 120, fy, stroke=MUTED, sw=2)
    b += rect(ox, fy - el * s, cw * s, el * s, fill='#e5e5ea', stroke=INK, sw=1.5)
    b += text(ox + cw * s / 2, fy - el * s / 2 + 5, 'elevation', 13, MUTED)
    gap = 0.2          # as in the venue model (layout_7x7.py)
    pw = (cw - 2 * gap) / 3
    for i in range(3):
        x = ox + i * (pw + gap) * s
        b += rect(x, fy - (el + ch) * s, pw * s, ch * s, fill=CANVAS, stroke='none')
        b += text(x + pw * s / 2, fy - (el + ch / 2) * s + 5, f'canvas {i + 1}', 14, '#ffffff', weight='bold')
    b += dim(ox, fy - (el + ch) * s - 20, ox + cw * s, fy - (el + ch) * s - 20, '7 m (three canvases)', side=-1)
    b += dim(ox + cw * s + 24, fy - el * s, ox + cw * s + 24, fy - (el + ch) * s, '4 m', side=1)
    b += dim(ox + cw * s + 24, fy, ox + cw * s + 24, fy - el * s, '1 m', side=1)
    b += dim(ox + cw * s + 84, fy, ox + cw * s + 84, fy - (el + ch) * s, '5 m', side=1)
    return svg(int(ox + cw * s + 150), fy + 40, b)


def hall5_side():
    s = 40.0
    ox, fy = 90, 380
    b = text(ox + 7 * s, 40, 'SIDE VIEW', 13, MUTED, weight='bold')
    b += line(ox - 30, fy, ox + 14.5 * s, fy, stroke=MUTED, sw=2)
    # entrance wall with the projector above the door (left), canvases on their elevation (right)
    b += rect(ox - 12, fy - 5.6 * s, 12, 5.6 * s, fill='#e5e5ea', stroke=MUTED, sw=1)
    b += rect(ox - 12, fy - 3.5 * s, 12, 3.5 * s, fill='#ffffff', stroke=MUTED, sw=1)
    b += text(ox - 6, fy + 20, 'entrance from the corridor', 12, MUTED, anchor='start')
    px, py = ox + 10, fy - 5.0 * s
    cx = ox + 11 * s
    b += rect(cx, fy - 1 * s, 18, 1 * s, fill='#e5e5ea', stroke=INK, sw=1)
    b += rect(cx + 6, fy - 5 * s, 8, 4 * s, fill=CANVAS, stroke='none')
    b += f"<path d='M{px + 22},{py + 4} L{cx + 6},{fy - 5 * s} L{cx + 6},{fy - 1 * s} Z' fill='rgba(58,123,213,0.08)' stroke='{ACCENT}' stroke-width='1' stroke-dasharray='5 4'/>"
    b += rect(px, py - 6, 26, 16, fill=INK, stroke='none', rx=3)
    b += text(px + 2, py - 14, 'projector, above the entrance, angled toward the canvases', 12, anchor='start')
    b += dim(ox, fy + 44, cx + 6, fy + 44, '10–11.5 m', side=1)
    b += dim(ox - 30, fy, ox - 30, py, '5 m', side=-1)
    b += text(cx + 30, fy - 3 * s, 'canvases', 12, anchor='start') + text(cx + 30, fy - 3 * s + 16, '4 m high', 12, MUTED, anchor='start')
    b += text(cx + 30, fy - 0.4 * s, 'on 1 m elevation', 12, MUTED, anchor='start')
    b += circle(ox + 6.5 * s, fy - 1.6 * s - 10, 9, fill=INK, stroke='none') + line(ox + 6.5 * s, fy - 1.6 * s, ox + 6.5 * s, fy - 0.8 * s, sw=4)
    b += line(ox + 6.5 * s, fy - 0.8 * s, ox + 6.5 * s - 7, fy, sw=3) + line(ox + 6.5 * s, fy - 0.8 * s, ox + 6.5 * s + 7, fy, sw=3)
    b += text(ox + 6.5 * s, fy - 2.1 * s - 6, 'visitors', 12, MUTED)
    return svg(int(cx + 160), fy + 80, b)


def main():
    write('hall4_zones.svg', zones())
    write('keystone_placement.svg', placement())
    write('keystone_accessibility.svg', accessibility())
    write('keystone_dimensions.svg', keystone_dims())
    write('hall4_rig_section.svg', rig_section())
    write('hall4_system.svg', system_hall4())
    write('corridor_system.svg', system_corridor())
    write('scaling_minimum.svg', area_plan([(0, 0)], [0], 'Minimum area: 4 keystones, 1 projector, 1 interaction zone'))
    write('scaling_width.svg', area_plan([(0, 0), (1, 0)], [0, 1], 'Extended in width: each new area adds an interaction zone', cols=2))
    write('scaling_depth.svg', area_plan([(0, 0), (0, 1)], [0], 'Extended in depth: the interaction zone stays', rows=2))
    write('hall4_annotated.svg', annotated())
    write('hall5_front.svg', hall5_front())
    write('hall5_side.svg', hall5_side())


def annotated():
    """hall4_zone_edge render with labels (the photo is embedded, so the SVG works on its own)."""
    with open(os.path.join(RENDERS, 'hall4_zone_edge.jpg'), 'rb') as f:
        data = base64.b64encode(f.read()).decode()
    W, H = 1600, 900
    b = f"<image href='data:image/jpeg;base64,{data}' x='0' y='0' width='{W}' height='{H}'/>"
    labels = [  # (point x, y, label x, y, text)   in px of the 1600 x 900 image
        (760, 75, 400, 130, 'hanging stones'),
        (495, 480, 270, 340, 'keystones'),
        (800, 560, 800, 455, 'main canvas'),
        (860, 720, 1180, 800, 'interaction zone'),
        (1400, 455, 1400, 340, 'flower beds'),
    ]
    for px, py, lx, ly, t in labels:
        b += f"<line x1='{px}' y1='{py}' x2='{lx}' y2='{ly}' stroke='#ffffff' stroke-width='1.5'/>"
        b += f"<circle cx='{px}' cy='{py}' r='5' fill='#ffffff'/>"
        tw = len(t) * 9.6 + 24
        b += f"<rect x='{lx - tw / 2:.0f}' y='{ly - 20}' width='{tw:.0f}' height='30' rx='15' fill='rgba(0,0,0,0.72)' stroke='#ffffff' stroke-width='1'/>"
        b += f"<text x='{lx}' y='{ly}' font-size='17' fill='#ffffff' text-anchor='middle'>{t}</text>"
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' height='{H}' {FONT}>{b}</svg>")


if __name__ == '__main__':
    main()
