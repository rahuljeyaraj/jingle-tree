# Writes today's build123d part, in the frame given, to models/fusion/ref/<name>.step, for compare.py.
#   ref.py 05-stem "parts.stem()"      (run with models/arm-rod-joint/source/.venv)
import sys; from pathlib import Path
MODELS = Path(__file__).resolve().parents[2]
for d in ('arm-rod-joint/source', 'arm-rod-joint/source/new-top-plate', 'turn-joint/source/new-holder', 'stacked-joint/source', 'shells/source', 'shells/source/layer-3', 'shells/source/led-frames', 'base/source'):
    sys.path.insert(0, str(MODELS / d))
name, expr = sys.argv[1], sys.argv[2]; sys.argv = sys.argv[:1]
from build123d import *
import importlib
g = {'Pos': Pos, 'Rot': Rot, 'Compound': Compound}
for mod in expr.replace('(', ' ').replace(')', ' ').replace(',', ' ').split():
    if '.' in mod and mod.split('.')[0].isidentifier():
        m = mod.split('.')[0]
        if m not in g: g[m] = importlib.import_module(m)
s = eval(expr, g); out = MODELS / 'fusion' / 'ref'; out.mkdir(exist_ok=True)
export_step(s, str(out / (name + '.step'))); print('ref', name, round(s.volume, 1), 'mm3')
