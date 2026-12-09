"""Original music bed + sound effects, synthesised with numpy, mixed under the narration.

    .venv/bin/python plot_switch/audio.py episodes/<slug>   -> build/mix.wav (48 kHz stereo, exact length)

Cues come from episode.json "audio": {"music": {...}, "sfx": [{"type", "shot", "event"|"at", ...}]}.
Times can be absolute ("at") or shot events from build/timeline.json.
"""
import json, math, os, sys
import numpy as np
import soundfile as sf

SR = 48000
ep_dir = sys.argv[1]
B = os.path.join(ep_dir, "build")
ep = json.load(open(os.path.join(ep_dir, "episode.json")))
tl = json.load(open(os.path.join(B, "timeline.json")))
# overrides let a longer cut (explainer + quiz) reuse the same music/SFX engine
DUR = float(os.environ.get("AUDIO_DUR", ep["format"]["duration_s"]))
NARR = os.environ.get("AUDIO_NARRATION", os.path.join(B, "narration.wav"))
OUTP = os.environ.get("AUDIO_OUT", os.path.join(B, "mix.wav"))
SFX_BEFORE = float(os.environ.get("AUDIO_SFX_BEFORE", 1e9))     # drop the episode's own cues at/after this time
EXTRA_SFX = json.load(open(os.environ["AUDIO_EXTRA_SFX"])) if os.environ.get("AUDIO_EXTRA_SFX") else []
n = int(DUR * SR)
rng = np.random.default_rng(7)


def t_of(c):
    if "at" in c: return c["at"]
    s = tl["shots"][c["shot"]]
    return s["start"] + (s[c["event"]] if c.get("event") else 0) + c.get("offset", 0)


def lp(x, fc):  # one-pole low-pass
    a = math.exp(-2 * math.pi * fc / SR); y = np.empty_like(x); z = 0.0
    for i in range(len(x)): z = (1 - a) * x[i] + a * z; y[i] = z
    return y


def lp_fast(x, fc, order=2):
    # FFT brick-ish low-pass with soft knee (fast for long buffers)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / fc) ** (2 * order)); return np.fft.irfft(X, len(x))


def bp_fast(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= (1 / (1 + (lo / np.maximum(f, 1)) ** 4)) * (1 / (1 + (f / hi) ** 4)); return np.fft.irfft(X, len(x))


def env_adsr(L, a, r):
    e = np.ones(L); A = int(a * SR); R = int(r * SR)
    if A: e[:A] = np.linspace(0, 1, A)
    if R: e[-R:] *= np.linspace(1, 0, R) ** 2
    return e


def whoosh(d=0.8, up=True, gain=0.35):
    L = int(d * SR); x = rng.standard_normal(L)
    t = np.linspace(0, 1, L)
    sweep = np.where(up, 300 + 3500 * t ** 2, 3800 - 3500 * t ** 0.5)
    # time-varying LP via blockwise filtering
    y = np.zeros(L); blk = 1024
    for i in range(0, L, blk):
        y[i:i + blk] = bp_fast(x[i:i + blk], 150, float(sweep[min(i, L - 1)]))
    e = np.sin(np.pi * t) ** 1.5
    return y * e * gain


def power_down(d=1.1, gain=0.5):
    L = int(d * SR); t = np.arange(L) / SR
    f = 320 * np.exp(-t * 2.6) + 38
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = 0.6 * np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.1 * np.sign(np.sin(ph))
    return lp_fast(y, 1800) * np.exp(-t * 1.2) * env_adsr(L, 0.01, 0.3) * gain


def thud(f0=58, d=0.6, gain=0.6):
    L = int(d * SR); t = np.arange(L) / SR
    f = f0 * (1 + 1.5 * np.exp(-t * 30))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
    y += lp_fast(rng.standard_normal(L), 400) * np.exp(-t * 25) * 0.4
    return y * gain


def gust(d=3.0, gain=0.25):
    L = int(d * SR); t = np.linspace(0, 1, L)
    x = bp_fast(rng.standard_normal(L), 200, 1600)
    mod = 0.6 + 0.4 * np.sin(2 * np.pi * 1.3 * t * d) * np.sin(2 * np.pi * 0.37 * t * d)
    return x * mod * np.sin(np.pi * t) ** 0.7 * gain


def ambience(d, gain=0.05):
    L = int(d * SR); x = lp_fast(rng.standard_normal(L), 700)
    return x * env_adsr(L, 0.4, 0.4) * gain


def squeak(d=0.28, gain=0.12):
    L = int(d * SR); t = np.arange(L) / SR
    f = 2600 + 400 * np.sin(2 * np.pi * 18 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env_adsr(L, 0.01, 0.12) * gain


def roll(d, gain=0.05):
    L = int(d * SR); x = bp_fast(rng.standard_normal(L), 80, 900)
    return x * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * np.arange(L) / SR)) * env_adsr(L, 0.3, 0.2) * gain


def tok(f0=900, gain=0.25, d=0.12):
    L = int(d * SR); t = np.arange(L) / SR
    return (np.sin(2 * np.pi * f0 * t) * 0.6 + np.sin(2 * np.pi * f0 * 1.5 * t) * 0.3) * np.exp(-t * 40) * gain


def pop(gain=0.18):
    L = int(0.09 * SR); t = np.arange(L) / SR
    f = 500 + 1400 * np.exp(-t * 60)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35) * gain


def chime(gain=0.22):
    """Bright two-note 'correct' chime."""
    L = int(0.7 * SR); t = np.arange(L) / SR; y = np.zeros(L)
    for k, (f, t0) in enumerate(((1046.5, 0.0), (1568.0, 0.09))):
        a = int(t0 * SR); tt = t[: L - a]
        y[a:] += (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 6) * (1 - np.exp(-tt * 400))
    return y * gain * 0.5


SFX = {"chime": chime, "whoosh": whoosh, "power_down": power_down, "thud": thud, "gust": gust, "ambience": ambience,
       "squeak": squeak, "roll": roll, "tok": tok, "pop": pop}


def music(cfg):
    """Soft synth pad + pluck arpeggio + light kick; original, generated from chord numbers."""
    bpm = cfg.get("bpm", 96); beat = 60 / bpm
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G (MIDI)
    mtof = lambda m: 440 * 2 ** ((m - 69) / 12)
    out = np.zeros(n); t = np.arange(n) / SR
    bar = 4 * beat
    for bi in range(int(DUR / bar) + 1):
        ch = chords[bi % 4]; s0 = int(bi * bar * SR); L = int(bar * SR)
        seg = np.zeros(L); tt = np.arange(L) / SR
        for m in ch:
            for det in (-0.12, 0.12):
                f = mtof(m) * 2 ** (det / 12)
                seg += (2 * ((tt * f) % 1) - 1) * 0.06
        seg = lp_fast(seg, 900) * env_adsr(L, 0.25, 0.35)
        # pluck arpeggio, 8ths
        for k in range(8):
            m = ch[k % 3] + 12 * (1 + (k // 3) % 2)
            a = int(k * beat / 2 * SR); Lp = int(beat / 2 * SR)
            tp = np.arange(Lp) / SR
            seg[a:a + Lp] += np.sin(2 * np.pi * mtof(m) * tp) * np.exp(-tp * 9) * 0.05
        # bass + soft kick on 1 and 3
        seg += np.sin(2 * np.pi * mtof(ch[0] - 24) * tt) * 0.07 * env_adsr(L, 0.05, 0.3)
        for k in (0, 2):
            a = int(k * beat * SR); Lk = int(0.25 * SR); tk = np.arange(Lk) / SR
            seg[a:a + Lk] += np.sin(2 * np.pi * (50 + 90 * np.exp(-tk * 35)) * tk) * np.exp(-tk * 12) * 0.22
        e = min(n, s0 + L) - s0
        if e > 0: out[s0:s0 + e] += seg[:e]
    # automation: duck holes (e.g. the stop) and the outro
    g = np.ones(n)
    for d in cfg.get("dropouts", []):
        t0 = t_of(d); a = int(t0 * SR); b = int((t0 + d["dur"]) * SR); r = int(d.get("ramp", 0.6) * SR)
        g[a:b] = 0; g[b:b + r] = np.minimum(g[b:b + r], np.linspace(0, 1, len(g[b:b + r])))
        pre = int(0.08 * SR); g[max(0, a - pre):a] *= np.linspace(1, 0, min(pre, a))
    fi = int(0.6 * SR); g[:fi] *= np.linspace(0, 1, fi)
    fo = int(1.0 * SR); g[-fo:] *= np.linspace(1, 0, fo)
    return out * g * cfg.get("gain", 1.0)


cfg = ep.get("audio", {})
mus = music(cfg.get("music", {}))
fx = np.zeros(n)
for c in [c for c in cfg.get("sfx", []) if t_of(c) < SFX_BEFORE] + EXTRA_SFX:
    y = SFX[c["type"]](**c.get("args", {}))
    a = int(t_of(c) * SR)
    e = min(n, a + len(y))
    if e > a: fx[a:e] += y[:e - a]
voice, vsr = sf.read(NARR)
if voice.ndim > 1: voice = voice.mean(1)
assert vsr == SR
v = np.zeros(n); v[:min(n, len(voice))] = voice[:n]
# side-chain style ducking of the music under the voice
venv = np.sqrt(np.maximum(lp_fast(v ** 2, 6), 0) + 1e-9)
duck = 1 - 0.55 * np.clip(venv / 0.08, 0, 1)
mix_mono = v + mus * duck * 0.55 + fx
# a little width: music/fx slightly decorrelated L/R
L = v + (mus * duck * 0.55) * 0.95 + fx * 0.9
R = v + np.roll(mus * duck * 0.55, 240) * 0.95 + np.roll(fx, 120) * 0.9
st = np.stack([L, R], 1)
RAW = os.path.join(os.path.dirname(OUTP), os.path.basename(OUTP).replace(".wav", "_raw.wav"))
sf.write(RAW, st, SR, subtype="FLOAT")
out = OUTP
os.system(f'ffmpeg -y -loglevel error -i "{RAW}" -af "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000" -ar 48000 -t {DUR} "{out}"')
os.system(f'ffmpeg -y -loglevel error -i "{out}" -af apad=whole_dur={DUR} -t {DUR} -ar 48000 "{out}.pad.wav" && mv "{out}.pad.wav" "{out}"')
print("wrote", out)
