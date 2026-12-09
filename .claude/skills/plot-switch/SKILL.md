---
name: plot-switch
description: Make a finished 60-second vertical Plot Switch "what if" science episode (1080x1920, 30 fps, 1,800 frames) with the Dr. Glitch presenter (visible face, audio lip-synced), original 3D visuals, fact-checked sources, synced captions, and an A/B vote card. Run as /plot-switch <topic>.
disable-model-invocation: true
argument-hint: <what-if topic, e.g. What if Earth had rings?>
---

# Plot Switch episode

**Topic for this episode:** $ARGUMENTS

If no topic was given, ask for one and stop. If the topic matches the A/B choice that won the last episode's vote, say so. Only report a winner from real vote counts the creator supplies, and never make one up.

Build a **finished, voiced, lip-synced 60-second episode**, not just a script. Episode 01 (`episodes/ep01-earth-stops-spinning/`) is the working reference implementation. Copy its structure, not its script.

## Non-negotiable rules

1. **Runtime and format:** exactly 60.0 s, 1080×1920, 30 fps, **1,800 frames**. H.264 High, yuv420p, AAC 48 kHz stereo, `+faststart`.
2. **Host:** Dr. Glitch from `episodes/ep01-earth-stops-spinning/presenter/dr_glitch_reference.png`. Keep his face visible with no visor. Keep his brown skin, short dark curls with a fade, beard, white lab coat and black top. Place him **lower-left, waist-up, angled toward the experiment**, on his own layer, separate from the background. He needs a natural blink, at least one point at the key graphic, and at least one reaction beat. Reuse the same reference every episode. The current reference is hands-free (no props), so the rig's "point" is a lean and glance toward the graphic; the landmarks for a reference live in `presenter/rig_config.json` (lip prior, eye and brow boxes, jaw box, `hand: null`). If the creator supplies a new reference, re-measure those landmarks, rebuild the rig (`plot_switch/presenter.py build`), and check blink, mouth and lean stills before compositing. The earlier reference with the globe is kept as `dr_glitch_reference_v1_globe.png`; don't use it.
3. **Other people:** faceless, or leave the scene empty. Show no injuries or harm to people or animals.
4. **Visuals:** original 3D and graphics only (Blender scenes and the numpy globe in `plot_switch/gfx.py`). Never reuse footage, audio, logos or platform UI from reference clips. Open straight on the experiment, with no logo intro. The corner label is off by creator request (Episode 01 dropped "Illustrated thought experiment"); `episode.json → label` turns it back on if wanted. Keep the narration and graphics framed as a thought experiment either way. Never present visuals as a numerical simulation, and never invent numbers such as wind speeds or casualties. House look (taken from the creator's reference clips as style only): a slow elevated camera glide over a warm sunlit street with crossings, palms and signals; a large unboxed live readout on the left over a soft scrim, with a small sub-label saying what it measures; short, punchy italic captions.
5. **Voice:** an authorized preset voice or the creator's own recording. **Never clone a creator's voice.** The default is the Kokoro-82M preset `am_michael` (Apache-2.0). Record the narration **first**, then fit pauses and shot timing to the minute. Never rush the last line.
6. **Lip-sync:** drive the mouth from the finished narration audio: phonemes per word, word timing from the transcription, gated by loudness (`plot_switch/lipsync.py` → `plot_switch/presenter.py`). Animating the whole PNG is never a substitute for lip-sync. If lip-sync or voice is unavailable, export a preview with **PREVIEW: NO VOICE/LIP-SYNC** burned in, say what is missing, and don't call it the finished cut.
7. **Captions:** 2–4 word chunks timed to the narration's words, with the active word highlighted. Keep them **clear of the host and of TikTok/Reels controls**: centred x 130–950, y ≈ 1,110–1,220, never over the right rail (x > 960) or the bottom 300 px. Also export `captions.srt`.
8. **Fact-check before rendering:** write `sources.md` with every on-screen number and claim, how it was checked, and the calculation. Use primary or reputable sources (NASA, USGS, NOAA, textbooks). If a source can't be reached, say so in `sources.md` and show the calculation.
9. **Vote card (last ~5 s):** store the two choices in `episode.json → vote.choices.A/B`. The vote card, the captions and the closing line all read from there. Show **both choices for the whole final 5 s**. `vote.results` stays `null` until the creator supplies real counts.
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
.venv/bin/python plot_switch/lipsync.py $EP         # build/presenter_track.json (visemes, blinks, point, reaction)
# 4. 3D plates (episode-specific Blender file, modelled on ep01's scenes_blender.py)
.venv/bin/python $EP/scenes_blender.py build && .venv/bin/python $EP/scenes_blender.py render <shot>
# 5. audio bed + sfx (cues in episode.json "audio")
.venv/bin/python plot_switch/audio.py $EP           # build/mix.wav, -14 LUFS, TP -1.5
# 6. composite (episode-specific, modelled on ep01's compose_ep01.py), then encode + QA
.venv/bin/python $EP/compose_<id>.py && .venv/bin/python $EP/compose_<id>.py --srt
bash plot_switch/finish.sh $EP                      # MP4 + cover.png + presenter assets + QA report
```

`plot_switch/` holds the reusable engine: `tts.py`, `transcribe.py`, `plan.py`, `lipsync.py`, `presenter.py` (rig), `gfx.py` (globe, text, arrows, panels), `audio.py`, `fill_frames.py`, `finish.sh`, `qa.py`. Episode folders hold everything specific to an episode: `episode.json` (script, timing pins, events, performance cues, audio cues, vote), `sources.md`, the Blender scene file and the compositor.

## Writing the episode

- **Script shape (≈150–165 words):** hook question plus "lock in your guess" with a beat to guess (0–6 s); the setup fact (6–16 s); the switch moment (16–25 s); the principle shown with an everyday demo (25–36 s); the twist (36–47 s); the answer, on the presenter, given room to breathe (47–55 s); the next-episode A/B vote (55–60 s).
- Spell out numbers the way they should be spoken ("one thousand and forty"). Add `phoneme_fix` entries for letters the voice misreads, such as "Comment A or B".
- Put each on-screen number in exactly one place and make sure it matches `sources.md`. Label readouts unambiguously (for example **GROUND SPEED**, not "speed").
- Animation keys come from word cues (`events` in `episode.json`), so a re-record re-syncs everything.

## Review checklist (do all of these before handing back)

Run `python3 plot_switch/qa.py $EP` and check its report. It covers:

- [ ] duration 60.000 s, 1,800 frames, 1080×1920, 30 fps, audio present (not silent), loudness about −14 LUFS
- [ ] narration transcription match ≥ 0.95 against the script, and the last line is not rushed (speech ends ≥ 0.25 s before 60 s)
- [ ] every caption cue sits inside its spoken words (±0.1 s) and inside the caption safe zone
- [ ] the vote card is visible from 55.0 s to the end, with both choices taken from `episode.json`
- [ ] a contact sheet of the face across the episode shows the same face, no visor, mouth moving with speech, at least one blink, the point, and the reaction
- [ ] the corner label matches `episode.json → label` (off when null)
- [ ] no other faces, no platform UI, no reused footage

## Deliverables (in the episode folder)

`<slug>.mp4`, `cover.png`, `captions.srt`, `episode.json`, `sources.md`, `presenter/` (the reference, rig assets, `rig.json`, an alpha presenter layer (VP9 alpha `.webm`) and a lip-sync track), plus `qa_report.md` and a contact sheet. Commit the source and the small deliverables. Keep `build/` out of git.

To finish, show the creator the MP4 path, what was checked, anything that is missing, and how to run the next one: `/plot-switch <next topic>`.
