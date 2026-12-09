"""QA for the quiz cut: explainer intact, reveals on time, captions match the new speech, original untouched.

    python3 plot_switch/qa_quiz.py episodes/<slug>      -> episodes/<slug>/qa_quiz_report.md (+ qa_quiz_sheet.png)
"""
import difflib, json, os, re, subprocess, sys
import numpy as np
from PIL import Image

ep_dir = os.path.abspath(sys.argv[1]); B = os.path.join(ep_dir, "build"); Q = os.path.join(B, "quiz")
EP = json.load(open(os.path.join(ep_dir, "episode.json"))); QZ = EP["quiz"]
FPS, W, H = 30, 1080, 1920
T0, QS, RS, ES = QZ["start"], QZ["question_s"], QZ["reveal_s"], QZ["end_s"]
NQ = len(QZ["questions"]); DUR = T0 + NQ * (QS + RS) + ES; N = int(round(DUR * FPS)); F0 = int(round(T0 * FPS))
mp4 = os.path.join(ep_dir, QZ["output"]); orig = os.path.join(ep_dir, EP["slug"] + ".mp4")
rows, fails = [], []


def check(name, ok, detail):
    rows.append(f"| {'PASS' if ok else 'FAIL'} | {name} | {detail} |")
    if not ok: fails.append(name)
    print(rows[-1], flush=True)


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                        "stream=codec_type,width,height,r_frame_rate,nb_read_frames:format=duration", "-of", "json", p],
                       capture_output=True, text=True)
    return json.loads(r.stdout)


def frames(p, n):
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-i", p, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
    sz = W * H * 3
    for _ in range(n):
        b = pr.stdout.read(sz)
        if len(b) < sz: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    pr.stdout.close(); pr.wait()


def audio(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", "48000", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.float32)


# 1. container -------------------------------------------------------------------------------
pq = probe(mp4); v = [s for s in pq["streams"] if s["codec_type"] == "video"][0]
check("New MP4 is separate from the original", os.path.abspath(mp4) != os.path.abspath(orig) and os.path.exists(orig),
      f"{os.path.basename(mp4)} vs {os.path.basename(orig)}")
check("Duration", abs(float(pq["format"]["duration"]) - DUR) < 0.03, f"{float(pq['format']['duration']):.3f} s (expected {DUR:.3f})")
check("Frame count", int(v["nb_read_frames"]) == N, f"{v['nb_read_frames']} frames")
check("Dimensions / frame rate", (v["width"], v["height"], v["r_frame_rate"]) == (1080, 1920, "30/1"),
      f"{v['width']}x{v['height']} @ {v['r_frame_rate']}")
po = probe(orig); vo = [s for s in po["streams"] if s["codec_type"] == "video"][0]
dirty = subprocess.run(["git", "status", "--porcelain", orig], capture_output=True, text=True, cwd=ep_dir).stdout.strip()
check("Original cut untouched", abs(float(po["format"]["duration"]) - 60.0) < 0.03 and int(vo["nb_read_frames"]) == 1800 and not dirty,
      f"{os.path.basename(orig)}: {float(po['format']['duration']):.3f} s, {vo['nb_read_frames']} frames, git: {'modified' if dirty else 'unchanged'}")

# 2. explainer intact: every frame 0..F0-1 and the audio up to T0 ------------------------------
worst = 99.0
for i, (a, b) in enumerate(zip(frames(orig, F0), frames(mp4, F0))):
    mse = np.mean((a.astype(np.float32) - b.astype(np.float32)) ** 2)
    psnr = 99.0 if mse == 0 else 10 * np.log10(255 ** 2 / mse)
    worst = min(worst, psnr)
check("Explainer video identical to the original (frames 1-%d)" % F0, worst > 40, f"lowest PSNR {worst:.1f} dB over {F0} frames")
ao, aq = audio(orig), audio(mp4)
e = int((T0 - 0.05) * 48000)
d = ao[:e] - aq[:e]
snr = 10 * np.log10(np.sum(ao[:e] ** 2) / max(np.sum(d ** 2), 1e-12))
check("Explainer sound identical to the original (0-%.2f s)" % (T0 - 0.05), snr > 30, f"difference SNR {snr:.1f} dB")

def parse_srt(p):
    out = []
    for blk in open(p).read().strip().split("\n\n"):
        ls = blk.strip().split("\n"); a, b = ls[1].split(" --> ")
        tt = lambda s: int(s[:2]) * 3600 + int(s[3:5]) * 60 + float(s[6:].replace(",", "."))
        out.append((tt(a), tt(b), " ".join(ls[2:])))
    return out
c_orig = parse_srt(os.path.join(ep_dir, "captions.srt")); c_new = parse_srt(os.path.join(ep_dir, QZ["captions"]))
keep = [(c[0], round(min(c[1], T0), 3), c[2]) for c in c_orig if c[0] < T0 - 1e-6]  # last cue now ends where the quiz starts
check("Explainer captions unchanged", c_new[:len(keep)] == keep, f"{len(keep)} explainer cues carried over; vote cues dropped: {len(c_orig) - len(keep)}")

# 3. reveal timing from the encoded frames ----------------------------------------------------
want = set()
for i in range(NQ):
    s = F0 + i * int((QS + RS) * FPS)
    want |= {s, s + 1, s + 75, s + 149, s + 150, s + 151, s + 179}
want |= set(range(F0 + NQ * int((QS + RS) * FPS), N, 15)) | {N - 1}
grab = {}
timer_vis = np.zeros(N, bool)
for f, img in enumerate(frames(mp4, N)):
    if f < F0: continue
    box = img[600:760, 430:580]                      # digit + "SECONDS" inside the countdown GIF
    timer_vis[f] = (box.min(2) > 215).sum() > 250
    if f in want: grab[f] = img

def card(img, j):                                    # sample the right side of answer card j (A=0, B=1)
    y = 824 + j * 148 + 65
    return img[y - 20:y + 20, 820:900].reshape(-1, 3).mean(0)
def is_green(px): return px[1] > 150 and px[1] > px[0] + 60 and px[1] > px[2] + 40
def is_neutral(px): return px[1] < 80 and px[2] > px[0]

for i, q in enumerate(QZ["questions"]):
    s = F0 + i * int((QS + RS) * FPS); r = s + int(QS * FPS); j = "AB".index(q["correct"]); o = 1 - j
    on = timer_vis[s:r].sum(); off = timer_vis[r:s + int((QS + RS) * FPS)].sum()
    before = grab[r - 1]; at = grab[r]; hold = grab[s + 179]
    ok = (on == int(QS * FPS) and off == 0 and is_neutral(card(before, j)) and is_neutral(card(before, o))
          and is_green(card(at, j)) and is_neutral(card(at, o)) and is_green(card(hold, j)) and is_neutral(card(grab[s], 0)) and is_neutral(card(grab[s], 1)))
    check(f"Q{i + 1} reveal at exactly {QS:.0f} s ({q['correct']} = {q[q['correct']]!r})", ok,
          f"timer on {on}/{int(QS * FPS)} frames then off ({off} after); answers neutral until {(r - 1) / FPS:.3f} s, "
          f"{q['correct']} green from {r / FPS:.3f} s through {(s + 179) / FPS:.3f} s, other answer stays neutral")
end0 = F0 + NQ * int((QS + RS) * FPS)
bub = [grab[f][490:530, 250:320].reshape(-1, 3).mean(0) for f in range(end0, N, 15)]
# the end card's white bubble covers the timer's centre, so look at the timer ring's lower-right arc, which lies
# outside the bubble: it has bright pixels whenever the countdown is on screen, none on the end card
ring = lambda img: int((img[740:800, 540:640].max(2) > 150).sum())
ring_end = max(ring(grab[f]) for f in range(end0, N, 15))
ring_q = min(ring(grab[F0 + i * int((QS + RS) * FPS) + 75]) for i in range(NQ))
check(f"End card held {ES:.0f} s, no timer", all(px.min() > 200 for px in bub) and ring_end == 0 and ring_q > 0,
      f"score bubble on screen {end0 / FPS:.2f}-{N / FPS:.2f} s; timer ring pixels {ring_end} on the end card (vs >= {ring_q} mid-question)")

# 4. captions vs new speech -------------------------------------------------------------------
import whisper
_r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T0), "-i", mp4, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True)
seg = np.frombuffer(_r.stdout, np.float32)  # whisper expects 16 kHz
m = whisper.load_model("small.en")
res = m.transcribe(seg.astype(np.float32), word_timestamps=True, language="en", fp16=False)
heard = [(w["word"].strip(), w["start"] + T0) for s in res["segments"] for w in s["words"]]
norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower().replace("’", "'")).replace("five", "5")
script = [q["q"] for q in QZ["questions"]] + [QZ["end_text"]]
sw = [norm(w) for line in script for w in line.split()]; hw = [norm(w) for w, _ in heard]
ratio = difflib.SequenceMatcher(a=sw, b=hw, autojunk=False).ratio()
check("New speech matches the quiz script (fresh transcription of the MP4)", ratio > 0.9, f"match ratio {ratio:.3f}")
check("No vote line in the new section", not any(norm(w) in ("rings", "melts", "vote") for w, _ in heard),
      "no 'rings' / 'melts' heard after 55 s")
qc = c_new[len(keep):]
cw = [norm(w) for _, _, t in qc for w in t.split()]
check("Quiz captions = new speech text", cw == sw, f"{len(qc)} cues, {len(cw)} words")
# cue start vs the heard words (align caption words to heard words)
sm = difflib.SequenceMatcher(a=cw, b=hw, autojunk=False); idx = {}
for blk in sm.get_matching_blocks():
    for k in range(blk.size): idx[blk.a + k] = heard[blk.b + k][1]
offs, k = [], 0
for a, b, t in qc:
    if k in idx: offs.append(abs(a - idx[k]))
    k += len(t.split())
check("Quiz caption timing vs the MP4's audio", np.median(offs) < 0.15 and max(offs) < 0.35,
      f"median {np.median(offs) * 1000:.0f} ms, worst {max(offs) * 1000:.0f} ms over {len(offs)} cues")

# sheet --------------------------------------------------------------------------------------
tiles = []
for i in range(NQ):
    s = F0 + i * int((QS + RS) * FPS)
    for f in (s, s + 75, s + 149, s + 150):
        tiles.append(Image.fromarray(grab[f]).resize((216, 384)))
tiles.append(Image.fromarray(grab[end0]).resize((216, 384)))
sheet = Image.new("RGB", (216 * 4, 384 * 6), (20, 20, 20))
for k, t in enumerate(tiles): sheet.paste(t, ((k % 4) * 216, (k // 4) * 384))
sheet.save(os.path.join(ep_dir, "qa_quiz_sheet.png"))

with open(os.path.join(ep_dir, "qa_quiz_report.md"), "w") as fh:
    fh.write(f"# QA: {QZ['output']}\n\n{DUR:.1f} s, {N} frames. Explainer 0-{T0:.1f} s reused unchanged; quiz {T0:.1f}-{DUR:.1f} s.\n\n"
             "| Result | Check | Detail |\n|---|---|---|\n" + "\n".join(rows) + "\n\nSheet: `qa_quiz_sheet.png` (each row: question start, mid-countdown, last timer frame, reveal frame).\n")
print("FAILS:", fails)
