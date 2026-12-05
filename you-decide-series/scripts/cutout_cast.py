"""Cut the courier and robot out of their character sheets (cream backgrounds) for Episode 2.

Writes to public/img/:
  courier_front.png, courier_3q.png      the faceless hooded courier holding the parcel
  robot_3q.png                           the tracked robot (amber visor), three-quarter view
  parcel_closeup.png                     the courier's gloved hands + parcel, cropped from the front view
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

root = Path(__file__).resolve().parent.parent


def cut(sheet, box, name, thr=30, edge_aware=False):
    src = Image.open(root / "reference" / sheet).convert("RGB")
    crop = src.crop(box)
    a = np.asarray(crop).astype(np.float32)
    bg = np.median(np.concatenate([a[:6].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)]), axis=0)
    dist = np.sqrt(((a - bg) ** 2).sum(-1))
    cand = dist < thr
    if edge_aware:
        # pale parts (the robot's cream pads) match the cream backdrop, so also require a flat area:
        # the shaded outline around each part breaks the flood fill
        g = ndimage.gaussian_filter(a.mean(-1), 1.2)
        grad = np.hypot(ndimage.sobel(g, 0), ndimage.sobel(g, 1))
        cand = (dist < thr) & (grad < 9)
        cand = ndimage.binary_opening(cand, iterations=2)
    lab, _ = ndimage.label(cand)
    edge = set(np.unique(np.concatenate([lab[0], lab[:, 0], lab[:, -1]]))) - {0}  # not the floor edge
    bgmask = np.isin(lab, list(edge))
    # the soft floor shadow is darker than the cream but still background: drop low-saturation warm greys near the bottom
    hsv = np.asarray(crop.convert("HSV")).astype(np.float32)
    shadow = (dist < 70) & (hsv[..., 1] < 70) & (hsv[..., 2] > 150)
    shadow[: int(a.shape[0] * 0.85)] = False
    alpha = ~(bgmask | shadow)
    alpha = ndimage.binary_opening(alpha, iterations=1)
    lab2, n = ndimage.label(alpha)
    if n > 1:  # keep the main figure only
        sizes = ndimage.sum(alpha, lab2, range(1, n + 1))
        alpha = lab2 == (np.argmax(sizes) + 1)
    alpha = ndimage.binary_fill_holes(alpha)
    al = Image.fromarray(alpha.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(1.0))
    out = crop.convert("RGBA")
    out.putalpha(al)
    out = out.crop(out.getbbox())
    out.save(root / "public/img" / name)
    print(name, out.size)
    return out


cf = cut("courier_character_sheet.png", (40, 15, 500, 1010), "courier_front.png")
cut("courier_character_sheet.png", (530, 15, 990, 1010), "courier_3q.png")

cut("robot_character_sheet.png", (510, 20, 1010, 1000), "robot_3q.png", thr=40, edge_aware=True)
# parcel close-up: hands + parcel region of the front view
w, h = cf.size
cf.crop((int(w * 0.05), int(h * 0.40), int(w * 0.95), int(h * 0.68))).save(root / "public/img/parcel_closeup.png")
print("parcel_closeup.png")
