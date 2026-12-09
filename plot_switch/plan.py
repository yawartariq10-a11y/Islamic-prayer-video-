"""Turn the recorded narration into the shot timeline.

    python3 plot_switch/plan.py episodes/<slug>   -> build/timeline.json

Shot cuts follow the narration (build/narration_timing.json); "pin" entries in
episode.json can force a cut to an exact time (e.g. the vote card at 55.0 s).
Events are word cues: {"name", "shot", "word", "nth"} -> shot-relative seconds.
"""
import json, os, re, sys
ep_dir = sys.argv[1]
B = os.path.join(ep_dir, "build")
ep = json.load(open(os.path.join(ep_dir, "episode.json")))
nt = json.load(open(os.path.join(B, "narration_timing.json")))
words = json.load(open(os.path.join(B, "words.json")))["words"]
fps, total = ep["format"]["fps"], ep["format"]["frames"]
HANDLE = ep.get("render_handle_frames", 12)
segs = nt["segments"]
starts = [s["start"] for s in segs]
for seg_def in ep["segments"]:
    if "pin_start" in seg_def:
        i = [s["id"] for s in segs].index(seg_def["id"]); starts[i] = seg_def["pin_start"]
shots = {}
for i, s in enumerate(segs):
    f0 = round(starts[i] * fps)
    f1 = round(starts[i + 1] * fps) if i + 1 < len(segs) else total
    shots[s["shot"]] = {"id": s["id"], "start": f0 / fps, "end": f1 / fps, "f0": f0, "f1": f1,
                        "frames": f1 - f0, "render_frames": f1 - f0 + HANDLE}
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
for ev in ep.get("events", []):
    hits = [w for w in words if norm(w["w"]) == norm(ev["word"])]
    w = hits[ev.get("nth", 0)]
    t = w["start"] + ev.get("offset", 0.0)
    if ev.get("absolute"):
        shots[ev["shot"]][ev["name"]] = round(t, 3)
    else:
        shots[ev["shot"]][ev["name"]] = round(t - shots[ev["shot"]]["start"], 3)
json.dump({"fps": fps, "frames": total, "shots": shots}, open(os.path.join(B, "timeline.json"), "w"), indent=1)
for k, v in shots.items():
    print(k, {kk: vv for kk, vv in v.items() if kk not in ("id",)})
