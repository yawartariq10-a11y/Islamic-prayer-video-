"""Audio-driven lip-sync + performance track for the presenter rig.

    .venv/bin/python plot_switch/lipsync.py episodes/<slug>   -> build/presenter_track.json

Mouth shapes come from the finished narration:
  * each word's phonemes (the TTS voice's own phonemiser) are spread over the word's
    audio span (build/words.json, from the transcription of narration.wav),
  * phonemes map to visemes (open, width),
  * the narration's loudness envelope gates and scales the opening, so silence closes the mouth,
  * a critically damped spring smooths the result.
Blinks, the point, the reaction and body motion come from "performance" cues in episode.json.
"""
import json, math, os, random, re, sys
import numpy as np
import soundfile as sf

ep_dir = sys.argv[1]
B = os.path.join(ep_dir, "build")
ep = json.load(open(os.path.join(ep_dir, "episode.json")))
tl = json.load(open(os.path.join(B, "timeline.json")))
# overrides let a longer cut (e.g. explainer + quiz) reuse this engine on its own narration and words
NARR = os.environ.get("LIPSYNC_NARRATION", os.path.join(B, "narration.wav"))
words = json.load(open(os.environ.get("LIPSYNC_WORDS", os.path.join(B, "words.json"))))["words"]
OUT = os.environ.get("LIPSYNC_OUT", os.path.join(B, "presenter_track.json"))
EXTRA = json.load(open(os.environ["LIPSYNC_EXTRA"])) if os.environ.get("LIPSYNC_EXTRA") else {}
FPS = tl["fps"]
N = int(os.environ.get("LIPSYNC_FRAMES", tl["frames"]))

try:
    from kokoro_onnx.tokenizer import Tokenizer
    tok = Tokenizer()
    phon = lambda w: tok.phonemize(w, "en-us")
except Exception:  # fallback: letters as rough phonemes
    phon = lambda w: w.lower()

# viseme table: (open 0..1, width 0..1 ; 1 = wide/neutral, low = rounded)
V = {}
for c in "ɑɔaæʌɐ": V[c] = (1.0, 1.0)
for c in "ɛe": V[c] = (0.7, 1.0)
for c in "ɪiᵻ": V[c] = (0.45, 1.0)
for c in "oʊuɜɚ": V[c] = (0.6, 0.45)
for c in "wɹ": V[c] = (0.3, 0.4)
for c in "mbp": V[c] = (0.0, 0.95)
for c in "fv": V[c] = (0.12, 0.95)
for c in "θð": V[c] = (0.25, 1.0)
for c in "szʃʒʧʤtdnlkɡŋhjɾʔ": V[c] = (0.28, 0.95)

# loudness envelope of the narration (per frame)
audio, sr = sf.read(NARR)
if audio.ndim > 1: audio = audio.mean(1)
hop = sr // FPS
audio = np.pad(audio, (0, max(0, N * hop - len(audio))))
env = np.array([np.sqrt(np.mean(audio[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(N)])
env = env / np.percentile(env[env > 1e-3], 95)
env = np.clip(env, 0, 1.2)
# the same envelope at 120 Hz, run through an attack/release follower so it never flickers frame to frame
hr = sr // 120
nr = int(N / FPS * 120) + 120
a120 = np.pad(audio, (0, max(0, nr * hr - len(audio))))
e120 = np.sqrt(np.array([np.mean(a120[i * hr:(i + 1) * hr] ** 2) for i in range(nr)]) + 1e-12)
e120 = np.clip(e120 / np.percentile(e120[e120 > 1e-3], 95), 0, 1.2)
att, rel = 1 - np.exp(-1 / (0.025 * 120)), 1 - np.exp(-1 / (0.090 * 120))
ef = np.zeros_like(e120); cur = 0.0
for i, x in enumerate(e120):
    cur += (att if x > cur else rel) * (x - cur); ef[i] = cur

# phoneme targets at 120 Hz then sampled per frame
R = 120
tgt_open = np.zeros(int(N / FPS * R) + R); tgt_w = np.ones_like(tgt_open)
# sprite mouth shapes: 0 closed, 1 small (teeth just showing), 2 teeth (ee/eh), 3 wide (ah), 4 round (oo/oh/w)
CLS = {}
for c in "ɑɔaæʌɐ": CLS[c] = 3
for c in "ɛeɪiᵻ": CLS[c] = 2
for c in "oʊuɜɚwɹ": CLS[c] = 4
for c in "mbp": CLS[c] = 0
tgt_cls = np.zeros(len(tgt_open), int)
for w in words:
    ph = [c for c in phon(re.sub(r"[^A-Za-z0-9' -]", "", w["w"])) if c in V]
    if not ph: continue
    s, e = w["start"], max(w["end"], w["start"] + 0.08)
    # leave the first ~40 ms for lips to part
    step = (e - s) / len(ph)
    for k, c in enumerate(ph):
        a, b = int((s + k * step) * R), int((s + (k + 1) * step) * R) + 1
        o, wd = V[c]
        tgt_open[a:b] = np.maximum(tgt_open[a:b], o) if o > 0 else o
        tgt_w[a:b] = wd
        tgt_cls[a:b] = CLS.get(c, 1)

def spring(x, dt, omega):
    y = np.zeros_like(x); v = 0.0; cur = x[0]
    for i, t in enumerate(x):
        a = omega * omega * (t - cur) - 2 * omega * v
        v += a * dt; cur += v * dt; y[i] = cur
    return y

# loudness gates and scales the phoneme targets BEFORE smoothing, so the spring removes any flicker
ef = np.pad(ef, (0, max(0, len(tgt_open) - len(ef))))[:len(tgt_open)]
gate = np.clip((ef - 0.05) / 0.25, 0, 1)
tgt = tgt_open * (0.62 + 0.62 * np.clip(ef, 0, 1)) * gate
o_s = spring(tgt, 1 / R, 34.0); w_s = spring(tgt_w, 1 / R, 22.0)
# each video frame shows the average over its 1/30 s (like a camera shutter), not one instant
def per_frame(x):
    k = R // FPS
    x = np.pad(x, (0, max(0, N * k - len(x))))[:N * k]
    return x.reshape(N, k).mean(1)
open_f = np.clip(per_frame(o_s), 0, 1)

width_f = np.clip(per_frame(w_s), 0.35, 1.0)
fr_t = np.arange(N) / FPS

# ------------------------------------------------------------------ performance
P = ep.get("performance", {})
rnd = random.Random(P.get("seed", 1))
def shot_t(shot, key):
    s = tl["shots"][shot]; return s["start"] + s[key]

blink = np.zeros(N)
t = 1.2
blink_times = []
while t < N / FPS:
    blink_times.append(t); t += rnd.uniform(2.6, 4.8)
for c in P.get("extra_blinks", []):
    blink_times.append(shot_t(c["shot"], c["event"]) + c.get("offset", 0))
prof = [0.35, 0.8, 1.0, 0.75, 0.35, 0.1]
for bt in blink_times:
    f0 = int(bt * FPS)
    for k, v in enumerate(prof):
        if 0 <= f0 + k < N: blink[f0 + k] = max(blink[f0 + k], v)

def envelope(t0, rise, hold, fall):
    x = np.zeros(N)
    for i in range(N):
        tt = i / FPS - t0
        if tt < 0: continue
        if tt < rise: x[i] = 0.5 - 0.5 * math.cos(math.pi * tt / rise)
        elif tt < rise + hold: x[i] = 1
        elif tt < rise + hold + fall: x[i] = 0.5 + 0.5 * math.cos(math.pi * (tt - rise - hold) / fall)
    return x

point = np.zeros(N)
for c in P.get("points", []):
    point = np.maximum(point, envelope(shot_t(c["shot"], c["event"]) + c.get("offset", 0), 0.3, c.get("hold", 1.4), 0.45))

brow = np.zeros(N); lurch = np.zeros(N); tilt = np.zeros(N)
for c in P.get("reactions", []):
    t0 = shot_t(c["shot"], c["event"]) + c.get("offset", 0)
    brow = np.maximum(brow, envelope(t0, 0.12, c.get("hold", 1.0), 0.6))
    for i in range(N):
        tt = i / FPS - t0
        if tt >= 0:  # damped lurch toward east (screen right) and a little lean back
            lurch[i] += c.get("lurch_px", 26) * math.exp(-tt * 3.2) * math.sin(min(tt * 9, math.pi / 2) + max(0, tt - 0.17) * 6)
            tilt[i] += -1.6 * math.exp(-tt * 2.5) * math.sin(min(tt * 8, math.pi / 2))
for c in P.get("brows", []):
    brow = np.maximum(brow, 0.6 * envelope(shot_t(c["shot"], c["event"]) + c.get("offset", 0), 0.15, c.get("hold", 0.6), 0.4))
# absolute-time cues from LIPSYNC_EXTRA (used by appended sections such as the quiz)
for t0 in EXTRA.get("brows", []):
    brow = np.maximum(brow, 0.7 * envelope(t0, 0.12, 0.5, 0.4))
for t0 in EXTRA.get("points", []):
    point = np.maximum(point, envelope(t0, 0.3, 1.0, 0.45))

breath = np.sin(2 * math.pi * fr_t / 3.6)
bob = 2.0 * np.sin(2 * math.pi * fr_t / 3.6 + 0.6) + 1.5 * np.clip(env, 0, 1) * np.sin(2 * math.pi * fr_t * 1.7)

# ------------------------------------------------------------------ sprite mouth shapes (used when presenter/sprites exists)
VN = ["closed", "small", "teeth", "wide", "round"]
k4 = R // FPS
tc = np.pad(tgt_cls, (0, max(0, N * k4 - len(tgt_cls))))[:N * k4].reshape(N, k4)
cls = np.array([np.bincount(r, minlength=5).argmax() for r in tc])
cls[open_f < 0.10] = 0                                   # quiet or closing: lips together
cls[(cls == 3) & (open_f < 0.42)] = 2                    # a soft "ah" shows teeth, not the full open mouth
cls[(cls == 2) & (open_f < 0.2)] = 1
# no shape shorter than 2 frames: a 1-frame flash merges into the shape before it (closures get stretched instead)
for _ in range(2):
    for i in range(1, N - 1):
        if cls[i] != cls[i - 1] and cls[i] != cls[i + 1]:
            if cls[i] == 0: cls[i + 1] = 0
            else: cls[i] = cls[i - 1]
vis = []
for i in range(N):
    if i > 0 and cls[i] != cls[i - 1]:  # one in-between frame on every change
        vis.append({VN[cls[i - 1]]: 0.35, VN[cls[i]]: 0.65})
    else:
        vis.append({VN[cls[i]]: 1.0})

# ------------------------------------------------------------------ gesture poses
# explicit windows (episode.json performance.gestures and LIPSYNC_EXTRA gestures) win; otherwise the presenter
# gestures through longer spoken phrases, alternating poses, and rests in pauses. Points use the pointing pose.
pose = ["neutral"] * N
segs = []
for w in words:
    if segs and w["start"] - segs[-1][1] < 0.45: segs[-1][1] = w["end"]
    else: segs.append([w["start"], w["end"]])
cycle = P.get("gesture_cycle", ["present", "explain", "neutral", "explain", "present", "neutral"])
k = 0
for a, b in segs:
    if b - a < 1.6: continue
    g = cycle[k % len(cycle)]; k += 1
    for i in range(max(0, int((a - 0.15) * FPS)), min(N, int((b + 0.25) * FPS))): pose[i] = g
for i in range(N):
    if point[i] > 0.3: pose[i] = "point"
def shot_or_abs(c, key):
    return shot_t(c["shot"], c[key]) if "shot" in c else c[key]
for c in P.get("gestures", []) + EXTRA.get("gestures", []):
    t0 = shot_or_abs(c, "t0") + c.get("offset", 0); t1 = shot_or_abs(c, "t1") + c.get("offset", 0)
    for i in range(max(0, int(round(t0 * FPS))), min(N, int(round(t1 * FPS)))): pose[i] = c["pose"]
# minimum hold 1.0 s: shorter runs take the pose before them (points and explicit windows excepted)
i = 0
while i < N:
    j = i
    while j < N and pose[j] == pose[i]: j += 1
    if j - i < FPS and i > 0 and pose[i] not in ("point",) and j < N:
        for q in range(i, j): pose[q] = pose[i - 1]
    i = j
XP = 4  # crossfade frames between poses, with a small scale pop
poses = [{p: 1.0} for p in pose]; pop = np.zeros(N)
for i in range(1, N):
    if pose[i] != pose[i - 1]:
        for q in range(XP):
            j = i + q - XP // 2
            if 0 <= j < N:
                u = (q + 1) / (XP + 1); u = u * u * (3 - 2 * u)
                poses[j] = {pose[i - 1]: round(1 - u, 3), pose[i]: round(u, 3)}
                pop[j] = max(pop[j], math.sin(math.pi * (q + 1) / (XP + 1)))

frames = [{"open": round(float(open_f[i]), 3), "width": round(float(width_f[i]), 3), "blink": round(float(blink[i]), 3),
           "point": round(float(point[i]), 3), "brow": round(float(brow[i]), 3), "lurch_x": round(float(lurch[i]), 2),
           "tilt": round(float(tilt[i]), 3), "breath": round(float(breath[i]), 3), "bob": round(float(bob[i]), 2),
           "vis": vis[i], "poses": poses[i], "pop": round(float(pop[i]), 3)}
          for i in range(N)]
json.dump({"fps": FPS, "frames": frames}, open(OUT, "w"))
talk = (open_f > 0.08).mean()
from collections import Counter
print("mouth shapes", dict(Counter(VN[c] for c in cls)), "| poses", dict(Counter(pose)))
print(f"presenter track: {N} frames, mouth open {talk:.0%} of the time, {len(blink_times)} blinks, max point {point.max():.2f}")
