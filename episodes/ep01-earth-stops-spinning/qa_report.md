# QA report: What If Earth Stopped Spinning in One Second?

File: `ep01-earth-stops-spinning.mp4`

| Result | Check | Detail |
|---|---|---|
| PASS | Duration | 60.000 s |
| PASS | Frame count | 1800 frames |
| PASS | Dimensions | 1080x1920 |
| PASS | Frame rate | 30/1 |
| PASS | Audio stream | aac 48000 Hz 2 ch |
| PASS | Loudness | -13.9 LUFS integrated, true peak -1.5 dBFS |
| PASS | Narration matches script (fresh transcription of the MP4) | match ratio 0.977 |
| PASS | Last line not rushed / not cut | speech ends at 59.52 s |
| PASS | Caption text = script | 63 cues, 178 words |
| PASS | Caption timing vs spoken words | max start offset 0 ms |
| PASS | Caption cues do not overlap | 0 overlaps |
| PASS | Caption timing vs the MP4's own audio | median 0 ms, 95th pct 60 ms |
| PASS | Corner label off (episode.json label: null) | label found on 0/60 sampled frames |
| PASS | Vote card: both choices visible for the whole final 5 s | cards from 55.00 s to 60.00 s; A = 'Earth gets rings', B = 'All land ice melts' |
| PASS | Vote results not invented | results: null (awaiting real counts) |
| PASS | Host face matches the reference (brows/eyes/nose, mouth excluded) | mean abs diff 7.4, worst 10.1 (0-255 gray, 28 samples) |
| PASS | Lip-sync: mouth moves with speech, closes in silence | mean opening 0.37 while speaking vs 0.01 in pauses |
| PASS | Blink, point and reaction present | 18 blinks, point max 1.00, reaction brow max 1.00 |
| PASS | Mouth shapes: several in use, lips closed in pauses | {'closed': 516, 'round': 252, 'small': 758, 'wide': 93, 'teeth': 181}; closed 99% of pause frames |
| PASS | Gesture poses used while explaining | {'present': 819, 'explain': 353, 'point': 156, 'neutral': 472} |

Visual sheets: `qa_contact_sheet.png` (one frame every 2 s), `qa_face_sheet.png` (host face every 2 s).

Fresh transcription of the MP4: `build/qa_transcript.txt`.

**All checks passed.**
