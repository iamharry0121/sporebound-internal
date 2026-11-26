#!/usr/bin/env python3
# Mutated rivals for the deep levels (4-7). Same families as the normal ones, grown bigger,
# spikier and blighted. Sample sheet: python3 tools/draw_mutants.py out.png
import math, sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
import draw_enemies as D
from draw_enemies import Canvas, blob, cap, line, tube, cleanup, hx, RAMP

RAMP.update({
    'xcap': [hx('140f2a'), hx('231a45'), hx('3a3478'), hx('5a5cb8')],      # shroomling, deeper blue
    'xstem': [hx('120e1a'), hx('1c1726'), hx('2c2638'), hx('453e58')],
    'xbcap': [hx('240c14'), hx('3e1420'), hx('66202a'), hx('943a30')],     # bloater, raw rust
    'xbody': [hx('1c0e14'), hx('32161c'), hx('52242a'), hx('7a3a36')],
    'xmite': [hx('180c24'), hx('2a1440'), hx('4a2470'), hx('7448a8')],
    'xlcap': [hx('081e1c'), hx('10342e'), hx('1e5a48'), hx('348a68')],
    'xlstem': [hx('0e1614'), hx('16221e'), hx('263a32'), hx('3c5a4c')],
    'bone': [hx('3a3440'), hx('6a6070'), hx('a89cb0'), hx('ddd4e4')],
})
RAMP.update({
    'chitin': [hx('0c0a14'), hx('181424'), hx('2a2438'), hx('423a56')],           # dark hardened spikes and plates
})

def glare(cv, x, y, col, z=6):
    """a narrowed, glowing eye: a bright slit under a dark brow, angled in toward the middle"""
    cv.put(x, y, col[0], z); cv.put(x + 1, y, col[1], z)
    cv.put(x - 1, y - 1, RAMP['chitin'][0], z); cv.put(x, y - 1, RAMP['chitin'][0], z); cv.put(x + 1, y - 1, RAMP['chitin'][1], z)

def spike(cv, x, y, ang, ln, z=5, mat='chitin', tip=None):
    for k in range(int(ln * 2) + 1):
        f = k / (ln * 2); px, py = x + math.cos(ang) * f * ln, y + math.sin(ang) * f * ln
        cv.put(px, py, tip if (tip and f > 0.8) else RAMP[mat][3 if f > 0.55 else 2 if f > 0.2 else 1], z)
        if f < 0.4: cv.put(px + math.sin(ang), py - math.cos(ang), RAMP[mat][1], z)

def crystal(cv, x, y, h, col, z=5):
    """a little glowing shard sprouting out of the flesh"""
    for k in range(h):
        w = 1 if k > h * 0.5 else 2
        for i in range(w): cv.put(x + i, y - k, col[0] if (i == 0 and k > 1) else col[1], z)
    cv.put(x, y - h, col[0], z)

def sprout(cv, x, y, r, mat, z=4, rot=0.0):
    """a small extra cap growing out of the body: the mutation spreading"""
    line(cv, [(x, y), (x + math.sin(rot) * r, y - r * 0.8)], lambda q: RAMP['xstem'][2], z)
    cap(cv, x + math.sin(rot) * r, y - r * 0.8, r, r * 0.65, z=z + 0.5, mat=mat, brim=1, rot=rot, glowspots=True, spot_list=((-0.3, -0.5), (0.3, -0.6)))

BLUE = (hx('e8f4ff'), hx('9db2f5')); AMBER = (hx('fff4dc'), hx('ffb35c')); VIO = (hx('faf0ff'), hx('c79cff')); JADE = (hx('f0fff6'), hx('8ff0c0'))

def path(*pts, n=16):
    """smooth a few control points into a dense list for tube()"""
    out = []
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        for k in range(n): f = k / n; out.append((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f))
    return out + [pts[-1]]

def shroom():
    """the shroomling grown up: a wider, torn cap with new caps budding on it, a heavier ribbed bulb, glowing crystal growths"""
    D.use_glow('blue'); cv = Canvas(40, 40); cx, gy = 20, 39
    for lx in (-7, -3, 3, 7):                                                     # short root claws gripping the ground
        line(cv, [(cx + lx * 0.6, gy - 4), (cx + lx, gy)], lambda q: RAMP['stem'][1], z=0)
    blob(cv, cx, gy - 9, 9, 9.5, 'stem', z=1, bias=0.05)                          # the bulb
    for rx_ in (-5, -2, 1, 4):                                                    # ribs down the bulb, like the original
        for y in range(gy - 15, gy - 1):
            if cv.get(cx + rx_, y) in RAMP['stem']: cv.put(cx + rx_, y, RAMP['stem'][0 if rx_ > 0 else 1], 1.5)
    crystal(cv, cx - 9, gy - 6, 5, BLUE); crystal(cv, cx + 8, gy - 4, 4, BLUE)
    cap(cv, cx, gy - 17, 17, 8.5, z=3, ragged=0.22, glowspots=True, gill_glow=0.6, brim=2,
        spot_list=((-0.6, -0.35), (-0.15, -0.7), (0.4, -0.55), (0.75, -0.2), (-0.35, -0.15), (0.15, -0.25)), spot_r=1)
    sprout(cv, cx - 7, gy - 23, 3.6, 'cap', rot=-0.4); sprout(cv, cx + 6, gy - 24, 4.4, 'cap', rot=0.3)
    glare(cv, cx - 4, gy - 13, BLUE); glare(cv, cx + 2, gy - 13, BLUE)
    return cleanup(cv.image())

def drift():
    """the driftcap grown up: a bigger bell crusted with crystals and buds, more and longer tendrils"""
    D.use_glow('blue'); cv = Canvas(44, 50); cx, cy = 22, 17
    for i, (ox, ln, ph) in enumerate(((-9, 16, 0.0), (-5.5, 22, 1.3), (-2, 26, 2.1), (2, 27, 0.7), (5.5, 22, 1.8), (9, 17, 0.4))):
        pts = []
        for k in range(11):
            f = k / 10; pts.append((cx + ox + math.sin(ph + f * 2.6) * 2 * f, cy + 4 + f * ln))
        line(cv, pts, lambda q: D.GLOW2 if q > 0.82 else D.GLOW if q > 0.45 else D.SPOT_DK if q > 0.2 else RAMP['stem'][2], z=0)
    blob(cv, cx, cy + 4.5, 6.5, 5, 'stem', z=1)
    glare(cv, cx - 4, cy + 4, BLUE); glare(cv, cx + 2, cy + 4, BLUE)
    cap(cv, cx, cy, 14, 10, z=3, ragged=0.18, glowspots=True, gill_glow=1.0, brim=2, spot_r=1)
    sprout(cv, cx + 8, cy - 7, 3.2, 'cap', rot=0.5)
    crystal(cv, cx - 7, cy - 6, 4, BLUE); crystal(cv, cx - 1, cy - 9, 5, BLUE)
    return cleanup(cv.image())

RAMP.update({
    'serp': [hx('24223a'), hx('2e2c40'), hx('4b4a5d'), hx('6c6f8f')],              # serpent: the burrowcap's own grey stem
    'belly': [hx('3a3a52'), hx('5a5c78'), hx('8a8fae'), hx('b4bad4')],
})

def worm():
    """the burrowcap mutated into a serpent: a long finned body bursting up out of the ground in an S-curve"""
    D.use_glow('blue'); cv = Canvas(56, 66); bx, gy = 24, 63
    pts = []
    for i in range(61):
        f = i / 60; pts.append((bx + math.sin(f * math.pi * 1.5) * 11 * (0.4 + f * 0.6), gy - 2 - f * 46))
    tube(cv, pts, 5.5, 3.6, 'serp', z=1, folds=3.5)
    for i in range(2, 58, 2):                                                     # pale belly stripe on the inner side
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]; dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) or 1
        nx, ny = dy / L, -dx / L; side = -1 if math.sin(i / 60 * math.pi * 1.5) > 0 else 1
        r = 5.5 - 1.9 * i / 60
        for k in (0.35, 0.65): cv.put(x0 + nx * side * r * k, y0 + ny * side * r * k, RAMP['belly'][2 if k < 0.5 else 3], 1.5)
    for i in range(6, 54, 6):                                                     # glowing fin frills along the back
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]; dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L; side = -1 if math.sin(i / 60 * math.pi * 1.5) > 0 else 1
        r = 5.5 - 1.9 * i / 60
        for k in range(4):
            fx_, fy_ = x0 + nx * side * (r + k), y0 + ny * side * (r + k) - k * 0.8
            cv.put(fx_, fy_, D.GLOW2 if k == 3 else D.GLOW if k > 0 else RAMP['serp'][3], 2)
            if k < 2: cv.put(fx_, fy_ + 1, D.SPOT_DK, 2)
    hx_, hy = pts[-1]                                                             # the head: a long wedge with a lit crest
    blob(cv, hx_ + 2, hy - 2, 7, 4.2, 'serp', z=3, rot=-0.35, bias=0.08)
    blob(cv, hx_ + 6, hy - 0.5, 4, 2, 'belly', z=3.5, rot=-0.35)                   # lower jaw
    for x in range(int(hx_ + 3), int(hx_ + 10)): cv.put(x, hy - 1 - (x - hx_) * 0.35 + 1.5, D.MOUTH, 4)
    for k in range(6): cv.put(hx_ - 4 - k * 0.8, hy - 5 - k * 0.9, D.GLOW2 if k > 3 else D.GLOW, 4)            # swept-back crest
    for k in range(4): cv.put(hx_ - 2 - k * 0.9, hy - 6 - k * 1.1, D.GLOW, 4)
    glare(cv, int(hx_ + 3), int(hy - 4), BLUE)
    blob(cv, bx, gy - 0.5, 14, 2.6, 'soil', z=4)                                   # torn-up ground where it burst out
    for k, (dx, dy) in enumerate(((-12, -3), (-8, -5), (9, -4), (13, -2), (5, -6))): cv.put(bx + dx, gy + dy, RAMP['soil'][2 + k % 2], 5)
    return cleanup(cv.image())

def bloater():
    """the bloater grown up: a bigger, tighter puffball splitting along glowing seams, a spiked crown"""
    D.use_glow('amber'); cv = Canvas(44, 44); cx, gy = 22, 42; r = 13.5; cy = gy - r - 3
    for fx_ in (-6, 0, 6): blob(cv, cx + fx_, gy - 1.5, 3, 2, 'bcap', z=0)
    blob(cv, cx, cy, r, r * 0.92, 'bpuff', z=1, bias=0.05)
    for seam in (((-9, -4), (-5, -1), (-7, 3), (-3, 7)), ((6, -8), (9, -3), (6, 2), (10, 6))):   # cracks glowing from inside
        line(cv, [(cx + x, cy + y) for x, y in seam], lambda q: D.GLOW2 if 0.3 < q < 0.7 else D.GLOW, z=2)
    for px_, py_ in ((-0.3, -0.5), (0.25, -0.2), (-0.1, 0.45), (0.45, 0.5), (-0.6, 0.15)):
        x, y = cx + px_ * r, cy + py_ * r; cv.put(x, y, D.GLOW2, 2); cv.put(x + 1, y, D.GLOW, 2); cv.put(x, y + 1, D.SPOT_DK, 2)
    cap(cv, cx - 0.5, cy - r * 0.8, 8, 4.6, z=3, mat='bcap', brim=1.3, glowspots=True, spot_list=((-0.4, -0.5), (0.35, -0.6)))
    for a in (-2.4, -1.57, -0.75): spike(cv, cx - 0.5 + math.cos(a) * 7, cy - r * 0.8 + math.sin(a) * 4, a, 4)
    glare(cv, cx - 5, cy - 1, AMBER); glare(cv, cx + 3, cy - 1, AMBER)
    for x in range(cx - 2, cx + 3): cv.put(x, cy + 4, D.MOUTH, 4)
    return cleanup(cv.image())

def mite():
    D.use_glow('violet'); cv = Canvas(22, 18); cx, gy = 11, 16; cy = gy - 6
    for lx in (-6, -4, -2, 2, 4, 6):
        line(cv, [(cx + lx * 0.4, cy), (cx + lx * 0.9, cy - 2), (cx + lx * 1.4, gy)], lambda q: RAMP['mleg'][2 if q < 0.5 else 1], z=0)
    blob(cv, cx, cy, 5.5, 3.8, 'xmite', z=1)
    cap(cv, cx, cy - 1.5, 5, 3, z=2, mat='xmite', brim=0.8, glowspots=True, spot_list=((-0.4, -0.5), (0.4, -0.5)))
    for a in (-2.3, -1.57, -0.85): spike(cv, cx + math.cos(a) * 4, cy - 1.5 + math.sin(a) * 2.5, a, 3)
    glare(cv, cx - 3, cy, VIO); glare(cv, cx + 2, cy, VIO)
    return cleanup(cv.image())

def lancer():
    D.use_glow('jade'); cv = Canvas(34, 64); cx, gy = 17, 62
    pts = [(cx + math.sin(f * 1.5) * 2 * f, gy - 1 - f * 42) for f in (i / 30 for i in range(31))]
    tube(cv, pts, 3.8, 2.6, 'xlstem', z=1, folds=8)
    for i in range(5, 27, 6): x, y = pts[i]; spike(cv, x + (4 if i % 2 else -4), y, -0.5 if i % 2 else math.pi + 0.5, 4)
    for i in (9, 19): x, y = pts[i]; crystal(cv, int(x + (2 if i == 9 else -3)), int(y), 4, JADE)
    for lx in (-7, -3, 3, 7): line(cv, [(cx, gy - 3), (cx + lx, gy)], lambda q: RAMP['xlstem'][2], z=0)
    hx_, hy = pts[-1]
    cap(cv, hx_ - 3, hy + 2, 8, 6, z=3, mat='xlcap', ragged=0.2, glowspots=True, gill_glow=1.0, brim=2, rot=-0.35, spot_r=1)
    cap(cv, hx_ + 4, hy - 1, 8.5, 7, z=3.5, mat='xlcap', ragged=0.2, glowspots=True, gill_glow=1.0, brim=2, rot=0.3, spot_r=1)
    glare(cv, hx_ - 4, hy + 6, JADE); glare(cv, hx_ + 4, hy + 4, JADE)
    return cleanup(cv.image())

def sheet(path, before=None):
    from PIL import Image
    S = 5
    spr = [shroom(), drift(), worm(), bloater(), mite(), lancer()]
    cols = [max(im.width, (before[i].width if before else 0)) * S + 28 for i, im in enumerate(spr)]
    rowh = max(im.height for im in spr) * S + 30
    H = rowh * (2 if before else 1) + 20
    out = Image.new('RGBA', (sum(cols) + 28, H), (18, 14, 26, 255)); x = 28
    for i, im in enumerate(spr):
        rows = [before[i], im] if before else [im]
        for r, s in enumerate(rows):
            big = s.resize((s.width * S, s.height * S), Image.NEAREST)
            out.alpha_composite(big, (x + (cols[i] - 28 - big.width) // 2, rowh * (r + 1) - big.height))
        x += cols[i]
    out.convert('RGB').save(path)

if __name__ == '__main__':
    from PIL import Image
    E = D.OUT if len(sys.argv) < 3 else sys.argv[2]
    before = []
    for f, fw in (('shroom/idle.png', 29), ('driftcap/idle.png', 32), ('burrowcap/idle.png', 50), ('bloater/walk.png', 34), ('mite/idle.png', 14), ('lancer/idle.png', 26)):
        im = Image.open(__import__('os').path.join(D.ROOT, 'assets', 'enemies', f)).convert('RGBA'); im = im.crop((0, 0, fw, im.height))
        before.append(im.crop(im.getbbox()))
    sheet(sys.argv[1] if len(sys.argv) > 1 else 'mutants.png', before)
