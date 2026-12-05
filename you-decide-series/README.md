# YOU DECIDE WHAT HAPPENS NEXT: Episode 01 "TOMORROW CALLED"

A 9:16 TikTok episode (1080×1920, 30 fps, about 38 s) built as an editable, data-driven Remotion template.

**Story beats:** voicemail from tomorrow (desk) → over-the-shoulder playback → *bridge:* "It has to be a prank", out the front door, and out of habit they call the lift → the lift opens on an empty reflection with its clock at 12:01 → A/B split (answer the call / take the stairs) → end card, looping back to the buzzing phone.

## Deliverables (`out/`)

| File | What it is |
|---|---|
| `ep01_tomorrow_called.mp4` | Final episode: H.264 + AAC, voiceover, SFX, burned-in captions |
| `cover_a_voicemail_from_tomorrow.png` | 1080×1920 cover reading "A VOICEMAIL FROM TOMORROW" |
| `thumbnail_part1.png` | Thumbnail: series banner, PART 1 badge, A or B? teaser, hook, 12:01 lift reveal and phone (`npx remotion still src/index.ts Thumbnail out/thumbnail_part1.png`) |
| `ep01_tomorrow_called.srt` | Captions timed from the real narration audio |
| `posting_copy.txt` | Post caption, hashtags and pinned comment |

## How it is built

- **`episode.json`** is the single source of truth: title, hook, cover text, shots (beat, camera, narration lines with pauses, SFX cues), phone UI text, A/B choices, end card, palette, voice settings, continuity notes and posting copy.
- **Voice:** [Kokoro-82M](https://github.com/hexgrad/kokoro) v1.0 (Apache-2.0, free for commercial use), run locally via `kokoro-onnx`. The narrator is a blend of two built-in presets (60% `am_michael`, 40% `am_onyx`) at 0.95 speed. It is not modelled on any real person. It costs nothing and uses no paid service.
- **Caption timing:** `scripts/build_voice.py` joins the TTS lines with the pauses set in `episode.json`, normalises the voice to −16 LUFS, then runs Whisper (`small.en`) word timestamps on the result. Caption chunks (marked with `|` in each line's `display` text) start where Whisper hears their first word. The output is `src/generated/timing.json` and the SRT. Every scene, SFX cue and the total length come from that file, so the cut follows the real read.
- **SFX and ambience:** `scripts/make_sfx.py` synthesises everything procedurally (phone buzz, keys, front door, call button, lift chime, lift doors, stairwell light, rain on glass, room tone, hallway hum). There are no samples, so it is all original. An SFX cue in `episode.json` can sit at a fixed time (`at`) or be anchored to a caption (`caption` + `offset`), so it follows the narration when the read changes.
- **Character:** the young adult in the charcoal hoodie is cut from your character sheet (`reference/hoodie_character_sheet.png`, back view) by `scripts/cutout_character.py`, then graded to a rim-lit silhouette. They are only ever seen from behind. A second cutout (`character_back_hand.png`) removes the small phone from the raised hand, so the over-the-shoulder shot shows just one phone.
- **Reusable components** (`src/components/`): `Phone.tsx` (lock screen, voicemail playback with typed transcript, incoming call), `Overlays.tsx` (captions, series tag, A/B choice cards, split end card), `Atmosphere.tsx` (rain on glass, city bokeh, silhouette, grain and vignette). `src/Cover.tsx` is the cover.
- **Scenes** (`src/scenes/`): `Desk` (shot 1, end-card background, loop frame), `Playback` (over-the-shoulder), `Leaving` (front door, then the lift call button), `Lift` (corridor + mirrored lift reflection), `Choice` (A/B split + stairwell).
- **Captions:** Oswald Medium in capitals, amber (`#FFB238`), with "tomorrow" picked out in white, a soft shadow and no box. Font and colour are set in `episode.json` → `captions` (`style`, `color`, `highlight_color`). The other font presets are in `src/components/captionStyles.ts`. `npx remotion still src/index.ts FontCompare out/fonts.png` renders them side by side.

## Rerender

```bash
cd you-decide-series
npm install
pip install kokoro-onnx soundfile openai-whisper
# one-time: TTS model files (about 350 MB, GitHub releases) into models/
mkdir -p models && cd models
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
cd ..

npm run build      # = audio (SFX + TTS + Whisper timing + SRT) → render MP4 → cover PNG
# or step by step:
npm run audio      # after changing narration, pauses or voice in episode.json
npm run render     # after visual edits (about 10 min on 4 CPUs; one Chromium tab, see remotion.config.ts)
npm run cover
npm run studio     # live preview / scrub in the browser
```

Whisper downloads its model from `openaipublic.azureedge.net` on first run. The **islamic-prayer-video** cloud environment allows that host and has a setup script that installs ffmpeg, yt-dlp, Whisper, HyperFrames and Remotion.

### Using your own voiceover instead

Put one WAV per narrated shot in `public/audio/`, named `vo_s1_voicemail.wav`, `vo_s2_playback.wav`, `vo_s2b_leaving.wav`, `vo_s3_lift.wav` and `vo_s4_choice.wav`. Each file holds that shot's lines, read in the order given in `episode.json`, with your own pauses. Then run:

```bash
python3 scripts/build_voice.py --use-existing-vo   # Whisper finds each line and caption chunk in your files
npm run render && npm run cover
```

## Next episode

Copy `episode.json`, change the text, shots and choices, run `npm run build`. New scene types go in `src/scenes/` and are added to the `switch` in `src/Episode.tsx`. The courier and robot sheets in `reference/` are kept for later episodes. They are not used in Episode 01.

## Notes and limits

- The narration is synthetic. The voice was checked by machine, not by ear: Whisper reads every line back correctly and median pitch is about 105 Hz. Listen before posting. Other Kokoro presets can be swapped in through `voice.blend`.
- Captions sit in the middle-left (x 50–890, y ≈ 1200; at the A/B split seam in shot 4), clear of TikTok's right-hand buttons and bottom caption area.
- A and B are on screen for the whole of shot 4 (about 7 s) and again on the end card (3 s fully visible). The last 0.55 s fades back to the buzzing phone on the desk, which matches frame 1, so the video loops cleanly.
- Nothing has been posted.
