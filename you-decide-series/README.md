# YOU DECIDE WHAT HAPPENS NEXT

9:16 TikTok episodes (1080×1920, 30 fps, 30–38 s) built as an editable, data-driven Remotion template. One folder per episode in `episodes/`, outputs in `out/<episode>/`.

| Episode | Title | Length | Ends on |
|---|---|---|---|
| `ep01` | Part 1 · TOMORROW CALLED | 38.0 s | A: answer the call / B: take the stairs |
| `ep02a` | Part 2A · DON'T OPEN IT (post if **A** won) | 37.3 s | A: open the parcel / B: follow the robot |
| `ep02b` | Part 2B · FLOOR NINE (post if **B** won) | 36.0 s | A: take the parcel / B: keep going down |

**Part 2A:** you answer; static, then your own voice: "Don't get in the lift. Wait for the courier. And don't open what they bring you." The lift doors close, footsteps, and a faceless courier walks out of the stairwell with a parcel addressed to you, dated tomorrow. Then the lift opens again and a small robot rolls out.

**Part 2B:** you take the stairs. Floor nine, eight, seven… then the sign says nine again (in amber). A faceless courier is waiting on the landing with a parcel dated tomorrow; further down, a robot's visor switches on in the dark.

Both parts introduce the courier and the robot, cut from `reference/courier_character_sheet.png` and `reference/robot_character_sheet.png` by `scripts/cutout_cast.py` (`src/components/Cast.tsx` grades them into the night palette and lights the robot's visor).

**Part 1 story beats:** voicemail from tomorrow (desk) → over-the-shoulder playback → *bridge:* "It has to be a prank", out the front door, and out of habit they call the lift → the lift opens on an empty reflection with its clock at 12:01 → A/B split (answer the call / take the stairs) → end card, looping back to the buzzing phone.

## Deliverables (`out/<episode>/`)

| File | What it is |
|---|---|
| `<ep>_<title>.mp4` | Final episode: H.264 + AAC, voiceover, SFX, burned-in captions |
| `cover_a_voicemail_from_tomorrow.png` | ep01 only: 1080×1920 cover reading "A VOICEMAIL FROM TOMORROW" |
| `thumbnail.png` | Thumbnail: series banner, PART badge, A or B? teaser, hook and a key frame (`npx remotion still src/index.ts <ep>-thumbnail out/<ep>/thumbnail.png`) |
| `<ep>_<title>.srt` | Captions timed from the real narration audio |
| `posting_copy.txt` | Post caption, hashtags and pinned comment |

## How it is built

- **`episodes/<ep>/episode.json`** is the single source of truth: title, hook, cover text, shots (beat, camera, narration lines with pauses, SFX cues), phone UI text, A/B choices, end card, palette, voice settings, continuity notes and posting copy.
- **Voice:** [Kokoro-82M](https://github.com/hexgrad/kokoro) v1.0 (Apache-2.0, free for commercial use), run locally via `kokoro-onnx`. The narrator is a blend of two built-in presets (60% `am_michael`, 40% `am_onyx`) at 0.95 speed. It is not modelled on any real person. It costs nothing and uses no paid service.
- **Caption timing:** `scripts/build_voice.py` joins the TTS lines with the pauses set in `episode.json`, normalises the voice to −16 LUFS, then runs Whisper (`small.en`) word timestamps on the result. Caption chunks (marked with `|` in each line's `display` text) start where Whisper hears their first word. The output is `src/generated/<ep>/timing.json` and the SRT. Lines marked `"voice": "phone"` (the caller in 2A) go through a phone-line filter with faint static. Every scene, SFX cue and the total length come from that file, so the cut follows the real read.
- **SFX and ambience:** `scripts/make_sfx.py` synthesises everything procedurally (phone buzz, keys, front door, call button, lift chime, lift doors, stairwell light, rain on glass, room tone, hallway hum). There are no samples, so it is all original. An SFX cue in `episode.json` can sit at a fixed time (`at`) or be anchored to a caption (`caption` + `offset`), so it follows the narration when the read changes.
- **Character:** the young adult in the charcoal hoodie is cut from your character sheet (`reference/hoodie_character_sheet.png`, back view) by `scripts/cutout_character.py`, then graded to a rim-lit silhouette. They are only ever seen from behind. A second cutout (`character_back_hand.png`) removes the small phone from the raised hand, so the over-the-shoulder shot shows just one phone.
- **Reusable components** (`src/components/`): `Phone.tsx` (lock screen, voicemail playback with typed transcript, incoming call), `Overlays.tsx` (captions, series tag, A/B choice cards, split end card), `Atmosphere.tsx` (rain on glass, city bokeh, silhouette, grain and vignette). `src/Cover.tsx` is the cover.
- **Scenes** (`src/scenes/`): `Desk` (shot 1, end-card background, loop frame), `Playback` (over-the-shoulder), `Leaving` (front door, then the lift call button), `Lift` (corridor + mirrored lift reflection; `HallwaySvg` is shared with Part 2), `Choice` (A/B split; panel art chosen by `choices[].panel`), `Part2` (call, courier in the hallway, parcel, robot from the lift, stairwell door, looping descent, courier on the landing, robot in the dark). The end card always plays the episode's first shot underneath, so every episode loops.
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

npm run build -- ep02a   # SFX → TTS + Whisper timing + SRT → MP4 → thumbnail → posting copy, into out/ep02a/
# or step by step:
python3 scripts/build_voice.py --episode ep02a          # after changing narration, pauses or voice
npx remotion render src/index.ts ep02a out/ep02a/x.mp4  # after visual edits (about 6 min per episode on 4 CPUs)
node scripts/stills.mjs ep02a out/stills 3 12 20        # quick preview stills at given seconds
npm run studio                                          # live preview / scrub in the browser
```

Whisper downloads its model from `openaipublic.azureedge.net` on first run. The **islamic-prayer-video** cloud environment allows that host and has a setup script that installs ffmpeg, yt-dlp, Whisper, HyperFrames and Remotion.

### Using your own voiceover instead

Put one WAV per narrated shot in `public/audio/<ep>/`, named `vo_<shot id>.wav` (shot ids are in that episode's `episode.json`, e.g. `vo_s1_voicemail.wav` or `vo_a1_answer.wav`). Each file holds that shot's lines, read in the order given in `episode.json`, with your own pauses. Then run:

```bash
python3 scripts/build_voice.py --episode ep01 --use-existing-vo   # Whisper finds each line and caption chunk in your files
npx remotion render src/index.ts ep01 out/ep01/ep01_tomorrow_called.mp4
```

## Next episode

Copy an `episodes/<ep>/` folder, change the text, shots and choices, add it to `src/episodes.ts`, run `npm run build -- <ep>`. New scene types go in `src/scenes/` and the `switch` in `src/Episode.tsx`.

## Notes and limits

- The narration is synthetic. The voice was checked by machine, not by ear: Whisper reads every line back correctly and median pitch is about 105 Hz. Listen before posting. Other Kokoro presets can be swapped in through `voice.blend`.
- Captions sit in the middle-left (x 50–890, y ≈ 1200; at the A/B split seam in shot 4), clear of TikTok's right-hand buttons and bottom caption area.
- A and B are on screen for the whole A/B shot (about 7 s) and again on the end card (3 s fully visible). The last 0.55 s fades back into frame 1 of the same episode, so each video loops cleanly.
- Nothing has been posted.
