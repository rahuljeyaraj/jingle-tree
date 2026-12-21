"""Scene 2: the tree shows what it can do, 47 s, to a very slow Jingle Bells. Follows scene 1 (ceremony.py) and keeps its gold light.

  python showoff.py                                 checks it on paper
  python showoff_sound.py                           makes sounds/showoff.wav from the same times
  python jingle_dance.py --scene showoff --music    plays it on the tree (on the Pi)

It adds one move at a time, and no move stops when the next one joins:   turn the head (joint 3)  >  + sway left and right (joints 1 and 2)  >  + hop (joint 1).
One turn of the head takes two sways, one sway takes four hops, so the three always fit together. Every move is a curve that never stops: no poses, no waiting. The melody is the verse, by James Lord Pierpont (1857).
"""
import numpy as np
import ceremony
from choreo import Dance, window

UNIT = .6                                                 # s a note of the melody lasts: the usual speed is .25
START, LENGTH = 5.0, 47.0                                 # the first sung note
TITLE = 'Scene 2: head, sway, hop'
HEAD, SWAY, HOP, HOME = 0, 16, 32, 62                     # when each move joins, in notes from START
at = lambda b: START + UNIT * b
PLACES = [(0, 'From the start'), (at(HEAD) - .5, 'Turn the head'), (at(SWAY) - .5, 'Add the sway'), (at(HOP) - .5, 'Add the hop')]
CREDIT = 'Melody: J. L. Pierpont. Played by the VSCO 2 Community Edition orchestra, CC0.'
LINES = ['Dashing through the snow', 'in a one-horse open sleigh', "o'er the fields we go", 'laughing all the way', 'bells on bobtail ring', 'making spirits bright', 'what fun it is to ride and sing', 'a sleighing song tonight']
WORDS = [(at(8 * i), at(8 * i + 8), w) for i, w in enumerate(LINES)]
PI2, sin, cos = 2 * np.pi, np.sin, np.cos

def bounce(b, soft=.55):
    """0 on every second note, 1 between them: a hop with a soft landing"""
    return (np.sqrt(sin(np.pi * b / 2) ** 2 + soft ** 2) - soft) / (np.sqrt(1 + soft ** 2) - soft)
def head(b): return dict(t=45 * np.tanh(1.3 * sin(PI2 * b / 16)) / np.tanh(1.3))      # far to one side, a slow look, far to the other
def sway(b):
    big = .85 + .15 * np.clip((b - SWAY) / 8, 0, 1); w = PI2 * b / 8          # slow but wide: a small slow sway makes the motors stick and jump, seen as little steps
    return dict(s1=big * sin(w), s2=big * sin(w - .75), f2=.10 * cos(w))      # the top follows the bottom, like a reed in the wind
def hop(b): grow = .5 + .5 * np.clip((b - HOP) / 12, 0, 1); return dict(h=-5 + 22 * grow * bounce(b))

def make():
    d = Dance(60 / UNIT, START); p = d.part(0)
    p.wave(HEAD - 4, HOME + 2, head, edge=4)              # only the head moves, the body stands still
    p.wave(SWAY - 1, HOME + 2, sway, edge=4); p.wave(HOP - 1, HOME + 1, hop, edge=3)
    p.wave(HOME - 2, HOME + 7, lambda b: dict(h=9 * np.ones_like(b)), edge=4)     # the last chord: it stands up proudly, and settles
    d.build(LENGTH); return d

GOLD = ceremony.LENGTH
def lights(T):
    """the gold, twinkling tree that scene 1 leaves behind. While only the head moves, the rest of the tree is dim, and it lights up as the sway joins; every landing of a hop makes the light swell a little"""
    b = (T - START) / UNIT; c = ceremony.lights(T + GOLD); one = lambda *a: float(window(np.array([b]), *a)[0])
    c[ceremony.K < 2] *= 1 - .65 * one(-3, SWAY + 2, 4)
    on = one(HOP - 1, HOME, 3); s = (b % 2) * UNIT; c[ceremony.body] *= 1 + on * (.45 * np.exp(-s / .35) - .15)
    return np.minimum(c, 255)

if __name__ == '__main__':
    from tree import Tree
    d = make(); Q = d.servos(); t = Tree('', 100, True); [t.limits(q) for q in Q]; [t.to_steps(q) for q in Q]
    v = np.gradient(Q, .02, axis=0); a = np.gradient(v, .02, axis=0); f = lambda x: ' '.join(f'{y:4.0f}' for y in abs(x).max(0))
    print('arms', Q[:, :3].min().round(), 'to', Q[:, :3].max().round(), 'deg | joint 2 up to', abs(Q[:, 3:5]).max().round(1), '| joint 3', Q[:, 5].min().round(), Q[:, 5].max().round()); print('top speed', f(v), 'deg/s | acceleration', f(a), 'deg/s2')
    m = (d.T > at(0)) & (d.T < at(HOME)); s = abs(v[m]).max(1); print('while the song is sung, nothing moves for', round(100 * float((s < 1).mean()), 1), '% of the time')
    print('most light in one frame', round(max(lights(x).sum() for x in np.arange(0, LENGTH, .05))), 'of', 196 * 255)
