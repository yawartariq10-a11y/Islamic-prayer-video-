"""Generate the narration from episode.json, then derive every timing from the real audio.

1. Kokoro TTS for each narration line (cached in build/tts/).
2. Lines are trimmed and joined with the pauses set in episode.json into one WAV per shot,
   then the same voice chain and a single loudness gain are applied to all of them.
3. Whisper word timestamps on each shot WAV place the caption chunk boundaries ("|" in
   `display`), so captions follow the actual read.
4. Writes src/generated/<episode>/timing.json (shots, captions, sfx, total length) and out/<episode>/<name>.srt.

A line with "voice": "phone" is the caller's voice: same narrator preset, band-limited and lightly
crushed like a phone line, with a bed of line static.

Usage: python3 scripts/build_voice.py --episode ep02a [--whisper-model small.en] [--use-existing-vo]
"""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
_ap = argparse.ArgumentParser()
_ap.add_argument("--episode", default="ep01", help="folder name under episodes/")
_ap.add_argument("--whisper-model", default="small.en")
_ap.add_argument("--use-existing-vo", action="store_true",
                 help="skip TTS: use your own public/audio/<episode>/vo_<shot id>.wav files; line timing comes from Whisper")
ARGS = _ap.parse_args()
EPID = ARGS.episode
EP = json.loads((ROOT / "episodes" / EPID / "episode.json").read_text())
AUDIO = ROOT / "public/audio" / EPID
BUILD = ROOT / "build"
GEN = ROOT / "src/generated" / EPID
OUT = ROOT / "out" / EPID
for d in (AUDIO, BUILD / "tts", GEN, OUT):
    d.mkdir(parents=True, exist_ok=True)
SR = 48000
TARGET_LUFS = -16.0


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


PHONE_CHAIN = ("highpass=f=320,lowpass=f=3300,acompressor=threshold=-24dB:ratio=6:attack=3:release=60,"
               "acrusher=bits=10:mix=0.25:mode=log,equalizer=f=1800:t=q:w=1:g=4")


def tts_line(text, kokoro, voice_style, cfg, voice="narrator"):
    key = hashlib.sha1(json.dumps([text, cfg["blend"], cfg["speed"], cfg["lang"]]).encode()).hexdigest()[:16]
    raw = BUILD / "tts" / f"{key}.wav"
    if not raw.exists():
        a, sr = kokoro.create(text, voice=voice_style, speed=cfg["speed"], lang=cfg["lang"])
        sf.write(raw, a, sr)
    proc = BUILD / "tts" / f"{key}_48k.wav"
    if not proc.exists():
        # warm, clear voice chain: rumble cut, gentle low shelf, de-harsh, light compression
        run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af",
             "highpass=f=70,bass=g=2.5:f=140,equalizer=f=3200:t=q:w=1.2:g=1.5,"
             "equalizer=f=7500:t=q:w=2:g=-2,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,"
             "aresample=48000", "-ac", "1", str(proc)])
    if voice == "phone":
        ph = BUILD / "tts" / f"{key}_phone.wav"
        if not ph.exists():
            run(["ffmpeg", "-y", "-v", "error", "-i", str(proc), "-af", PHONE_CHAIN, "-ar", "48000", "-ac", "1", str(ph)])
        proc = ph
    a, _ = sf.read(proc)
    # trim silence at both ends (keep 30 ms of air)
    thr = 10 ** (-45 / 20) * np.max(np.abs(a))
    idx = np.where(np.abs(a) > thr)[0]
    pad = int(0.03 * SR)
    a = a[max(idx[0] - pad, 0): min(idx[-1] + pad, len(a))]
    if voice == "phone":  # faint line static under the caller
        rng = np.random.default_rng(len(a))
        a = a + rng.standard_normal(len(a)) * 0.004
    return a


def loudness(path):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1])


def norm_word(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def main():
    args = ARGS
    if args.use_existing_vo:
        return existing_vo(args)

    from kokoro_onnx import Kokoro
    cfg = EP["voice"]
    kokoro = Kokoro(str(ROOT / "models/kokoro-v1.0.onnx"), str(ROOT / "models/voices-v1.0.bin"))
    style = sum(w * kokoro.get_voice_style(v) for v, w in cfg["blend"].items())

    # ---- 1+2: per-shot narration files ----------------------------------------------------
    shot_audio = {}
    for shot in EP["shots"]:
        if not shot["lines"]:
            continue
        parts, lines = [], []
        cur = 0
        for ln in shot["lines"]:
            a = tts_line(ln["tts"], kokoro, style, cfg, ln.get("voice", "narrator"))
            lines.append({"start": cur / SR, "end": (cur + len(a)) / SR})
            parts.append(a)
            cur += len(a)
            gap = int(ln.get("pause_after", 0) * SR)
            parts.append(np.zeros(gap))
            cur += gap
        shot_audio[shot["id"]] = (np.concatenate(parts), lines)

    # one gain for all shots so the narrator stays at a constant level
    allvo = np.concatenate([a for a, _ in shot_audio.values()])
    sf.write(BUILD / "vo_all.wav", allvo, SR)
    gain = 10 ** ((TARGET_LUFS - loudness(BUILD / "vo_all.wav")) / 20)
    peak = np.max(np.abs(allvo)) * gain
    if peak > 0.95:
        gain *= 0.95 / peak
    for sid, (a, _) in shot_audio.items():
        sf.write(AUDIO / f"vo_{sid}.wav", (a * gain).astype(np.float32), SR)

    return finish(args, shot_audio)


def existing_vo(args):
    """Supplied voiceover: one WAV per narrated shot. Line starts/ends come from Whisper word timestamps."""
    import whisper
    model = whisper.load_model(args.whisper_model)
    shot_audio = {}
    for shot in EP["shots"]:
        if not shot["lines"]:
            continue
        path = AUDIO / f"vo_{shot['id']}.wav"
        if not path.exists():
            sys.exit(f"missing {path}")
        a, sr = sf.read(path, always_2d=True)
        a = a.mean(axis=1)
        dur = len(a) / sr
        r = model.transcribe(str(path), language="en", word_timestamps=True, fp16=False)
        words = [w for seg in r["segments"] for w in seg["words"]]
        starts, wi = [], 0
        for ln in shot["lines"]:
            tw = [norm_word(x) for x in ln["display"].replace("|", " ").split()][:2]
            def hit(k):  # first two words of the line must match in order
                return all(k + i < len(words) and norm_word(words[k + i]["word"])[:4] == tw[i][:4] for i in range(len(tw)))
            j = next((k for k in range(wi, len(words)) if hit(k)), None)
            starts.append(words[j]["start"] if j is not None else (starts[-1] + 0.5 if starts else 0.0))
            wi = (j + 1) if j is not None else wi
        lines = []
        for i, st in enumerate(starts):
            nxt = starts[i + 1] if i + 1 < len(starts) else dur
            ends = [w["end"] for w in words if st <= w["start"] < nxt]
            lines.append({"start": st, "end": max(ends) if ends else nxt})
        shot_audio[shot["id"]] = (np.zeros(int(dur * SR)), lines)
    return finish(args, shot_audio)


def finish(args, shot_audio):
    # ---- 3: whisper word timestamps --------------------------------------------------------
    import whisper
    model = whisper.load_model(args.whisper_model)
    words_by_shot, transcripts = {}, {}
    for sid in shot_audio:
        r = model.transcribe(str(AUDIO / f"vo_{sid}.wav"), language="en", word_timestamps=True, fp16=False)
        words_by_shot[sid] = [w for seg in r["segments"] for w in seg["words"]]
        transcripts[sid] = r["text"].strip()
        print(f"[whisper] {sid}: {transcripts[sid]}")

    # ---- 4: timeline ----------------------------------------------------------------------------
    timeline, captions, sfx = [], [], []
    t0 = 0.0
    for shot in EP["shots"]:
        sid = shot["id"]
        entry = {"id": sid, "scene": shot["scene"], "start": round(t0, 3)}
        if sid in shot_audio:
            a, lines = shot_audio[sid]
            vo_dur = len(a) / SR
            lead = shot.get("lead_in", 0.3)
            dur = lead + vo_dur + shot.get("tail", 0.5)
            entry.update(vo_file=f"audio/{EPID}/vo_{sid}.wav", vo_start=round(t0 + lead, 3), vo_duration=round(vo_dur, 3))
            words = words_by_shot[sid]
            abs_lines = []
            wi = 0
            for li, (ln, lt) in enumerate(zip(shot["lines"], lines)):
                abs_lines.append({"start": round(t0 + lead + lt["start"], 3), "end": round(t0 + lead + lt["end"], 3)})
                chunks = [c.strip() for c in ln["display"].split("|")]
                # chunk starts: first is the line start; later ones come from whisper
                starts = [lt["start"]]
                for c in chunks[1:]:
                    target = norm_word(c.split()[0])
                    found = None
                    for j in range(wi, len(words)):
                        w = words[j]
                        if w["start"] < lt["start"] - 0.05 or w["start"] > lt["end"]:
                            continue
                        if norm_word(w["word"])[:4] == target[:4]:
                            found = j
                            break
                    if found is None:
                        # fall back to a share of the line proportional to characters
                        done = sum(len(x) for x in chunks[: len(starts)])
                        frac = done / sum(len(x) for x in chunks)
                        starts.append(lt["start"] + frac * (lt["end"] - lt["start"]))
                        print(f"  ! no whisper match for '{c}' in {sid}; used proportional timing")
                    else:
                        starts.append(words[found]["start"])
                        wi = found + 1
                next_line_start = lines[li + 1]["start"] if li + 1 < len(lines) else None
                line_hold = lt["end"] + 0.35
                if next_line_start is not None:
                    line_hold = min(line_hold, next_line_start - 0.04)
                for k, c in enumerate(chunks):
                    s = starts[k]
                    e = starts[k + 1] - 0.02 if k + 1 < len(chunks) else line_hold
                    nwords = len(c.split())
                    cap = EP["captions"]
                    if not (cap["min_words"] <= nwords <= cap["max_words"]) and not c.startswith(("A:", "B:")):
                        print(f"  ! caption '{c}' has {nwords} words")
                    captions.append({"start": round(t0 + lead + s, 3), "end": round(t0 + lead + e, 3),
                                     "text": c, "shot": sid, "voice": ln.get("voice", "narrator")})
            entry["lines"] = abs_lines
        else:
            dur = shot["duration"]
        entry["duration"] = round(dur, 3)
        for fx in shot.get("sfx", []):
            if "caption" in fx:  # anchored to the moment a caption chunk is spoken
                anchor = next((c["start"] for c in captions if c["shot"] == sid and c["text"] == fx["caption"]), None)
                if anchor is None:
                    sys.exit(f"sfx anchor caption not found: {fx['caption']!r} in {sid}")
                at = anchor + fx.get("offset", 0)
            else:
                at = t0 + fx["at"]
            sfx.append({"id": fx["id"], "file": f"audio/sfx/{fx['id']}.wav", "start": round(at, 3),
                        "volume": fx.get("volume", 0.5)})
        timeline.append(entry)
        t0 += dur

    fps = EP["format"]["fps"]
    out = {"fps": fps, "total": round(t0, 3), "total_frames": int(round(t0 * fps)), "shots": timeline,
           "captions": captions, "sfx": sfx, "whisper_model": args.whisper_model, "transcripts": transcripts}
    (GEN / "timing.json").write_text(json.dumps(out, indent=2))

    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    srt = "\n".join(f"{i}\n{ts(c['start'])} --> {ts(c['end'])}\n{c['text']}\n" for i, c in enumerate(captions, 1))
    name = f"{EPID}_" + re.sub(r"[^a-z0-9]+", "_", EP["title"].lower()).strip("_")
    (OUT / f"{name}.srt").write_text(srt)
    print(f"total {t0:.2f}s, {len(captions)} captions -> src/generated/{EPID}/timing.json, out/{EPID}/{name}.srt")


if __name__ == "__main__":
    sys.exit(main())
