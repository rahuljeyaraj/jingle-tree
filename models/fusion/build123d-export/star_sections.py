# Writes the star's numbers and its cap's level slices (cap3.py) to models/fusion/geo/star.json, for Fusion.
import sys, json, math; from pathlib import Path
M = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(M / 'shells/source/layer-3')]
import cap3 as k, star as s3, numpy as np
e = math.hypot(s3.SR - s3.SI * math.cos(math.pi / 5), s3.SI * math.sin(math.pi / 5)); s = s3.SR * s3.SI * math.sin(math.pi / 5) / e; d0 = s3.SD * s / math.hypot(s3.SD, s)
zs = [*np.arange(k.Z0, k.Z_RECT, 1.0), k.Z_RECT]
secs = [{'z': float(z), 'pts': [[float(r * math.cos(t)), float(r * math.sin(t))] for r, t in zip(k.r_at(z), k.TH)]} for z in zs]
out = dict(secs=secs, C=s3.C, SR=s3.SR, SI=s3.SI, SD=s3.SD, SW=s3.SW, d0=d0, DZ=k.DZ, NECK_X=k.NECK_X, NECK_Y=k.NECK_Y, NECK_TOP=k.NECK_TOP, SLOT_X=k.SLOT_X, SLOT_Y=k.SLOT_Y,
           TIPZ=k.TIPZ, TIP0=k.TIP0, TIP_R0=k.TIP_R0, PR=k.PR, CAP_GAP=k.CAP_GAP, Z0=k.Z0, Z_RECT=k.Z_RECT, PIN_T=k.PIN_T, PIN_X1=k.PIN_X1)
(M / 'fusion/geo/star.json').write_text(json.dumps(out)); print(len(secs), 'cap slices', {a: b for a, b in out.items() if a != 'secs'})
