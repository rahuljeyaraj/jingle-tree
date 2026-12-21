"""Makes sounds/deck.wav, the music of Scene 3 (deck.py): one verse of "Deck the Halls" (Welsh tune, 16th century; English words Thomas Oliphant, 1862), in F, by the orchestra of orchestra.py.
First line: everybody. Second: strings, harp and sleigh bells. Third: begins softly, then trumpets and drums join. Fourth: everybody, and one more chord.
"""
import re
import numpy as np
import soundfile as sf
import orchestra as O, deck as P
from orchestra import LIB, NM, R, add, bow, midi, pluck
for k, h in dict(trumpet='Sum_SHTrumpet_sus_', spic='VlnEns_Spic_', vspic='Violas_spic_', trombone='tenortbn_stac_', tuba='Tuba3_stac_', hornshort='MOHorn_stac_').items():
    O.BANK[k] = {midi(''.join(re.search(r'_([A-G]#?)(\d)_', '_' + p.name[len(h):]).groups())) + 12: p for p in sorted(LIB.glob(h + '*.wav'), reverse=True)}      # these names are an octave low, too
S = {}
def short(ins, m, t, g, pan=0, stop=None, room=.45):
    """one short note: all of them equally loud over their first quarter second"""
    m = midi(m) if isinstance(m, str) else m
    if (ins, m) not in S:
        near = min(O.BANK[ins], key=lambda q: abs(q - m)); assert abs(near - m) <= 3, (ins, m, near); x, r = sf.read(O.BANK[ins][near], always_2d=True); a = abs(x).max(1); x = x[max(0, int(np.argmax(a > .12 * a.max())) - int(.004 * r)):]
        q = int(round(1000 * 2 ** ((m - near) / 12) * r / R)); d = np.gcd(q, 1000); x = O.resample_poly(x, 1000 // d, q // d); k = int(.003 * R); x[:k] *= np.linspace(0, 1, k)[:, None]; S[ins, m] = x / np.sqrt((x[:int(.25 * R)] ** 2).mean()) * .1
    x = S[ins, m]
    if stop: s = np.arange(len(x)) / R; x = x * np.cos(np.pi / 2 * np.clip((s - stop) / .09, 0, 1))[:, None] ** 2
    add(x, t, g, pan, room)
def drum(file, t, g, pan=0, up=0, stop=None, room=.5):
    if (file, up) not in S:
        x, r = sf.read(LIB / f'{file}.wav', always_2d=True); a = abs(x).max(1); x = x[max(0, int(np.argmax(a > .15 * a.max())) - 200):]; q = int(round(1000 * 2 ** (up / 12) * r / R)); d = np.gcd(q, 1000); x = O.resample_poly(x, 1000 // d, q // d); S[file, up] = x / np.sqrt((x[:int(.3 * R)] ** 2).mean()) * .1
    x = S[file, up]
    if stop: s = np.arange(len(x)) / R; x = x * np.cos(np.pi / 2 * np.clip((s - stop) / (.5 * stop), 0, 1))[:, None] ** 2
    add(x, t, g, pan, room)
SAME = 'C5:1.5 A#4:.5 A4 G4 F4 G4 A4 F4 '
TUNES = [SAME + 'G4:.5 A4:.5 A#4:.5 G4:.5 A4:1.5 G4:.5 F4 E4 F4:2'] * 2 + ['G4:1.5 A4:.5 A#4 G4 A4:1.5 A#4:.5 C5 G4 A4:.5 B4:.5 C5 D5:.5 E5:.5 F5 E5 D5 C5:2', SAME + 'D5:.5 D5:.5 D5:.5 D5:.5 C5:1.5 A#4:.5 A4 G4 F4:2']      # the four lines of a verse
CHORD = dict(F=('A3', 'C4', 'F4'), Dm=('A3', 'D4', 'F4'), Bb=('A#3', 'D4', 'F4'), C=('G3', 'C4', 'E4'), C7=('A#3', 'C4', 'E4'), G7=('B3', 'D4', 'F4'))
HARMONIES = ['F F Dm C Bb C F F C7 C7 F F F C7 F F'] * 2 + ['C7 C7 C7 C7 F F F C F C G7 F C G7 C C', 'F F Dm C Bb C F F Bb Bb F F F C7 F F']
BASSES = ['F2 F2 D2 C2 A#1 C2 F2 C2 C2 E2 F2 A2 C3 C2 F2 F2'] * 2 + ['C2 C2 E2 C2 F2 F2 A2 E2 F2 E2 G2 F2 G2 G2 C2 C2', 'F2 F2 D2 C2 A#1 C2 F2 A2 A#2 A#1 F2 A2 C3 C2 F2 F2']
DRUMS = [[(0, 'F', .6), (3, 'C', .3), (4, 'F', .45), (5, 'C', .3), (8, 'C', .55), (9, 'C', .3), (10, 'F', .5), (12, 'C', .5), (13, 'C', .45), (13.5, 'C', .4), (14, 'F', .7)]] * 2
DRUMS += [[(8, 'F', .35), (9, 'C', .35), (11, 'F', .45), (12, 'C', .45), (14, 'C', .55), (14.5, 'C', .3), (15, 'C', .4), (15.25, 'C', .4), (15.5, 'C', .5), (15.75, 'C', .55)], [(0, 'F', .7), (3, 'C', .35), (4, 'F', .5), (5, 'C', .35), (7, 'F', .35), (10, 'F', .5), (12, 'C', .55), (13, 'C', .5), (13.5, 'C', .45), (14, 'F', .75), (15, 'C', .35), (15.5, 'C', .4), (16, 'F', .85)]]
name = lambda m: NM[m % 12] + str(m // 12 - 1)
def second(m, chord):                                     # the second voice: the nearest note of the chord under the tune, at least a third away
    return next(q for q in range(m - 3, m - 12, -1) if q % 12 in {midi(c) % 12 for c in CHORD[chord]})
def line(t0, full, i=0, last=False):
    """i: which line of the verse; full: the full orchestra in its first and in its second half; last: the end of the song, the last note rings"""
    U = P.Q; at = lambda b: t0 + U * b; b = 0; half = full if isinstance(full, tuple) else (full, full)
    for x in TUNES[i].split():
        full = half[b >= 8]
        n, l = (x.split(':') + ['1'])[:2]; l = float(l); m = midi(n); fa = b >= 8; g = (1.12 if b % 4 == 0 else 1.0) * (1.05 if fa else 1); end = at(b + l) - (.10 if l < 1.5 else .06) + (.55 if last and b == 14 else 0); two = second(m, HARMONIES[i].split()[int(b)]) if HARMONIES[i] else m - 12
        short('spic', m + 12, at(b), .50 * g, -.4); short('vspic', m, at(b), .34 * g, .2)      # the bite of every note ...
        bow('violin', name(m + 12), at(b) - .03, end, .52 * g, .44 * g, -.35, up=.06, down=.14); bow('viola', n, at(b) - .03, end, .36 * g, .30 * g, .2, up=.06, down=.14)      # ... and its body
        pluck('glock', name(m + 24), at(b), .10 if full else .13, -.2, .6)
        if full:
            bow('trumpet', n, at(b) - .01, end, .50 * g, .42 * g, .1, up=.03, down=.10); bow('trumpet', name(two), at(b) - .01, end, .30 * g, .25 * g, .25, up=.03, down=.10)
            if fa and i != 2: bow('trumpet', name(m + 12), at(b) - .01, end, .20 * g, .16 * g, .0, up=.03, down=.10)
        elif fa: pluck('harp', name(m + 12), at(b), .42, .2, stop=at(b + l) + .3); short('hornshort', two - 12, at(b), .22, -.2, stop=max(.16, l * U - .12))
        b += l
    tune = O.y.copy(), O.wet.copy()
    for b, (c, low) in enumerate(zip(HARMONIES[i].split(), BASSES[i].split())):
        full = half[b >= 8]; rest = b == 15 and i != 2; g = 1 if full else .8
        if not rest:
            bow('cello', low, at(b) - .02, at(b) + .22, .60 * g, .42 * g, .4, up=.03, down=.12); bow('bass', low if midi(low) <= 42 else name(midi(low) - 12), at(b) - .02, at(b) + .22, .46 * g, .34 * g, .3, up=.03, down=.12)
            for k, m in enumerate(CHORD[c]): short('vspic', m, at(b + .5), .20 * g, .3 - .1 * k); pluck('harp', m, at(b + .5), .24, .1, stop=at(b + 1.1))
        if full and not rest:
            short('tuba', low, at(b), .40, .25, stop=.26); [short('trombone', midi(m), at(b), .17 if b % 2 == 0 else .12, .35, stop=.22) for m in CHORD[c][:2]]
            [bow('horn', m if midi(m) <= 62 else name(midi(m) - 12), at(b) - .03, at(b + 1) - .08, .20, .17, -.25, up=.06, down=.12) for m in CHORD[c][:2]]
        drum(('sleighbell1_hit_1', 'sleighbell2_hit_1', 'sleighbell1_hit_2', 'sleighbell2_hit_2')[b % 4], at(b), .26 if b % 2 == 0 else .17, .35)
        if not rest: drum('sleighbell1_hit_quiet', at(b + .5), .10, .35)
    for b, w, g in DRUMS[i]:
        if half[b >= 8]: drum(TIMP[w][0], at(b), g, .1, TIMP[w][1], stop=.55 if b < 16 else 1.2)
    for b, f, g in ((0, 'ff', .20), (8, 'mp', .12), (14, 'ff', .18)) if not last else ((0, 'ff', .22), (8, 'mp', .14), (14, 'ff', .16), (16, 'ff', .24)):
        if half[b >= 8] and (i, b) != (2, 14): drum(f'crash_hit_{f}_loose', at(b), g, -.2, stop=1.4 if b in (0, 16) else .85)
    for b in range(16):
        if half[b >= 8]: drum('tambourine_down_2' if b % 2 else 'triangle1_hit_mp', at(b), .12 if b % 2 else .07, -.4, stop=.3)
    if last:                                              # one more chord, all together
        for ins, ms, g in (('violin', 'A5 C6 F6', .34), ('viola', 'A4 C5', .34), ('trumpet', 'A4 C5 F5', .34), ('horn', 'F3 A3 C4', .28), ('cello', 'F2 C3', .5), ('bass', 'F1', .5)): [bow(ins, m, at(16) - .02, at(17.2), g, .7 * g, 0, up=.03, down=.5) for m in ms.split()]
        short('tuba', 'F2', at(16), .5, .2); [short('trombone', m, at(16), .25, .3) for m in ('A3', 'C4')]; [pluck('harp', m, at(16) + .03 * k, .35, .1) for k, m in enumerate(('F3', 'C4', 'F4', 'A4', 'C5', 'F5'))]; drum('sleighbell1_hit_loud_1', at(16), .3, .3)
    for y, before in zip((O.y, O.wet), tune): y -= before; y *= .62; y += before      # everything else stays under the tune
TIMP = dict(F=('Timpani4_Hit_v4_rr1_Sum', .5), C=('Timpani2_Hit_v4_rr1_Sum', 1.2))      # the lowest partial of these drums is a little under F3 and C3 (169 and 122 Hz): tuned up
if __name__ == '__main__':
    O.start(P.LENGTH)
    for i, full in enumerate(P.FULL): line(P.START + i * P.LINE, full, i, i == 3)
    for k, m in enumerate('C4 F4 A4 C5 F5 A5'.split()): pluck('harp', m, P.START - .62 + .1 * k, .24 + .03 * k, -.3 + .1 * k, stop=P.START + .3)
    O.finish(O.HERE / 'sounds' / f'{P.__name__}.wav', 1.2, 1.35)
