"""Builds every sound effect from scratch: oscillators, filtered noise and bubbles.
Writes assets/sfx/<name>.mp3 (and a .wav copy in /tmp/sfx for previewing).
Run: python3 tools/make_sfx.py"""
import os, subprocess, numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
OUT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'sfx')
WAV = '/tmp/sfx'
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- building blocks
def T(d): return np.arange(int(d * SR)) / SR
def pad(x, n): return np.pad(x, (0, max(0, n - len(x))))
def mix(*parts):
    n = max(len(p) for p in parts); return sum(pad(p, n) for p in parts)
def at(x, sec, total=None):
    y = np.concatenate([np.zeros(int(sec * SR)), x]); return pad(y, int(total * SR)) if total else y
def env(d, a=0.005, curve=6.0, hold=0.0):
    t = T(d); e = np.minimum(1, t / max(a, 1e-4))
    rel = np.clip((t - a - hold) / max(d - a - hold, 1e-4), 0, 1)
    return e * np.exp(-curve * rel) * (1 - rel) ** 0.5
def osc(f0, f1=None, d=0.2, kind='sine', curve='exp'):
    """oscillator gliding f0 -> f1 (exp or linear)"""
    t = T(d); f1 = f0 if f1 is None else f1
    f = f0 * (f1 / f0) ** (t / d) if curve == 'exp' else f0 + (f1 - f0) * t / d
    ph = 2 * np.pi * np.cumsum(f) / SR
    if kind == 'sine': return np.sin(ph)
    if kind == 'tri': return 2 / np.pi * np.arcsin(np.sin(ph))
    if kind == 'saw': return 2 * ((ph / (2 * np.pi)) % 1) - 1
    if kind == 'sq': return np.sign(np.sin(ph))
def noise(d): return rng.uniform(-1, 1, int(d * SR))
def filt(x, kind, f, order=2):
    f = np.atleast_1d(f); f = np.clip(f, 20, SR / 2 - 100)
    return sosfilt(butter(order, f if len(f) > 1 else f[0], btype=kind, fs=SR, output='sos'), x)
def sweep(x, kind, f0, f1, q=0.9, chunks=64):
    """time-varying state-variable filter, run in chunks (keeps state between them)"""
    n = len(x); y = np.zeros(n); low = band = 0.0
    fs = f0 * (f1 / f0) ** (np.arange(n) / max(n - 1, 1))
    for i in range(n):
        F = 2 * np.sin(np.pi * min(fs[i], SR / 6) / SR)
        low += F * band; high = x[i] - low - band / q; band += F * high
        y[i] = low if kind == 'low' else band if kind == 'band' else high
    return y
def bubble(f0=600, d=0.08, rise=2.2, a=0.002):
    """a water bubble: a sine whose pitch rises as it decays"""
    t = T(d); f = f0 * (1 + rise * t / d)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (d * 0.28)) * np.minimum(1, t / a)
def bubbles(n, d, f=(300, 900), size=(0.03, 0.09), gain=0.5):
    out = np.zeros(int(d * SR) + int(0.2 * SR))
    for _ in range(n):
        b = bubble(rng.uniform(*f), rng.uniform(*size)) * gain * rng.uniform(0.4, 1)
        s = int(rng.uniform(0, d) * SR); out[s:s + len(b)] += b
    return out
def drive(x, k=2.0): return np.tanh(x * k) / np.tanh(k)
def room(x, wet=0.18, size=0.25):
    ir = noise(size) * np.exp(-T(size) / (size * 0.2)); ir = filt(ir, 'low', 3500)
    y = np.convolve(x, ir)[:len(x) + len(ir) // 2]; y = y / (np.max(np.abs(y)) + 1e-9)
    return pad(x, len(y)) * (1 - wet) + y * wet * np.max(np.abs(x))
def fade(x, ms=6):
    n = min(len(x), int(ms / 1000 * SR)); x = x.copy(); x[-n:] *= np.linspace(1, 0, n); return x
def norm(x, peak=0.89): return x / (np.max(np.abs(x)) + 1e-9) * peak

# ---------------------------------------------------------------- the sounds
S = {}
def snd(name, peak=0.89):
    def deco(fn): S[name] = (fn, peak); return fn
    return deco

# --- the Elder's roar: built from a throat, not a synth. A jittery glottal buzz with period-doubling
#     (that's the growl), pushed through moving vowel formants, layered with breath, a screech
#     an octave and a bit above, and a sub drop, then drowned in a long dark cave.
def walk(d, rate=8.0, depth=0.12, seed=None):
    """a smooth random wander around 1.0, for wobbly pitch and loudness"""
    r = np.random.default_rng(seed); n = int(d * SR); k = max(4, int(d * rate))
    pts = r.normal(0, depth, k + 2)
    return np.exp(np.interp(np.arange(n) / SR, np.linspace(0, d, k + 2), pts))
def line(d, *pts):
    """piecewise path through (time, value) points"""
    ts, vs = zip(*pts); return np.interp(np.arange(int(d * SR)) / SR, ts, vs)
def throat(f0, sub=0.7, rough=0.5, seed=1):
    """glottal buzz at pitch f0 (array): sharp pulses, every other one weaker (period doubling),
    plus a fast chaotic flutter: the growl"""
    n = len(f0); r = np.random.default_rng(seed)
    jit = 1 + filt(r.normal(0, 0.06, n), 'low', 60) * 4
    ph = np.cumsum(f0 * jit) / SR
    frac = ph % 1; pulse = np.exp(-frac * 9) - 0.12          # a sharp glottal click each period
    alt = np.where((np.floor(ph) % 2) == 0, 1.0, 1 - sub)      # alternate periods: subharmonic growl
    flutter = 1 + rough * filt(r.normal(0, 1, n), 'band', [18, 55]) * 3
    return pulse * alt * np.clip(flutter, 0, 3)
def formant(x, f, q):
    """resonant band-pass that can move: f is a frequency path (array)"""
    y = np.zeros(len(x)); low = band = 0.0
    F = 2 * np.sin(np.pi * np.minimum(f, SR / 6) / SR)
    for i in range(len(x)):
        low += F[i] * band; high = x[i] - low - band / q; band += F[i] * high; y[i] = band
    return y
def vowel(x, d, path):
    """path: list of (time, F1, F2, F3) — the mouth shape over time"""
    f1 = line(d, *[(t, a) for t, a, b, c in path]); f2 = line(d, *[(t, b) for t, a, b, c in path]); f3 = line(d, *[(t, c) for t, a, b, c in path])
    return formant(x, f1, 5) * 1.0 + formant(x, f2, 7) * 0.7 + formant(x, f3, 9) * 0.45
def cave(x, sec=3.0, wet=0.45, dark=1800, pre=0.03):
    ir = noise(sec) * np.exp(-T(sec) / (sec * 0.22)); ir = filt(ir, 'low', dark)
    ir = np.concatenate([np.zeros(int(pre * SR)), ir])
    y = np.convolve(x, ir); y = y / (np.max(np.abs(y)) + 1e-9) * np.max(np.abs(x))
    return pad(x, len(y)) * (1 - wet) + y * wet
def swellin(d, dark=900):
    """a reversed-reverb inhale: the sound of something drawing breath before it screams"""
    x = filt(noise(d), 'low', dark) * (T(d) / d) ** 2.5
    return x + formant(noise(d), line(d, (0, 300), (d, 900)), 3) * (T(d) / d) ** 3 * 0.5

def elder_voice(d, f0path, mouth, seed=1, scream=0.45, breath=0.5, sub=0.75):
    n = int(d * SR); f0 = line(d, *f0path) * walk(d, 6, 0.07, seed)
    body = vowel(throat(f0, sub, 0.6, seed), d, mouth)
    low = filt(throat(f0 * 0.5, 0.8, 0.7, seed + 1), 'low', 400) * 1.2           # an octave below: the chest
    air = vowel(noise(d) * walk(d, 20, 0.3, seed + 2), d, mouth) * breath           # rasp and breath through the same mouth
    # the screech: inharmonic, high, ring-modulated — this is the part that makes it wrong
    sc = throat(f0 * 4.23, 0.3, 0.9, seed + 3) * np.sin(2 * np.pi * np.cumsum(f0 * 2.71) / SR)
    sc = formant(sc, line(d, (0, 2400), (d * 0.4, 3300), (d, 2000)), 6) * scream
    return drive(body + low + air + sc, 2.6)

@snd('roar', 0.95)
def roar():   # the biggest sound in the game
    pre, d = 0.7, 3.2
    inhale = swellin(pre) * 0.5
    shape = line(d, (0, 0), (0.06, 1), (1.4, 0.9), (2.3, 1), (d - 0.6, 0.6), (d, 0))
    v = elder_voice(d, [(0, 62), (0.3, 88), (1.5, 96), (2.4, 74), (d, 46)],
                    [(0, 380, 760, 2400), (0.25, 720, 1150, 2600), (1.6, 820, 1250, 2700), (2.5, 560, 900, 2400), (d, 320, 700, 2200)],
                    seed=3, scream=0.55) * shape
    hit = mix(drive(osc(58, 24, 1.2) * env(1.2, 0.003, 2.5), 3) * 0.9, filt(noise(0.12), 'band', [150, 2500]) * env(0.12, 0.001, 4) * 0.7)
    sub = osc(31, 26, d) * shape * 0.55
    x = mix(inhale, at(mix(v, hit, sub), pre))
    return cave(x, 3.5, 0.42, 1500)

# ---------------------------------------------------------------- more building blocks
def pluck(f, d=0.6, bright=0.5, seed=0):
    """Karplus-Strong: a plucked string or rubber band"""
    r = np.random.default_rng(seed); N = max(2, int(SR / f)); n = int(d * SR)
    buf = r.uniform(-1, 1, N); buf = filt(buf, 'low', 800 + bright * 6000) if N > 20 else buf
    out = np.zeros(n); b = list(buf); k = 0.5 + bright * 0.48
    for i in range(n):
        x0 = b[i % N]; x1 = b[(i + 1) % N]; v = (x0 * k + x1 * (1 - k)) * 0.996; b[i % N] = v; out[i] = x0
    return out * np.minimum(1, T(d) / 0.001)
def creak(d, rate0=20, rate1=60, f=400, q=6, seed=0):
    """a slow rasp of clicks, like stretching wood or leather"""
    n = int(d * SR); r = np.random.default_rng(seed)
    ph = np.cumsum(line(d, (0, rate0), (d, rate1))) / SR
    clicks = (np.diff(np.floor(ph), prepend=0) > 0).astype(float) * r.uniform(0.4, 1, n)
    return formant(clicks, np.full(n, f), q) * 3
def wood(f, d=0.5, decay=8.0):
    """a struck piece of wood or a hollow cap: a few inharmonic modes, the high ones dying first"""
    t = T(d); out = np.zeros(len(t))
    for k, (r, g) in enumerate([(1, 1), (2.76, 0.5), (5.4, 0.25), (8.93, 0.12)]):
        out += np.sin(2 * np.pi * f * r * t) * g * np.exp(-t * decay * (1 + k * 1.2))
    return out * np.minimum(1, t / 0.0008)
def bell(f, d=1.5, decay=2.5):
    """glassy bell: inharmonic partials with a slow shimmer"""
    t = T(d); out = np.zeros(len(t))
    for k, (r, g) in enumerate([(1, 1), (2.0, 0.6), (2.99, 0.35), (4.17, 0.25), (5.43, 0.15)]):
        out += np.sin(2 * np.pi * f * r * t + 0.4 * np.sin(2 * np.pi * 3.1 * t)) * g * np.exp(-t * decay * (1 + k * 0.6))
    return out * np.minimum(1, t / 0.002)
def fizz(d, density=900, lo=1500, hi=7000, seed=0):
    """carbonation: lots of tiny random pops"""
    r = np.random.default_rng(seed); n = int(d * SR)
    x = (r.uniform(0, 1, n) < density / SR) * r.uniform(-1, 1, n)
    return filt(x, 'band', [lo, hi]) * 4
def drip(f, d=0.12):
    """a single drop: short, falling, then a tiny rising plip"""
    return mix(osc(f, f * 0.6, d * 0.4) * env(d * 0.4, 0.001, 6) * 0.5, at(bubble(f * 1.3, d * 0.6, 1.8) * 0.6, d * 0.15))
def thump(f=60, d=0.4, k=3.0):
    """a heavy body hitting something soft"""
    return drive(osc(f * 1.6, f * 0.6, d) * env(d, 0.002, 4), k)
def grit(d, n=20, lo=400, hi=4000, seed=0, spread=None):
    """scattered crumbs of rock or bone"""
    r = np.random.default_rng(seed); out = np.zeros(int((spread or d) * SR) + int(0.1 * SR))
    for _ in range(n):
        L = r.uniform(0.01, 0.05); g = filt(noise(L), 'band', [r.uniform(lo, lo * 2), r.uniform(hi * 0.5, hi)]) * env(L, 0.0005, 5) * r.uniform(0.2, 1)
        s = int(r.uniform(0, spread or d) * SR); out[s:s + len(g)] += g
    return out

# ================================================================ the spore: light, soft, wet
for i in range(3):
    def mk(i=i):
        def land():   # a soft cap landing on moss: a hollow pat and a little squish
            f = [150, 132, 168][i]
            return room(mix(wood(f, 0.25, 14) * 0.7, filt(noise(0.06), 'low', 900) * env(0.06, 0.001, 5) * 0.8,
                            bubbles(2 + i, 0.05, (700, 1300), (0.02, 0.04), 0.3)), 0.1)
        return land
    snd('land_%d' % (i + 1))(mk())

@snd('hop')
def hop():   # a springy little "pip"
    return room(mix(pluck(440, 0.18, 0.5, 4) * env(0.18, 0.001, 6) * 0.6, filt(noise(0.03), 'low', 1200) * env(0.03, 0.001, 5) * 0.6, bubble(700, 0.05, 2.5) * 0.4), 0.1)

@snd('tick', 0.45)
def tick():   # aim notch: a tiny wooden click
    return wood(1800, 0.03, 60)

@snd('fling', 0.95)
def fling():   # a big cartoon cork: pop, bloop up, puff
    def cork(f0, d, rise, g=1.0):
        t = T(d); f = f0 * (1 + rise * (t / d) ** 0.7)
        ph = 2 * np.pi * np.cumsum(f) / SR
        return (np.sin(ph) + 0.25 * np.sin(2 * ph)) * np.exp(-t / (d * 0.35)) * np.minimum(1, t / 0.0015) * g
    click = filt(noise(0.006), 'high', 2500) * env(0.006, 0.0003, 3) * 0.5
    puff = filt(noise(0.16), 'band', [700, 3000]) * line(0.16, (0, 0), (0.008, 1), (0.16, 0)) ** 2 * 0.4
    return room(drive(mix(click, cork(330, 0.12, 2.6), at(cork(700, 0.06, 1.2, 0.3), 0.03), at(puff, 0.006)), 1.6), 0.14)

@snd('boing')
def boing():   # bouncing off a big cap: a deep hollow drum
    return room(mix(wood(88, 0.6, 5) * 0.9, wood(132, 0.4, 7) * 0.35, filt(noise(0.04), 'low', 600) * env(0.04) * 0.7), 0.22)

@snd('splash')
def splash():   # into the water
    d = 0.7
    hit = filt(noise(d), 'band', [500, 5000]) * line(d, (0, 0), (0.01, 1), (0.15, 0.4), (d, 0)) ** 2
    return room(mix(hit, thump(70, 0.2, 1.5) * 0.4, at(bubbles(18, 0.5, (300, 1300), (0.03, 0.1), 0.35), 0.06)), 0.2)

@snd('dna_loss')
def dna_loss():   # drops leaking out of you, each one a little lower
    out = mix(*[at(drip(f, 0.14) * (1 - k * 0.12), k * 0.09) for k, f in enumerate([1200, 980, 820, 680, 560])])
    return room(mix(out, filt(noise(0.5), 'band', [300, 900]) * line(0.5, (0, 0.3), (0.5, 0)) * 0.3), 0.2)

@snd('ouch')
def ouch():   # a rubbery squeak and a squish
    sq = pluck(980, 0.12, 0.9, 6) * env(0.12, 0.001, 6) * 0.6
    return room(mix(sq, filt(noise(0.08), 'low', 1500) * env(0.08, 0.001, 5) * 0.7, bubbles(4, 0.07, (400, 900), (0.02, 0.05), 0.4)), 0.12)

@snd('pop')
def pop():   # the spore bursts into dust
    d = 0.6
    puff = filt(noise(d), 'band', [400, 3000]) * line(d, (0, 0), (0.005, 1), (0.08, 0.35), (d, 0)) ** 2
    return room(mix(puff, wood(110, 0.2, 10) * 0.6, at(fizz(0.45, 500, 2000, 6000, 3) * line(0.45, (0, 0.5), (0.45, 0)), 0.03)), 0.25)

@snd('reborn')
def reborn():   # growing back: creaking stems, wet buds opening, then a bright little chord
    grow = creak(1.1, 14, 70, 700, 5, 3) * line(1.1, (0, 0), (0.8, 1), (1.1, 0)) * 0.5
    buds = at(bubbles(12, 0.8, (500, 1400), (0.02, 0.06), 0.35), 0.3)
    bloom = at(mix(*[at(pluck(f, 1.0, 0.6, k) * env(1.0, 0.001, 4) * 0.35, k * 0.06) for k, f in enumerate([392, 494, 587, 784])]), 0.95)
    return room(mix(grow, buds, bloom), 0.3, 0.6)

@snd('mutate')
def mutate():   # glass bells, slightly out of tune with each other: something changed
    out = mix(*[at(bell(f, 1.0, 3) * 0.3, k * 0.07) for k, f in enumerate([622, 740, 932, 1245])])
    return room(mix(out, fizz(0.5, 300, 3000, 8000, 5) * line(0.5, (0, 0.4), (0.5, 0)) * 0.4), 0.35, 0.6)

# ================================================================ toxin: acid, fizz, sizzle
@snd('blast')
def blast():   # a wet "thk" and a hiss of fizzing acid
    thk = mix(wood(160, 0.08, 25), filt(noise(0.03), 'band', [300, 2000]) * env(0.03, 0.0005, 4))
    hiss = fizz(0.35, 2500, 1500, 6000, 1) * line(0.35, (0, 1), (0.35, 0)) ** 1.5 * 0.7
    return room(mix(thk, hiss, bubbles(3, 0.1, (900, 1600), gain=0.2)), 0.12)

@snd('rival_hurt')
def rival_hurt():   # acid on fungus: a splat that keeps sizzling
    splat = filt(noise(0.06), 'low', 1200) * env(0.06, 0.0005, 5)
    return room(mix(splat, at(fizz(0.3, 1800, 2500, 7000, 2) * line(0.3, (0, 1), (0.3, 0)) * 0.6, 0.02)), 0.1)

@snd('rival_die')
def rival_die():   # a cap cracks open and its spores puff out
    crack = mix(wood(240, 0.15, 12), filt(noise(0.02), 'high', 2000) * env(0.02, 0.0005, 4) * 0.7)
    puff = at(filt(noise(0.35), 'band', [600, 2500]) * line(0.35, (0, 1), (0.35, 0)) ** 2 * 0.6, 0.02)
    return room(mix(crack, puff, at(fizz(0.3, 400, 3000, 8000, 4) * 0.4, 0.05)), 0.2)

@snd('stomp')
def stomp():   # landing on a rival: crunch under your weight
    return room(mix(grit(0.08, 10, 600, 5000, 2), wood(120, 0.15, 12) * 0.8, filt(noise(0.05), 'low', 500) * env(0.05) * 0.6), 0.12)

@snd('spit')
def spit():   # a rival spits a spore glob: "ptoo"
    return room(mix(filt(noise(0.04), 'band', [800, 3000]) * env(0.04, 0.0005, 5) * 0.6, bubble(260, 0.12, 2.2) * 0.8), 0.15)

# ================================================================ the new rivals
@snd('swell')
def swell():   # bloater filling up: skin creaking tight, gas gurgling inside
    d = 0.75; t = T(d)
    stretch = creak(d, 18, 90, 500, 4, 5) * (0.3 + t / d) * 0.7
    return room(mix(stretch, bubbles(16, d, (150, 420), (0.05, 0.14), 0.45), filt(noise(d), 'low', 300) * (t / d) ** 2 * 0.5), 0.15)

@snd('burst')
def burst():   # bloater bursts: a wet pop and a spray of goo
    d = 1.0
    pop_ = mix(thump(80, 0.3, 2.5), filt(noise(0.05), 'band', [300, 4000]) * env(0.05, 0.0005, 4))
    spray = filt(noise(0.6), 'band', [800, 5000]) * line(0.6, (0, 0), (0.01, 1), (0.6, 0)) ** 2 * 0.6
    splats = mix(*[at(filt(noise(0.05), 'low', 1500) * env(0.05, 0.001, 5) * rng.uniform(0.2, 0.6), rng.uniform(0.15, 0.8)) for _ in range(8)])
    return room(mix(pop_, spray, splats, at(bubbles(20, 0.6, (150, 800), (0.04, 0.12), 0.4), 0.04)), 0.25, 0.5)

@snd('mite_hop', 0.55)
def mite_hop():   # tiny legs ticking
    return mix(wood(3200, 0.02, 80), at(wood(3600, 0.02, 80) * 0.6, 0.012))

@snd('mite_die', 0.7)
def mite_die():   # a tiny crunch
    return room(mix(grit(0.04, 4, 2000, 8000, 3), wood(2400, 0.05, 40) * 0.5), 0.1)

@snd('lance_charge')
def lance_charge():   # a stalk drawn back, creaking under tension faster and faster, then two hard clicks
    d = 1.05; t = T(d)
    tension = creak(d, 10, 110, 900, 7, 7) * (0.3 + 0.7 * t / d) * 0.7
    lock = at(mix(wood(2600, 0.04, 40), at(wood(2600, 0.04, 40), 0.08)) * 0.8, d - 0.28)
    return room(mix(tension, lock), 0.15)

@snd('lance')
def lance():   # the shot: a whip-crack and the air ripping behind it
    crack = filt(noise(0.02), 'high', 2000) * env(0.02, 0.0005, 3)
    rip = filt(noise(0.3), 'band', [1200, 5000]) * line(0.3, (0, 1), (0.3, 0)) ** 2 * 0.6
    return room(mix(crack, rip, wood(700, 0.1, 20) * 0.4), 0.2)

# ================================================================ the Elder's world: weight, stone, flesh, dread
#   (no voice here: only the roar gets a voice, so it stays the scariest thing you hear)
@snd('slam', 0.95)
def slam():   # the ground breaking: boom, a crack of stone, rubble raining down
    boom = thump(42, 1.1, 4)
    crack = mix(filt(noise(0.04), 'band', [500, 6000]) * env(0.04, 0.0005, 3), wood(90, 0.3, 6) * 0.6)
    rubble = grit(1.2, 40, 300, 3500, 9, 1.2) * line(1.3, (0, 1), (1.3, 0.2))
    return cave(mix(boom, crack, at(rubble * 0.7, 0.05), filt(noise(1.2), 'low', 150) * env(1.2, 0.01, 3) * 0.8), 2.5, 0.35, 1200)

@snd('engulf', 0.95)
def engulf():   # being swallowed: flesh closing, suction, a long wet gulp
    d = 2.0
    close = mix(thump(55, 0.5, 2) * 0.8, filt(noise(0.4), 'low', 400) * line(0.4, (0, 0), (0.05, 1), (0.4, 0)))
    suck = filt(noise(1.0), 'band', [150, 600]) * line(1.0, (0, 0), (0.6, 1), (1.0, 0)) ** 2 * 0.6
    gulps = mix(*[at(osc(90 - k * 15, 30, 0.5) * env(0.5, 0.01, 4) * 0.8, 0.6 + k * 0.45) for k in range(3)])
    goo = bubbles(34, 1.8, (70, 300), (0.08, 0.25), 0.55)
    return cave(drive(mix(close, at(suck, 0.2), gulps, goo), 1.6), 2.5, 0.45, 900)

@snd('devour', 0.95)
def devour():   # it eats every mutation: glass bells cracking, crunched one by one, then gone
    out = []
    for k in range(5):
        s = k * 0.22
        out.append(at(bell(rng.uniform(700, 1300), 0.25, 8) * 0.35, s))                      # a mutation, ringing...
        out.append(at(mix(grit(0.08, 8, 1000, 7000, 20 + k), thump(70, 0.15, 2) * 0.6), s + 0.06))  # ...crunched
    swallow = at(mix(osc(80, 25, 0.8) * env(0.8, 0.01, 3), bubbles(14, 0.6, (70, 250), (0.08, 0.2), 0.5)), 1.2)
    return cave(mix(*out, swallow), 2.5, 0.4, 1100)

@snd('rumble', 0.95)
def rumble():   # it's under you somewhere: the ground shudders and dust trickles down
    d = 2.6; t = T(d)
    quake = filt(noise(d), 'low', 90, 4) * walk(d, 5, 0.5, 31) * np.sin(np.pi * t / d) ** 0.6 * 2.6
    trickle = grit(d, 30, 1500, 6000, 33) * np.sin(np.pi * T(d + 0.1) / (d + 0.1)) ** 2 * 0.25
    return cave(mix(quake, trickle, osc(30, 27, d) * np.sin(np.pi * t / d) * 0.5), 2.5, 0.35, 800)

@snd('stalk', 0.9)
def stalk():   # something old is following you: a slow heartbeat, and a glass tone that won't stay in tune
    d = 4.0; t = T(d)
    beat = mix(*[at(mix(thump(45, 0.25, 2), at(thump(40, 0.25, 2) * 0.7, 0.22)), s) for s in (0.2, 1.25, 2.2, 3.05)])
    glass = sum(osc(f, f * w, d) * g for f, w, g in [(1244, 0.985, 0.25), (1318, 1.01, 0.2), (1864, 0.99, 0.1)])
    glass *= line(d, (0, 0), (1.5, 1), (3.2, 1), (d, 0)) * 0.35
    air = filt(noise(d), 'band', [200, 600]) * line(d, (0, 0), (2, 0.5), (d, 0)) * 0.3
    return cave(mix(beat * 0.9, glass, air), 3.0, 0.45, 1800, 0.05)

@snd('hunt', 0.95)
def hunt():   # RUN: a huge drum, bowed metal screaming over it, a heartbeat suddenly fast
    d = 2.6; t = T(d)
    drum = mix(thump(38, 1.3, 5), filt(noise(0.08), 'band', [100, 2500]) * env(0.08, 0.001, 4) * 0.8)
    metal = sum(np.sin(2 * np.pi * f * t + 2 * np.sin(2 * np.pi * f * 1.41 * t)) for f in [311, 330, 466]) / 3
    metal = filt(metal, 'band', [500, 5000]) * line(d, (0, 0), (0.08, 1), (1.6, 0.6), (d, 0)) * 0.5
    beats = mix(*[at(thump(50, 0.15, 2) * 0.6, 0.6 + k * 0.32) for k in range(6)])
    return cave(mix(drum, metal, beats), 3.0, 0.4, 1800)

@snd('lost', 0.85)
def lost():   # it lost your trail: wind through the cave, the heartbeat slowing, a soft resolve
    d = 3.0; t = T(d)
    wind = filt(noise(d), 'band', [300, 900]) * np.sin(np.pi * t / d) * 0.4
    beats = mix(*[at(thump(45, 0.2, 1.5) * (0.6 - k * 0.12), s) for k, s in enumerate([0.1, 0.55, 1.1, 1.8])])
    resolve = at(mix(*[pluck(f, 1.6, 0.4, 30 + k) * env(1.6, 0.002, 3) * 0.3 for k, f in enumerate([196, 247, 294])]), 1.2)
    return cave(mix(wind, beats, resolve), 3.0, 0.45, 1500, 0.06)

@snd('volley')
def volley():   # it flings a fan of spores: a heavy wet launch, then the whistle of them flying
    launch = mix(thump(70, 0.25, 2), filt(noise(0.06), 'low', 1500) * env(0.06, 0.001, 4) * 0.7)
    spores = mix(*[at(filt(noise(0.25), 'band', [1500 + k * 300, 2500 + k * 400]) * line(0.25, (0, 1), (0.25, 0)) ** 2 * 0.35, 0.03 + k * 0.03) for k in range(6)])
    return cave(mix(launch, spores), 1.5, 0.3, 2000)

# ================================================================ world, story, UI: warm and wooden
@snd('reveal')
def reveal():   # artifact found: glass bells blooming over a low warm hum
    notes = [(523, 0), (659, 0.1), (784, 0.2), (1047, 0.34)]
    out = [at(bell(f, 2.0, 1.6) * 0.3, s) for f, s in notes]
    hum = sum(osc(f, f, 2.4, 'tri') for f in [131, 196]) * line(2.4, (0, 0), (0.5, 1), (2.4, 0)) * 0.18
    return room(mix(*out, hum), 0.4, 1.0)

@snd('holed')
def holed():   # level complete: a little wooden fanfare
    seq = [(392, 0), (523, 0.12), (659, 0.24), (784, 0.36)]
    out = [at(mix(wood(f, 0.6, 5) * 0.4, pluck(f, 0.8, 0.5, k) * env(0.8, 0.001, 4) * 0.3), s) for k, (f, s) in enumerate(seq)]
    return room(mix(*out, at(bell(1568, 1.0, 2.5) * 0.15, 0.36)), 0.3, 0.7)

@snd('murmur', 0.45)
def murmur():   # one syllable of the hooded one's whisper (not real words)
    d = 0.1; f = rng.uniform(1500, 3000)
    return filt(noise(d), 'band', [f * 0.7, f * 1.3]) * line(d, (0, 0), (0.02, 1), (d, 0))

@snd('ui', 0.55)
def ui():   # menu: a soft wooden tap
    return room(wood(880, 0.12, 18), 0.1)

@snd('card_pick')
def card_pick():   # picking a mutation card: a wooden knock and a bell
    return room(mix(wood(523, 0.2, 10) * 0.6, at(bell(1047, 0.8, 3) * 0.35, 0.04)), 0.25)

@snd('nice', 0.65)
def nice():   # tutorial: you landed a fling
    return room(mix(wood(784, 0.3, 8) * 0.5, at(wood(1175, 0.35, 8) * 0.5, 0.08)), 0.25)

# ---------------------------------------------------------------- write them out
KEEP = {'roar', 'fling'}
def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(WAV, exist_ok=True)
    from scipy.io import wavfile
    for name, (fn, peak) in S.items():
        if name in KEEP and os.path.exists(os.path.join(OUT, name + '.mp3')): continue   # locked in, don't regenerate
        x = norm(filt(fn(), 'low', 9000), peak)   # a touch of warmth on everything
        loud = np.where(np.abs(x) > 0.01)[0]   # trim the silent tail
        x = fade(x[:min(len(x), loud[-1] + int(0.05 * SR))], 40)
        w = os.path.join(WAV, name + '.wav'); wavfile.write(w, SR, (x * 32767).astype(np.int16))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', w, '-ac', '1', '-b:a', '96k', os.path.join(OUT, name + '.mp3')], check=True)
        print('%-14s %.2fs' % (name, len(x) / SR))

if __name__ == '__main__':
    main()
