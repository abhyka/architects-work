"""LedsExt.py - /leds/LedsExt (extension on the leds COMP, op.Leds)

F5 addressable LEDs. Every LED gets a position in floor metres. Stone LEDs take the main
canvas (loop + network) sampled at their position; the corridor is its own look (below).
Art-Net reads only null_out_pixels.

LED map (built from op.Config, rebuilt when the venue changes):
  corridor   two strips along the corridor edge (y = space depth), either side of the
             emergency-exit gap in the middle: led_corridor_each_side_m each, Leds Per
             Metre. Indicative layout until the blueprint fixes the strip route.
  keystone   a ring of Ring Leds around every keystone (Keystone Radius) - Keystone LEDs switch, off for now
  hanging    a ring of Ring Leds around every hanging stone (Hanging Radius) - Hanging LEDs switch, off for now
Corridor (Corridor par):
  signal     mostly White, and now and then (every Signal Min..Max s, or the Signal Now
             pulse) a dark signal runs along both strips at Signal Speed, Signal Width
             long, Signal Depth dark (1 = fully off). Signal Direction: inward = from the
             far ends toward the exit gap / installation, outward = the other way.
  canvas     sample a band near the canvas edge closest to the corridor, stretched along
             the whole corridor (u = position along it) - the first stub's look.

Modes (Mode par), for the canvas-sampled LEDs:
  loop       just the sampled canvas
  reactive   + touched keystones pulse to white (Pulse Rate; no accent colour since 25 Nov)
             + brightness follows op.State: Idle Brightness when idle, 1 otherwise (smoothed)

Outputs: led_map (table) id, group, index, x, y  |  null_out_pixels (CHOP) r, g, b,
one sample per LED in led_map order  |  null_preview (TOP) strip / top-down view  |
dmxout_artnet (Art-Net, Packet Per Channel): one CHOP channel per universe, 170 RGB LEDs
per universe, blocks in order corridor left, corridor right (each from the gap outward),
keystone rings, hanging rings; universes count up from Start Universe (dmx_routing).

The LED data image (script_leddata, W x rows, float): r = u, g = v, b = pulse 0-1 or the
direct white level, a = 1 sample the canvas / 2 use b as a white level / 0 padding.
W <= 1024 keeps it under the Non-Commercial limit.

USB Strip (page USB Strip, desk test 26 Nov): the corridor also goes to the keystone board's
strip over the USB cable (op.Touch serial_keystones, which must be open: touch Serial on), as
binary frames 0xA5 0x5A n (r g b) x n checksum, Strip Rate per second, scaled by Strip Level
(the board also limits current). Order along the strip: the left side from its far end to the
exit gap, then the right side from the gap outward, so it reads like the real corridor.
Firmware: firmware/keystone_esp32 (CORRIDOR_LEDS after the keystone LEDs).
"""

import math
import random
import numpy as np

ROW = 1024
PER_UNIVERSE = 170                                   # RGB LEDs in one DMX universe (510 slots)
GROUPS = ['corridor', 'keystone', 'hanging']


class LedsExt:

    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        self.leds = np.zeros((0, 2), np.float32)     # x, y in metres
        self.uv = np.zeros((0, 2), np.float32)
        self.group = np.zeros(0, np.int32)
        self.owner = []                              # keystone id per LED ('' if none)
        self.pulse = np.zeros(0, np.float32)
        self.gain = 1.0
        self.phase = 0.0
        self.dist = np.zeros(0, np.float32)          # corridor: metres from the centre (-1 = not corridor)
        self.side = np.zeros(0, np.int32)            # corridor: -1 left, 1 right, 0 not corridor
        self.level = np.zeros(0, np.float32)         # corridor white level 0-1 (signal look)
        self.signals = []                            # running dark signals: position in metres from the centre
        self.next_signal = 2.0
        self._dist_range = (0.0, 0.0)
        self._key = None
        self._strip_t = 0.0
        self.Rebuild()

    # ------------------------------------------------------------ promoted

    @property
    def Count(self):
        return len(self.leds)

    @property
    def Gain(self):
        return self.gain

    @property
    def Width(self):
        return max(1, min(ROW, self.Count))

    @property
    def Rows(self):
        return max(1, math.ceil(self.Count / ROW))

    def Rebuild(self):
        """Build the LED map from the venue config and the LED pars."""
        p = self.ownerComp.par
        cfg = op.Config
        venue = {r[0].val: r[1].val for r in cfg.op('null_out_venue').rows()[1:]}

        def num(k, d=0.0):
            try:
                return float(venue.get(k, d))
            except ValueError:
                return d

        surf = cfg.Surface('main_canvas')
        sx, sy, sw, sh = surf['x'], surf['y'], surf['w'], surf['h']
        width, depth = num('space_width', sw), num('space_depth', sh)
        per_m = max(1.0, float(p.Ledspermetre.eval()))
        ring_n = int(p.Ringleds.eval())

        pos, uv, grp, own, dist, side_of = [], [], [], [], [], []

        def canvas_uv(x, y):
            # GLSL uv: u left -> right, v bottom -> top; image top = back wall (y = 0)
            return ((x - sx) / sw, 1.0 - (y - sy) / sh)

        # corridor: either side of the exit gap, centred on the space width
        each = num('led_corridor_each_side_m', num('led_corridor_m') / 2)
        gap = num('led_corridor_exit_gap_m', 0.0)
        if each > 0:
            xmin, xmax = width / 2 - gap / 2 - each, width / 2 + gap / 2 + each
            n = int(round(each * per_m))
            band = float(p.Corridorband.eval())
            for side in (-1, 1):
                for i in range(n):
                    d = gap / 2 + (i + 0.5) / per_m          # distance from the centre
                    x = width / 2 + side * d
                    pos.append((x, depth))
                    uv.append(((x - xmin) / (xmax - xmin), band))
                    grp.append(0)
                    own.append('')
                    dist.append(d)
                    side_of.append(side)
            self._dist_range = (gap / 2, gap / 2 + each)

        def ring(cx, cy, rad, g, oid):
            for i in range(ring_n):
                a = 2 * math.pi * i / ring_n
                x, y = cx + rad * math.cos(a), cy + rad * math.sin(a)
                pos.append((x, y))
                uv.append(canvas_uv(x, y))
                grp.append(g)
                own.append(oid)
                dist.append(-1.0)
                side_of.append(0)

        def stones(name):
            t = cfg.op(name)
            return [(t[i, 'id'].val, float(t[i, 'x'].val), float(t[i, 'y'].val)) for i in range(1, t.numRows)]

        # stone rings: only when the venue has them AND the Layout switch is on (off for now)
        if num('led_keystones', 1) > 0 and p.Keystoneleds.eval():
            for sid, x, y in stones('null_out_keystones'):
                ring(x, y, float(p.Keystoneradius.eval()), 1, sid)
        if num('led_hanging_stones', 1) > 0 and p.Hangingleds.eval():
            for sid, x, y in stones('null_out_hanging'):
                ring(x, y, float(p.Hangingradius.eval()), 2, '')

        self.leds = np.array(pos, np.float32).reshape(-1, 2)
        self.uv = np.clip(np.array(uv, np.float32).reshape(-1, 2), 0.0, 1.0)
        self.group = np.array(grp, np.int32)
        self.owner = own
        self.pulse = np.zeros(len(pos), np.float32)
        self.dist = np.array(dist, np.float32)
        self.side = np.array(side_of, np.int32)
        self.level = np.ones(len(pos), np.float32)
        self._write_map()
        self._write_routing()

    def Tick(self):
        """Every frame: rebuild if the venue/pars changed, update pulses and gain."""
        key = self._venue_key()
        if key != self._key:
            self._key = key
            self.Rebuild()
        p = self.ownerComp.par
        dt = max(absTime.stepSeconds, 1e-4)
        reactive = p.Mode.eval() == 'reactive'

        # keystone pulse: touched stones breathe to white
        self.phase = (self.phase + dt * float(p.Pulserate.eval())) % 1.0
        wave = 0.5 + 0.5 * math.sin(2 * math.pi * self.phase)
        touched = set()
        if reactive:
            touched = {r[0].val for r in op.Touch.op('null_out_touch').rows()[1:] if r[1].val == '1'}
        target = np.array([wave if o in touched else 0.0 for o in self.owner], np.float32)
        k = min(1.0, dt * 8.0)
        self.pulse += (target - self.pulse) * k if len(self.pulse) == len(target) else 0

        # brightness by experience state
        goal = 1.0
        if reactive and op.State.State == 'idle':
            goal = float(p.Idlebrightness.eval())
        self.gain += (goal - self.gain) * min(1.0, dt * 2.0)

        self._corridor(dt)

        # the shader samples this frame; pixels/preview read the GPU result one frame late
        oc = self.ownerComp
        oc.op('script_leddata').cook(force=True)
        oc.op('script_pixels').cook(force=True)
        oc.op('script_dmx').cook(force=True)
        if p.Preview.eval():
            oc.op('script_preview').cook(force=True)
        self._sendStrip(dt)

    # ------------------------------------------------------------ USB strip

    def _stripOrder(self):
        idx = np.arange(self.Count)
        cor = self.group == 0
        left = idx[cor & (self.side == -1)][::-1]           # far end -> gap
        right = idx[cor & (self.side == 1)]                 # gap -> far end
        return np.concatenate([left, right]).astype(int)

    def _sendStrip(self, dt):
        p = self.ownerComp.par
        if not p.Usbstrip.eval():
            return
        self._strip_t += dt
        if self._strip_t < 1.0 / max(1.0, float(p.Striprate.eval())):
            return
        self._strip_t = 0.0
        ser = op.Touch.op('serial_keystones')
        rgb = self._pixelColours()
        if ser is None or rgb is None or not ser.par.active.eval():
            return
        order = self._stripOrder()[:int(p.Stripleds.eval())][:255]
        vals = np.round(np.clip(rgb[order] * float(p.Striplevel.eval()), 0.0, 1.0) * 255.0)
        data = bytes(vals.astype(np.uint8).reshape(-1))
        try:
            ser.sendBytes(bytes([0xA5, 0x5A, len(order)]) + data + bytes([sum(data) & 0xFF]))
        except Exception:
            pass                                             # port just closed / unplugged

    def OnCook(self, scriptOp):
        """script_leddata: the LED data image for the sampling shader."""
        w, rows = self.Width, self.Rows
        img = np.zeros((rows, w, 4), np.float32)
        n = self.Count
        flat = img.reshape(-1, 4)
        if n:
            flat[:n, 0:2] = self.uv
            flat[:n, 2] = self.pulse
            flat[:n, 3] = 1.0
            if self.ownerComp.par.Corridor.eval() == 'signal':
                cor = self.group == 0
                flat[:n][cor, 2] = self.level[cor]
                flat[:n][cor, 3] = 2.0
        scriptOp.copyNumpyArray(np.ascontiguousarray(img, dtype=np.float32))

    def OnCookPixels(self, scriptOp):
        """script_pixels (Script CHOP): LED colours r, g, b, one sample per LED."""
        scriptOp.clear()
        n = self.Count
        scriptOp.numSamples = max(n, 1)
        top = self.ownerComp.op('null_ledcolors')
        arr = top.numpyArray(delayed=True)                 # rows x W x 4, row 0 = bottom
        if arr is None or n == 0:
            for c in 'rgb':
                scriptOp.appendChan(c)
            return
        flat = arr.reshape(-1, 4)[:n]
        for i, c in enumerate('rgb'):
            ch = scriptOp.appendChan(c)
            ch.vals = flat[:, i].tolist()

    def OnCookPreview(self, scriptOp):
        """script_preview: corridor only -> strip view; with stone rings -> top-down view."""
        if self.Count and not (self.group != 0).any():
            self._preview_strip(scriptOp)
        else:
            self._preview_floor(scriptOp)

    def _preview_strip(self, scriptOp):
        """The corridor as one strip, left to right, exit gap in the middle: every image
        column shows the LED under it (unlit LEDs dim grey, the gap black)."""
        n = self.Count
        key = ('strip', self._key, n)
        if getattr(self, '_strip', None) is None or self._strip[0] != key:
            W, H = 1240, 64
            xs = self.leds[:, 0]
            x0, x1 = xs.min() - 0.3, xs.max() + 0.3
            cx = x0 + (np.arange(W) + 0.5) * (x1 - x0) / W        # column centres in metres
            order = np.argsort(xs)
            pos = np.clip(np.searchsorted(xs[order], cx), 1, n - 1)
            left, right = order[pos - 1], order[pos]
            near = np.where(np.abs(xs[left] - cx) <= np.abs(xs[right] - cx), left, right)
            spacing = 1.0 / max(1.0, float(self.ownerComp.par.Ledspermetre.eval()))
            near = np.where(np.abs(xs[near] - cx) <= spacing, near, -1)  # -1 = no LED (gap, ends)
            self._strip = (key, W, H, near)
        _, W, H, near = self._strip
        img = np.zeros((H, W, 4), np.float32)
        img[..., 3] = 1.0
        on = near >= 0
        col = np.full((n, 3), 0.08, np.float32)
        rgb = self._pixelColours()
        if rgb is not None:
            col = np.maximum(rgb, 0.08)                         # unlit LEDs stay visible
        img[12:H - 12, on, :3] = col[near[on]][None, :, :]
        scriptOp.copyNumpyArray(np.ascontiguousarray(img, dtype=np.float32))

    def _pixelColours(self):
        """LED colours (n, 3) from null_out_pixels, already on the CPU. The preview used to
        read null_ledcolors back from the GPU itself, which stalled the frame (~17 ms)."""
        pix = self.ownerComp.op('null_out_pixels')
        n = self.Count
        if pix is None or pix.numChans < 3 or pix.numSamples != n or n == 0:
            return None
        return np.stack([pix['r'].numpyArray(), pix['g'].numpyArray(), pix['b'].numpyArray()], axis=1)

    def _preview_floor(self, scriptOp):
        """Top-down view, every LED as a dot in its colour. The fixed background
        (canvas + tracked area outlines) is cached per LED map."""
        n = self.Count
        key = (self._key, n)
        if getattr(self, '_bg', None) is None or self._bg[0] != key:
            cell = op.Config.op('null_out_venue')['space_width', 1]
            width = float(cell.val) if cell is not None else 7.0
            xs = self.leds[:, 0] if n else np.array([0.0, width])
            ys = self.leds[:, 1] if n else np.array([0.0, 10.0])
            x0, x1 = min(xs.min(), 0.0) - 0.5, max(xs.max(), width) + 0.5
            y0, y1 = min(ys.min(), 0.0) - 0.5, ys.max() + 0.5
            ppm = min(40.0, 1240.0 / (x1 - x0), 1240.0 / (y1 - y0))
            W, H = int((x1 - x0) * ppm), int((y1 - y0) * ppm)
            bg = np.zeros((H, W, 4), np.float32)
            bg[..., 3] = 1.0

            def rect(x, y, w, h, val):
                ax, bx = int((x - x0) * ppm), int((x + w - x0) * ppm)
                ay, by = int((y - y0) * ppm), int((y + h - y0) * ppm)
                bg[ay:by, ax:bx, :3] = val

            st = op.Config.op('null_out_surfaces')
            for i in range(1, st.numRows):
                if st[i, 'kind'].val != 'floor':
                    continue
                x, y, w, h = (float(st[i, c].val) for c in ('x', 'y', 'w', 'h'))
                rect(x, y, w, h, 0.12)
                rect(x + 0.03, y + 0.03, w - 0.06, h - 0.06, 0.05)
            px = np.clip(((xs - x0) * ppm).astype(int), 1, W - 2) if n else np.zeros(0, int)
            py = np.clip(((ys - y0) * ppm).astype(int), 1, H - 2) if n else np.zeros(0, int)
            self._bg = (key, bg, px, py)
        _, bg, px, py = self._bg
        img = bg.copy()
        rgb = self._pixelColours()
        if rgb is not None and n:
            col = np.maximum(rgb, 0.08)                       # unlit LEDs stay visible
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    img[py + dy, px + dx, :3] = col
        # image row 0 = bottom in TD, so flip: top of the preview = back wall (y = 0)
        scriptOp.copyNumpyArray(np.ascontiguousarray(np.flipud(img), dtype=np.float32))

    # ------------------------------------------------------------ corridor signals

    def SignalNow(self):
        """Start a dark signal right away (also what the random timer does)."""
        near, far = self._dist_range
        w = float(self.ownerComp.par.Signalwidth.eval())
        inward = self.ownerComp.par.Signaldirection.eval() == 'inward'
        self.signals.append(far + w if inward else near - w)

    def _corridor(self, dt):
        """Mostly white; running dark signals carve a soft dip into both strips."""
        p = self.ownerComp.par
        cor = self.group == 0
        if not cor.any():
            return
        white = float(p.White.eval())
        if p.Corridor.eval() != 'signal':
            self.signals = []
            return
        # timer: a new signal every Signal Min..Max seconds
        self.next_signal -= dt
        if self.next_signal <= 0:
            self.SignalNow()
            lo, hi = float(p.Signalmin.eval()), float(p.Signalmax.eval())
            self.next_signal = random.uniform(lo, max(lo, hi))
        near, far = self._dist_range
        w = max(0.05, float(p.Signalwidth.eval()))
        step = float(p.Signalspeed.eval()) * dt
        inward = p.Signaldirection.eval() == 'inward'
        self.signals = [s - step if inward else s + step for s in self.signals]
        self.signals = [s for s in self.signals if near - w <= s <= far + w]
        dark = np.zeros(cor.sum(), np.float32)
        d = self.dist[cor]
        for s in self.signals:
            x = np.clip((d - s) / w, -1.0, 1.0)
            dark = np.maximum(dark, 0.5 + 0.5 * np.cos(math.pi * x))   # 1 at the centre, 0 at +-w
        lvl = white * (1.0 - float(p.Signaldepth.eval()) * dark)
        self.level[cor] = lvl

    # ------------------------------------------------------------ Art-Net

    def _blocks(self):
        """LED index lists in output order: corridor left, corridor right, keystone, hanging.
        Corridor LEDs are already stored from the gap outward."""
        idx = np.arange(self.Count)
        return [b for b in (idx[(self.group == 0) & (self.side == -1)], idx[(self.group == 0) & (self.side == 1)],
                            idx[self.group == 1], idx[self.group == 2]) if len(b)]

    def _universes(self):
        """[(universe number, LED indices)], 170 LEDs per universe, a block never shares one."""
        out = []
        u = int(self.ownerComp.par.Startuniverse.eval())
        for b in self._blocks():
            for k in range(0, len(b), PER_UNIVERSE):
                out.append((u, b[k:k + PER_UNIVERSE]))
                u += 1
        return out

    @property
    def Universes(self):
        return len(self._universes())

    def OnCookDmx(self, scriptOp):
        """script_dmx (Script CHOP): one channel per universe, 510 samples (R G B per LED,
        0-255, in Colour Order), from null_out_pixels so DMX always matches the contract."""
        p = self.ownerComp.par
        scriptOp.clear()
        scriptOp.numSamples = PER_UNIVERSE * 3
        unis = self._universes()
        pix = self.ownerComp.op('null_out_pixels')
        n = self.Count
        rgb = np.zeros((n, 3), np.float32)
        if pix.numChans >= 3 and pix.numSamples == n:
            rgb = np.stack([pix['r'].numpyArray(), pix['g'].numpyArray(), pix['b'].numpyArray()], axis=1)
        order = {'rgb': [0, 1, 2], 'grb': [1, 0, 2], 'brg': [2, 0, 1]}[p.Colourorder.eval()]
        vals = np.clip(rgb[:, order] * float(p.Maxlevel.eval()), 0.0, 1.0) * 255.0
        vals = np.round(vals)
        for u, leds in unis:
            ch = scriptOp.appendChan('u%d' % u)
            data = np.zeros(PER_UNIVERSE * 3, np.float32)
            data[:len(leds) * 3] = vals[leds].reshape(-1)
            ch.vals = data.tolist()

    def _write_routing(self):
        """dmx_routing: channel, net, subnet, universe for every universe channel."""
        t = self.ownerComp.op('dmx_routing')
        if t is None:
            return
        t.clear()
        t.appendRow(['channel', 'net', 'subnet', 'universe'])
        for u, _ in self._universes():
            t.appendRow(['u%d' % u, (u >> 8) & 127, (u >> 4) & 15, u & 15])

    # ------------------------------------------------------------ helpers

    def _venue_key(self):
        cfg = op.Config
        p = self.ownerComp.par
        return (cfg.op('null_out_venue').text, cfg.op('null_out_keystones').text, cfg.op('null_out_hanging').text,
                cfg.op('null_out_surfaces').text, p.Ledspermetre.eval(), p.Ringleds.eval(),
                p.Keystoneleds.eval(), p.Hangingleds.eval(),
                p.Keystoneradius.eval(), p.Hangingradius.eval(), p.Corridorband.eval(),
                p.Startuniverse.eval())

    def _write_map(self):
        t = self.ownerComp.op('led_map')
        if t is None:
            return
        t.clear()
        t.appendRow(['id', 'group', 'index', 'x', 'y'])
        counters = {}
        for i, ((x, y), g) in enumerate(zip(self.leds, self.group)):
            name = GROUPS[g]
            counters[name] = counters.get(name, -1) + 1
            t.appendRow([i, name, counters[name], round(float(x), 3), round(float(y), 3)])
