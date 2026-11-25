#!/usr/bin/env python3
"""Adds effects from the Super Pixel Effects Gigapack (unTied Games) to the game.

    python3 tools/build_fx.py "<path to>/Super Pixel Effects Gigapack (Free Version)"

Each effect is cut into a strip in assets/fx/<key>.png and listed in src/fx-manifest.js (entries
already there are kept). Some are gradient-mapped onto the game's palettes, so the rivals' effects
glow in the same blue as the mushrooms and the soil bursts match the island tops. Needs Pillow.
"""
import json, os, re, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FXDIR = os.path.join(ROOT, 'assets', 'fx')
MANIFEST = os.path.join(ROOT, 'src', 'fx-manifest.js')

def hx(s): s = s.lstrip('#'); return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
RAMPS = {
    'blue': [hx(c) for c in ('1e1d33', '353853', '4c5aa6', '6f8be0', '9db2f5', 'cddcff', 'f4f8ff')],
    'soil': [hx(c) for c in ('2a1e26', '46262b', '75352f', '914b2f', 'b8703f', 'd9a066')],
    'plum': [hx(c) for c in ('1a1622', '2b2233', '443543', '5e4a5c', '7a6678')],
}

# key: (category/effect, size, ramp or None)
PICKS = {
    'impB':     ('Impacts/symmetrical_impact_002', 'small', 'blue'),      # a hit on a rival
    'hitDir':   ('Impacts/directional_impact_001', 'small', 'blue'),      # stomps, strikes
    'ringB':    ('Impacts/symmetrical_impact_004', 'small', 'blue'),      # shockwave ring
    'ringBig':  ('Impacts/symmetrical_impact_006', 'large', 'blue'),      # the Elder's roar
    'popB':     ('Magic Bursts/round_sparkle_burst_001', 'small', None),  # a rival bursts (already blue)
    'orbPop':   ('Explosions/stylized_explosion_002', 'small', 'blue'),   # a spore bullet pops
    'boltB':    ('Lightning/lightning_burst_001', 'small', 'blue'),       # eye flare
    'flareB':   ('Magic Bursts/round_light_burst_001', 'small', 'blue'),  # the maw flares
    'slamUp':   ('Impacts/directional_impact_004', 'small', 'blue'),      # ground slam
    'dirtUp':   ('Impacts/directional_impact_003', 'small', 'soil'),      # the worm bursts out
    'smokeP':   ('Smoke Bursts/looping_smoke_burst_002', 'small', 'plum'),  # dust as the Elder rises
    'puffW':    ('Smoke Bursts/directional_smoke_burst_001', 'small', 'blue'),  # spit puff
    'splatG':   ('Splatters/burst_splatter_003', 'small', None),          # toxin splatter (green)
    'poisonG':  ('Fantasy Spells/spell_poison_001', 'small', None),       # lingering toxin cloud
}

def gradient_map(im, ramp):
    im = im.convert('RGBA'); p = im.load(); n = len(ramp) - 1
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = p[x, y]
            if not a: continue
            l = (0.3 * r + 0.55 * g + 0.15 * b) / 255
            i = min(n, int(round(l * n)))
            p[x, y] = ramp[i] + (a,)
    return im

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    base = os.path.join(sys.argv[1], 'spritesheet')
    src = open(MANIFEST).read()
    man = json.loads(re.search(r'=\s*(\{.*\})\s*;', src, re.S).group(1))
    for key, (eff, size, ramp) in PICKS.items():
        folder = os.path.join(base, eff)
        sub = [d for d in os.listdir(folder) if '_%s_' % size in d + '_'][0]
        d = os.path.join(folder, sub)
        rects = [tuple(map(int, l.split('=')[1].split())) for l in open(os.path.join(d, 'spritesheet.txt')) if '=' in l]
        sheet = Image.open(os.path.join(d, 'spritesheet.png')).convert('RGBA')
        w, h = rects[0][2], rects[0][3]
        out = Image.new('RGBA', (w * len(rects), h), (0, 0, 0, 0))
        for i, (x, y, rw, rh) in enumerate(rects): out.paste(sheet.crop((x, y, x + rw, y + rh)), (i * w, 0))
        if ramp: out = gradient_map(out, RAMPS[ramp])
        out.save(os.path.join(FXDIR, key + '.png'))
        man[key] = {'file': 'fx/' + key + '.png', 'frames': [[i * w, 0, w, h] for i in range(len(rects))]}
        print('%-8s %-45s %dx%d x%d' % (key, sub, w, h, len(rects)))
    with open(MANIFEST, 'w') as f:
        f.write('/* frame rectangles for the effect sheets in assets/fx (Super Pixel Effects Gigapack — unTied Games) */\n')
        f.write('window.FX_MANIFEST = ' + json.dumps(man, separators=(',', ':')) + ';\n')

if __name__ == '__main__':
    main()
