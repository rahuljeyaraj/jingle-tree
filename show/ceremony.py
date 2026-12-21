"""Scene 1: lighting up the tree, 23 s. The tree stands still; this says what lights when. ceremony_sound.py makes the sound from the same times.

  python ceremony.py                                 checks it on paper
  python jingle_dance.py --scene ceremony --music    plays it on the tree (on the Pi)

One deep amber fills the tree from the bottom. The star comes on, low, with the first bell; with the second it flares up, all its four lamps alike.
Its glow leaves it and flows down row by row, together with the harp, every lamp equally bright as it passes, and leaves the tree warm gold.
Behind it come soft twinkles, a few at a time, here and there.
"""
import numpy as np
import leds
from choreo import Dance

LENGTH = 23.3
TITLE = 'Scene 1: lighting up the tree'
PLACES = [(0, 'From the start'), (9.2, 'The star'), (10.0, 'The glow'), (15.8, 'Twinkling')]
CREDIT = 'Sound: real harp, strings, horn, glockenspiel and cymbal from the VSCO 2 Community Edition library, CC0.'
WORDS = []
RISE = (1.0, 8.4)                                         # the light starts at the hem, and at the top
WARM = 3.0                                                # s a lamp takes from dark to its full light
STAR = 9.7                                                # the star comes on, with the first bell, in .3 s. Its four lamps always do the same
FLARE = STAR + .7                                         # then, with the second bell, it flares up: .2 s to its brightest, .4 s there ...
FALL = (FLARE + .6, 3.6)                                  # ... and its glow leaves it and flows down the tree: from when, for how long

K, ANG, Y, H = leds._layout(); N = leds.NUM; body = K < 3; h = H / H[body].max()
soft = lambda x: (lambda x: x * x * (3 - 2 * x))(np.clip(x, 0, 1))
rgb = lambda *c: np.array(c, float)                       # this strip's green is strong: yellow needs far less than 255 of it
EMBER, AMBER, SPARKLE = rgb(255, 26, 0), rgb(255, 40, 0), rgb(255, 185, 105)
HEM, TOP = rgb(255, 84, 8), rgb(255, 112, 18)              # the lit tree: warm gold, a little lighter towards the star. Below full, so that the twinkles stand out
GLOW = rgb(255, 170, 75)                                   # the band flowing down: lighter than the gold it leaves behind, or it cannot be seen
STARGOLD = TOP                                            # the star and its glow: the same gold as the tree
D = np.random.default_rng(4).random((4, N)); D[:, 192:] = D[:, 192:193]
FLASH = rgb(255, 200, 120)                                # the star at the top of its flare: the brightest light of the scene
EDGE = 1 - .26 * soft(Y * 1.1)                            # each layer a little brighter along its lower edge
ROW = np.where(K == 2, (1 - Y) * 7, np.where(K == 1, 8 + (1 - Y) * 8, 17 + (1 - Y) * 8))      # 0-25: the rows in the order the glow meets them. A layer is finished before the next begins
MEET = np.where(body, FALL[0] + FALL[1] * ROW / 25, FALL[0] + 4)                       # when the glow reaches each lamp

spark = lambda s: soft(np.minimum(s / .5, (1.7 - s) / 1.2))        # one twinkle: up in .5 s, down in 1.2 s
NAME = np.minimum(np.arange(N), 192)                      # the star's four lamps share one dice
def twinkle(T):
    """0-1 per lamp: each lights up by itself once in its own 30 to 50 s, at a new random moment every time: about 7 of the 192 at once. The star every 6 s or so"""
    P = np.where(body, 30 + 20 * D[1], 6.0); out = np.zeros(N)
    for back in (0, 1):
        n = np.floor(T / P + D[2]) - back; at = (n - D[2]) * P + np.modf(np.abs(np.sin(n * 12.9898 + NAME * 78.233)) * 43758.5453)[0] * (P - 1.8)
        out = np.maximum(out, spark(T - at) * (at > MEET + .2))
    first = MEET + .2 + 2.6 * D[3]; return np.maximum(out, spark(T - first) * (D[0] < .07) * body)      # a few right behind the glow, so that it leaves a twinkling tree

def make():
    d = Dance(120, 0); d.build(LENGTH); return d          # no moves: the tree stands quite still

def lights(T):
    on = soft((T - RISE[0] - (RISE[1] - RISE[0]) * h) / WARM)[:, None]
    breath = 1 + .06 * np.sin(2 * np.pi * (T / (3.6 + 2.4 * D[1]) + D[3])) + .06 * np.sin(2 * np.pi * (T / 5.5 - .8 * h))
    light = lambda level: (np.clip(level, 0, 1) ** 2.2)[:, None]
    amber = (EMBER + (AMBER - EMBER) * on) * light(on[:, 0] * .70 * EDGE * breath)                  # one amber over the whole tree
    gold = (HEM + (TOP - HEM) * h[:, None]) * light(.74 * EDGE * (.93 + .07 * D[0]) * breath)
    amber *= 1 - .65 * soft((T - STAR) / 1.0); gold *= .50 + .50 * soft((T - FALL[0] - FALL[1]) / 2.5)      # dimmer in front of the glow and behind it, full when it has passed
    s = T - MEET; m = soft((s + .05) / .25)[:, None]; c = amber * (1 - m) + gold * m
    w = np.where(s < 0, soft((s + .18) / .18), np.exp(-np.maximum(s - .05, 0) / .12))[:, None]; c = c * (1 - w) + GLOW * w       # the star's glow: the same light on every lamp
    a = float(soft((T - STAR) / .3)); f = float(soft((T - FLARE) / .2) * (1 - soft((T - FALL[0]) / .7)))      # the star: low, so that its flare is seen; low again as soon as its light has left it
    c[192:] = STARGOLD * a * .22 * (1 - f) + FLASH * f
    k = twinkle(T)[:, None]; c = c * (1 - k) + np.where(body[:, None], SPARKLE, SPARKLE * .5) * k
    x = c.sum(); return c * min(1, 196 * 255 / max(x, 1))

if __name__ == '__main__':
    d = make(); Q = d.servos(); assert abs(np.diff(Q, axis=0)).max() < 1e-6, 'the tree must stand still'
    S = np.array([lights(i / 50) for i in range(int(LENGTH * 50))]); print('tree stands still | most light in one frame', round(S.sum((1, 2)).max()), 'of', 196 * 255)
    n = np.array([(twinkle(t)[body & (MEET < t)] > .3).sum() for t in np.arange(FALL[0], FALL[0] + 4, .25)]); print('twinkling behind the glow, every .25 s:', *n)
    near = lambda i: S[max(0, int(MEET[i] * 50) - 5):int(MEET[i] * 50) + 6, i].max(0)
    P = np.array([near(i) for i in range(192)]); print('the glow on each lamp, weakest', P.min(0).round(), 'strongest', P.max(0).round(), '| rows arrive', [round(float(MEET[(K == l) & (Y == y)][0]), 2) for l in (2, 1, 0) for y in (1, 0)])
    n = np.array([(twinkle(t) > .3).sum() for t in np.arange(15, LENGTH, .1)]); print('lamps twinkling at once: least', n.min(), 'mean', n.mean().round(1), 'most', n.max())
