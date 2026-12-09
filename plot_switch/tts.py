"""Record the narration for an episode with a Kokoro preset voice.

    .venv/bin/python plot_switch/tts.py episodes/<slug>

Reads episode.json, synthesises each segment sentence by sentence, places every
segment inside its time slot (start + lead-in) and writes:
    build/narration.wav         48 kHz mono, exactly duration_s long
    build/narration_timing.json sentence start/end times
Raises if a segment cannot fit its slot without rushing (speed > 1.12).
"""
import json, os, re, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

MODELS = os.environ.get("KOKORO_DIR", "/tmp/claude-0/s/061833475621/scratchpad/models")
ep_dir = sys.argv[1]
ep = json.load(open(os.path.join(ep_dir, "episode.json")))
build = os.path.join(ep_dir, "build"); os.makedirs(build, exist_ok=True)
k = Kokoro(os.path.join(MODELS, "kokoro-v1.0.onnx"), os.path.join(MODELS, "voices-v1.0.bin"))
voice, base_speed = ep["voice"]["preset"], ep["voice"].get("speed", 1.0)
SR_OUT = 48000

def say(sentence, fixes, speed):
    ph = k.tokenizer.phonemize(sentence, "en-us")
    for key, val in (fixes or {}).items():
        if key in sentence:
            ph = ph.replace(k.tokenizer.phonemize(key, "en-us").rstrip(".?!"), val)
    a, sr = k.create(ph, voice=voice, speed=speed, is_phonemes=True)
    a = np.asarray(a, dtype=np.float32)
    # trim silence the model leaves at the edges
    idx = np.where(np.abs(a) > 0.01)[0]
    a = a[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.08 * sr)]
    return a, sr

DUR = ep["format"]["duration_s"]
total = np.zeros(int(DUR * 24000) + 1, np.float32)
segs = ep["segments"]
sents = [[x for x in re.split(r"(?<=[.?!])\s+", g["text"].strip()) if x] for g in segs]
# minimum pauses: inside a segment, after each segment (override with "pause_after")
INTRA, BETWEEN, LEAD0, TAIL = 0.14, 0.30, 0.12, 0.30
speed = base_speed
while True:
    clips = [[say(x, g.get("phoneme_fix"), speed) for x in ss] for g, ss in zip(segs, sents)]
    pauses = []  # (kind, min)
    for gi, g in enumerate(segs):
        pauses += [INTRA] * (len(sents[gi]) - 1)
        if gi < len(segs) - 1:
            pauses.append(g.get("pause_after", BETWEEN))
    speech = sum(len(a) / sr for cs in clips for a, sr in cs)
    spare = DUR - LEAD0 - TAIL - speech - sum(pauses)
    if spare >= 0 or speed > 1.10:
        break
    speed += 0.02
if spare < 0:
    raise SystemExit(f"narration is {-spare:.2f}s too long even at speed {speed:.2f}: trim the script")
scale = 1 + spare / sum(pauses)          # stretch every pause evenly into the spare time
pauses = [p * scale for p in pauses]
t, pi, timing = LEAD0, 0, []
for gi, g in enumerate(segs):
    st = []
    for si, (a, sr) in enumerate(clips[gi]):
        i0 = int(t * sr); total[i0:i0 + len(a)] += a[: len(total) - i0]
        st.append({"text": sents[gi][si], "start": round(t, 3), "end": round(t + len(a) / sr, 3)})
        t += len(a) / sr
        if pi < len(pauses) and (si < len(clips[gi]) - 1 or gi < len(segs) - 1):
            t += pauses[pi]; pi += 1
    timing.append({"id": g["id"], "shot": g["shot"], "sentences": st})
# shot cuts land 0.2 s before each segment's first word (first shot starts at 0)
for gi, tm in enumerate(timing):
    tm["start"] = 0.0 if gi == 0 else round(tm["sentences"][0]["start"] - 0.2, 3)
for gi, tm in enumerate(timing):
    tm["end"] = timing[gi + 1]["start"] if gi + 1 < len(timing) else float(DUR)
    print(f"{tm['id']:9s} shot {tm['start']:6.2f}-{tm['end']:6.2f}  speech {tm['sentences'][0]['start']:6.2f}-{tm['sentences'][-1]['end']:6.2f}  (target {segs[gi]['start']}-{segs[gi]['end']})")
print(f"speed {speed:.2f}, pause scale {scale:.2f}")
timing = {"speed": round(speed, 2), "pause_scale": round(scale, 3), "segments": timing}
peak = np.max(np.abs(total)); total = total / peak * 0.89
tmp = os.path.join(build, "narration_24k.wav"); sf.write(tmp, total, 24000)
out = os.path.join(build, "narration.wav")
os.system(f'ffmpeg -y -loglevel error -i "{tmp}" -af "aresample=48000:resampler=soxr,highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,loudnorm=I=-15:TP=-1.5:LRA=9" -ar 48000 -t {ep["format"]["duration_s"]} "{out}"')
json.dump(timing, open(os.path.join(build, "narration_timing.json"), "w"), indent=1)
print("wrote", out)
