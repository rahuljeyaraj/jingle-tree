# Appearances for every part, in the colours of the live tree (live_tree.py): gold for what the motor shafts drive, the plates and holders each their own,
# purple LED holders, the shells all white. Each colour is a copy of Fusion's 'Plastic - Matte (White)' with its colour set.
import math, adsk.core, adsk.fusion, jt
from jt import picture
C = {'gold': (255, 215, 0), 'darkcyan': (0, 139, 139), 'firebrick': (178, 34, 34), 'saddlebrown': (139, 69, 19), 'seagreen': (46, 139, 87), 'royalblue': (65, 105, 225),
     'antiquewhite': (250, 235, 215), 'burlywood': (222, 184, 135), 'mediumpurple': (147, 112, 219), 'goldenrod': (218, 165, 32), 'slategray': (112, 128, 144), 'white': (255, 255, 255)}
PART = {'01': 'gold', '02': 'gold', '06': 'gold', '09': 'gold', '12': 'gold', '13': 'gold', '03': 'darkcyan', '10': 'darkcyan', '04': 'firebrick', '05': 'saddlebrown',
        '07': 'seagreen', '11': 'royalblue', '14': 'white', '16': 'white', '18': 'white', '24': 'goldenrod', '25': 'slategray',
        **{k: 'mediumpurple' for k in ('15', '17', '19', '20', '21', '21b', '22', '23')}}
def look(name):
    d = jt.design(); a = d.appearances.itemByName('JT ' + name)
    if a is None:
        base = jt.app.materialLibraries.itemByName('Fusion Appearance Library').appearances.itemByName('Plastic - Matte (White)')
        a = d.appearances.addByCopy(base, 'JT ' + name)
    a.appearanceProperties.itemById('opaque_albedo').value = adsk.core.Color.create(*C[name], 255)
    return a
def run():
    root = jt.design().rootComponent; done = set()
    for o in root.occurrences:
        k = o.component.name.split(' ')[0]
        if k not in PART or o.component.name in done: continue
        done.add(o.component.name); a = look(PART[k])
        for b in o.component.bRepBodies: b.appearance = a
        print(f'{o.component.name:34s} {PART[k]}')
    for o in root.occurrences:                   # all shells white, no other colours (the petals alternated before): no colour of their own on the copies
        if o.component.name.split(' ')[0] in ('14', '16'): o.appearance = None
def pictures():
    out = [picture('tree-colours', 'iso'), picture('tree-colours-front', 'front')]
    root = jt.design().rootComponent; hide = [o for o in root.occurrences if o.component.name.split(' ')[0] in ('14', '16', '18', '24') and o.isLightBulbOn]
    for o in hide: o.isLightBulbOn = False
    try: out += [picture('tree-inside', 'iso'), picture('tree-inside-front', 'front')]
    finally:
        for o in hide: o.isLightBulbOn = True
    return out

if __name__ == '__main__':     # run as a file: colour every part, then the pictures (does not save)
    run(); print(pictures())
