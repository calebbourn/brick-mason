"""BRICK MASON — opening_render.py
Renders the approved opening sound (bricks climbing the ladder + the 963 Hz
crown saw swelling in/out, cathedral air) to a WAV on first launch and
caches it in the app folder. Adapted from opening_963.py (approved by
Caleb's ears Dec 29, 2026 20:09).
"""
import os
import wave

import numpy as np

import voices as V

SR = V.SR


def _place(buf, sig, at):
    i = int(at * SR)
    end = min(len(buf), i + len(sig))
    if end > i:
        buf[i:end] += sig[:end - i]


def _fft_reverb(x, wet=0.45, size=1.0, seed=21):
    n = int(SR * 3.0 * size)
    rng = np.random.default_rng(seed)
    t = np.arange(n) / SR
    ir = rng.normal(0, 1, n).astype(np.float32) * np.exp(-t * (2.2 / size))
    ir = np.convolve(ir, np.ones(24, dtype=np.float32) / 24)[:n]
    # ENERGY-normalize the IR. Peak-normalizing a 3 s noise IR made the wet
    # path ~20 dB too hot (peak 11x on a 0.55 signal) — the Dec 29 roar.
    ir /= (np.sqrt(np.sum(ir.astype(np.float64) ** 2)) + 1e-9)
    ir = ir.astype(np.float32)
    nfft = 1 << int(np.ceil(np.log2(len(x) + len(ir))))
    wet_sig = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)
    out = np.zeros(len(x) + int(SR * 2.5 * size), dtype=np.float32)
    out[:len(x)] += x * (1 - wet)
    out += wet_sig[:len(out)] * wet
    return out


def _ambient_saw(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    swell = np.clip(t / 4.5, 0, 1) ** 1.6 * np.clip((dur - t) / 5.5, 0, 1) ** 1.4
    chans = []
    for det_cents, ph in ((-4, 0.0), (4, 2.0)):
        f = freq * 2 ** (det_cents / 1200.0)
        sig = np.zeros(n, dtype=np.float32)
        for h in range(1, 10):
            sig += (1.0 / h ** 2.1) * np.sin(2 * np.pi * f * h * t + h * 0.7)
        sub = 0.16 * np.sin(2 * np.pi * (f / 2) * t)
        beat = 0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * t + ph)
        chans.append((sig * 0.5 + sub) * beat * swell * 0.5)
    return chans[0].astype(np.float32), chans[1].astype(np.float32)


def ensure(path):
    if os.path.exists(path):
        return path
    total = 16.0
    mixL = np.zeros(int(total * SR), dtype=np.float32)
    mixR = np.zeros(int(total * SR), dtype=np.float32)
    climb = [174, 285, 396, 417, 528, 639, 741, 852, 963, 963 * 1.5,
             963 * 2, 528 * 4]
    t = 0.15
    for i, f in enumerate(climb):
        k = V.knock(f, 0.12) * (0.5 + i * 0.05)
        _place(mixL, k, t)
        _place(mixR, k, t)
        t += 0.21 - i * 0.008
    L, R = _ambient_saw(963.0, 12.5)
    _place(mixL, L, 2.1)
    _place(mixR, R, 2.1)
    outL = _fft_reverb(mixL)
    outR = _fft_reverb(mixR)
    n = min(len(outL), int(total * SR))
    stereo = np.stack([outL[:n], outR[:n]], axis=1)
    stereo = np.tanh(stereo * 0.4)
    peak = np.max(np.abs(stereo)) + 1e-9
    stereo = (stereo / peak * 0.72 * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(stereo.tobytes())
    return path
