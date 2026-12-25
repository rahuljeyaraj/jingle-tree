# Adds column names and dividers to out/layout/tiers-top.png and crops it to 3:2 (tiers-labelled.png).
import json, os, sys
NUM = '--numbers' in sys.argv
NAMES = '--names' in sys.argv
from PIL import Image, ImageDraw, ImageFont
import numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'layout')
J = json.load(open(os.path.join(D, 'tiers.json'))); im = Image.open(os.path.join(D, 'tiers-top.png')).convert('RGB'); a = np.asarray(im).astype(int)
bg = a[5, 5]; mask = (np.abs(a - bg).sum(2) > 30); ys, xs = np.where(mask)
px0, px1, py0, py1 = xs.min(), xs.max(), ys.min(), ys.max()
(lx, ly), (hx, hy) = J['parts_lo'], J['parts_hi']
s = ((px1 - px0) / (hx - lx) + (py1 - py0) / (hy - ly)) / 2
X = lambda x: px0 + (x - lx) * s; Y = lambda y: py0 + (hy - y) * s
top = int(Y(J['H'])) - 60; W0, H0 = im.size; pad = 400
bgc = tuple(int(v) for v in bg); can = Image.new('RGB', (W0 + 2 * pad, H0 + 2 * pad), bgc); can.paste(im, (pad, pad)); d = ImageDraw.Draw(can)
fb = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 46); fs = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 32)
names = {'Base': ('Base', 'round base, stem'), 'Tier 1': ('Tier 1', 'hips and layer 1'), 'Tier 2': ('Tier 2', 'waist and layer 2'), 'Tier 3': ('Tier 3', 'head, layer 3, star')}
ty = top + pad
for i, (title, x0, gw, H) in enumerate(J['labels']):
    t, sub = names[title.split(':')[0]]; cx = X(x0 + gw / 2) + pad
    d.text((cx, ty), t, font=fb, fill=(31, 41, 51), anchor='mt'); d.text((cx, ty + 58), sub, font=fs, fill=(91, 102, 114), anchor='mt')
    if i: xl = X(x0 - 45) + pad; d.line([(xl, ty), (xl, py1 + pad + 20)], fill=(214, 219, 225), width=3)
if NUM:
    fn = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 30); r = 25
    for code, lo, hi in J['parts']:
        cx = X((lo[0] + hi[0]) / 2) + pad; cy = Y((lo[1] + hi[1]) / 2) + pad
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(31, 41, 51), outline=(255, 255, 255), width=4); d.text((cx, cy), str(int(code)), font=fn, fill=(255, 255, 255), anchor='mm')
ext = [1e9, -1e9]
if NAMES:
    NM = {'01': 'arm', '02': 'rod', '03': 'top plate', '04': 'base plate', '05': 'stem', '06': 'insert', '07': 'motor holder',
          '09': 'bracket', '10': 'top plate', '11': 'motor holder', '12': 'hub', '13': 'mast', '14': 'petal', '15': 'strip support',
          '16': 'petal', '17': 'strip support', '18': 'shell', '19': 'strip support', '20': 'LED ring', '21': 'strut', '22': 'LED crown',
          '23': 'collar', '24': 'star', '25': 'round base'}
    import re, glob
    CNT = {}
    for f in glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '*.3mf')):
        m = re.match(r'(\d+)-.*-x(\d+)\.3mf$', os.path.basename(f))
        if m: CNT.setdefault('%02d' % int(m.group(1)), int(m.group(2)))
    fnb = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 28); fnr = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 28)
    for code, lo, hi in J['parts']:
        n = str(int(code)); nm = '  ' + NM[code] + '  \u00d7' + str(CNT[code]); cx = X((lo[0] + hi[0]) / 2) + pad; cy = Y(lo[1]) + pad + 14
        w1 = d.textlength(n, font=fnb); w2 = d.textlength(nm, font=fnr); x = cx - (w1 + w2) / 2
        mx = (lo[0] + hi[0]) / 2
        for _, c0, cw, _ in J['labels']:
            if c0 - 1 <= mx <= c0 + cw + 1:
                left, right = X(c0 - 30) + pad, X(c0 + cw + 30) + pad; x = min(max(x, left), right - (w1 + w2))
        ext[0] = min(ext[0], x); ext[1] = max(ext[1], x + w1 + w2)
        d.text((x, cy), n, font=fnb, fill=(31, 41, 51), anchor='lt'); d.text((x + w1, cy), nm, font=fnr, fill=(91, 102, 114), anchor='lt')
c0x, c1x, c0y, c1y = px0 + pad - 50, px1 + pad + 50, ty - 50, py1 + pad + (90 if NAMES else 60)
c0x = min(c0x, ext[0] - 40); c1x = max(c1x, ext[1] + 40)
w, h = c1x - c0x, c1y - c0y
if w / h > 1.5: e = (w / 1.5 - h) / 2; c0y -= e; c1y += e
else: e = (h * 1.5 - w) / 2; c0x -= e; c1x += e
can.crop((int(c0x), int(c0y), int(c1x), int(c1y))).resize((2400, 1600), Image.LANCZOS).save(os.path.join(D, 'tiers-numbered.png' if NUM else 'tiers-named.png' if NAMES else 'tiers-labelled.png'))
