"""Quiz ending: append a timed A/B quiz after an episode's explainer without touching the explainer.

The explainer is reused frame-for-frame and sample-for-sample up to quiz.start (the old vote card is
dropped). Each question shows the question and both answers at once, plays the 5-second countdown GIF
once while the host reads the question, then at exactly question_s removes the timer and highlights the
correct answer in green with a check mark for reveal_s. An end card asks viewers to comment their score.

    .venv/bin/python plot_switch/quiz.py voice  episodes/<slug>   # TTS lines -> build/quiz/quiz_voice.wav
    python3          plot_switch/quiz.py words  episodes/<slug>   # whisper word timings (system python)
    .venv/bin/python plot_switch/quiz.py track  episodes/<slug>   # lip-sync + audio mix for the long cut
    .venv/bin/python plot_switch/quiz.py render episodes/<slug> [--start F --end F]
    .venv/bin/python plot_switch/quiz.py finish episodes/<slug>   # captions + encode

All settings live in episode.json -> "quiz".
"""
import json, math, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cmd, ep_dir = sys.argv[1], sys.argv[2]
ep_dir = os.path.abspath(ep_dir)
B = os.path.join(ep_dir, "build"); Q = os.path.join(B, "quiz"); os.makedirs(Q, exist_ok=True)
EP = json.load(open(os.path.join(ep_dir, "episode.json")))
QZ = EP["quiz"]
FPS = 30
T0 = float(QZ["start"])
QS, RS, ES = float(QZ["question_s"]), float(QZ["reveal_s"]), float(QZ["end_s"])
NQ = len(QZ["questions"])
DUR = T0 + NQ * (QS + RS) + ES
F0, N = int(round(T0 * FPS)), int(round(DUR * FPS))
SR = 48000


def q_start(i):          # absolute start time of question i
    return T0 + i * (QS + RS)


def say_text(s):         # what the voice reads (typographic apostrophes -> plain)
    return s.replace("’", "'")


def lines():
    """Spoken lines: (abs start, display text, spoken text, latest allowed end)."""
    out = []
    for i, q in enumerate(QZ["questions"]):
        out.append((q_start(i) + QZ.get("voice_offset_s", 0.25), q["q"], say_text(q.get("say", q["q"])), q_start(i) + QS - 0.15))
    te = q_start(NQ)
    out.append((te + 0.3, QZ["end_text"], QZ.get("end_say", QZ["end_text"]), te + ES - 0.4))
    return out


# ------------------------------------------------------------------------------------------- voice
def cmd_voice():
    import numpy as np, soundfile as sf
    from kokoro_onnx import Kokoro
    MODELS = os.environ.get("KOKORO_DIR", "/tmp/claude-0/s/061833475621/scratchpad/models")
    k = Kokoro(os.path.join(MODELS, "kokoro-v1.0.onnx"), os.path.join(MODELS, "voices-v1.0.bin"))
    voice = EP["voice"]["preset"]
    base = json.load(open(os.path.join(B, "narration_timing.json")))["speed"]   # same pace as the explainer

    def say(text, speed):
        ph = k.tokenizer.phonemize(text, "en-us")
        a, sr = k.create(ph, voice=voice, speed=speed, is_phonemes=True)
        a = np.asarray(a, np.float32); idx = np.where(np.abs(a) > 0.01)[0]
        return a[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.08 * sr)], sr

    rel = DUR - T0
    total = np.zeros(int(rel * 24000) + 1, np.float32); timing = []
    for (ts, disp, spoken, latest) in lines():
        sp = base
        while True:
            a, sr = say(spoken, sp)
            if ts + len(a) / sr <= latest or sp >= 1.25: break
            sp += 0.03
        if ts + len(a) / sr > latest:
            raise SystemExit(f"line too long for its slot: {spoken!r}")
        i0 = int((ts - T0) * sr); total[i0:i0 + len(a)] += a
        timing.append({"start": round(ts, 3), "end": round(ts + len(a) / sr, 3), "speed": round(sp, 2), "text": spoken})
        print(f"{ts:6.2f}-{ts + len(a) / sr:6.2f}  speed {sp:.2f}  {spoken}")
    total = total / np.max(np.abs(total)) * 0.89
    tmp = os.path.join(Q, "quiz_voice_24k.wav"); sf.write(tmp, total, 24000)
    out = os.path.join(Q, "quiz_voice.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af",
                    "aresample=48000:resampler=soxr,highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,loudnorm=I=-15:TP=-1.5:LRA=9",
                    "-ar", "48000", "-t", str(rel), out], check=True)
    qv, _ = sf.read(out)
    if qv.ndim > 1: qv = qv.mean(1)
    # match the explainer narration's speech level (RMS over voiced samples)
    nar, _ = sf.read(os.path.join(B, "narration.wav"))
    if nar.ndim > 1: nar = nar.mean(1)
    def vrms(x):
        e = np.abs(x); thr = 0.02; v = x[e > thr]; return np.sqrt(np.mean(v ** 2)) if len(v) else 1
    qv = qv * (vrms(nar[: int(T0 * SR)]) / vrms(qv))
    qv = np.pad(qv, (0, max(0, int(rel * SR) - len(qv))))[: int(rel * SR)]
    sf.write(out, qv.astype(np.float32), SR)
    full = np.concatenate([nar[: int(T0 * SR)], qv])
    sf.write(os.path.join(Q, "narration_full.wav"), full.astype(np.float32), SR)
    json.dump(timing, open(os.path.join(Q, "quiz_voice_timing.json"), "w"), indent=1)
    print("quiz voice ->", out, f"({rel:.1f} s); full narration {len(full) / SR:.1f} s")


# ------------------------------------------------------------------------------------------- words
def _norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower().replace("’", "'"))


def cmd_words():
    import difflib, whisper
    m = whisper.load_model("small.en")
    r = m.transcribe(os.path.join(Q, "quiz_voice.wav"), word_timestamps=True, language="en", fp16=False)
    hw = [{"w": w["word"].strip(), "start": w["start"] + T0, "end": w["end"] + T0} for s in r["segments"] for w in s["words"]]
    words, cues = [], []
    for (ts, disp, spoken, latest) in lines():
        sw = spoken.split(); dw = disp.split()
        assert len(sw) == len(dw), (spoken, disp)
        win = [w for w in hw if ts - 0.3 <= w["start"] <= latest + 0.3]
        sm = difflib.SequenceMatcher(a=[_norm(x) for x in sw], b=[_norm(w["w"]) for w in win], autojunk=False)
        tm = [None] * len(sw)
        for blk in sm.get_matching_blocks():
            for j in range(blk.size):
                tm[blk.a + j] = (win[blk.b + j]["start"], win[blk.b + j]["end"])
        # fill unmatched words by interpolation between neighbours
        known = [i for i, x in enumerate(tm) if x]
        if not known:
            raise SystemExit(f"whisper found none of: {spoken!r}")
        for i in range(len(sw)):
            if tm[i] is None:
                lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
                a = tm[lo][1] if lo is not None else ts
                b = tm[hi][0] if hi is not None else a + 0.3
                span = (b - a) / ((hi if hi is not None else len(sw)) - (lo if lo is not None else -1))
                s0 = a + span * (i - (lo if lo is not None else -1) - 1)
                tm[i] = (s0, s0 + span)
        ws = [{"w": d, "start": round(t[0], 3), "end": round(t[1], 3)} for d, t in zip(dw, tm)]
        words += [{"w": s, "start": w["start"], "end": w["end"]} for s, w in zip(sw, ws)]
        cues += chunk(ws, latest)
        print(f"{sum(1 for x in sm.get_matching_blocks() for _ in range(x.size))}/{len(sw)} words matched: {spoken}")
    base = json.load(open(os.path.join(B, "words.json")))["words"]
    full = [w for w in base if w["start"] < T0] + words
    json.dump({"words": full}, open(os.path.join(Q, "words_full.json"), "w"), indent=1)
    json.dump({"quiz_words": words, "cues": cues}, open(os.path.join(Q, "quiz_words.json"), "w"), indent=1)
    print("quiz words ->", len(words), "cues ->", len(cues))


def chunk(ws, latest):
    """Balanced 2-4 word caption chunks (DP), same feel as the explainer's captions."""
    WEAK = {"the", "a", "an", "and", "of", "to", "in", "at", "on", "is", "if", "you", "do", "does", "what", "which", "how", "when", "would", "out"}
    def cost(ch):
        c = {1: 3.2, 2: 0, 3: 0.2, 4: 1.6, 5: 9}.get(len(ch), 99)
        if _norm(ch[-1]["w"]) in WEAK and ch[-1]["w"][-1] not in ".?!,": c += 4
        return c
    phrases, cur = [], []
    for w in ws:
        cur.append(w)
        if w["w"][-1] in ",.?!": phrases.append(cur); cur = []
    if cur: phrases.append(cur)
    chunks = []
    for ph in phrases:
        n = len(ph); best = [0.0] + [1e9] * n; prev = [0] * (n + 1)
        for j in range(1, n + 1):
            for k in range(1, 6):
                if j - k >= 0 and best[j - k] + cost(ph[j - k:j]) < best[j]:
                    best[j] = best[j - k] + cost(ph[j - k:j]); prev[j] = j - k
        cuts, j = [], n
        while j > 0: cuts.append((prev[j], j)); j = prev[j]
        chunks += [ph[a:b] for a, b in reversed(cuts)]
    out = []
    for i, ch in enumerate(chunks):
        nxt = chunks[i + 1][0]["start"] if i + 1 < len(chunks) else latest
        out.append({"start": ch[0]["start"], "end": round(min(nxt, ch[-1]["end"] + 0.5, latest), 3), "words": ch})
    return out


# ------------------------------------------------------------------------------------------- track + audio
def cmd_track():
    py = os.path.join(ROOT, ".venv", "bin", "python")
    extra = {"brows": [q_start(i) + QS + 0.03 for i in range(NQ)] + [q_start(NQ) + 0.2],
             "points": [],
             # gestures: present the two answers while the question runs, point at the reveal, explain on the end card
             "gestures": [g for i in range(NQ) for g in ({"pose": "present", "t0": q_start(i), "t1": q_start(i) + QS},
                                                          {"pose": "point", "t0": q_start(i) + QS, "t1": q_start(i) + QS + RS})]
                         + [{"pose": "explain", "t0": q_start(NQ), "t1": q_start(NQ) + 5.0}]}
    json.dump(extra, open(os.path.join(Q, "perf_extra.json"), "w"))
    env = dict(os.environ, LIPSYNC_NARRATION=os.path.join(Q, "narration_full.wav"), LIPSYNC_WORDS=os.path.join(Q, "words_full.json"),
               LIPSYNC_FRAMES=str(N), LIPSYNC_OUT=os.path.join(Q, "presenter_track_full.json"), LIPSYNC_EXTRA=os.path.join(Q, "perf_extra.json"))
    subprocess.run([py, os.path.join(ROOT, "plot_switch", "lipsync.py"), ep_dir], check=True, env=env)
    # quiz SFX: whoosh in, a soft tick on each second, chime on the reveal, pop for the end card
    sfx = []
    for i in range(NQ):
        t = q_start(i)
        sfx.append({"type": "whoosh", "at": max(T0, t - 0.15), "args": {"d": 0.45, "gain": 0.16}})
        sfx += [{"type": "tok", "at": t + s, "args": {"f0": 1250, "gain": 0.12, "d": 0.08}} for s in range(1, int(QS))]
        sfx.append({"type": "chime", "at": t + QS, "args": {"gain": 0.3}})
    sfx.append({"type": "whoosh", "at": q_start(NQ) - 0.15, "args": {"d": 0.5, "gain": 0.18}})
    sfx.append({"type": "pop", "at": q_start(NQ) + 0.15, "args": {"gain": 0.2}})
    json.dump(sfx, open(os.path.join(Q, "sfx.json"), "w"), indent=1)
    env = dict(os.environ, AUDIO_DUR=str(DUR), AUDIO_NARRATION=os.path.join(Q, "narration_full.wav"),
               AUDIO_OUT=os.path.join(Q, "mix_full.wav"), AUDIO_SFX_BEFORE=str(T0), AUDIO_EXTRA_SFX=os.path.join(Q, "sfx.json"))
    subprocess.run([py, os.path.join(ROOT, "plot_switch", "audio.py"), ep_dir], check=True, env=env)
    # splice: the explainer's own finished mix up to T0 (unchanged), then the long mix's quiz section
    import numpy as np, soundfile as sf
    a, _ = sf.read(os.path.join(B, "mix.wav")); b, _ = sf.read(os.path.join(Q, "mix_full.wav"))
    s0 = int(T0 * SR); xf = int(0.02 * SR)
    out = np.concatenate([a[:s0], b[s0:int(DUR * SR)]], 0)
    ramp = np.linspace(0, 1, xf)[:, None]
    out[s0 - xf:s0] = a[s0 - xf:s0] * (1 - ramp) + b[s0 - xf:s0] * ramp      # 20 ms seam, music is phase-continuous
    sf.write(os.path.join(Q, "mix_quiz.wav"), out.astype(np.float32), SR, subtype="FLOAT")
    print("quiz mix ->", os.path.join(Q, "mix_quiz.wav"), f"{len(out) / SR:.3f} s")


# ------------------------------------------------------------------------------------------- render
def cmd_render(start, end):
    import numpy as np, cv2
    from PIL import Image, ImageSequence
    sys.path.insert(0, os.path.join(ROOT, "plot_switch"))
    import gfx
    from presenter import make_rig
    H, W = 1920, 1080
    YELLOW = (1.0, 0.80, 0.10); WHITE = (1, 1, 1); INK = (0.02, 0.03, 0.06)
    GREEN = (0.20, 0.78, 0.38); GREEN_HI = (0.45, 1.0, 0.55); NAVY = (0.07, 0.09, 0.20); EDGE = (0.62, 0.66, 0.86)
    PURPLE = (0.36, 0.25, 0.72)
    track = json.load(open(os.path.join(Q, "presenter_track_full.json")))["frames"]
    cues = json.load(open(os.path.join(Q, "quiz_words.json")))["cues"]
    rig = make_rig(os.path.join(ep_dir, "presenter"))
    sc, px, py = EP["presenter_place"]["base"][:3]
    gif = [np.asarray(f.convert("RGBA")) for f in ImageSequence.Iterator(Image.open(os.path.join(ROOT, QZ["timer_gif"])))]
    gdur = [f.info.get("duration", 100) for f in ImageSequence.Iterator(Image.open(os.path.join(ROOT, QZ["timer_gif"])))]
    gstart = np.concatenate([[0], np.cumsum(gdur)]) / 1000.0           # GIF frame start times (s)
    assert abs(gstart[-1] - QS) < 1e-6, f"countdown GIF lasts {gstart[-1]} s, expected {QS}"
    stars = gfx.stars(9, 520)
    _glow = {}
    def glow_layer(key, center, radius, color, sigma):
        """Big soft glows are expensive to blur: build each once, on a downscaled canvas."""
        if key not in _glow:
            sm = np.zeros((H // 4, W // 4, 4), np.float32)
            cv2.circle(sm, (center[0] // 4, center[1] // 4), radius // 4, (*color, 1), -1, cv2.LINE_AA)
            sm = cv2.GaussianBlur(sm, (0, 0), sigma / 4)
            _glow[key] = cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR)
        return _glow[key]
    TIMER = 260; CX = 505                                                 # content centre (clear of the right rail)

    def greedy(s, size, font, maxw):
        out, cur = [], ""
        for w in s.split():
            t = (cur + " " + w).strip()
            if gfx.text_width(t, size, font) <= maxw or not cur: cur = t
            else: out.append(cur); cur = w
        return out + [cur]

    def wrap(s, size, font, maxw):
        """Fewest lines that fit, then the narrowest width that keeps that count (balanced, no orphan word)."""
        n = len(greedy(s, size, font, maxw)); lo, hi = 100, maxw
        while hi - lo > 4:
            mid = (lo + hi) / 2
            if len(greedy(s, size, font, mid)) <= n: hi = mid
            else: lo = mid
        return greedy(s, size, font, hi)

    def check_mark(c, cx, cy, r, color, width):
        pts = [(cx - 0.45 * r, cy + 0.02 * r), (cx - 0.12 * r, cy + 0.36 * r), (cx + 0.5 * r, cy - 0.34 * r)]
        gfx.poly(c, pts, color, width)

    def answer_card(c, y0, key, text, state, k_pop):
        """state: 'neutral' or 'correct'. k_pop: 0..1 pop animation progress."""
        s = 1.0 + 0.05 * math.sin(math.pi * min(1, k_pop)) if state == "correct" else 1.0
        x0, x1, h = 80, 930, 130
        cxm, cym = (x0 + x1) / 2, y0 + h / 2
        X0, X1 = cxm - (x1 - x0) / 2 * s, cxm + (x1 - x0) / 2 * s
        Y0, Y1 = cym - h / 2 * s, cym + h / 2 * s
        if state == "correct":
            key = ("card", int(y0))
            if key not in _glow:                      # blur only the card's neighbourhood, once
                pad = 60; gl = np.zeros((h + 2 * pad, x1 - x0 + 2 * pad, 4), np.float32)
                cv2.rectangle(gl, (pad - 6, pad - 6), (pad + x1 - x0 + 6, pad + h + 6), (*GREEN_HI, 0.9), -1)
                _glow[key] = (cv2.GaussianBlur(gl, (0, 0), 18) * 0.9, x0 - pad, int(y0) - pad)
            g, gx, gy = _glow[key]
            gfx.over(c, g, gx, gy)
            gfx.rounded_rect(c, X0, Y0, X1, Y1, 40, GREEN, 0.98, border=(GREEN_HI, 6))
            cv2.circle(c, (int(X0 + 72 * s), int(cym)), int(42 * s), (1, 1, 1, 1), -1, cv2.LINE_AA)
            check_mark(c, X0 + 72 * s, cym, 42 * s, GREEN, max(6, int(10 * s)))
        else:
            gfx.rounded_rect(c, X0, Y0, X1, Y1, 40, NAVY, 0.94, border=(EDGE, 4))
            cv2.circle(c, (int(X0 + 72), int(cym)), 42, (0.24, 0.28, 0.48, 1), -1, cv2.LINE_AA)
            gfx.text(c, key, X0 + 72, cym + 2, 56, "Montserrat-Black", WHITE, anchor="mm")
        size = 56
        while gfx.text_width(text, size, "Montserrat-ExtraBold") > (X1 - X0) - 190: size -= 2
        gfx.text(c, text, X0 + 140 * s, cym + 2, int(size * s), "Montserrat-ExtraBold", WHITE, anchor="lm")

    def sparkles(c, cx, cy, tt, seed):
        if not (0 <= tt < 0.8): return
        rng = np.random.default_rng(seed)
        for _ in range(22):
            ang = rng.uniform(0, 2 * math.pi); sp = rng.uniform(260, 560)
            d = sp * (1 - (1 - min(1, tt / 0.8)) ** 3)
            x, y = cx + math.cos(ang) * d * 1.6, cy + math.sin(ang) * d * 0.55
            a = max(0.0, 1 - tt / 0.8)
            col = [GREEN_HI, YELLOW, WHITE][rng.integers(0, 3)]
            r = int(rng.uniform(5, 10) * (1 - 0.4 * tt))
            cv2.circle(c, (int(x), int(y)), r, (col[0] * a, col[1] * a, col[2] * a, a), -1, cv2.LINE_AA)

    def header(c, t, i, revealed_upto):
        gfx.text(c, "QUICK QUIZ", CX, 214, 46, "Montserrat-Black", YELLOW, anchor="mm", stroke=6, stroke_color=INK, tracking=4)
        for j in range(NQ):                                               # progress pips
            x = CX - (NQ - 1) * 34 + j * 68; y = 272
            if j < revealed_upto:
                cv2.circle(c, (x, y), 15, (*GREEN, 1), -1, cv2.LINE_AA)
            elif j == i:
                r = int(15 + 3 * (0.5 + 0.5 * math.sin(t * 7)))
                cv2.circle(c, (x, y), r, (*YELLOW, 1), -1, cv2.LINE_AA)
            else:
                cv2.circle(c, (x, y), 14, (0.55, 0.6, 0.8, 1), 3, cv2.LINE_AA)
        if i < NQ:
            gfx.text(c, f"{i + 1}/{NQ}", CX + (NQ - 1) * 34 + 70, 272, 34, "Montserrat-ExtraBold", WHITE, anchor="lm")

    def caption(c, t):
        for cp in cues:
            if cp["start"] - 0.02 <= t < cp["end"]:
                full = " ".join(w["w"] for w in cp["words"]); size = 80
                while gfx.text_width(full, size, "Montserrat-BlackItalic") > 820: size -= 2
                k = gfx.back_out((t - cp["start"]) / 0.16)
                x = 540 - gfx.text_width(full, size, "Montserrat-BlackItalic") / 2
                for w in cp["words"]:
                    col = YELLOW if (w["start"] - 0.02 <= t < w["end"] + 0.05) else WHITE
                    gfx.text(c, w["w"], x, 1182, size, "Montserrat-BlackItalic", col, anchor="lm", stroke=8, stroke_color=INK,
                             alpha=min(1, k) * (1.0 if w["start"] - 0.02 <= t else 0.92))
                    x += gfx.text_width(w["w"] + " ", size, "Montserrat-BlackItalic")
                return

    def frame(f):
        t = f / FPS
        c = np.roll(stars, int((t - T0) * 14) % W, axis=1).copy()
        i = int((t - T0) // (QS + RS))
        if i < NQ:
            q = QZ["questions"][i]
            lt = t - q_start(i)                      # local time in this question
            lf = f - int(round(q_start(i) * FPS))    # local frame
            revealed = lf >= int(round(QS * FPS))
            # soft glow behind the timer / reveal
            gl = glow_layer("g" if revealed else "p", (CX, 670), 240, GREEN if revealed else PURPLE, 90)
            gfx.over(c, gl * (0.45 + 0.1 * math.sin(t * 4)))
            header(c, t, i, i + (1 if revealed else 0))
            # question panel: on screen from the first frame, with a quick scale pop
            kq = gfx.back_out(lf / 5.0)
            qs = 0.94 + 0.06 * min(1.0, kq)
            fs = 56
            ql = wrap(q["q"], fs, "Montserrat-Black", 780)
            while len(ql) > 3: fs -= 4; ql = wrap(q["q"], fs, "Montserrat-Black", 780)
            # fixed slots: panel 300-524, timer 540-800, answers 824-954 / 972-1102, caption 1182, host below
            y0, y1 = 300, 524
            cyq = (y0 + y1) / 2; hq = (y1 - y0) * qs
            gfx.rounded_rect(c, CX - 425 * qs, cyq - hq / 2, CX + 425 * qs, cyq + hq / 2, 34, (1, 1, 1), 0.97, border=(YELLOW, 6))
            lh = fs * 1.12
            for j, ln in enumerate(ql):
                gfx.text(c, ln, CX, cyq + (j - (len(ql) - 1) / 2) * lh * qs, int(fs * qs), "Montserrat-Black", INK, anchor="mm")
            ty = 540                                  # timer slot top
            if not revealed:
                gi = int(np.searchsorted(gstart, lf / FPS, side="right") - 1)    # GIF frame for this video frame
                gi = min(max(gi, 0), len(gif) - 1)
                beat = math.exp(-((lf / FPS) % 1.0) * 9)
                size = int(TIMER * (1 + 0.05 * beat))
                g = cv2.resize(gif[gi], (size, size), interpolation=cv2.INTER_AREA)
                gfx.over(c, gfx.from_rgba8(g), int(CX - size / 2), int(ty + TIMER / 2 - size / 2))
            ay = 824
            for j, key in enumerate("AB"):
                st = "correct" if revealed and q["correct"] == key else "neutral"
                kp = (lf - QS * FPS) / 6.0 if st == "correct" else 0
                answer_card(c, ay + j * 148, key, q[key], st, kp)
            if revealed:
                j = "AB".index(q["correct"])
                sparkles(c, 505, ay + j * 148 + 65, lt - QS, 100 + i)
        else:
            lt = t - q_start(NQ); lf = f - int(round(q_start(NQ) * FPS))
            gfx.over(c, glow_layer("y", (CX, 640), 300, YELLOW, 110) * 0.35)
            header(c, t, NQ, NQ)
            k = gfx.back_out(lf / 6.0)
            gfx.text(c, "HOW DID YOU DO?", CX, 380, 62, "Montserrat-Black", WHITE, anchor="mm", stroke=7, stroke_color=INK, scale=0.85 + 0.15 * min(1, k))
            # speech bubble with the score slot
            bx0, by0, bx1, by1 = CX - 300, 450, CX + 300, 720
            bob = 6 * math.sin(lt * 3.2)
            gfx.rounded_rect(c, bx0, by0 + bob, bx1, by1 + bob, 60, (1, 1, 1), 0.98, border=(YELLOW, 8))
            gfx.fill_poly(c, [(CX - 120, by1 + bob - 4), (CX - 40, by1 + bob - 4), (CX - 150, by1 + bob + 70)], (1, 1, 1))
            gfx.text(c, "? / 5" if NQ == 5 else f"? / {NQ}", CX, (by0 + by1) / 2 + bob, 150, "Montserrat-Black", INK, anchor="mm")
            lines_ = wrap(QZ["end_text"], 66, "Montserrat-Black", 820)
            for j, ln in enumerate(lines_):
                kk = gfx.back_out((lf - 4 - 3 * j) / 6.0)
                if kk > 0:
                    gfx.text(c, ln, CX, 880 + 84 * j, 66, "Montserrat-Black", YELLOW if j == len(lines_) - 1 else WHITE, anchor="mm",
                             stroke=8, stroke_color=INK, alpha=min(1, kk), scale=0.9 + 0.1 * min(1, kk))
        # presenter (same placement, shadow and rig as the explainer)
        fr = rig.frame(track[f])
        w_, h_ = int(round(fr.shape[1] * sc)), int(round(fr.shape[0] * sc))
        fr = cv2.resize(fr, (w_, h_), interpolation=cv2.INTER_AREA)
        pl = gfx.from_rgba8(fr)
        sh = cv2.GaussianBlur(pl[..., 3], (0, 0), 14); shadow = np.zeros_like(pl); shadow[..., 3] = sh * 0.45
        gfx.over(c, shadow, int(px) + 14, int(py) + 8); gfx.over(c, pl, int(px), int(py))
        caption(c, t)
        return gfx.to_rgb8(c)

    out = os.path.join(Q, "frames"); os.makedirs(out, exist_ok=True)
    import time; t0 = time.time()
    for k, f in enumerate(range(max(F0, start), min(N, end))):
        p = os.path.join(out, f"{f + 1:04d}.png")
        if os.path.exists(p): continue
        cv2.imwrite(p, frame(f)[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])
        if k % 60 == 0: print(f"quiz frame {f + 1} ({time.time() - t0:.0f}s)", flush=True)


# ------------------------------------------------------------------------------------------- finish
def srt_ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"


def parse_srt(path):
    out = []
    for blk in open(path).read().strip().split("\n\n"):
        ls = blk.strip().split("\n")
        a, b = ls[1].split(" --> ")
        tt = lambda s: int(s[:2]) * 3600 + int(s[3:5]) * 60 + float(s[6:].replace(",", "."))
        out.append((tt(a), tt(b), " ".join(ls[2:])))
    return out


def cmd_finish():
    cues = json.load(open(os.path.join(Q, "quiz_words.json")))["cues"]
    base = [c for c in parse_srt(os.path.join(ep_dir, "captions.srt")) if c[0] < T0 - 1e-6]
    allc = [(a, min(b, T0), s) for a, b, s in base] + [(c["start"], c["end"], " ".join(w["w"] for w in c["words"])) for c in cues]
    with open(os.path.join(ep_dir, QZ["captions"]), "w") as fh:
        for i, (a, b, s) in enumerate(allc, 1):
            fh.write(f"{i}\n{srt_ts(a)} --> {srt_ts(b)}\n{s}\n\n")
    # frame list: explainer frames 1..F0 from build/frames, quiz frames after
    al = os.path.join(Q, "all"); os.makedirs(al, exist_ok=True)
    for f in range(N):
        src = os.path.join(B, "frames", f"{f + 1:04d}.png") if f < F0 else os.path.join(Q, "frames", f"{f + 1:04d}.png")
        assert os.path.exists(src), src
        dst = os.path.join(al, f"{f + 1:04d}.png")
        if os.path.lexists(dst): os.remove(dst)
        os.symlink(src, dst)
    out = os.path.join(ep_dir, QZ["output"])
    orig = os.path.join(ep_dir, EP["slug"] + ".mp4")
    assert os.path.abspath(out) != os.path.abspath(orig), "would overwrite the original cut"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-framerate", "30", "-start_number", "1",
                    "-i", os.path.join(al, "%04d.png"), "-i", os.path.join(Q, "mix_quiz.wav"), "-map", "0:v", "-map", "1:a",
                    "-frames:v", str(N), "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-profile:v", "high", "-level", "4.2", "-r", "30", "-g", "60", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-t", f"{DUR:.3f}", "-movflags", "+faststart", out], check=True)
    print("wrote", out, f"{DUR:.3f} s, {N} frames; captions -> {QZ['captions']} ({len(allc)} cues)")


if __name__ == "__main__":
    if cmd == "voice": cmd_voice()
    elif cmd == "words": cmd_words()
    elif cmd == "track": cmd_track()
    elif cmd == "render":
        a = sys.argv
        s = int(a[a.index("--start") + 1]) if "--start" in a else 0
        e = int(a[a.index("--end") + 1]) if "--end" in a else 10 ** 9
        cmd_render(s, e)
    elif cmd == "finish": cmd_finish()
    elif cmd == "info": print(json.dumps({"start": T0, "duration": DUR, "frames": N, "first_quiz_frame": F0}))
    else: raise SystemExit(__doc__)
