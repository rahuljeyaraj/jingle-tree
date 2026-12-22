"""The whole show: every scene, one after the other, as one piece. One program, one sound file and one clock, so there is no gap and no blink between two scenes.

  python show.py                                    puts the scenes' sounds together: sounds/show.wav
  python jingle_dance.py --scene show --music       plays it on the tree (on the Pi)

A new scene: add it to SCENES. It must begin with the light and the pose that the scene before it ends with.
"""
import numpy as np
import ceremony, deck, showoff, wish

SCENES = [ceremony, showoff, deck, wish]
START = [0, ceremony.LENGTH - 1.7]; START += [START[1] + deck.FROM]; START += [START[2] + wish.FROM]      # a scene begins while the last sound of the one before it fades, so the music never stops
LENGTH = START[-1] + SCENES[-1].LENGTH
showoff.GOLD = START[1]                                   # the twinkling of scene 1 simply goes on
TITLE = 'The show'
PLACES = [(0, 'From the start')] + [(t, s.TITLE.split(':')[0]) for t, s in zip(START, SCENES)][1:]
CREDIT = showoff.CREDIT
WORDS = [(t + a, t + z, w) for t, s in zip(START, SCENES) for a, z, w in s.WORDS]

class Joined:
    def __init__(self): self.parts = [s.make() for s in SCENES]; self.Y = self.join([d.Y for d in self.parts])
    @staticmethod
    def join(Q): cut = [round((z - a) * 50) for a, z in zip(START, START[1:])] + [None]; return np.concatenate([q[:n] for q, n in zip(Q, cut)])      # 50 a second
    def body(self, b): i = max(k for k, t in enumerate(START) if t <= b / 2 or k == 0); d = self.parts[i]; return d.body((b / 2 - START[i] - d.start) * d.bps)      # b: beats at 120 a minute
    def servos(self, size=1.0):
        Q = [d.servos(size) for d in self.parts]
        J = self.join(Q)
        for t in START[1:]: k = round(t * 50); assert abs(J[k] - J[k - 1]).max() < .5, f'a scene does not begin in the pose the one before it is in at {t:.1f} s'
        return J
def make(): return Joined()
def lights(T):
    i = max(k for k in range(len(SCENES)) if T >= START[k] or k == 0); return SCENES[i].lights(T - START[i])

if __name__ == '__main__':
    import soundfile as sf
    from pathlib import Path
    D = Path(__file__).resolve().parent / 'sounds'; out = None
    for t, s in zip(START, SCENES):
        x, R = sf.read(D / f'{s.__name__}.wav', always_2d=True)
        if out is None: rate, out = R, np.zeros((int(LENGTH * R) + 1, 2))
        assert R == rate; n = int(round(t * R)); x = x[:len(out) - n]; out[n:n + len(x)] += x
    sf.write(D / 'show.wav', out, rate, subtype='PCM_16'); Q = make().servos(); step = max(abs(lights(t) - lights(t - .02)).max() for t in np.arange(START[1] - .5, START[1] + .5, .02))
    print(f'{LENGTH:.1f} s | loudest {abs(out).max():.2f} | the largest jump of the motors {abs(np.diff(Q, axis=0)).max():.2f} deg a tick, of a lamp where scenes 1 and 2 meet {step:.0f} of 255')
