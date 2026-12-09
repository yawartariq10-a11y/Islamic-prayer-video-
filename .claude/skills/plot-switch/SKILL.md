---
name: plot-switch
description: Make a finished vertical Plot Switch "what if" science episode (1080x1920, 30 fps) - a full explainer with the Dr. Glitch presenter (visible face, audio lip-synced), original 3D visuals, fact-checked sources and synced captions, followed by a five-question timed quiz ending (about 90 s in total). Run as /plot-switch <topic>.
disable-model-invocation: true
argument-hint: <what-if topic, e.g. What if Earth had rings?>
---

# Plot Switch episode

**Topic for this episode:** $ARGUMENTS

If no topic was given, ask for one and stop. Never invent viewer results (scores, votes, comment counts); only report numbers the creator supplies.

Build a **finished, voiced, lip-synced episode**, not just a script: the explainer first, then the quiz ending. Episode 01 (`episodes/ep01-earth-stops-spinning/`) is the working reference implementation (`ep01-earth-stops-spinning-quiz.mp4` is the explainer + quiz cut). Copy its structure, not its script.

## Non-negotiable rules

1. **Runtime and format:** 1080×1920, 30 fps, H.264 High, yuv420p, AAC 48 kHz stereo, `+faststart`. The **explainer** is written and paced on its own (Episode 01's explainer runs 55 s; aim for about 50–60 s) and is **never cut, rushed or rewritten to make room for the quiz**. The quiz is appended after it, so the total is explainer + 5 × 6 s + 5 s (about 90 s). Don't force the total to 60 s. Set `format.duration_s` to the explainer length and `quiz.start` to the same value; frame counts follow (duration × 30).
2. **Host:** Dr. Glitch from `episodes/ep01-earth-stops-spinning/presenter/dr_glitch_reference.png`. Keep his face visible with no visor. Keep his brown skin, short dark curls with a fade, beard, white lab coat and black top. Place him **lower-left, waist-up, angled toward the experiment**, on his own layer, separate from the background. He needs a natural blink, at least one point at the key graphic, and at least one reaction beat. Reuse the same reference every episode. **Sprite rig (current):** the creator's own drawings in `presenter/sprites/` drive him: mouth shapes (`neutral` closed, `mouth_small_teeth`, `mouth_smile_teeth`, `mouth_wide`, `mouth_round`) and gesture poses (`pose_point` pointing up-right, `pose_explain_two` two-hand explaining, `pose_present` open palm), all on the same 1278×1230 canvas as `dr_glitch_reference.png`. `plot_switch/presenter.py` picks `SpriteRig` automatically when `sprites/neutral.png` exists: phonemes choose the mouth shape (2-frame minimum hold, one in-between frame per change, lips closed in pauses), longer spoken phrases cycle the gesture poses (`performance.gesture_cycle`, ≥1 s holds, 4-frame crossfade with a small scale pop), point cues use the pointing pose, and `performance.gestures` / the quiz can pin a pose to a window. Blinks and brows are drawn on the neutral face and carried onto each pose through an affine fitted to that pose's face (`sprites/align.json`). Before using new sprites, check them for watermarks, logos or stray marks (one clean component, empty corners) and look at blink, mouth and pose stills. Without sprites the older warp rig is used (landmarks in `presenter/rig_config.json`; a hands-free "point" is a lean and glance). The earlier reference with the globe is kept as `dr_glitch_reference_v1_globe.png`; don't use it.
3. **Other people:** faceless, or leave the scene empty. Show no injuries or harm to people or animals.
4. **Visuals:** original 3D and graphics only (Blender scenes and the numpy globe in `plot_switch/gfx.py`). Never reuse footage, audio, logos or platform UI from reference clips. Open straight on the experiment, with no logo intro. The corner label is off by creator request (Episode 01 dropped "Illustrated thought experiment"); `episode.json → label` turns it back on if wanted. Keep the narration and graphics framed as a thought experiment either way. Never present visuals as a numerical simulation, and never invent numbers such as wind speeds or casualties. House look (taken from the creator's reference clips as style only): a slow elevated camera glide over a warm sunlit street with crossings, palms and signals; a large unboxed live readout on the left over a soft scrim, with a small sub-label saying what it measures; short, punchy italic captions.
5. **Voice:** an authorized preset voice or the creator's own recording. **Never clone a creator's voice.** The default is the Kokoro-82M preset `am_michael` (Apache-2.0). Record the narration **first**, then fit pauses and shot timing to the minute. Never rush the last line.
6. **Lip-sync:** drive the mouth from the finished narration audio: phonemes per word, word timing from the transcription, gated by loudness (`plot_switch/lipsync.py` → `plot_switch/presenter.py`). Animating the whole PNG is never a substitute for lip-sync. If lip-sync or voice is unavailable, export a preview with **PREVIEW: NO VOICE/LIP-SYNC** burned in, say what is missing, and don't call it the finished cut.
7. **Captions:** 2–4 word chunks timed to the narration's words, with the active word highlighted. Keep them **clear of the host and of TikTok/Reels controls**: centred x 130–950, y ≈ 1,110–1,220, never over the right rail (x > 960) or the bottom 300 px. Also export `captions.srt`.
8. **Fact-check before rendering:** write `sources.md` with every on-screen number and claim, how it was checked, and the calculation. Use primary or reputable sources (NASA, USGS, NOAA, textbooks). If a source can't be reached, say so in `sources.md` and show the calculation.
9. **Quiz ending (no vote card):** after the explainer, five A/B questions stored in `episode.json → quiz.questions` (`q`, `A`, `B`, `correct`). Each answer must come straight from the explainer and be backed by `sources.md`. For each question:
   - show the question **and both answers immediately**;
   - play the countdown GIF `assets/quiz/countdown_5s.gif` **once, 5 → 1, over exactly 5.0 s**, frame-timed from the GIF's own frame durations (if a GIF can't be timed, recreate the same countdown with frame-timed graphics);
   - the host **reads the question while the timer runs** (same voice and pace as the explainer; the line must finish inside the 5 s);
   - keep **both answers neutral** until time is up;
   - at **exactly 5.0 s** remove the timer and highlight **only the correct answer** in green with a check mark; hold the reveal **1 s**; then cut to the next question.
   After question five, show and say **"Comment how many you got out of 5!"** (`quiz.end_text`, spoken as `quiz.end_say`) and hold that card **5 s**. No vote for the next episode. Keep it lively so viewers stay: quick pop-ins, progress pips (1/5 … 5/5), a soft tick each second, a chime and sparkle burst on the reveal, host reactions on each reveal.
10. **Credits and paid tools:** before any paid generation (Higgsfield or similar), check which tools exist (MCP connectors, CLI) and their **credit cost**, and **ask before spending** unless the creator has approved a cap. The Higgsfield connector in this workspace is read-only (balance and models only). The local pipeline needs no credits. If a paid lip-sync or video tool is approved, run a short test with the real audio first, then generate in short batches with the same reference and voice.
11. **Never post or upload anywhere.** Hand the files back.

## Pipeline (run from the repo root)

```bash
EP=episodes/epNN-<slug>
# 0. one-time setup (Python 3.11 venv with Blender-as-module and Kokoro)
uv venv -p python3.11 .venv && uv pip install -p .venv/bin/python bpy==4.2.0 pillow numpy kokoro-onnx soundfile opencv-python-headless
#    Kokoro model files -> $KOKORO_DIR (kokoro-v1.0.onnx, voices-v1.0.bin, from github.com/thewh1teagle/kokoro-onnx releases)
#    EEVEE needs EGL in the container:  apt-get install -y libegl1 libegl-mesa0 libgl1-mesa-dri
# 1. script + facts
mkdir -p $EP && cp episodes/ep01-earth-stops-spinning/episode.json $EP/   # then rewrite every field for the new topic
#    write $EP/sources.md (fact-check) BEFORE rendering
# 2. narration first, then the timeline
.venv/bin/python plot_switch/tts.py $EP             # build/narration.wav + narration_timing.json (fits the minute)
python3 plot_switch/transcribe.py $EP               # build/words.json, must report a match ratio >= 0.95
python3 plot_switch/plan.py $EP                     # build/timeline.json (shot cuts + word-cued events)
# 3. presenter performance
.venv/bin/python plot_switch/lipsync.py $EP         # build/presenter_track.json (mouth shapes, gesture poses, blinks, point, reaction)
# 4. 3D plates (episode-specific Blender file, modelled on ep01's scenes_blender.py)
.venv/bin/python $EP/scenes_blender.py build && .venv/bin/python $EP/scenes_blender.py render <shot>
# 5. audio bed + sfx (cues in episode.json "audio")
.venv/bin/python plot_switch/audio.py $EP           # build/mix.wav, -14 LUFS, TP -1.5
# 6. composite (episode-specific, modelled on ep01's compose_ep01.py), then encode + QA
.venv/bin/python $EP/compose_<id>.py && .venv/bin/python $EP/compose_<id>.py --srt
bash plot_switch/finish.sh $EP                      # explainer MP4 + cover.png + presenter assets + QA report
# 7. quiz ending (settings in episode.json "quiz"; the explainer is reused frame-for-frame and sample-for-sample)
.venv/bin/python plot_switch/quiz.py voice  $EP     # question lines, same voice/pace -> build/quiz/
python3          plot_switch/quiz.py words  $EP     # whisper word timings -> quiz captions
.venv/bin/python plot_switch/quiz.py track  $EP     # lip-sync + music/SFX for the long cut (explainer audio kept as-is)
.venv/bin/python plot_switch/quiz.py render $EP     # quiz frames (split with --start/--end across workers)
.venv/bin/python plot_switch/quiz.py finish $EP     # <slug>-quiz.mp4 + captions_quiz.srt (never overwrites <slug>.mp4)
python3          plot_switch/qa_quiz.py $EP         # qa_quiz_report.md + qa_quiz_sheet.png
```

`plot_switch/` holds the reusable engine: `tts.py`, `transcribe.py`, `plan.py`, `lipsync.py`, `presenter.py` (rig), `gfx.py` (globe, text, arrows, panels), `audio.py`, `fill_frames.py`, `finish.sh`, `qa.py`, `quiz.py`, `qa_quiz.py`. Episode folders hold everything specific to an episode: `episode.json` (script, timing pins, events, performance cues, audio cues, quiz), `sources.md`, the Blender scene file and the compositor.

## Writing the episode

- **Explainer shape (≈150 words, about 55 s):** hook question plus "lock in your guess" with a beat to guess; the setup fact; the switch moment; the principle shown with an everyday demo; the twist; the answer, on the presenter, given room to breathe. Then the quiz ending (rule 9). Don't add a vote segment.
- **Quiz questions:** five short questions (each read in under ~4.5 s), one per key idea of the explainer, with a plausible wrong answer. Mix which letter is correct.
- Spell out numbers the way they should be spoken ("one thousand and forty"); on screen use numerals (`caption_display`, and `quiz.end_say` vs `quiz.end_text`). Add `phoneme_fix` entries for letters the voice misreads.
- Put each on-screen number in exactly one place and make sure it matches `sources.md`. Label readouts unambiguously (for example **GROUND SPEED**, not "speed").
- Animation keys come from word cues (`events` in `episode.json`), so a re-record re-syncs everything.

## Review checklist (do all of these before handing back)

Run `python3 plot_switch/qa.py $EP` and check its report. It covers:

- [ ] explainer: duration and frames match `format.duration_s`, 1080×1920, 30 fps, audio present (not silent), loudness about −14 LUFS
- [ ] narration transcription match ≥ 0.95 against the script, and the last line is not rushed
- [ ] every caption cue sits inside its spoken words (±0.1 s) and inside the caption safe zone
- [ ] `python3 plot_switch/qa_quiz.py $EP` passes: quiz cut duration/frames, explainer frames and sound identical to the explainer render, explainer captions unchanged, every reveal exactly at 5.0 s with the timer on for 150 frames then off, only the correct answer green and held 1 s, end card held 5 s, new speech matches the quiz script, quiz captions match and are in sync, no vote line
- [ ] a contact sheet of the face across the episode shows the same face, no visor, mouth shapes changing with speech and closed in pauses, gesture poses while explaining, at least one blink, the point, and the reaction
- [ ] the corner label matches `episode.json → label` (off when null)
- [ ] no other faces, no platform UI, no reused footage

## Deliverables (in the episode folder)

`<slug>-quiz.mp4` (explainer + quiz, the cut to post), `captions_quiz.srt`, `qa_quiz_report.md` + `qa_quiz_sheet.png`, the explainer-only `<slug>.mp4` and `captions.srt`, `cover.png`, `episode.json`, `sources.md`, `presenter/` (the reference, rig assets, `rig.json`, an alpha presenter layer (VP9 alpha `.webm`) and a lip-sync track), plus `qa_report.md` and a contact sheet. Commit the source and the small deliverables. Keep `build/` out of git.

To finish, show the creator the MP4 path, what was checked, anything that is missing, and how to run the next one: `/plot-switch <next topic>`.
