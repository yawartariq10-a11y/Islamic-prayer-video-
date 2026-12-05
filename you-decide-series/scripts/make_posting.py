"""Write out/<episode>/posting_copy.txt from the episode's `posting` block."""
import argparse, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--episode", default="ep01")
a = ap.parse_args()
d = json.loads((ROOT / "episodes" / a.episode / "episode.json").read_text())
p = d["posting"]
part = d.get("part_label", f"EP {d['episode']:02d}")
txt = f"""{d['series']}, {part}: {d['title']}
{'=' * 60}

POST CAPTION
------------
{p['caption']}

{' '.join(p['hashtags'])}

PINNED COMMENT
--------------
{p['pinned_comment']}

COVER / THUMBNAIL TEXT
----------------------
{d['cover_text']}

NOTES
-----
- Choose out/{a.episode}/thumbnail.png as the cover when you upload.
- The narration is AI-generated (Kokoro TTS). Turn on TikTok's "AI-generated content" label when you post.
- Count A and B replies yourself. Nothing has been posted and no results exist yet.
"""
if p.get("notes"):
    txt += "".join(f"- {n}\n" for n in p["notes"])
out = ROOT / "out" / a.episode
out.mkdir(parents=True, exist_ok=True)
(out / "posting_copy.txt").write_text(txt)
print(out / "posting_copy.txt")
