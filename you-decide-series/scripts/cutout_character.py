"""Cut the back-view figure out of the hoodie character sheet (cream background)
and save it as a transparent PNG used for the silhouette shots."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

root = Path(__file__).resolve().parent.parent
src = Image.open(root / "reference/hoodie_character_sheet.png").convert("RGB")
crop = src.crop((1040, 20, 1490, 1010))           # back view (third figure)
a = np.asarray(crop).astype(np.float32)
bg = np.median(np.concatenate([a[:8].reshape(-1, 3), a[:, :8].reshape(-1, 3)]), axis=0)
dist = np.sqrt(((a - bg) ** 2).sum(-1))
cand = dist < 38                                   # pixels that look like background
lab, _ = ndimage.label(cand)
edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
bgmask = np.isin(lab, list(edge))
alpha = (~bgmask).astype(np.uint8) * 255
alpha = ndimage.binary_opening(alpha > 0, iterations=1)
alpha = ndimage.binary_fill_holes(alpha).astype(np.uint8) * 255
al = Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(1.2))
out = crop.convert("RGBA"); out.putalpha(al)
out = out.crop(out.getbbox())
dst = root / "public/img/character_back.png"
out.save(dst)
print(dst, out.size)

# Variant without the small phone in the raised hand: the over-the-shoulder shot puts the
# full-size phone UI in that hand instead, so the figure never holds two phones.
from PIL import ImageDraw
arr = np.asarray(out).copy()
mask = Image.new("L", out.size, 0)
ImageDraw.Draw(mask).polygon([(344, 374), (430, 386), (410, 466), (326, 440)], fill=255)
m = np.asarray(mask) > 0
r, g, b = arr[..., 0].astype(int), arr[..., 1].astype(int), arr[..., 2].astype(int)
skin = (r > 140) & (r - b > 60)              # keep the orange hand
erase = m & ~skin
arr[..., 3][erase] = 0
Image.fromarray(arr).save(root / "public/img/character_back_hand.png")
print(root / "public/img/character_back_hand.png")
