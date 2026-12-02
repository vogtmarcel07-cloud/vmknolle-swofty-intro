"""Own spoken "Swofty" without any TTS engine: source-filter formant synthesis.

Glottal pulse train (falling announcer pitch, jitter, aspiration) through time-varying
formant resonators, plus shaped noise for s / f / t. Two layers (normal + one octave down,
quiet) for a deep announcer timbre. No Windows voice, no downloads.

py -3 scratch/swofty_voice_synth.py --out builds/swofty_intro/voice_own.wav
then: py -3 scratch/swofty_intro.py --logo ... --sound chimes --voice builds/swofty_intro/voice_own.wav
"""
import argparse, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000

# phone segments: (name, start, end) in seconds
SEG = [("s", 0.00, 0.12), ("w", 0.12, 0.19), ("o", 0.19, 0.35), ("f", 0.35, 0.45),
       ("cl", 0.45, 0.49), ("t", 0.49, 0.52), ("i", 0.52, 0.74)]
END = 0.80
# formant targets (F1, F2, F3, F4) and bandwidths
FT = {"w": (310, 640, 2300, 3300), "o": (640, 1000, 2500, 3400), "f": (500, 1300, 2500, 3400),
      "i": (290, 2250, 2950, 3600)}
BW = (70, 90, 140, 200)


def keyframes():
    """formant tracks as (time, F1..F4) keyframes, glides between vowels"""
    return [(0.12, FT["w"]), (0.17, FT["w"]), (0.24, FT["o"]), (0.33, FT["o"]), (0.37, FT["f"]),
            (0.52, FT["i"]), (0.56, FT["i"]), (0.74, FT["i"])]


def tracks(n):
    t = np.arange(n) / SR
    k = keyframes()
    kt = np.array([a for a, _ in k]); kv = np.array([b for _, b in k], float)
    return np.stack([np.interp(t, kt, kv[:, j]) for j in range(4)], 1)


def voicing(n):
    t = np.arange(n) / SR
    v = np.zeros(n)
    for name, a, b in SEG:
        if name in ("w", "o", "i"):
            m = (t >= a) & (t < b); v[m] = 1
    # smooth on/offs (8 ms) and the end decay of the "i"
    k = int(0.008 * SR); v = np.convolve(v, np.ones(k) / k, "same")
    v *= np.where(t > 0.62, np.exp(-(t - 0.62) * 9), 1)
    v *= np.interp(t, [0.12, 0.30, 0.35, 0.52, 0.74], [1.0, 1.0, 0.9, 0.42, 0.35])   # stress on SWOF
    return v


def pitch(n, base):
    t = np.arange(n) / SR
    # stressed SWOF high and falling, -ty lower with a small lift then fall (announcer)
    f = np.interp(t, [0.12, 0.22, 0.35, 0.52, 0.60, 0.74], [1.18, 1.22, 1.0, 0.86, 0.9, 0.72]) * base
    rng = np.random.default_rng(5)
    jit = np.convolve(rng.standard_normal(n), np.ones(400) / 400, "same") * 0.06
    return f * (1 + jit + 0.008 * np.sin(2 * np.pi * 5.2 * t))


def glottal(f):
    """band-limited LF-like pulse: sum of harmonics with -12 dB/oct tilt"""
    ph = 2 * np.pi * np.cumsum(f) / SR
    out = np.zeros_like(f)
    for k in range(1, 60):
        m = f * k < SR / 2.2
        out += np.where(m, np.sin(k * ph - 0.4 * k) / k ** 1.15, 0)
    return out


def resonate(x, F, bw):
    """time-varying 2-pole resonator per sample"""
    y = np.zeros_like(x); y1 = y2 = 0.0
    r = np.exp(-np.pi * bw / SR)
    for i in range(len(x)):
        c = 2 * r * np.cos(2 * np.pi * F[i] / SR)
        y0 = (1 - r) * x[i] + c * y1 - r * r * y2
        y[i] = y0; y2 = y1; y1 = y0
    return y


def band(x, lo, hi):
    return sosfilt(butter(4, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def env(n, a, b, att, rel):
    t = np.arange(n) / SR
    e = np.clip((t - a) / att, 0, 1) * np.clip((b - t) / rel, 0, 1)
    return e


def voice(base):
    n = int(END * SR)
    F = tracks(n)
    v = voicing(n)
    rng = np.random.default_rng(9)
    src = glottal(pitch(n, base)) * v + 0.04 * rng.standard_normal(n) * v   # + aspiration
    out = sum(resonate(src, F[:, j], BW[j]) * g for j, g in enumerate((1.0, 1.1, 0.7, 0.35)))
    out /= np.max(np.abs(out)) + 1e-9
    # fricatives / burst
    noi = rng.standard_normal(n)
    s = band(noi, 4200, 10500) * env(n, 0.0, 0.13, 0.05, 0.03) * 0.13
    f = band(noi, 1400, 7500) * env(n, 0.35, 0.46, 0.02, 0.03) * 0.045
    tb = band(noi, 2500, 6500) * env(n, 0.49, 0.53, 0.002, 0.02) * 0.18
    return out + s + f + tb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--base", type=float, default=108.0)
    a = ap.parse_args()
    x = voice(a.base)
    low = voice(a.base / 2)                       # octave-down layer for depth
    y = x + 0.28 * low
    y = np.tanh(y / np.max(np.abs(y)) * 1.4) / np.tanh(1.4) * 0.9
    with wave.open(a.out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((y * 32767).astype("<i2").tobytes())
    print("OK", a.out, f"{len(y) / SR:.2f}s")


if __name__ == "__main__":
    main()
