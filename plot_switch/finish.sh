#!/usr/bin/env bash
# Encode the episode, make the cover, export the reusable presenter layer, run QA.
#   bash plot_switch/finish.sh episodes/<slug>
set -euo pipefail
EP=${1:?episode dir}
cd "$(dirname "$0")/.."
SLUG=$(python3 -c "import json;print(json.load(open('$EP/episode.json'))['slug'])")
B=$EP/build
DUR=$(python3 -c "import json;print(json.load(open('$EP/episode.json'))['format']['duration_s'])")
NF=$(python3 -c "print(round($DUR*30))")
N=$(ls $B/frames/*.png | wc -l)
[ "$N" -eq "$NF" ] || { echo "expected $NF frames, have $N"; exit 1; }
COMP=$(ls $EP/compose_*.py | head -1)
# 1. MP4: frames + mix, exact frame count / duration from episode.json
ffmpeg -y -hide_banner -loglevel warning -framerate 30 -start_number 1 -i "$B/frames/%04d.png" -i "$B/mix.wav" \
  -map 0:v -map 1:a -frames:v $NF -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -profile:v high -level 4.2 \
  -r 30 -g 60 -c:a aac -b:a 192k -ar 48000 -t $DUR -movflags +faststart "$EP/$SLUG.mp4"
# 2. captions + cover
.venv/bin/python "$COMP" --srt
.venv/bin/python "$COMP" --cover
# 3. reusable presenter layer (constant scale, alpha) + lip-sync track
.venv/bin/python plot_switch/presenter.py render "$EP/presenter" "$B/presenter_track.json" "$B/presenter_frames" --scale 0.6
ffmpeg -y -hide_banner -loglevel warning -framerate 30 -i "$B/presenter_frames/%04d.png" -c:v libvpx-vp9 -pix_fmt yuva420p \
  -b:v 0 -crf 30 -row-mt 1 -auto-alt-ref 0 -an "$EP/presenter/dr_glitch_presenter_alpha.webm"
cp "$B/presenter_track.json" "$EP/presenter/lipsync_track.json"
cp "$B/narration.wav" "$EP/presenter/narration.wav"
# 4. QA
python3 plot_switch/qa.py "$EP"
