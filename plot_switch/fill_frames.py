"""Fill missing frames of a numbered PNG sequence by blending the nearest neighbours.

    python3 plot_switch/fill_frames.py DIR FIRST LAST
Used for near-static stretches rendered on every other frame.
"""
import os, sys
import numpy as np
from PIL import Image
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
p = lambda i: os.path.join(d, f"{i:04d}.png")
for i in range(a, b + 1):
    if os.path.exists(p(i)): continue
    lo = next(j for j in range(i - 1, a - 2, -1) if os.path.exists(p(j)))
    hi = next(j for j in range(i + 1, b + 2) if os.path.exists(p(j)))
    w = (i - lo) / (hi - lo)
    A = np.asarray(Image.open(p(lo))).astype(np.float32); Bm = np.asarray(Image.open(p(hi))).astype(np.float32)
    Image.fromarray((A * (1 - w) + Bm * w + 0.5).astype(np.uint8)).save(p(i))
    print("filled", i)
