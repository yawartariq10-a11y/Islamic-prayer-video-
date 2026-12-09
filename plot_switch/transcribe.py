"""Word-level timestamps of the finished narration (QA + caption/lip-sync timing).

    python3 plot_switch/transcribe.py episodes/<slug>   -> build/words.json
Uses openai-whisper (system Python). Words are aligned to the script text so the
captions keep the script's spelling, while times come from the audio.
"""
import json, os, re, sys, difflib
import whisper
ep_dir = sys.argv[1]
ep = json.load(open(os.path.join(ep_dir, "episode.json")))
m = whisper.load_model(os.environ.get("WHISPER_MODEL", "small.en"))
r = m.transcribe(os.path.join(ep_dir, "build", "narration.wav"), word_timestamps=True, language="en",
                 initial_prompt=" ".join(s["text"] for s in ep["segments"]))
heard = [w for s in r["segments"] for w in s["words"]]
script = " ".join(s["text"] for s in ep["segments"]).split()
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
a, b = [norm(w["word"]) for w in heard], [norm(w) for w in script]
sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
out = [None] * len(script)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
        for k in range(j2 - j1):
            out[j1 + k] = (heard[i1 + k]["start"], heard[i1 + k]["end"])
    elif tag == "replace":   # merge spans
        s0, e0 = heard[i1]["start"], heard[i2 - 1]["end"]
        for k in range(j2 - j1):
            out[j1 + k] = (s0 + (e0 - s0) * k / (j2 - j1), s0 + (e0 - s0) * (k + 1) / (j2 - j1))
# fill any gaps by interpolation
for i, v in enumerate(out):
    if v is None:
        p = next((out[j][1] for j in range(i - 1, -1, -1) if out[j]), 0.0)
        n = next((out[j][0] for j in range(i + 1, len(out)) if out[j]), p + 0.3)
        out[i] = (p, n)
words = [{"w": w, "start": round(s, 3), "end": round(e, 3)} for w, (s, e) in zip(script, out)]
ratio = sm.ratio()
json.dump({"text_heard": r["text"].strip(), "match_ratio": round(ratio, 4), "words": words},
          open(os.path.join(ep_dir, "build", "words.json"), "w"), indent=1)
print("heard:", r["text"].strip()); print("script match ratio", round(ratio, 4))
