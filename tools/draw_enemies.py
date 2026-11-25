#!/usr/bin/env python3
"""Draws Sporebound's own enemy sprites: the Driftcap (a floating cap), the Burrowcap (a worm), the Elder,
the Bloater (a swelling puffball), Mites (tiny spore bugs) and the Stalk Lancer (a tall sniper).

    python3 tools/draw_enemies.py [outdir]

They're drawn in the style of the glowing blue mushroom enemy: no outline, light from the
top left, a three-step shading ramp, glowing spots and pale eyes. Every shape is built from
lit ellipses and tubes, so the animation frames are generated rather than hand-placed.
Writes horizontal sprite strips (one PNG per animation) to assets/enemies/<name>/.
Needs Pillow.
"""
import math, os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'assets', 'enemies')

def hx(s): s = s.lstrip('#'); return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)

# palette: the same ramps as the blue mushroom enemy and the background caps
RAMP = {
    'cap':  [hx('272645'), hx('353853'), hx('4c5aa6'), hx('6f8be0')],
    'stem': [hx('24223a'), hx('2e2c40'), hx('4b4a5d'), hx('6c6f8f')],
    'gill': [hx('1e1d33'), hx('272645'), hx('353853'), hx('4c5aa6')],
    'soil': [hx('2a1e26'), hx('46262b'), hx('75352f'), hx('914b2f')],
    # the Elder is older and darker: deep caps and near-black flesh, so its glow carries
    'dcap': [hx('141327'), hx('1f1e3a'), hx('2f3360'), hx('4a5596')],
    'dstem': [hx('0f0d16'), hx('17141f'), hx('221f33'), hx('343249')],
    # the newer rivals come in their own colour families, shaded exactly the same way
    'bcap': [hx('3a1a24'), hx('5c2430'), hx('8f3a35'), hx('b8573c')],      # bloater: rust, with amber glow
    'bpuff': [hx('2a1a22'), hx('44262a'), hx('663832'), hx('8e5440')],
    'mite': [hx('241634'), hx('3a2254'), hx('62388a'), hx('9466c8')],     # mites: violet
    'mleg': [hx('1a1226'), hx('2a1d3c'), hx('3f2d58'), hx('5c4680')],
    'lcap': [hx('10302b'), hx('1a4a3f'), hx('2c7a60'), hx('52b488')],      # lancer: deep teal and green
    'lstem': [hx('172420'), hx('22332d'), hx('3a5248'), hx('5c7a6c')],
}
# glow colours for each family: (spot, spot shadow, spot dark, glow, glow2, eye)
GLOWS = {
    'blue':   ('cddcff', '9db2f5', '5b76be', '9db2f5', 'cddcff', 'e8f4ff'),
    'amber':  ('ffe2a8', 'ffb35c', 'a8562f', 'ffb35c', 'ffe2a8', 'fff4dc'),
    'violet': ('f0d4ff', 'c79cff', '7a4fb0', 'c79cff', 'f0d4ff', 'faf0ff'),
    'jade':   ('d4ffe8', '8ff0c0', '3f9a74', '8ff0c0', 'd4ffe8', 'f0fff6'),
}
def use_glow(name):
    """switch the spot/glow/eye colours that cap() and the eyes use"""
    global SPOT, SPOT_SH, SPOT_DK, GLOW, GLOW2, EYE
    SPOT, SPOT_SH, SPOT_DK, GLOW, GLOW2, EYE = (hx(c) for c in GLOWS[name])
SPOT, SPOT_SH, SPOT_DK = hx('cddcff'), hx('9db2f5'), hx('5b76be')
EYE, GLOW, GLOW2 = hx('e8f4ff'), hx('9db2f5'), hx('cddcff')
MOUTH, TOOTH = hx('1a1828'), hx('c9cde0')
L = (-0.55, -0.68, 0.48)
_n = math.sqrt(sum(v * v for v in L)); L = tuple(v / _n for v in L)

def level(nx, ny, nz, bias=0.0):
    i = nx * L[0] + ny * L[1] + nz * L[2] + bias
    return 0 if i < -0.05 else 1 if i < 0.32 else 2 if i < 0.72 else 3

class Canvas:
    """z-buffered pixel canvas: higher z draws on top"""
    def __init__(s, w, h): s.w, s.h = w, h; s.px = {}; s.z = {}
    def put(s, x, y, c, z=0):
        x, y = int(x), int(y)
        if 0 <= x < s.w and 0 <= y < s.h and z >= s.z.get((x, y), -1e9): s.px[(x, y)] = c; s.z[(x, y)] = z
    def get(s, x, y): return s.px.get((int(x), int(y)))
    def image(s):
        im = Image.new('RGBA', (s.w, s.h), (0, 0, 0, 0)); p = im.load()
        for (x, y), c in s.px.items(): p[x, y] = c
        return im

def blob(cv, cx, cy, rx, ry, mat, z=0, bias=0.0, clip=None, rot=0.0):
    """a lit ellipsoid; clip(x, y, u, v) can veto pixels (u, v are -1..1 local coords)"""
    ca, sa = math.cos(rot), math.sin(rot)
    R = int(max(rx, ry)) + 2
    for y in range(int(cy - R), int(cy + R) + 1):
        for x in range(int(cx - R), int(cx + R) + 1):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            lx, ly = dx * ca + dy * sa, -dx * sa + dy * ca
            u, v = lx / rx, ly / ry
            d = u * u + v * v
            if d > 1 or (clip and not clip(x, y, u, v)): continue
            nz = math.sqrt(max(0, 1 - d))
            nx, ny = u * ca - v * sa, u * sa + v * ca
            cv.put(x, y, RAMP[mat][level(nx, ny, nz, bias)], z)

def cap(cv, cx, cy, rx, ry, z=0, rot=0.0, spots=True, brim=1.6, glowspots=False, spot_list=None, spot_r=0, gill_glow=0.0, mat='cap', ragged=0.0):
    """a mushroom cap: a dome above (cx, cy) along -y (rotated by rot), a dark gill band under it"""
    ca, sa = math.cos(rot), math.sin(rot)
    R = int(max(rx, ry + brim)) + 2
    for y in range(int(cy - R), int(cy + R) + 1):
        for x in range(int(cx - R), int(cx + R) + 1):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            lx, ly = dx * ca + dy * sa, -dx * sa + dy * ca
            u = lx / rx
            if ly <= 0:
                v = ly / ry; d = u * u + v * v
                if ragged and v > -0.35:                          # a torn, uneven rim
                    d += ragged * (0.5 + 0.5 * math.sin(u * 23.0 + 1.3) * math.sin(u * 9.0))
                if d > 1: continue
                nz = math.sqrt(max(0, 1 - d)); nx, ny = u * ca - v * sa, u * sa + v * ca
                lv = max(1, level(nx, ny, nz, 0.12))
                if d > 0.72 and u < 0.1 and v < -0.2: lv = 3                          # lit rim, top left
                if u > 0.55 and v > -0.45: lv = 1                                     # shadow side
                c = RAMP[mat][lv]
                if v > -0.28 and abs(u) > 0.82: c = RAMP[mat][max(1, lv - 1)]       # the rim curls under
                cv.put(x, y, c, z)
            elif ly <= brim and abs(u) <= 1 - (ly / brim) * 0.18 - (ragged * 0.12 * (1 + math.sin(u * 23.0 + 1.3)) if ragged else 0):
                gl = gill_glow > 0 and int(lx + 100) % 2 == 0 and abs(u) < 0.92
                cv.put(x, y, (GLOW2 if gill_glow > 0.6 else GLOW) if gl else RAMP['gill'][1 if u > 0.2 else 2], z)   # gill band
    if spots:
        for su, sv in (spot_list or ((-0.55, -0.45), (-0.05, -0.8), (0.45, -0.55), (-0.25, -0.15), (0.78, -0.18), (0.2, -0.22))):
            lx, ly = su * rx, sv * ry
            x = cx + lx * ca - ly * sa; y = cy + lx * sa + ly * ca
            lit = (su * L[0] + sv * L[1]) > -0.25
            col = (GLOW2 if lit else GLOW) if glowspots else (SPOT if lit else SPOT_DK)
            pattern = [(0, 0, col)] if spot_r == 0 else [(0, 0, col), (1, 0, col), (0, 1, GLOW), (1, 1, GLOW), (-1, 0, SPOT_DK), (2, 1, SPOT_DK)]
            for ddx, ddy, c2 in pattern:
                if cv.get(x + ddx, y + ddy) in RAMP[mat]: cv.put(x + ddx, y + ddy, c2, z + 0.01)

def line(cv, pts, cols, z=0):
    """a 1px polyline; cols picks a colour from t in 0..1 along it"""
    n = len(pts)
    for i in range(n - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 2))
        for k in range(steps + 1):
            t = (i + k / steps) / (n - 1)
            cv.put(x0 + (x1 - x0) * k / steps, y0 + (y1 - y0) * k / steps, cols(t), z)

def cleanup(im):
    """drop lone pixels that stick out of the silhouette and fill one-pixel pinholes"""
    p = im.load(); w, h = im.size
    for y in range(h):
        for x in range(w):
            n = [p[x + dx, y + dy] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + dx < w and 0 <= y + dy < h]
            if p[x, y][3] == 0:
                if len(n) == 4 and all(c[3] for c in n): p[x, y] = n[0]
    return im

def strip(frames):
    w, h = frames[0].size
    s = Image.new('RGBA', (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames): s.paste(f, (i * w, 0))
    return s

# =============================================================== Driftcap (flier)
DW, DH, DCX, DCY = 32, 34, 16, 13          # frame size and where the cap sits

def driftcap(t=0.0, squash=0.0, eyes=1.0, droop=0.0, tilt=0.0, sink=0.0, limp=0.0, flash=False, tendril_amp=1.0):
    """t: 0..1 animation phase. squash > 0 flattens the bell (a swim pulse). droop/limp for dying."""
    cv = Canvas(DW, DH)
    cy = DCY + sink
    rx = 9.5 + squash * 1.6 - droop * 1.5
    ry = 7.2 - squash * 1.5 - droop * 2.5
    # hanging hyphae: glowing tips, sway with the phase
    for i, (ox, ln, ph) in enumerate(((-5.8, 9, 0.0), (-2.2, 13, 1.3), (1.6, 14, 2.1), (5.4, 10, 0.7))):
        ln = ln * (1 - squash * 0.25) * (1 - limp * 0.35)
        pts = []
        for k in range(9):
            f = k / 8
            sway = math.sin(t * math.tau + ph + f * 2.4) * 1.7 * f * tendril_amp
            pts.append((DCX + ox * (1 + squash * 0.2) + sway + limp * f * 2 * (1 if ox > 0 else -1) + tilt * 3 * f, cy + 2.5 + f * ln))
        line(cv, pts, lambda q: GLOW2 if q > 0.82 else GLOW if q > 0.45 else SPOT_DK if q > 0.2 else RAMP['stem'][2], z=0)
    # the little body under the cap, with the eyes
    blob(cv, DCX + tilt * 1.5, cy + 3.2, 4.4 + squash * 0.6, 3.6 - squash * 0.4, 'stem', z=1)
    if eyes > 0 and not flash:
        for ex in (-2, 1):
            x, y = DCX + tilt * 1.5 + ex, cy + 3
            if eyes >= 1:
                cv.put(x, y, EYE, z=2); cv.put(x + 1, y, GLOW2, z=2); cv.put(x, y + 1, GLOW, z=2)
            else: cv.put(x, y + 1, RAMP['stem'][0], z=2); cv.put(x + 1, y + 1, RAMP['stem'][0], z=2)
    # the bell
    cap(cv, DCX, cy, rx, ry, z=3, rot=tilt * 0.35, glowspots=True)
    im = cleanup(cv.image())
    return white(im) if flash else im

def white(im):
    p = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if p[x, y][3]: p[x, y] = (255, 255, 255, p[x, y][3])
    return im

def build_driftcap():
    anims = {}
    anims['idle'] = [driftcap(t=i / 8, squash=0.55 * max(0, math.sin(i / 8 * math.tau))) for i in range(8)]
    # attack: draws in tight, then flares out and spits spores downwards (the spores themselves are game particles)
    atk = [(0.0, 0.0), (-0.4, 0.15), (-0.8, 0.3), (-1.0, 0.45), (1.0, 0.6), (0.9, 0.7), (0.4, 0.8), (0.0, 0.9)]
    anims['attack'] = [driftcap(t=p, squash=s, tendril_amp=1.6 if s > 0.5 else 1.0) for s, p in atk]
    anims['hit'] = [driftcap(t=0.2, squash=0.9, eyes=0.5), driftcap(t=0.3, squash=0.4, eyes=0.5)]
    anims['die'] = [driftcap(t=0.1 * i, droop=d, tilt=tl, sink=sk, limp=lp, eyes=0.5)
                    for i, (d, tl, sk, lp) in enumerate(((0.2, 0.3, 0, 0.3), (0.45, 0.7, 1, 0.6), (0.7, 1.1, 3, 0.9),
                                                         (0.9, 1.4, 6, 1.0), (1.0, 1.6, 10, 1.0), (1.05, 1.7, 15, 1.0)))]
    return anims

# =============================================================== Burrowcap (worm)
WW, WH, WBX, WGY = 50, 40, 19, 34          # frame size, where it comes out of the soil, ground line

def spine(length, bend, sway, coil=0.0, step=0.5):
    """centre line from the burrow upward. bend > 0 leans it right (toward the player), coil < 0 leans back."""
    pts = [(WBX, WGY + 4.0)]
    ang = -math.pi / 2
    n = int(length / step)
    for i in range(n):
        f = i / max(1, n)
        a = ang + (bend * f ** 1.35) + sway * math.sin(f * math.pi) + coil * math.sin(f * math.pi * 1.2)
        x, y = pts[-1]
        pts.append((x + math.cos(a) * step, y + math.sin(a) * step))
    return pts

def burrowcap(length=20.0, bend=0.0, sway=0.0, coil=0.0, mouth=0.0, eyes=1.0, flash=False, mound=1.0, rise=1.0,
              specks=0, dirt=None, flat=0.0):
    cv = Canvas(WW, WH)
    if length > 0.5:
        pts = spine(length, bend, sway, coil)
        if flat:                                             # dying: the body slumps onto the ground
            pts = [(x + flat * (WGY - 1 - y) * 0.9 * (i / len(pts)), y + flat * (WGY - 4.0 - y) * (i / len(pts)) ** 0.6)
                   for i, (x, y) in enumerate(pts)]
        n = len(pts)
        r0, r1 = 4.0, 2.9
        R = lambda i: r0 + (r1 - r0) * (i / max(1, n - 1))
        # tube: nearest spine point per pixel
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        for y in range(int(min(ys) - 5), int(max(ys) + 5)):
            for x in range(int(min(xs) - 5), int(max(xs) + 5)):
                if y >= WGY: continue                        # underground
                px_, py_ = x + 0.5, y + 0.5
                best, bi = 1e9, 0
                for i in range(0, n, 1):
                    d = (px_ - pts[i][0]) ** 2 + (py_ - pts[i][1]) ** 2
                    if d < best: best, bi = d, i
                r = R(bi); d = math.sqrt(best)
                if d > r: continue
                ox, oy = (px_ - pts[bi][0]) / r, (py_ - pts[bi][1]) / r
                nz = math.sqrt(max(0, 1 - ox * ox - oy * oy))
                lv = level(ox, oy, nz, 0.22)
                s = bi * 0.5
                if (s + 0.4) % (2.6 + 0.9 * (bi / n)) < 0.7 and lv > 0: lv -= 1    # the folds between segments
                cv.put(x, y, RAMP['stem'][lv], z=1 + bi * 0.001)
        # a few glowing specks along its back (the side away from the light is dark, so they read)
        for k in range(5, n - 8, 7):
            (x0, y0), (x1, y1) = pts[k], pts[min(n - 1, k + 1)]
            tx, ty = x1 - x0, y1 - y0; tl = math.hypot(tx, ty) or 1
            bx, by = -ty / tl, tx / tl                        # left of the direction of travel
            if by > 0: bx, by = -bx, -by
            sx, sy = x0 + bx * (R(k) - 0.6), y0 + by * (R(k) - 0.6)
            if sy < WGY - 1 and cv.get(sx, sy): cv.put(sx, sy, GLOW2 if k % 2 else GLOW, z=2)
        # head: a round worm head, a fungal cap growing off the back of it, eye and mouth at the front
        (hx_, hy_), (px0, py0) = pts[-1], pts[max(0, len(pts) - 6)]
        tx, ty = hx_ - px0, hy_ - py0; tl = math.hypot(tx, ty) or 1; tx, ty = tx / tl, ty / tl
        rx_, ry_ = -ty, tx                                    # the side facing right (toward the player)
        if rx_ < 0 or (abs(rx_) < 0.2 and ry_ < 0): rx_, ry_ = -rx_, -ry_
        hcx, hcy = hx_ + tx * 0.6, hy_ + ty * 0.6
        if hcy < WGY - 1:
            blob(cv, hcx, hcy, 4.3, 3.7, 'stem', z=3, rot=math.atan2(ty, tx), bias=0.3)
            rot = math.atan2(ty, tx) + math.pi / 2 - 0.7
            cap(cv, hcx - rx_ * 2.2 + tx * 2.4, hcy - ry_ * 2.2 + ty * 2.4, 4.4, 3.0, z=3.5, rot=rot, brim=1.0)
            if not flash:
                if mouth > 0:                                 # open mouth at the front, two pale teeth
                    mx, my = hcx + rx_ * 2.4 - tx * 1.2, hcy + ry_ * 2.4 - ty * 1.2
                    big = mouth > 0.6
                    for dx in range(0, 2 + big):
                        for dy in range(0, 1 + big):
                            cv.put(mx + dx * rx_ + dy * tx, my + dx * ry_ + dy * ty, MOUTH, z=4)
                    cv.put(mx, my, TOOTH, z=4.1)
                    if big: cv.put(mx + tx, my + ty, TOOTH, z=4.1)
                ex, ey = hcx + rx_ * 1.6 + tx * 0.9, hcy + ry_ * 1.6 + ty * 0.9
                if eyes >= 1:
                    cv.put(ex, ey, EYE, z=4.2); cv.put(ex + rx_, ey + ry_, EYE, z=4.2); cv.put(ex - tx, ey - ty, GLOW, z=4.2)
                elif eyes > 0: cv.put(ex, ey, RAMP['stem'][0], z=4.2); cv.put(ex + rx_, ey + ry_, RAMP['stem'][0], z=4.2)
    # the soil mound: behind the body at its base, and a front lip over it
    if mound > 0:
        mw = 7.5 * mound
        for y in range(WGY - 5, WGY):
            for x in range(int(WBX - mw - 2), int(WBX + mw + 3)):
                u = (x + 0.5 - WBX) / mw; v = (y + 0.5 - WGY) / (3.4 * mound)
                if u * u + v * v > 1: continue
                hole = abs(x + 0.5 - WBX) < 3.2 and y < WGY - 1 and length > 0.5
                nz = math.sqrt(max(0, 1 - u * u - v * v))
                lv = level(u, v, nz, 0.1)
                if (x * 7 + y * 13) % 11 == 0: lv = max(0, lv - 1)     # grit
                zz = 0.5 if hole else 5
                cv.put(x, y, RAMP['soil'][lv], zz)
        for k in range(specks):                                         # the tell: glints in the soil
            sx = WBX + (-3, 2, 5)[k % 3]; sy = WGY - (2, 3, 1)[k % 3]
            cv.put(sx, sy, GLOW if k % 2 else GLOW2, 6)
    if dirt:                                                            # flung clods: (x, y, size)
        for x, y, s in dirt:
            cv.put(x, y, RAMP['soil'][2], 7)
            if s > 1: cv.put(x + 1, y, RAMP['soil'][1], 7); cv.put(x, y + 1, RAMP['soil'][1], 7)
    for (x, y) in list(cv.px):                                          # nothing shows below the ground line
        if y >= WGY: del cv.px[(x, y)]
    im = cleanup(cv.image())
    return white(im) if flash else im

def build_burrowcap():
    a = {}
    # lurking: a low mound, now and then a glint (the only warning)
    a['lurk'] = [burrowcap(length=0, mound=0.75, specks=s) for s in (0, 0, 1, 0, 0, 2)]
    # erupts: clods fly, body shoots up
    o = WBX - 15
    clods = [[], [(10, 26, 2), (19, 27, 2), (14, 25, 1)], [(7, 20, 2), (22, 21, 2), (13, 17, 1), (17, 15, 1)],
             [(5, 17, 1), (25, 18, 1), (12, 11, 1), (19, 10, 1)], [(4, 19, 1), (27, 20, 1), (11, 9, 1)], [(3, 24, 1), (28, 25, 1)]]
    clods = [[(x + o, y, sz) for x, y, sz in c] for c in clods]
    lens = [2, 7, 14, 19, 21, 20]
    a['emerge'] = [burrowcap(length=l, sway=0.1 * i, mound=0.75 + 0.05 * i, dirt=c, mouth=0.5 if i in (2, 3) else 0)
                   for i, (l, c) in enumerate(zip(lens, clods))]
    a['idle'] = [burrowcap(length=20, sway=0.28 * math.sin(i / 8 * math.tau), bend=0.12 * math.sin(i / 8 * math.tau + 1)) for i in range(8)]
    # strike: rears back, then whips its head across to the right and snaps
    st = [(20, 0, -0.45, 0), (21, -0.2, -0.6, 0.3), (22, -0.3, -0.7, 0.6), (27, 1.75, 0.0, 1.0), (31, 2.15, 0.1, 1.0),
          (29, 1.9, 0.05, 0.6), (24, 0.9, 0, 0.2), (21, 0.25, 0, 0)]
    a['strike'] = [burrowcap(length=l, bend=b, coil=c, mouth=m) for l, b, c, m in st]
    a['burrow'] = [burrowcap(length=l, sway=0.1, mound=0.8) for l in (18, 13, 8, 4, 1)] + [burrowcap(length=0, mound=0.75)]
    a['hit'] = [burrowcap(length=19, bend=-0.45, eyes=0.5), burrowcap(length=20, bend=-0.2, eyes=0.5)]
    a['die'] = [burrowcap(length=20 - i * 0.5, bend=0.3 + i * 0.25, flat=min(1, i * 0.22), eyes=0.5, mound=0.8) for i in range(6)]
    return a

def tube(cv, pts, r0, r1, mat, z=0, bias=0.0, folds=0.0, below=None):
    """a lit tube along a polyline, radius r0 -> r1; folds > 0 darkens rings every `folds` px"""
    n = len(pts)
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    for y in range(int(min(ys) - r0 - 2), int(max(ys) + r0 + 2)):
        if below is not None and y >= below: continue
        for x in range(int(min(xs) - r0 - 2), int(max(xs) + r0 + 2)):
            px_, py_ = x + 0.5, y + 0.5
            best, bi = 1e9, 0
            for i in range(n):
                d = (px_ - pts[i][0]) ** 2 + (py_ - pts[i][1]) ** 2
                if d < best: best, bi = d, i
            r = r0 + (r1 - r0) * bi / max(1, n - 1); d = math.sqrt(best)
            if d > r: continue
            ox, oy = (px_ - pts[bi][0]) / r, (py_ - pts[bi][1]) / r
            lv = level(ox, oy, math.sqrt(max(0, 1 - ox * ox - oy * oy)), bias)
            if folds and (bi * 0.5) % folds < 0.7 and lv > 0: lv -= 1
            cv.put(x, y, RAMP[mat][lv], z + bi * 0.0001)

def curve(x0, y0, ang, length, bend, step=0.6):
    pts = [(x0, y0)]
    n = max(2, int(length / step))
    for i in range(n):
        f = i / n; a = ang + bend * f
        x, y = pts[-1]; pts.append((x + math.cos(a) * step, y + math.sin(a) * step))
    return pts

# =============================================================== the Elder (boss)
EW, EH, ECX, EGY = 96, 80, 48, 76          # frame size, centre, ground line

# eyes in the dark under the cap: (x offset, y offset, size)
ELDER_EYES = ((-1, 0, 3), (-8, -2, 2), (6, -3, 2), (-13, 1, 1), (12, 0, 1), (-5, 4, 1), (4, 4, 2), (-10, 6, 1), (9, 6, 1), (15, 4, 1), (-16, 4, 1))

def elder(t=0.0, rise=1.0, lift=0.0, squash=0.0, lean=0.0, maw=0.0, gills=0.0, blink=-1, eyes=1.0, flash=False,
          tend=1.0, slam=0.0, sink=0.0):
    """t: idle phase. lift raises the cap (roar), squash flattens it (slam), lean tips it toward +x (engulf),
    maw opens the mouth (the veil parts), gills makes the gills glow, blink shuts one eye, sink lowers it into the soil."""
    cv = Canvas(EW, EH)
    dy = (1 - rise) * 62 + sink
    br = math.sin(t * math.tau) * 0.9                                     # breathing
    capx = ECX + lean * 13
    cy = EGY - 38 + dy - br * 0.6 - lift * 8 + squash * 7 + slam * 4
    # the body: a dark mass behind the veil
    blob(cv, ECX + lean * 5, cy + 20 + slam * 2, 17 + squash * 3, 19 - squash * 3, 'dstem', z=1, bias=0.05)
    # roots splayed over the ground, the outer ones lift and slam
    for i, (ox, ang, ln, bd, ph) in enumerate(((-15, 2.75, 22, 0.35, 0.0), (-10, 2.45, 16, 0.25, 1.1), (11, 0.7, 16, -0.25, 2.0),
                                               (16, 0.38, 22, -0.35, 0.6))):
        up = (lift * 0.9 - slam * 0.3) * (1 if ox < 0 else -1)
        sw = math.sin(t * math.tau + ph) * 0.12 * tend
        pts = curve(ECX + ox + lean * 4, EGY - 5 + dy * 0.5, ang + up + sw, ln + slam * 5 + lean * (6 if ox > 0 else 0), bd)
        tube(cv, pts, 3.0, 1.0, 'dstem', z=2, bias=0.15, folds=2.6, below=EGY)
    # under the cap: a deep dark where its eyes live
    blob(cv, capx * 0.6 + ECX * 0.4, cy + 6, 22 + squash * 4, 9 + lift * 3, 'gill', z=3, bias=-0.9)
    # the veil: strands hanging from the cap to the ground, parting when the maw opens
    for k in range(17):
        f = k / 16 - 0.5
        ox = f * (44 + squash * 8)
        part = maw * 7 * (1 if f > 0 else -1) * max(0, 1 - abs(f) * 2.2)
        top_x, top_y = capx + ox, cy + 4 + abs(f) * 3
        bot_y = min(EGY - 1, top_y + 14 + (k * 7 % 5) * 2 + (1 - abs(f) * 2) * 14 + lift * 4)
        pts = []
        for q in range(7):
            g = q / 6
            sw = math.sin(t * math.tau + k * 0.9 + g * 2.0) * 1.2 * g * tend
            pts.append((top_x + part * math.sin(g * math.pi) + sw + (ECX - capx) * 0.3 * g, top_y + (bot_y - top_y) * g))
        glow_tip = k % 4 == 1
        line(cv, pts, lambda q, gt=glow_tip: (GLOW if gt and q > 0.85 else RAMP['dstem'][2] if q < 0.3 else RAMP['dstem'][1 + (k % 2)]), z=4)
    # the maw: opens in the gap of the veil
    if maw > 0:
        mh, mw = 4 + maw * 12, 3 + maw * 5
        mx, my = capx * 0.6 + ECX * 0.4, cy + 17 + lift * 2
        for y in range(int(my - mh / 2), int(my + mh / 2) + 1):
            for x in range(int(mx - mw), int(mx + mw) + 1):
                u, v = (x + 0.5 - mx) / mw, (y + 0.5 - my) / (mh / 2)
                if u * u + v * v <= 1:
                    r2 = u * u + v * v
                    ring = maw > 0.5 and 0.12 < r2 < 0.3
                    cv.put(x, y, (GLOW2 if (x + y) % 2 else GLOW) if ring else hx('0a0910') if r2 < 0.12 else MOUTH, z=5)
        for k in range(int(mh)):                                          # teeth down both sides
            if k % 2: continue
            yy = my - mh / 2 + k + 1
            w = mw * math.sqrt(max(0, 1 - ((yy - my) / (mh / 2)) ** 2))
            cv.put(mx - w + 0.5, yy, TOOTH, z=5.1); cv.put(mx + w - 0.5, yy, TOOTH, z=5.1)
    # eyes: an uneven cluster, big and small
    if eyes > 0 and not flash:
        ex0, ey0 = capx * 0.6 + ECX * 0.4, cy + 6
        for i, (ox, oy, sz) in enumerate(ELDER_EYES):
            x, y = ex0 + ox * (1 + lift * 0.12 + squash * 0.15), ey0 + oy * (1 + lift * 0.3)
            if i == blink or eyes < 1:
                cv.put(x, y + sz - 1, RAMP['gill'][3], z=6); cv.put(x + sz - 1, y + sz - 1, RAMP['gill'][3], z=6); continue
            for ddx in range(sz):
                for ddy in range(sz):
                    cv.put(x + ddx, y + ddy, EYE, z=6)
            if sz == 3: cv.put(x + 1, y, MOUTH, z=6.1); cv.put(x + 1, y + 1, MOUTH, z=6.1)       # slit pupil
            cv.put(x + sz, y + sz - 1, GLOW, z=6); cv.put(x - 1, y, GLOW, z=6)
    # the great cap: torn rim, sparse glowing spots
    spots = ((-0.6, -0.4), (-0.28, -0.72), (0.12, -0.86), (0.42, -0.6), (0.7, -0.3), (-0.12, -0.38), (0.24, -0.2), (-0.8, -0.12))
    cap(cv, capx, cy, 31 + squash * 6 - lift * 2, 17 - squash * 6 + lift * 2, z=7, rot=lean * 0.3 - 0.06,
        brim=2.6 + lift, glowspots=True, spot_list=spots, spot_r=1, gill_glow=gills, mat='dcap', ragged=0.18)
    for (x, y) in list(cv.px):
        if y >= EGY: del cv.px[(x, y)]
    if rise < 1 or sink > 0:                                               # soil heaped around it as it comes up
        amt = (1 - abs(rise - 0.5) * 2) if rise < 1 else min(1, sink / 20)
        for x in range(ECX - 34, ECX + 35):
            h = int((1 - abs(x - ECX) / 35) * 5 * amt + 1)
            for k in range(h):
                lv = 2 if k == h - 1 else 1
                if (x * 5 + k * 3) % 7 == 0: lv -= 1
                cv.put(x, EGY - 1 - k, RAMP['soil'][max(0, lv)], z=9)
    im = cleanup(cv.image())
    return white(im) if flash else im

def build_elder():
    a = {}
    a['rise'] = [elder(t=i / 8, rise=r, eyes=1 if r > 0.6 else 0.5) for i, r in enumerate((0.12, 0.25, 0.4, 0.55, 0.7, 0.82, 0.93, 1.0))]
    a['idle'] = [elder(t=i / 10, blink=(4 if i in (3, 4) else 1 if i == 8 else -1)) for i in range(10)]
    lifts = (0.2, 0.5, 0.85, 1.0, 1.0, 1.0, 0.8, 0.4)
    a['roar'] = [elder(t=i / 8, lift=l, maw=min(1, l * 1.1), gills=l, tend=1.8) for i, l in enumerate(lifts)]
    a['volley'] = [elder(t=i / 6, squash=s, gills=g, maw=m) for i, (s, g, m) in
                   enumerate(((0.3, 0.3, 0), (0.6, 0.6, 0.2), (-0.4, 1.0, 0.7), (-0.5, 1.0, 0.8), (-0.2, 0.6, 0.4), (0.0, 0.2, 0)))]
    a['slam'] = [elder(t=i / 8, lift=l, squash=sq, slam=sl, maw=m) for i, (l, sq, sl, m) in
                 enumerate(((0.4, 0, 0, 0), (0.9, -0.2, 0, 0.3), (1.0, -0.3, 0, 0.5), (0.0, 0.9, 1.0, 0.8), (0.0, 0.7, 0.8, 0.6),
                            (0.1, 0.4, 0.4, 0.3), (0.2, 0.2, 0.1, 0), (0.0, 0.0, 0, 0)))]
    a['engulf'] = [elder(t=i / 6, lean=le, lift=l, maw=m, gills=0.5) for i, (le, l, m) in
                   enumerate(((0.2, 0.3, 0.3), (0.5, 0.8, 0.8), (1.0, 1.0, 1.0), (1.4, 0.3, 1.0), (1.5, -0.2, 0.6), (1.4, -0.3, 0.2)))]
    a['hit'] = [elder(t=0.2, squash=0.25, blink=1, eyes=1), elder(t=0.3, squash=0.1)]
    a['sleep'] = [elder(t=i / 12, eyes=0.5, tend=0.35, squash=0.12 + 0.06 * math.sin(i / 12 * math.tau)) for i in range(12)]   # in the garden, at peace
    a['sink'] = [elder(t=i / 6, sink=s, eyes=1 if s < 20 else 0.5) for i, s in enumerate((0, 6, 14, 24, 36, 50))]
    return a

# =============================================================== Bloater (swelling puffball)
BW, BH, BCX, BGY = 34, 34, 17, 32          # frame size, centre, ground line

def bloater(t=0.0, swell=0.0, step=0.0, eyes=1.0, flash=False, burst=0.0, pores=0.0):
    """swell 0..1 inflates it (pores glow brighter). step is the waddle. burst > 0 is it popping."""
    use_glow('amber')
    cv = Canvas(BW, BH)
    if burst > 0.55:                                          # popped: a ragged husk and spores flying
        k = (burst - 0.55) / 0.45
        for i in range(14):
            a = i / 14 * math.tau + 0.3
            r = 6 + k * 11
            x, y = BCX + math.cos(a) * r, BGY - 10 + math.sin(a) * r * 0.8
            cv.put(x, y, GLOW2 if i % 3 else GLOW, z=5); cv.put(x + 1, y, GLOW, z=5)
        blob(cv, BCX, BGY - 3, 7 - k * 3, 3 - k, 'bpuff', z=1)
        im = cleanup(cv.image()); use_glow('blue'); return im
    r = 9.5 + swell * 3.2 + burst * 4
    bob = abs(math.sin(step * math.pi)) * 1.2
    cy = BGY - r - 2 + bob * 0.5 - burst
    # stubby feet
    for fx_, ph in ((-4, 0.0), (4, 0.5)):
        lift = max(0, math.sin((step + ph) * math.tau)) * 1.5
        blob(cv, BCX + fx_, BGY - 1.5 - lift, 2.6, 1.8, 'bcap', z=0)
    # the swollen body
    blob(cv, BCX, cy, r, r * (0.92 - swell * 0.04), 'bpuff', z=1, bias=0.05)
    # a little crown cap on top
    cap(cv, BCX - 0.5, cy - r * 0.78, 5.5 + swell, 3.4, z=3, mat='bcap', brim=1.2, spot_list=((-0.4, -0.5), (0.35, -0.6)))
    # pores that glow brighter as it swells
    glow_amt = min(1, 0.3 + swell * 0.7 + pores)
    for px_, py_ in ((-0.55, -0.15), (0.45, -0.35), (-0.15, 0.35), (0.6, 0.3), (-0.65, 0.4), (0.1, -0.55), (0.25, 0.1)):
        x, y = BCX + px_ * r, cy + py_ * r
        cv.put(x, y, GLOW2 if glow_amt > 0.6 else GLOW, z=2); cv.put(x, y + 1, SPOT_DK, z=2)
        if glow_amt > 0.55: cv.put(x + 1, y, GLOW, z=2)
    # eyes and a worried little mouth
    if not flash and eyes > 0:
        for ex in (-4, 2):
            x, y = BCX + ex, cy - 1
            if eyes >= 1: cv.put(x, y, EYE, z=4); cv.put(x + 1, y, EYE, z=4); cv.put(x, y + 1, GLOW, z=4); cv.put(x + 1, y + 1, GLOW2, z=4)
            else: cv.put(x, y + 1, RAMP['bpuff'][0], z=4); cv.put(x + 1, y + 1, RAMP['bpuff'][0], z=4)
        cv.put(BCX, cy + 3, MOUTH, z=4)
        if swell > 0.5: cv.put(BCX - 1, cy + 3, MOUTH, z=4)
    im = cleanup(cv.image()); use_glow('blue')
    return white(im) if flash else im

def build_bloater():
    a = {}
    a['walk'] = [bloater(t=i / 6, step=i / 6) for i in range(6)]
    a['swell'] = [bloater(t=i / 6, swell=s, step=0.1 * i) for i, s in enumerate((0.15, 0.35, 0.55, 0.75, 0.9, 1.0))]
    a['hit'] = [bloater(swell=0.3, eyes=0.5, pores=0.6), bloater(swell=0.1, eyes=0.5)]
    a['die'] = [bloater(burst=b, eyes=0.5) for b in (0.15, 0.35, 0.5, 0.65, 0.82, 1.0)]
    return a

# =============================================================== Mite (tiny spore bug, comes in packs)
MW, MH, MCX, MGY = 14, 12, 7, 11

def mite(t=0.0, crouch=0.0, air=0.0, eyes=1.0, flash=False, pop=0.0):
    use_glow('violet')
    cv = Canvas(MW, MH)
    if pop > 0:
        for i in range(8):
            a = i / 8 * math.tau
            cv.put(MCX + math.cos(a) * (2 + pop * 5), MGY - 4 + math.sin(a) * (2 + pop * 4), GLOW2 if i % 2 else GLOW, z=5)
        im = cleanup(cv.image()); use_glow('blue'); return im
    cy = MGY - 4.2 + crouch * 1.2 - air * 2
    # four little legs, splayed when crouched, tucked in the air
    for lx, ph in ((-3.5, 0), (-1.5, 0.5), (1.5, 0.25), (3.5, 0.75)):
        sp = 1 + crouch * 0.8 - air * 0.6
        wig = math.sin((t + ph) * math.tau) * 0.6
        line(cv, [(MCX + lx * 0.5, cy + 1), (MCX + lx * sp + wig, MGY - air * 2)], lambda q: RAMP['mleg'][2] if q < 0.5 else RAMP['mleg'][1], z=0)
    blob(cv, MCX, cy, 3.6 + crouch * 0.4, 2.8 - crouch * 0.3, 'mite', z=1)
    cap(cv, MCX, cy - 1.8, 3.2, 2.2, z=2, mat='mite', brim=0.8, spot_list=((-0.3, -0.6),))
    if not flash and eyes > 0:
        cv.put(MCX - 1, cy, EYE, z=3); cv.put(MCX + 1, cy, EYE, z=3)
    im = cleanup(cv.image()); use_glow('blue')
    return white(im) if flash else im

def build_mite():
    a = {}
    a['idle'] = [mite(t=i / 4, crouch=0.15 * (i % 2)) for i in range(4)]
    a['hop'] = [mite(t=i / 4, crouch=c, air=ai) for i, (c, ai) in enumerate(((0.9, 0), (0.2, 0.6), (0, 1.0), (0.4, 0.3)))]
    a['die'] = [mite(pop=p) for p in (0.2, 0.45, 0.7, 1.0)]
    return a

# =============================================================== Stalk Lancer (tall sniper on high ledges)
LW, LH, LCX, LGY = 26, 48, 13, 46

def lancer(t=0.0, charge=0.0, recoil=0.0, lean=0.0, eyes=1.0, flash=False, wilt=0.0):
    """charge 0..1 makes the gills glow up; recoil kicks the cap back after a shot; wilt topples it (dying)."""
    use_glow('jade')
    cv = Canvas(LW, LH)
    sway = math.sin(t * math.tau) * 0.8
    height = 30 - charge * 2.5 + recoil * 2 - wilt * 14
    top_x = LCX + sway + lean * 3 - recoil * 2 + wilt * 9
    pts = []
    for i in range(24):
        f = i / 23
        pts.append((LCX + (top_x - LCX) * f ** 1.6, LGY - 1 - height * f))
    tube(cv, pts, 2.6, 1.8, 'lstem', z=1, folds=5)
    # a little root flare at the base
    blob(cv, LCX, LGY - 1.5, 4.5, 1.8, 'lstem', z=0)
    cx, cy = pts[-1]
    rot = (lean * 0.25 - recoil * 0.3 + wilt * 0.9 + sway * 0.04)
    cap(cv, cx, cy, 7.5 - charge * 0.8, 6.2 + charge * 0.6, z=3, rot=rot, mat='lcap', glowspots=True,
        gill_glow=charge, brim=1.8, spot_list=((-0.5, -0.45), (0.1, -0.78), (0.55, -0.4)))
    if not flash and eyes > 0:
        ex, ey = cx, cy + 2.4
        if eyes >= 1:
            cv.put(ex - 1.5, ey, EYE, z=4); cv.put(ex + 1.5, ey, EYE, z=4)
            if charge > 0.6: cv.put(ex - 1.5, ey + 1, GLOW2, z=4); cv.put(ex + 1.5, ey + 1, GLOW2, z=4)
        else: cv.put(ex - 1.5, ey + 1, RAMP['lstem'][0], z=4); cv.put(ex + 1.5, ey + 1, RAMP['lstem'][0], z=4)
    im = cleanup(cv.image()); use_glow('blue')
    return white(im) if flash else im

def build_lancer():
    a = {}
    a['idle'] = [lancer(t=i / 8) for i in range(8)]
    a['charge'] = [lancer(t=0.1 * i, charge=c) for i, c in enumerate((0.15, 0.3, 0.45, 0.6, 0.8, 1.0))]
    a['fire'] = [lancer(t=0.6, recoil=r, charge=max(0, 1 - r * 1.4)) for r in (1.0, 0.7, 0.4, 0.15)]
    a['hit'] = [lancer(t=0.2, recoil=0.6, eyes=0.5), lancer(t=0.3, recoil=0.3, eyes=0.5)]
    a['die'] = [lancer(t=0.2, wilt=w, eyes=0.5) for w in (0.15, 0.3, 0.5, 0.7, 0.85, 1.0)]
    return a

def main():
    for name, anims in (('driftcap', build_driftcap()), ('burrowcap', build_burrowcap()), ('elder', build_elder()),
                        ('bloater', build_bloater()), ('mite', build_mite()), ('lancer', build_lancer())):
        os.makedirs(os.path.join(OUT, name), exist_ok=True)
        for k, frames in anims.items():
            strip(frames).save(os.path.join(OUT, name, k + '.png'))
        print(name, {k: len(v) for k, v in anims.items()})

if __name__ == '__main__':
    main()
