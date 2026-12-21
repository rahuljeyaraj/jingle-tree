"""LED frames for the XIAO bridge (led-test/src/bridge.cpp): servos and LEDs share one USB port.

  frame(colors)       bytes of one frame: colors is a list of (r, g, b), 0-255, lamp 0 first
  show(port, colors)  send it on the Feetech SDK's PortHandler (or a pyserial port)
  bright()            the brightness setting, 0-1: every show() is dimmed by it. Set it with bright.py, also while a program runs
  status(port)        the bridge's counters, e.g. 'good=120 bad=0 shown=118 tobus=... frombus=...'

Send frames between servo calls, from the same thread: a frame written in the middle of a servo
packet would break that packet.
"""
import math, time
from pathlib import Path

NUM = 196   # layer 1 72, layer 2 72, layer 3 48, star 4


def frame(colors):
    n = len(colors)
    body = bytes([n & 255, n >> 8]) + bytes(int(max(0, min(255, c))) for rgb in colors for c in rgb)
    return b'LD' + body + bytes([sum(body) & 255])


def _ser(port): return getattr(port, 'ser', port)


BRIGHT_FILE, _bright = Path(__file__).resolve().with_name('brightness.txt'), 1.0      # percent, written by bright.py; no file: 100


def bright():
    """read again for every frame, so a change shows at once; an unreadable file keeps the last value"""
    global _bright
    try: _bright = max(0.0, min(1.0, float(BRIGHT_FILE.read_text()) / 100))
    except FileNotFoundError: _bright = 1.0
    except (OSError, ValueError): pass
    return _bright


def show(port, colors):
    k = bright()
    if k < 1: colors = [[round(k * max(0, min(255, c))) for c in rgb] for rgb in colors]
    _ser(port).write(frame(colors))


def status(port, wait=0.3):
    s = _ser(port)
    s.reset_input_buffer()
    s.write(b'LS')
    t, line = time.time(), b''
    while time.time() - t < wait and not line.endswith(b'\n'):
        line += s.read(s.in_waiting or 1)
    return line.decode(errors='replace').strip()


def hsv(h, v):
    """h 0-1 round the colour wheel, v 0-255 level: (r, g, b)"""
    i, f = int(h * 6) % 6, h * 6 % 1
    q, t = v * (1 - f), v * f
    return [(v, t, 0), (q, v, 0), (0, v, t), (0, q, v), (t, 0, v), (v, 0, q)][i]


# ---------- light that follows the dance ----------
# Chain order: layer 1 (8 strips x 9), layer 2 (8 x 9), layer 3 (6 x 8), star 4.
LAYERS = [(0, 8, 9), (72, 8, 9), (144, 6, 8)]
STAR = range(192, 196)


class DanceLight:
    """every lamp its own colour: a rainbow round each layer, turned by joint 3, rising layer to layer;
    brighter while the tree moves fast; the star twinkles warm white. level: resting brightness, top: most"""
    def __init__(self, level=12, top=28):
        self.level, self.top, self.glow, self.t0 = level, top, 0.0, time.perf_counter()

    def colors(self, q, speed):
        t = time.perf_counter() - self.t0
        self.glow += (min(1.0, speed / 150) - self.glow) * 0.15          # speed in deg/s, smoothed
        v = self.level + (self.top - self.level) * self.glow
        turn = q[5] / 360
        out = [(0, 0, 0)] * NUM
        for k, (start, strips, per) in enumerate(LAYERS):
            for s in range(strips):
                for j in range(per):
                    h = s / strips + turn + 0.08 * t - 0.12 * k - 0.02 * j
                    wave = 0.75 + 0.25 * math.sin(2 * math.pi * (0.5 * t - j / per - k / 3))
                    out[start + s * per + j] = hsv(h % 1, v * wave)
        for n, i in enumerate(STAR):
            w = v * (0.7 + 0.3 * math.sin(7 * t + 2.1 * n)) * 1.4
            out[i] = (w, w * 0.75, w * 0.35)
        return out

    def __call__(self, port, q, speed): show(port, self.colors(q, speed))


def off(port): show(port, [(0, 0, 0)] * NUM)


# ---------- light driven by the movement ----------
SERPENTINE = False  # every strip runs bottom to top, then the next one starts at the bottom again. True: up one, down the next
MOODS = dict(look=0.55, peek=0.83, sway=0.30, giggle=None, hop=0.02)    # base hue per dance; None: hue runs round fast


# Checked lamp by lamp on the tree, 2026-12-21. Places are numbered seen from above, clockwise, 1 = front (you);
# on layer 3 the star looks out between places 1 (front left) and 6 (front right). PLACES[layer][strip along the chain] = its place.
STAR_PLACES = [(270, 0.0), (270, 1.0), (90, 1.0), (90, 0.0)]     # along the chain: front below, front above, back above, back below
PLACES = [(4, 3, 2, 1, 8, 7, 6, 5), (6, 5, 4, 3, 2, 1, 8, 7), (5, 4, 3, 2, 1, 6)]


def _layout():
    """per lamp: layer (3 = star), angle round the tree (radians, anticlockwise from above, 0 = your right, 90 deg = back, 180 = your left,
    270 = front), height in its layer 0-1, height on the tree 0-1. Layer 3 and the star: with joint 3 at 0"""
    import numpy as np
    k, ang, y = np.zeros(NUM), np.zeros(NUM), np.zeros(NUM)
    for li, (start, strips, per) in enumerate(LAYERS):
        for s in range(strips):
            a = 270 - (360 / strips) * (PLACES[li][s] - 1) - (30 if li == 2 else 0)
            for j in range(per):
                jj = per - 1 - j if SERPENTINE and s % 2 else j
                i = start + s * per + j
                k[i], ang[i], y[i] = li, math.radians(a % 360), jj / (per - 1)
    for i, (a, h) in zip(STAR, STAR_PLACES): k[i], ang[i], y[i] = 3, math.radians(a), h
    return k, ang, y, (k + y) / 3.0          # Y: 0 = bottom of layer 1, 1 = top of layer 3, star above


class MoveLight:
    """every lamp follows the joints:
      height (joint 1 up/down)  the light fills the tree from the bottom up to a line that rides with the height
      up/down speed             that line glows white-hot
      lean (joints 1 and 2)     the side the tree leans to is bright, the far side dim
      turn (joint 3)            comets run round each layer, as fast as it turns (x3), the way it turns
      hard stop going down      (a hop's landing) a white flash runs up the tree from the bottom
      any fast move             sparkles, more the faster it goes
    colours: a base hue per dance (mood), spread a little round each layer so no layer is one colour.
    level: brightness of a filled lamp, top: the most any lamp gets"""
    ARM_LO, ARM_HI = -53.0, 39.0              # joint 1 arms at heave -39 and +39 mm

    MAX_SUM = 6000      # all channels of all lamps added up: about 1 A (the level-16 rainbow, sum ~3100, drew ~0.5 A)

    def __init__(self, level=16, top=60):
        import numpy as np
        self.np, self.level, self.top = np, level, top
        self.k, self.ang, self.y, self.Y = _layout()
        self.hue, self.spin = 0.55, False
        self.prev = None; self.t_prev = None
        self.vh = self.vt = 0.0; self.phase = 0.0
        self.land = -9.0; self.down = -9.0
        self.spark = np.zeros(NUM)
        self.t0 = time.perf_counter()

    def mood(self, name):
        h = MOODS.get(name, 0.55); self.spin = h is None; self.hue = 0.0 if h is None else h

    def colors(self, q, t=None):
        np = self.np
        if t is None: t = time.perf_counter() - self.t0
        q = np.asarray(q, float)
        dt = 0.02 if self.t_prev is None else max(1e-3, t - self.t_prev)
        if self.prev is None: self.prev = q.copy()
        d = (q - self.prev) / dt; self.prev, self.t_prev = q.copy(), t
        a = 0.35
        self.vh += (d[:3].mean() - self.vh) * a          # arms deg/s, + = up
        self.vt += (d[5] - self.vt) * a                   # turn deg/s
        speed = abs(d).max()

        # landing: was going down fast, now stopped
        if self.vh < -100: self.down = t
        if t - self.down < 0.25 and self.vh > -15 and t - self.land > 0.5: self.land = t

        h = np.clip((q[:3].mean() - self.ARM_LO) / (self.ARM_HI - self.ARM_LO), 0, 1)   # 0 low, 1 high
        fill = 0.15 + 0.8 * h
        dev = q[:3] - q[:3].mean()
        # deg to your right and towards you: joint 1 fitted to tree.j1pose (within 0.5 deg), joint 2 = tree.j2pose backwards (J2_TURN 156)
        lx = dev @ (-0.311, -0.299, 0.610) - 3 + (-0.914 * q[3] + 0.407 * q[4])
        ly = dev @ (-0.516, 0.534, -0.019) + (0.407 * q[3] + 0.914 * q[4])
        lean, phi = min(1.0, math.hypot(lx, ly) / 14), math.atan2(-ly, lx)       # phi as _layout's angles: 0 = your right, 270 = front

        Y, ang = self.Y, self.ang
        # fill from the bottom, soft edge
        lit = np.clip((fill - Y) / 0.06 + 0.5, 0, 1)
        v = self.level * (0.12 + 0.88 * lit)
        # glowing line at the fill level while moving up or down
        edge = np.exp(-((Y - fill) / 0.05) ** 2) * min(1.0, abs(self.vh) / 80)
        # lean: bright on the lean side
        v = v * (1 + 0.9 * lean * np.cos(ang - phi))
        # comets round each layer, carried by the turn
        self.phase += math.radians(self.vt) * 3 * dt
        tw = min(1.0, abs(self.vt) / 40)
        rel = (ang - self.phase) % (2 * math.pi)
        tail = rel if self.vt >= 0 else (2 * math.pi - rel) % (2 * math.pi)
        comet = np.exp(-tail / 0.9) * tw
        # landing flash running up
        r = (t - self.land) * 2.5
        flash = np.exp(-((Y - r) / 0.12) ** 2) * max(0.0, 1 - (t - self.land) / 0.7)
        # sparkles with speed
        self.spark *= 0.8
        n = int(min(12, speed / 25))
        if n: self.spark[np.random.randint(0, NUM, n)] = 1.0

        hue = (self.hue + 0.6 * t) % 1 if self.spin else self.hue
        hues = (hue + 0.06 * np.sin(ang + 2 * self.k) + 0.04 * self.Y) % 1
        rgb = np.array([hsv(x, 1.0) for x in hues])                 # unit colours
        base = rgb * v[:, None]
        white = (0.9 * edge + comet + flash + 0.7 * self.spark) * self.top
        out = base + np.stack([white, white * 0.85, white * 0.6], 1)  # warm white on top
        # star: brighter the higher the tree, flashes on landing
        si = list(STAR)
        sv = self.level * (0.6 + 1.6 * h) + self.top * flash.max()
        out[si] = np.array([1.0, 0.8, 0.35]) * sv
        out = np.clip(out, 0, self.top)
        tot = out.sum()
        return out * (self.MAX_SUM / tot) if tot > self.MAX_SUM else out

    def __call__(self, port, q, speed=None): show(port, self.colors(q).round().astype(int).tolist())
