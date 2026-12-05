#!/usr/bin/env bash
# Build one episode end to end: SFX → narration + timing + SRT → MP4 → thumbnail → posting copy.
# Usage: bash scripts/build.sh ep02a        (add the episode to src/episodes.ts first)
set -euo pipefail
EP="${1:?usage: scripts/build.sh <episode id, e.g. ep01>}"
cd "$(dirname "$0")/.."
python3 scripts/make_sfx.py
python3 scripts/build_voice.py --episode "$EP"
TITLE=$(python3 -c "import json;d=json.load(open('episodes/$EP/episode.json'));import re;print(re.sub(r'[^a-z0-9]+','_',d['title'].lower()).strip('_'))")
npx remotion render src/index.ts "$EP" "out/$EP/${EP}_${TITLE}.mp4" --codec h264 --crf 18 --audio-codec aac --audio-bitrate 192k
npx remotion still src/index.ts "$EP-thumbnail" "out/$EP/thumbnail.png"
python3 scripts/make_posting.py --episode "$EP"
echo "done: out/$EP/"
