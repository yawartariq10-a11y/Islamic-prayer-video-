"""Automated review of a finished Plot Switch episode.

    python3 plot_switch/qa.py episodes/<slug>     -> <ep>/qa_report.md, <ep>/qa_contact_sheet.png, <ep>/qa_face_sheet.png

Checks: container (duration, frames, size, fps, audio), loudness, narration vs script
(fresh transcription of the MP4), caption sync and safe zone, vote card on screen for the
last 5 s with both choices, the corner label on every sampled frame (or on none when turned off), and face consistency of the host.
"""
import difflib, json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

ep_dir = sys.argv[1]
B = os.path.join(ep_dir, "build")
ep = json.load(open(os.path.join(ep_dir, "episode.json")))
tl = json.load(open(os.path.join(B, "timeline.json")))
DUR = float(ep["format"]["duration_s"]); NF = int(round(DUR * 30))   # explainer length (a quiz ending is checked by qa_quiz.py)
mp4 = os.path.join(ep_dir, ep["slug"] + ".mp4")
rows, fails = [], []


def check(name, ok, detail):
    rows.append(f"| {'PASS' if ok else 'FAIL'} | {name} | {detail} |")
    if not ok: fails.append(name)


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)


# 1. container ------------------------------------------------------------------
pr = json.loads(sh(f'ffprobe -v error -count_frames -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,nb_read_frames,sample_rate,channels:format=duration -of json "{mp4}"').stdout)
v = [s for s in pr["streams"] if s["codec_type"] == "video"][0]
a = [s for s in pr["streams"] if s["codec_type"] == "audio"]
dur = float(pr["format"]["duration"])
check("Duration", abs(dur - DUR) < 0.05, f"{dur:.3f} s")
check("Frame count", int(v["nb_read_frames"]) == NF, f"{v['nb_read_frames']} frames")
check("Dimensions", (v["width"], v["height"]) == (1080, 1920), f"{v['width']}x{v['height']}")
check("Frame rate", v["r_frame_rate"] == "30/1", v["r_frame_rate"])
check("Audio stream", bool(a), f"{a[0]['codec_name']} {a[0]['sample_rate']} Hz {a[0]['channels']} ch" if a else "missing")
lo = sh(f'ffmpeg -hide_banner -i "{mp4}" -af ebur128=peak=true -f null -').stderr
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", lo); P = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", lo)
Iv = float(I[-1]) if I else -99
check("Loudness", -16.5 < Iv < -12.5, f"{Iv} LUFS integrated, true peak {P[-1] if P else '?'} dBFS")

# 2. narration ------------------------------------------------------------------
import whisper
m = whisper.load_model(os.environ.get("WHISPER_MODEL", "small.en"))
r = m.transcribe(mp4, word_timestamps=True, language="en")
heard = [w for s in r["segments"] for w in s["words"]]
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
script = " ".join(s["text"] for s in ep["segments"]).split()
homophones = {"breaks": "brakes", "pole": "pull", "a": "a"}
hw = [homophones.get(norm(w["word"]), norm(w["word"])) for w in heard]
ratio = difflib.SequenceMatcher(a=hw, b=[norm(w) for w in script], autojunk=False).ratio()
check("Narration matches script (fresh transcription of the MP4)", ratio >= 0.95, f"match ratio {ratio:.3f}")
last_end = heard[-1]["end"] if heard else 0
check("Last line not rushed / not cut", last_end <= DUR - 0.15, f"speech ends at {last_end:.2f} s")
with open(os.path.join(ep_dir, "build", "qa_transcript.txt"), "w") as f:
    f.write(r["text"].strip())

# 3. captions -------------------------------------------------------------------
words = json.load(open(os.path.join(B, "words.json")))["words"]
def parse_srt(p):
    cues = []
    for blk in open(p).read().strip().split("\n\n"):
        L = blk.splitlines(); a_, b_ = L[1].split(" --> ")
        ts = lambda x: int(x[:2]) * 3600 + int(x[3:5]) * 60 + float(x[6:].replace(",", "."))
        txt = " ".join(L[2:])
        for src, dst in ep.get("caption_display", {}).items():   # numerals on screen -> spoken words
            txt = txt.replace(dst, src)
        cues.append((ts(a_), ts(b_), txt))
    return cues
cues = parse_srt(os.path.join(ep_dir, "captions.srt"))
wi, worst, bad = 0, 0.0, []
for (s, e, txt) in cues:
    n = len(txt.split())
    ws = words[wi:wi + n]; wi += n
    d0 = abs(s - ws[0]["start"]); worst = max(worst, d0)
    if d0 > 0.1 or e < ws[-1]["end"] - 0.05: bad.append(txt)
check("Caption text = script", " ".join(c[2] for c in cues).split() == script, f"{len(cues)} cues, {sum(len(c[2].split()) for c in cues)} words")
check("Caption timing vs spoken words", not bad, f"max start offset {worst*1000:.0f} ms" + (f"; off: {bad[:3]}" if bad else ""))
ovl = [i for i in range(len(cues) - 1) if cues[i][1] > cues[i + 1][0] + 1e-3]
check("Caption cues do not overlap", not ovl, f"{len(ovl)} overlaps")
# also: does the fresh transcription of the MP4 agree with caption timing?
hs = [(homophones.get(norm(w["word"]), norm(w["word"])), w["start"]) for w in heard]
sm = difflib.SequenceMatcher(a=[x[0] for x in hs], b=[norm(w["w"]) for w in words], autojunk=False)
offs = [abs(hs[i1 + k][1] - words[j1 + k]["start"]) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag == "equal" for k in range(i2 - i1)]
check("Caption timing vs the MP4's own audio", np.median(offs) < 0.08 and np.percentile(offs, 95) < 0.2,
      f"median {np.median(offs)*1000:.0f} ms, 95th pct {np.percentile(offs,95)*1000:.0f} ms")

# 4. frames: label, vote card, safe zones ---------------------------------------------
F = lambda i: Image.open(os.path.join(B, "frames", f"{i:04d}.png")).convert("RGB")
lab_ok = 0; samples = list(range(1, NF + 1, 30))
for i in samples:
    reg = np.asarray(F(i).crop((56, 204, 300, 238))).astype(int)
    lab_ok += ((reg.min(2) > 200).sum() > 150)
if ep.get("label"):
    check(f"{ep['label']!r} label on screen", lab_ok == len(samples), f"{lab_ok}/{len(samples)} sampled frames")
else:
    check("Corner label off (episode.json label: null)", lab_ok == 0, f"label found on {lab_ok}/{len(samples)} sampled frames")
if "vote_card" in tl["shots"]:   # episodes with a quiz ending have no vote card
    vs = tl["shots"]["vote_card"]["f0"]
    def card_border(img, y, col):
        px = np.asarray(img.crop((924, y, 932, y + 200))).astype(int).reshape(-1, 3)  # right border (icons overlap the left)
        return (np.abs(px - np.array(col)).sum(1) < 120).mean() > 0.3
    vf = [vs + 1, vs + 75, NF]
    okA = all(card_border(F(i), 500, (255, 158, 38)) for i in vf); okB = all(card_border(F(i), 806, (64, 178, 255)) for i in vf)
    check("Vote card: both choices visible for the whole final 5 s", okA and okB and abs(vs / 30 - 55.0) < 1e-6,
          f"cards from {vs/30:.2f} s to {DUR:.2f} s; A = {ep['vote']['choices']['A']!r}, B = {ep['vote']['choices']['B']!r}")
    check("Vote results not invented", ep["vote"].get("results") is None, "results: null (awaiting real counts)")

# 5. face consistency + sheets -------------------------------------------------------
ref = Image.open(os.path.join(ep_dir, "presenter", "dr_glitch_reference.png")).convert("RGBA")
def face_box(t):
    # matches compose: base placement unless in the presenter_globe shot
    s = tl["shots"]["presenter_globe"]
    big = s["start"] + 0.8 <= t <= s["end"] - 0.6
    sc, px, py = ep["presenter_place"]["big" if big else "base"][:3]
    return sc, px, py, s["start"] <= t <= s["end"]
def gray(im): return np.asarray(im.convert("L")).astype(np.float32)
scores, tiles = [], []
_rc = json.load(open(os.path.join(ep_dir, "presenter", "rig_config.json"))) if os.path.exists(os.path.join(ep_dir, "presenter", "rig_config.json")) else {}
REG = tuple(_rc.get("face_region", (395, 190, 660, 360)))   # brows/eyes/nose/cheeks (excludes mouth); reference px
TILE = _rc.get("face_tile", (330, 150, 730, 560))
_trk = json.load(open(os.path.join(B, "presenter_track.json")))["frames"]
for i in range(15, NF, 60):
    # compare neutral poses only: blinks, the lean/point and brow reactions are meant to differ
    while i < 1799 and (_trk[i]["blink"] > 0.1 or _trk[i]["point"] > 0.15 or _trk[i].get("brow", 0) > 0.15
                       or len(_trk[i].get("poses", {})) > 1):
        i += 3
    t = i / 30; sc, px, py, trans = face_box(t)
    if trans and not (tl["shots"]["presenter_globe"]["start"] + 0.8 <= t <= tl["shots"]["presenter_globe"]["end"] - 0.6):
        continue
    r0 = ref.crop(REG); r0 = r0.resize((int(r0.width * sc), int(r0.height * sc)), Image.LANCZOS)
    rg = gray(r0.convert("RGB")); ra = np.asarray(r0)[..., 3] > 250
    fr = F(i + 1); best = 1e9
    x0, y0 = int(px + REG[0] * sc), int(py + REG[1] * sc)
    G = gray(fr.crop((x0 - 24, y0 - 24, x0 + rg.shape[1] + 24, y0 + rg.shape[0] + 24)))
    for dy in range(0, 49, 2):
        for dx in range(0, 49, 2):
            d = np.abs(G[dy:dy + rg.shape[0], dx:dx + rg.shape[1]] - rg)[ra].mean()
            best = min(best, d)
    scores.append(best)
    tiles.append(fr.crop((int(px + TILE[0] * sc), int(py + TILE[1] * sc), int(px + TILE[2] * sc), int(py + TILE[3] * sc))).resize((180, 184)))
check("Host face matches the reference (brows/eyes/nose, mouth excluded)", max(scores) < 14,
      f"mean abs diff {np.mean(scores):.1f}, worst {max(scores):.1f} (0-255 gray, {len(scores)} samples)")
track = json.load(open(os.path.join(B, "presenter_track.json")))["frames"]
op = np.array([f["open"] for f in track]); bl = np.array([f["blink"] for f in track]); pt = np.array([f["point"] for f in track])
nar = json.load(open(os.path.join(B, "narration_timing.json")))
speaking = np.zeros(NF, bool)
for sgm in nar["segments"]:
    for s_ in sgm["sentences"]: speaking[int(s_["start"] * 30):int(s_["end"] * 30)] = True
check("Lip-sync: mouth moves with speech, closes in silence",
      op[speaking].mean() > 3 * max(op[~speaking].mean(), 0.01),
      f"mean opening {op[speaking].mean():.2f} while speaking vs {op[~speaking].mean():.2f} in pauses")
check("Blink, point and reaction present", (bl > 0.9).sum() >= 8 and pt.max() > 0.95 and max(f["brow"] for f in track) > 0.9,
      f"{int((np.diff((bl > 0.9).astype(int)) == 1).sum())} blinks, point max {pt.max():.2f}, reaction brow max {max(f['brow'] for f in track):.2f}")
if any("vis" in f for f in track):  # sprite rig: real mouth shapes and gesture poses
    from collections import Counter
    vc = Counter(max(f["vis"], key=f["vis"].get) for f in track); pc = Counter(max(f["poses"], key=f["poses"].get) for f in track)
    shut = np.array([max(f["vis"], key=f["vis"].get) == "closed" for f in track])
    check("Mouth shapes: several in use, lips closed in pauses", len([k for k in vc if vc[k] > 15]) >= 4 and shut[~speaking].mean() > 0.8,
          f"{dict(vc)}; closed {shut[~speaking].mean():.0%} of pause frames")
    check("Gesture poses used while explaining", len([k for k in pc if pc[k] > 30]) >= 3, str(dict(pc)))
sheet = Image.new("RGB", (180 * 10, 184 * ((len(tiles) + 9) // 10)), (20, 20, 20))
for k, tile in enumerate(tiles): sheet.paste(tile, ((k % 10) * 180, (k // 10) * 184))
sheet.save(os.path.join(ep_dir, "qa_face_sheet.png"))
cs = Image.new("RGB", (216 * 10, 384 * 3), (0, 0, 0)); d = ImageDraw.Draw(cs)
for k, i in enumerate(np.linspace(1, NF, 30).astype(int)):
    cs.paste(F(i).resize((216, 384)), ((k % 10) * 216, (k // 10) * 384)); d.text(((k % 10) * 216 + 6, (k // 10) * 384 + 6), f"{(i-1)/30:.1f}s", fill=(255, 255, 0))
cs.save(os.path.join(ep_dir, "qa_contact_sheet.png"))

rep = ["# QA report: " + ep["title"], "", f"File: `{os.path.basename(mp4)}`", "", "| Result | Check | Detail |", "|---|---|---|"] + rows + [
    "", "Visual sheets: `qa_contact_sheet.png` (one frame every 2 s), `qa_face_sheet.png` (host face every 2 s).",
    "", "Fresh transcription of the MP4: `build/qa_transcript.txt`.", "",
    ("**All checks passed.**" if not fails else "**Failed:** " + ", ".join(fails))]
open(os.path.join(ep_dir, "qa_report.md"), "w").write("\n".join(rep) + "\n")
print("\n".join(rows)); print("FAILS:", fails)
