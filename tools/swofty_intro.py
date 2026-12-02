"""Swofty logo intro as replacement for F1 25 videos/cm_f1_sting.bk2.

v1.1 (2026-11-17): logo from the vector icon (apps/launcher/assets/icon.svg rendered
at 2048 px, e.g. Edge headless) instead of the upscaled 256 px exe icon; glow composited
in float with fresh dither + light grain per frame (v1.0 showed rings); light sweep over
the mark; spoken "Swofty" (offline Windows TTS, scratch/swofty_intro_voice.ps1) with a
short hall tail, mixed under the chimes. 1920x1080, 30 fps, 6 s.

py -3 scratch/swofty_intro.py --logo <logo_2048.png> [--voice voice_raw.wav] [--ffmpeg PATH]
-> builds/swofty_intro/swofty_intro.mp4 (+ .wav)
then: radvideo64.exe binkc swofty_intro.mp4 swofty_intro.bk2 /O /#
"""
import argparse, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
DUR = 6.0
NFR = int(DUR * FPS)
SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "builds", "swofty_intro")
FONT = r"C:\Windows\Fonts\segoeuib.ttf"
DEF_FF = r"C:\Program Files\Streamlabs OBS\resources\app.asar.unpacked\node_modules\obs-studio-node\ffmpeg.exe"
BG = np.array([14, 14, 20], np.float32)
PURPLE = np.array([0x71, 0x68, 0xAF], np.float32)   # icon.svg fill
LOGO_PX = 540
T_LOGO, T_WORD, T_OUT = 0.3, 1.2, 4.9


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def load_logo(path):
    im = Image.open(path).convert("RGBA")
    return im.crop(im.getbbox())


def wordmark():
    font = ImageFont.truetype(FONT, 92)
    tmp = Image.new("RGBA", (1400, 160), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    x = 0
    for ch in "SWOFTY":
        d.text((x, 0), ch, font=font, fill=(235, 235, 245, 255))
        x += d.textbbox((0, 0), ch, font=font)[2] + 26
    return np.asarray(tmp.crop(tmp.getbbox()), np.float32) / 255


def over(fr, rgba, x0, y0, a):
    h, w = rgba.shape[:2]
    al = rgba[..., 3:4] * a
    fr[y0:y0 + h, x0:x0 + w] = fr[y0:y0 + h, x0:x0 + w] * (1 - al) + rgba[..., :3] * 255 * al


def render(pipe, logo_src):
    wm = wordmark()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cy = H / 2 - 90
    r2 = ((xx - W / 2) / 1.0) ** 2 + ((yy - cy) / 1.15) ** 2
    glow = (np.exp(-r2 / (2 * 330.0 ** 2)) * 0.30)[..., None] * PURPLE[None, None]
    rng = np.random.default_rng(7)
    for i in range(NFR):
        t = i / FPS
        a_logo = smooth((t - T_LOGO) / 0.9)
        a_word = smooth((t - T_WORD) / 0.8)
        a_out = 1 - smooth((t - T_OUT) / 0.9)
        fr = np.broadcast_to(BG, (H, W, 3)).copy() + glow * (a_logo * a_out)
        if a_logo * a_out > 0:
            sc = 0.92 + 0.08 * smooth((t - T_LOGO) / 1.4) + 0.012 * max(0, t - 1.7) / 4.3
            sz = int(LOGO_PX * sc)
            lw = int(sz * logo_src.width / logo_src.height)
            lg = np.asarray(logo_src.resize((lw, sz), Image.LANCZOS), np.float32) / 255
            # light sweep over the mark (diagonal band, 1.7 s -> 2.6 s)
            p = smooth((t - 1.7) / 0.9)
            if 0 < p < 1:
                ly, lx = np.mgrid[0:sz, 0:lw].astype(np.float32)
                d = (lx / lw * 0.8 + ly / sz * 0.6) - (-0.3 + 1.9 * p)
                band = np.exp(-(d / 0.07) ** 2)[..., None] * 0.45
                lg = lg.copy()
                lg[..., :3] = lg[..., :3] + (1 - lg[..., :3]) * band
            over(fr, lg, int(W / 2 - lw / 2), int(cy - sz / 2), a_logo * a_out)
        if a_word * a_out > 0:
            over(fr, wm, int(W / 2 - wm.shape[1] / 2), int(H / 2 + 230 + 14 * (1 - a_word)), a_word * a_out)
        # triangular dither + light grain against banding (also survives Bink better)
        n = rng.random((H, W, 1), np.float32) + rng.random((H, W, 1), np.float32) - 1.0
        fr += n * 1.6
        pipe.write(np.clip(fr + 0.5, 0, 255).astype(np.uint8).tobytes())


def load_voice(path):
    with wave.open(path) as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        x = np.frombuffer(w.readframes(n), "<i2").astype(np.float64).reshape(-1, ch).mean(1) / 32768
    # trim silence
    idx = np.nonzero(np.abs(x) > 0.02)[0]
    x = x[max(0, idx[0] - int(0.01 * sr)): idx[-1] + int(0.05 * sr)]
    t_new = np.arange(int(len(x) * SR / sr)) / SR
    x = np.interp(t_new, np.arange(len(x)) / sr, x)
    # gentle low shelf lift (announcer body) + hall tail
    lp = np.convolve(x, np.ones(48) / 48, "same")
    x = x + 0.6 * lp
    rng = np.random.default_rng(3)
    L = int(1.4 * SR)
    ir = rng.standard_normal(L) * np.exp(-np.arange(L) / SR * 4.5)
    ir[: int(0.02 * SR)] = 0
    ir = np.convolve(ir, np.ones(24) / 24, "same")            # darker tail
    wet = np.convolve(x, ir)[: len(x) + L]
    wet = wet / (np.max(np.abs(wet)) + 1e-9)
    dry = np.concatenate([x / (np.max(np.abs(x)) + 1e-9), np.zeros(len(wet) - len(x))])
    return dry + 0.28 * wet


def audio(path, voice=None, t_voice=1.35):
    n = int(DUR * SR); t = np.arange(n) / SR
    out = np.zeros(n)
    sw = np.sin(2 * np.pi * 55 * t) * np.clip(t / 1.2, 0, 1) * np.exp(-np.maximum(0, t - 1.2) * 1.2)
    out += 0.35 * sw
    for t0, f in ((0.35, 659.25), (1.25, 987.77)):
        m = t >= t0; tt = t[m] - t0
        env = (1 - np.exp(-tt * 60)) * np.exp(-tt * 1.6)
        s = sum(a * np.sin(2 * np.pi * f * k * tt) for k, a in ((1, 1), (2, 0.35), (3, 0.12), (4.2, 0.05)))
        out[m] += 0.3 * env * s
    pad = sum(np.sin(2 * np.pi * f * t) for f in (164.81, 246.94, 329.63))
    out += 0.06 * pad * np.clip((t - 0.3) / 1.5, 0, 1) * np.clip((5.8 - t) / 1.2, 0, 1)
    out = out / np.max(np.abs(out)) * 0.55
    if voice:
        v = load_voice(voice)
        i0 = int(t_voice * SR); k = min(len(v), n - i0)
        out[i0:i0 + k] += 0.62 * v[:k]
    out *= np.clip((DUR - t) / 0.4, 0, 1)
    out = out / np.max(np.abs(out)) * 0.8
    pcm = (out * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.repeat(pcm[:, None], 2, 1).tobytes())


def _lp(x, a):
    """one-pole low-pass, a in (0,1): higher = darker"""
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        s = a * s + (1 - a) * x[i]; y[i] = s
    return y


def sonic_logo(path):
    """v1.3 sound: own stereo sonic logo, no voice. F1 pass-by (doppler, panned L->R) into a
    sub impact on the logo, a bright chord stinger on the wordmark, a shimmer on the light sweep,
    a soft pad out."""
    n = int(DUR * SR); t = np.arange(n) / SR
    L = np.zeros(n); R = np.zeros(n)
    rng = np.random.default_rng(11)
    # --- F1 pass-by, closest at t_pass
    t_pass, v, d0, c = 0.42, 85.0, 6.0, 343.0
    x = v * (t - t_pass)                       # car position along the straight
    r = np.sqrt(x ** 2 + d0 ** 2)
    vr = v * x / r                              # radial speed (away > 0)
    f0 = 310.0 * c / (c + vr)                   # doppler on a 11.5k rpm V6-ish note
    ph = 2 * np.pi * np.cumsum(f0) / SR
    eng = sum(a * np.sin(k * ph + 0.3 * k) for k, a in ((1, 1), (2, 0.7), (3, 0.45), (4, 0.3), (6, 0.18), (8, 0.1)))
    eng += 0.25 * np.sign(np.sin(ph)) * 0.3     # a little rasp
    eng *= (1 + 0.15 * np.sin(2 * np.pi * 47 * t))
    amp = (d0 / r) ** 1.3 * np.clip(t / 0.05, 0, 1)
    noise = _lp(rng.standard_normal(n), 0.6) * 0.5
    pb = (eng * 0.55 + noise) * amp
    pan = 0.5 + 0.5 * np.tanh(x / 12.0)          # left -> right
    L += pb * np.sqrt(1 - pan) * 0.55; R += pb * np.sqrt(pan) * 0.55
    # --- sub impact on the logo
    ti = 0.38; m = t >= ti; tt = t[m] - ti
    fsub = 38 + 50 * np.exp(-tt * 18)
    sub = np.sin(2 * np.pi * np.cumsum(fsub) / SR) * np.exp(-tt * 3.2)
    click = _lp(rng.standard_normal(m.sum()), 0.3) * np.exp(-tt * 40) * 0.4
    L[m] += 0.9 * sub + click; R[m] += 0.9 * sub + click
    # --- chord stinger on the wordmark (E, B, E, G#, B, F#) with soft saw + chorus
    ts = 1.22; m = t >= ts; tt = t[m] - ts
    env = (1 - np.exp(-tt * 45)) * np.exp(-tt * 0.9)
    for f, a in ((164.81, 0.6), (246.94, 0.5), (329.63, 0.5), (415.30, 0.35), (493.88, 0.3), (739.99, 0.18)):
        for det, side in ((-0.0035, 0), (0.0035, 1)):
            ff = f * (1 + det)
            s = sum(np.sin(2 * np.pi * ff * k * tt) / k ** 1.6 for k in range(1, 7))
            (L if side == 0 else R)[m] += 0.11 * a * env * s
    # bell on top
    for t0, f in ((1.22, 1318.5), (1.30, 1975.5)):
        m = t >= t0; tt = t[m] - t0
        bell = sum(a * np.sin(2 * np.pi * f * k * tt) for k, a in ((1, 1), (2.76, 0.3), (5.4, 0.12)))
        e = (1 - np.exp(-tt * 200)) * np.exp(-tt * 2.2) * 0.12
        L[m] += bell * e; R[m] += bell * e
    # --- shimmer following the light sweep (1.7 -> 2.6 s), panned L -> R like the band
    m = (t >= 1.65) & (t < 3.2); tt = t[m] - 1.65
    sh = rng.standard_normal(m.sum()); sh = sh - _lp(sh, 0.85)      # high-pass
    gl = sum(np.sin(2 * np.pi * f * tt) for f in (2637.0, 3135.9, 3951.1)) * 0.3
    e = np.sin(np.clip(tt / 1.1, 0, 1) * np.pi) ** 2 * 0.05
    p = np.clip(tt / 1.1, 0, 1)
    L[m] += (sh + gl) * e * np.sqrt(1 - p); R[m] += (sh + gl) * e * np.sqrt(p)
    # --- pad to the end
    pad = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate((82.41, 123.47, 164.81, 207.65)))
    pe = 0.05 * np.clip((t - 1.2) / 1.0, 0, 1) * np.clip((5.8 - t) / 1.4, 0, 1)
    L += pad * pe; R += pad * pe
    # --- short room
    ir = rng.standard_normal(int(0.9 * SR)) * np.exp(-np.arange(int(0.9 * SR)) / SR * 6)
    ir = _lp(ir, 0.5); ir /= np.abs(ir).sum() / 6
    L = L + 0.18 * np.convolve(L, ir)[:n]; R = R + 0.18 * np.convolve(R, ir[::-1].copy())[:n]
    fade = np.clip((DUR - t) / 0.4, 0, 1); L *= fade; R *= fade
    st = np.stack([L, R], 1)
    st = np.tanh(st / np.max(np.abs(st)) * 1.3) / np.tanh(1.3) * 0.85
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logo", required=True)
    ap.add_argument("--voice")
    ap.add_argument("--sound", choices=["sonic", "chimes"], default="sonic")
    ap.add_argument("--ffmpeg", default=DEF_FF)
    ap.add_argument("--shot", type=float, nargs="*", default=[2.1, 3.0])
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    wav = os.path.join(OUT, "swofty_intro.wav")
    if a.sound == "sonic":
        sonic_logo(wav)
    else:
        audio(wav, a.voice)
    logo = load_logo(a.logo)
    mp4 = os.path.join(OUT, "swofty_intro.mp4")
    p = subprocess.Popen([a.ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-crf", "12", "-tune", "grain", "-pix_fmt", "yuv420p",
                          "-c:a", "aac_mf", "-b:a", "192k", "-shortest", mp4], stdin=subprocess.PIPE)
    render(p.stdin, logo)
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    for s in a.shot:
        subprocess.run([a.ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", str(s), "-i", mp4,
                        "-frames:v", "1", os.path.join(OUT, f"shot_{s:.1f}s.png")], check=True)
    print("OK", mp4)


if __name__ == "__main__":
    main()
