"""The choreography engine: turns a score (which move lands on which word) into the six servo angles. The Jingle Bells score is jingle_score.py.

Built from how the professionals do it:
  tracks     the body (joint 1), the head (joint 2) and the star (joint 3) are written separately and may do different things at once (Boston Dynamics Choreographer)
  words      a move is placed on a sung word, and its END lands there: people see the end of a movement as the beat, never its start (Takehana et al. 2019)
  hit        wind-up the other way > fast way there > a little too far, turning back exactly on the word > settles (animation principles)
  overlap    the star looks first, the body follows, the head arrives last, so the parts never move like one stiff block
  groove     a small bounce, lowest on every beat, runs under the poses, so a held pose is still alive (Keepon; Disney's always-running background layer)
  phrases    a part is written once, then repeated mirrored, bigger or varied (motif, A A' B)
  limits     every way is checked against the servos' speed and acceleration, and starts earlier if it is too short (Disney checks 1st and 2nd derivatives)

Channels: h height mm (+ up) | s1 f1 the body's lean to YOUR RIGHT and TOWARDS YOU (1 = 9 deg) | s2 f2 the same for the head (1 = 10 deg) | t the star's turn, deg (+ = your right)
"""
import math
import numpy as np
from tree import HZ, J3_MAX, j1pose, j2pose

CH = ('h', 's1', 'f1', 's2', 'f2', 't')
SIDEWAYS = ('s1', 's2', 't')                              # these change sign in a mirrored phrase
FULL = dict(h=38.0, s1=1.0, f1=1.0, s2=1.0, f2=1.0, t=115.0)
SPEED = dict(h=130.0, s1=5.5, f1=5.5, s2=8.0, f2=8.0, t=205.0)          # the most a way may reach, per s
ACC = dict(h=620.0, s1=38.0, f1=38.0, s2=60.0, f2=60.0, t=1000.0)       # and per s2
OVERLAP = dict(h=0.0, s1=0.0, f1=0.0, s2=.16, f2=.16, t=-.02)           # beats: the star first, the head last
R1, R2 = 9.0, 10.0
EARLY = -.06                                               # beats. A soft stop looks finished before it is: with this the body is seen to stop on the word (measured as on version 3's real run)

def ease(x, snap=1.0):
    """0 to 1, starting and stopping softly (minimum jerk); snap > 1 moves the fast part towards the end, so it arrives with a hit"""
    x = np.clip(x, 0, 1) ** snap
    return x * x * x * (10 - 15 * x + 6 * x * x)
def _peaks(snap):
    x = np.linspace(0, 1, 2001); y = ease(x, snap); v = np.gradient(y, x); return v.max(), abs(np.gradient(v, x)).max()
PEAKS = {}
def peaks(snap):
    if snap not in PEAKS: PEAKS[snap] = _peaks(snap)
    return PEAKS[snap]
def window(b, a, z, edge=.6):
    x = np.clip(np.minimum((b - a) / edge, (z - b) / edge), 0, 1); return x * x * (3 - 2 * x)

class Dance:
    def __init__(self, bpm, start):
        self.bps, self.start = bpm / 60, start              # beats a second; song time of beat 0
        self.standing = False                               # True: it begins in the pose of beat -99, where the scene before left it, and not from the middle
        self.keys, self.waves, self.hits, self.moved = {c: [] for c in CH}, [], [], []
    def part(self, beat, words=None, side=1, size=1.0): return Part(self, beat, words or {}, side, size)
    def build(self, length):
        """the six channels for the whole song, one row per servo tick"""
        T = np.arange(int(length * HZ)) / HZ; b = (T - self.start) * self.bps + EARLY; out = {}
        for c in CH:
            y, last, before = np.zeros(len(b)), 0.0, -1e9
            for land, v, way, wind, over, snap in sorted(self.keys[c], key=lambda k: k[0]):
                d = v - last
                if abs(d) < 1e-9: before = land; continue
                over_ = min(over, max(0.0, (FULL[c] - abs(v)) / abs(d))) if v * d > 0 else over
                go = d * (1 + wind + over_); pv, pa = peaks(snap)
                need = max(pv * abs(go) / SPEED[c], math.sqrt(pa * abs(go) / ACC[c])) * self.bps
                if need > way + .02: self.moved.append((round(land, 2), c, round(way, 2), round(need, 2))); way = need
                t0 = land - way
                if wind: y += -wind * d * ease((b - (t0 - .45)) / .6)              # the wind-up flows into the way there
                y += go * ease((b - t0) / way, snap)
                if over_: y += -over_ * d * ease((b - land) / .8)
                last, before = v, land
            out[c] = y
        for f, a, z, edge in self.waves:
            w = window(b, a, z, edge)
            on = w > 0
            for c, y in f(b[on]).items(): out[c][on] += w[on] * y
        self.T, self.b, self.Y = T, b, np.array([out[c] for c in CH]).T
        return self.Y
    def body(self, b):
        """for the lights: height mm, lean to your right and towards you (body and head together), turn, at beat b"""
        x = np.clip((b / self.bps + self.start) * HZ, 0, len(self.T) - 1.001); i = int(x); y = self.Y[i] + (self.Y[i + 1] - self.Y[i]) * (x - i)
        return y[0], (y[1] + y[3]) / 1.8, (y[2] + y[4]) / 1.8, y[5]
    def servos(self, size=1.0, smooth=.022):
        """the 6 joint angles per tick, inside every limit, corners rounded over a few ticks"""
        P = [np.r_[j1pose(h, R1 * s1, R1 * f1), j2pose(R2 * s2, R2 * f2), max(-J3_MAX, min(J3_MAX, t))] for h, s1, f1, s2, f2, t in
             self.Y * (size if self.standing else size * np.minimum(1, self.T)[:, None])]
        n = int(4 * smooth * HZ) + 1; k = np.exp(-.5 * (np.arange(-n, n + 1) / (smooth * HZ)) ** 2); k /= k.sum()
        P = np.array(P); P = np.r_[np.repeat(P[:1], n, 0), P, np.repeat(P[-1:], n, 0)]
        return np.array([np.convolve(P[:, j], k, 'valid') for j in range(6)]).T

class Part:
    """a verse or a chorus: beats count from its start, words stand for beats, side -1 mirrors it, size makes it bigger or smaller"""
    def __init__(self, dance, beat, words, side, size): self.d, self.b0, self.words, self.side, self.size = dance, beat, words, side, size
    def beat(self, w): return self.words[w] if isinstance(w, str) else w
    def to(self, word, way=1.5, wind=0.0, over=0.0, snap=1.0, overlap=1.0, **pose):
        """a plain way to a pose, arriving on the word: soft, for the quiet parts and for getting ready"""
        for c, v in pose.items():
            v = v * self.size * (self.side if c in SIDEWAYS else 1); v = max(-FULL[c], min(FULL[c], v))
            self.d.keys[c].append((self.b0 + self.beat(word) + overlap * OVERLAP[c], v, way, wind, over, snap))
    def hit(self, word, way=1.3, wind=.08, over=.1, snap=1.25, **pose):
        """an accent: winds up, snaps there, goes a little too far exactly on the word, settles"""
        self.to(word, way, wind, over, snap, **pose); self.d.hits.append(self.b0 + self.beat(word))
    def wave(self, a, z, f, edge=.6):
        """something that goes on from a to z: f(beat in this part) gives a number per channel, added to the poses"""
        def g(b):
            return {c: y * self.size * (self.side if c in SIDEWAYS else 1) for c, y in f(b - self.b0).items()}
        self.d.waves.append((g, self.b0 + self.beat(a), self.b0 + self.beat(z), edge))
    def groove(self, a, z, mm=2.5):
        """the bounce: lowest on every beat; the head nods a moment later"""
        self.wave(a, z, lambda b: dict(h=-mm * np.cos(2 * np.pi * b), f2=.035 * mm * np.cos(2 * np.pi * (b - .15))), edge=.8)
