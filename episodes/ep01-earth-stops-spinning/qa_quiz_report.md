# QA: ep01-earth-stops-spinning-quiz.mp4

90.0 s, 2700 frames. Explainer 0-55.0 s reused unchanged; quiz 55.0-90.0 s.

| Result | Check | Detail |
|---|---|---|
| PASS | New MP4 is separate from the original | ep01-earth-stops-spinning-quiz.mp4 vs ep01-earth-stops-spinning.mp4 |
| PASS | Duration | 90.000 s (expected 90.000) |
| PASS | Frame count | 2700 frames |
| PASS | Dimensions / frame rate | 1080x1920 @ 30/1 |
| PASS | Original cut untouched | ep01-earth-stops-spinning.mp4: 60.000 s, 1800 frames, git: unchanged |
| PASS | Explainer video identical to the original (frames 1-1650) | lowest PSNR 46.7 dB over 1650 frames |
| PASS | Explainer sound identical to the original (0-54.95 s) | difference SNR 170.1 dB |
| PASS | Explainer captions unchanged | 60 explainer cues carried over; vote cues dropped: 3 |
| PASS | Q1 reveal at exactly 5 s (A = 'At the equator') | timer on 150/150 frames then off (0 after); answers neutral until 59.967 s, A green from 60.000 s through 60.967 s, other answer stays neutral |
| PASS | Q2 reveal at exactly 5 s (B = 'Keeps moving east') | timer on 150/150 frames then off (0 after); answers neutral until 65.967 s, B green from 66.000 s through 66.967 s, other answer stays neutral |
| PASS | Q3 reveal at exactly 5 s (A = 'Inertia') | timer on 150/150 frames then off (0 after); answers neutral until 71.967 s, A green from 72.000 s through 72.967 s, other answer stays neutral |
| PASS | Q4 reveal at exactly 5 s (B = 'No') | timer on 150/150 frames then off (0 after); answers neutral until 77.967 s, B green from 78.000 s through 78.967 s, other answer stays neutral |
| PASS | Q5 reveal at exactly 5 s (B = 'Forward') | timer on 150/150 frames then off (0 after); answers neutral until 83.967 s, B green from 84.000 s through 84.967 s, other answer stays neutral |
| PASS | End card held 5 s, no timer | score bubble on screen 85.00-90.00 s; timer ring pixels 0 on the end card (vs >= 522 mid-question) |
| PASS | New speech matches the quiz script (fresh transcription of the MP4) | match ratio 0.964 |
| PASS | No vote line in the new section | no 'rings' / 'melts' heard after 55 s |
| PASS | Quiz captions = new speech text | 22 cues, 55 words |
| PASS | Quiz caption timing vs the MP4's audio | median 0 ms, worst 140 ms over 20 cues |

Sheet: `qa_quiz_sheet.png` (each row: question start, mid-countdown, last timer frame, reveal frame).
