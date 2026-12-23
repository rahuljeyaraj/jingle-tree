"""Scene 4: we wish YOU a merry Christmas. The first line of "We Wish You a Merry Christmas", 14 s, straight after the last chord of scene 3 (deck.py).

  python wish.py                                checks it on paper
  python wish_sound.py                          makes sounds/wish.wav from the same times
  python jingle_dance.py --scene wish --music   plays it on the tree (on the Pi)

The song counts ONE two three, and so does the tree: in scene 3 all its parts move together, here each part has a beat of its own.
  line 1        WISH the body leans to one side, YOU the head bends to the other side, MERry the star whips round, CHRISTmas all of it jumps up
  line 2        the same to the other side
  line 3        WISH it bows deep to the people, MERry a little deeper, CHRISTmas it throws itself up and back
  happy new year    it sinks low, then climbs like stairs: HAP, PY, NEW, and YEAR the highest of all; two small hops for joy
The light: one strong colour at a time, always on the move, up or down the tree, so that it is seen from the front, and every line paints a new one over it, together with the dance:
  line 1 red and line 2 green climb layer by layer, with the part that moves; on the jump a bright ring shoots up to the star and falls back
  line 3 purple pours down from the star while it bows, and flashes from the bottom up when it rises
  line 4 gold comes with the stairs, a third of the tree a step; YEAR: all of it, and the star
  the star always takes the colour of the line, as soon as it reaches it
"""
import numpy as np
import deck
from ceremony import K, Y, body, rgb, soft
from choreo import Dance
FROM = round(deck.at(4, 18) + .1, 2)                       # this scene begins here in scene 3: the last chord has rung for a second
Q = .40; START = 1.7; LENGTH = START + 21 * Q + 4.2        # s: a beat (three to a bar), the word WISH
TITLE = 'Scene 4: We Wish You a Merry Christmas'; at = lambda b: round(START + b * Q, 2)
PLACES = [(0, 'We wish you'), (at(10.5), 'The bow'), (at(16.5), 'Happy new year')]; CREDIT = deck.showoff.CREDIT.split('Melody')[0] + 'Melody: We Wish You a Merry Christmas, traditional. Played by the VSCO 2 Community Edition orchestra, CC0.'
WORDS = [(at(a), at(z), w) for a, z, w in ((-1.2, 4.8, 'We wish you a merry Christmas'), (4.8, 10.8, 'we wish you a merry Christmas'), (10.8, 16.8, 'we wish you a merry Christmas'), (16.8, 40, 'and a happy new year'))]
TUNE = 'F4 A#4 A#4:.5 C5:.5 A#4:.5 A4:.5 G4 G4 G4 C5 C5:.5 D5:.5 C5:.5 A#4:.5 A4 F4 F4 D5 D5:.5 D#5:.5 D5:.5 C5:.5 A#4 G4 F4:.5 F4:.5 G4 C5 A4 A#4:3'      # begins one beat before WISH
D = None
def make():
    global D
    d = Dance(60 / Q, START); d.standing = True; p = d.part(0); p.to(-99, 1, h=26, s1=.36, s2=.40, t=11, f1=0, f2=0)      # as scene 3 leaves it
    go = lambda b, way, snap=1.12, **x: p.to(b, way, snap=snap, overlap=0, **x)
    go(-1.7, 2.4, h=8, s1=0, s2=0, t=0)                                                              # stands straight, and waits
    for n, k in enumerate((1, -1)):
        b = 6 * n; jump = (18, 22)[n]
        go(b, 1.3, h=-7, s1=.95 * k); go(b + 1, 1.0, s2=-1.0 * k); go(b + 2, 1.35, t=62 * k)         # ONE: the body, low and to one side; two: the head, the other way; three: the star
        go(b + 3, 1.35, h=jump, s1=0, s2=0); go(b + 3.6, 1.5, t=0)                                   # CHRIST-: up, all together
        go(b + 4, 1.0, h=jump - 13); go(b + 5, 1.0, h=jump - 5)                                      # -mas we: one more small bounce
    go(12, 1.7, h=-14, f1=.85, f2=.80); go(14, 1.2, h=-18, f1=1.0, f2=1.0)                           # WISH: a deep bow to the people; MERry: a little deeper
    go(15, 1.15, f1=-.25, f2=-.45); go(15.2, 1.6, h=22)                                              # CHRIST-: up, and thrown back
    go(18, 2.3, h=-20, f1=0, f2=0)                                                                   # HAP: it has sunk low, straight
    go(19, .9, h=-4); go(20, .9, h=12); go(21, 1.2, h=36)                                            # PY, NEW, YEAR: up the stairs
    for b, h in ((22.5, 20), (23.7, 34), (25, 20), (26.2, 32)): go(b, 1.15, h=h)                     # two hops for joy, and it stays tall
    d.build(LENGTH); D = d; return d
SHADES = np.array([[rgb(255, 0, 0), rgb(255, 16, 0)], [rgb(0, 170, 12), rgb(12, 230, 4)], [rgb(95, 0, 255), rgb(200, 0, 255)], [rgb(255, 66, 0), rgb(255, 135, 22)]])      # red, green, purple, gold: each with a second shade that runs through it
UP = np.where(body, (K + Y) / 3, 1.12)                                       # where a lamp is on the whole tree: 0 the lowest, 1 the top row, the star a step above it, so that what climbs reaches it last
STAIR = np.where(body, np.minimum(K, 2), 2)
COMES = np.array([np.where(body, at(6 * n) + Q * K - .16 + .30 * Y, at(6 * n + 2) + .18) for n in (0, 1)] + [at(12) - .45 + .75 * (1 - UP), np.where(body, at(18) + Q * STAIR - .12 + .20 * Y, at(18) + Q * 2 + .12)])      # when each colour reaches each lamp
bump = lambda x, w: np.exp(-(x / w) ** 2)
def lights(T):
    b = (T - START) / Q; c = np.zeros((196, 3)); run = .5 + .5 * np.sin(2 * np.pi * (1.5 * UP - T / .8))      # bright and dim run up the tree, all the time
    have = T >= COMES; now = have.sum(0) - 1; since = np.where(now >= 0, T - COMES[np.maximum(now, 0), np.arange(196)], 0)      # the newest colour that has reached each lamp, and how long ago
    two = SHADES[np.maximum(now, 0)]; c = two[:, 0] + (two[:, 1] - two[:, 0]) * run[:, None]
    level = .22 + .30 * run; level = np.maximum(level, np.exp(-np.maximum(since, 0) / .38))          # it arrives bright, then goes on running
    for n in (0, 1):                                                                                  # the jump: a ring shoots up to the star, and falls back on -MAS
        q = T - at(6 * n + 3) + .18
        if 0 < q < 1.6: level = np.maximum(level, bump(UP - q / .36, .16) if q < .42 else bump(UP - 1.05 + (q - .42) / .75, .13)); level = np.maximum(level, .8 * np.exp(-abs(q - .36) / .14))
    if 13.5 < b < 17: q = T - at(15) + .22; level = np.maximum(level * (1 - .6 * float(soft((b - 13.5) / .5) * soft((15 - b) / .3))), bump(UP - q / .34, .22) if q < .34 else np.exp(-(q - .34) / .45))      # dimmer deep in the bow, then a flash from the bottom up
    if b > 16.5: level = np.where(now < 3, level * (1 - .75 * float(soft((b - 16.5) / 1.2))), level)     # it sinks: the light, too; the gold of the stairs stands out
    if b > 20.5: level = np.maximum(level, np.exp(-abs(T - at(21) - .10 * UP) / (.12 if T < at(21) + .1 * UP.min() else .9)))      # YEAR: everything
    for x in (23.7, 26.2): level = np.maximum(level, .9 * bump(UP - (T - at(x) + .2) / .40, .20))     # a ring up with each hop
    c = c * np.clip(level, 0, 1)[:, None]
    hit = max([float(np.exp(-abs(T - at(x)) / .25)) for x in (2.45, 3, 8.45, 9, 11.3, 15, 21)]); c[192:] = (two[192:, 0] + (two[192:, 1] - two[192:, 0]) * run[192:, None]) * np.maximum(level[192:], .3 + .7 * max(hit, float(np.exp(-max(0, T - at(21)) / 1.5)) if b > 21 else 0))[:, None]      # the star in the colour of the line, and the waves that run up the tree run through it too
    if (now < 0).any(): c = np.where((now < 0)[:, None], deck.lights(FROM + T), c)                    # until the red comes, the light of scene 3 stays
    s = c.sum(); return np.clip(c * min(1, 196 * 255 / max(s, 1)), 0, 255)
if __name__ == '__main__':
    from tree import Tree
    d = make(); Q6 = d.servos(); t = Tree('', 100, True); [t.limits(q) for q in Q6]; [t.to_steps(q) for q in Q6]; v = np.gradient(Q6, .02, axis=0); a = np.gradient(v, .02, axis=0); m = lambda x: abs(x).max(0).round()
    ma, mv = a[:, :3].mean(1), v[:, :3].mean(1); print('arms', Q6[:, :3].min().round(), Q6[:, :3].max().round(), '| speed', m(v), '| acceleration', m(a), 'hardest at beat', round((abs(a[:, :3]).max(1).argmax() / 50 - START) / Q, 1), '| braking down', ma[mv < -10].max().round(), '| late ways', [(float(x[0]), x[1], round(float(x[3] / x[2]), 1)) for x in d.moved[1:]])
    S = [lights(x).sum() for x in np.arange(0, LENGTH, .04)]; print('level of light', round(min(S)), 'to', round(max(S)), 'of', 196 * 255)
