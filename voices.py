"""BRICK MASON — voices.py
Pure-synthesis voices rendered with numpy (the Bliss method: oscillators,
envelopes, filters — no assets). Every melodic voice takes its pitch from
tuning.py. Plus the DUST family and a generated-IR cathedral reverb.
All functions return mono float32 arrays at SR.
"""
import numpy as np

SR = 44100


def _t(n):
    return np.arange(n, dtype=np.float32) / SR


def _env(n, a, d, sustain=0.0, r=0.05):
    """Simple ADSR-ish envelope of length n (seconds for a/d/r)."""
    t = _t(n)
    e = np.zeros(n, dtype=np.float32)
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    if na > 0:
        e[:na] = np.linspace(0, 1, na)
    if nd > 0:
        e[na:na + nd] = np.linspace(1, sustain, nd)
    mid = na + nd
    e[mid:n - nr if nr else n] = sustain
    if nr > 0:
        e[n - nr:] = np.linspace(sustain, 0, nr)
    return e


def pad(freq, dur):
    n = int(dur * SR)
    t = _t(n)
    # Three detuned saws softened by a one-pole lowpass feel (harmonic rolloff).
    sig = np.zeros(n, dtype=np.float32)
    for det in (-4, 0, 4):
        f = freq * 2 ** (det / 1200.0)
        for h in range(1, 6):
            sig += (1.0 / h ** 2.3) * np.sin(2 * np.pi * f * h * t + h)
    sig *= _env(n, 0.35, 0.4, sustain=0.75, r=0.5)
    return (sig * 0.11).astype(np.float32)


def pluck(freq, dur):
    n = int(dur * SR)
    t = _t(n)
    sig = np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * freq * 2 * t) \
        + 0.22 * np.sin(2 * np.pi * freq * 3.01 * t)
    sig *= np.exp(-t * 6.0)
    return (sig * 0.5).astype(np.float32)


def bell(freq, dur):
    """FM bell, the DX7 recipe: modulator at 3.5x (inharmonic), fast decay."""
    n = int(dur * SR)
    t = _t(n)
    mod = np.sin(2 * np.pi * freq * 3.5 * t) * np.exp(-t * 5.0) * freq * 2.2
    sig = np.sin(2 * np.pi * freq * t + mod)
    sig *= np.exp(-t * 2.6)
    return (sig * 0.42).astype(np.float32)


def flute(freq, dur):
    n = int(dur * SR)
    t = _t(n)
    vib = 1.0 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t * 3)
    sig = np.sin(2 * np.pi * freq * vib * t) + 0.28 * np.sin(2 * np.pi * freq * 2 * vib * t)
    breath = np.random.default_rng(7).normal(0, 0.012, n).astype(np.float32)
    sig = sig + breath
    sig *= _env(n, 0.09, 0.1, sustain=0.8, r=0.12)
    return (sig * 0.4).astype(np.float32)


def kick(dur=0.28):
    n = int(dur * SR)
    t = _t(n)
    f = 120 * np.exp(-t * 22) + 44
    phase = np.cumsum(f) / SR
    sig = np.sin(2 * np.pi * phase) * np.exp(-t * 9)
    return (sig * 0.95).astype(np.float32)


def snare(dur=0.22):
    n = int(dur * SR)
    t = _t(n)
    rng = np.random.default_rng(3)
    noise = rng.normal(0, 1, n).astype(np.float32)
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 18)
    sig = noise * np.exp(-t * 16) * 0.5 + body * 0.5
    return sig.astype(np.float32)


def hat(dur=0.06, open_=False):
    d = 0.3 if open_ else dur
    n = int(d * SR)
    t = _t(n)
    rng = np.random.default_rng(5)
    noise = rng.normal(0, 1, n).astype(np.float32)
    hp = np.diff(np.concatenate([[0], noise]))  # crude highpass sparkle
    hp = np.convolve(hp, np.ones(3, dtype=np.float32) / 3)[:n]  # take the edge off
    sig = hp * np.exp(-t * (14 if open_ else 70))
    return (sig * 0.2).astype(np.float32)


def bass(freq, dur):
    n = int(dur * SR)
    t = _t(n)
    sig = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2 * t)
    sig *= _env(n, 0.005, 0.08, sustain=0.85, r=0.04)
    return (sig * 0.55).astype(np.float32)


def dust(dur, amount=0.5, seed=11):
    """The DUST family: vinyl crackle, clicks & pops, tape hiss."""
    n = int(dur * SR)
    rng = np.random.default_rng(seed)
    hiss = rng.normal(0, 0.006, n).astype(np.float32)
    crackle = np.zeros(n, dtype=np.float32)
    hits = rng.random(n) < (0.00035 * amount * 2)
    crackle[hits] = rng.normal(0, 0.5, hits.sum())
    # smear each pop a touch
    k = np.array([0.5, 0.3, 0.15, 0.05], dtype=np.float32)
    crackle = np.convolve(crackle, k)[:n]
    pops = np.zeros(n, dtype=np.float32)
    for _ in range(int(dur * 1.2 * amount) + 1):
        i = rng.integers(0, n - 200)
        pops[i:i + 200] += np.hanning(200).astype(np.float32) * rng.uniform(0.1, 0.3)
    return ((hiss + crackle * 0.5 + pops) * amount).astype(np.float32)


_IR_CACHE = {}


def cathedral(x, wet=0.35, size=1.0):
    """Cathedral reverb: convolution with a generated decaying-noise IR.
    size 1.0 ~ 3 s stone hall (the Bliss SPACE=50 neighborhood)."""
    key = round(size, 2)
    if key not in _IR_CACHE:
        n = int(SR * 3.0 * size)
        rng = np.random.default_rng(21)
        ir = rng.normal(0, 1, n).astype(np.float32) * np.exp(-_t(n) * (2.2 / size))
        # gentle lowpass by cumulative smoothing, keeps it dark and ambient
        ir = np.convolve(ir, np.ones(24, dtype=np.float32) / 24)[:n]
        _IR_CACHE[key] = ir / (np.max(np.abs(ir)) + 1e-9)
    ir = _IR_CACHE[key]
    full = np.convolve(x, ir)[:len(x) + int(SR * 2.5 * size)]
    out = np.zeros_like(full)
    out[:len(x)] += x * (1 - wet)
    out += full * wet * 0.5
    return out.astype(np.float32)


def knock(freq, dur=0.09):
    """A brick landing: woody knock + a short tone. The opening riser's unit."""
    n = int(dur * SR)
    t = _t(n)
    rng = np.random.default_rng(int(freq) % 997)
    thock = rng.normal(0, 1, n).astype(np.float32) * np.exp(-t * 90) * 0.6
    tone = np.sin(2 * np.pi * freq * t) * np.exp(-t * 26) * 0.5
    return (thock + tone).astype(np.float32)


def soft_clip(x, drive=1.0):
    return np.tanh(x * drive).astype(np.float32)
