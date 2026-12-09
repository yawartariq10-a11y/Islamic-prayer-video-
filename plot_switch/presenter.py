"""Dr. Glitch presenter rig: a 2.5D cut-out built from the single reference PNG.

The face is never replaced: the rig keeps the reference pixels and adds
  * a jaw/lower-lip warp with a drawn mouth interior (teeth, tongue) for lip-sync,
  * eyelids that close over the real eyes for blinks,
  * a brow-raise warp for reactions,
  * either the pointing hand cut out on its own layer (the coat behind it inpainted) so it
    can lift and jab toward an on-screen target, or, for a hands-free reference
    (rig_config.json "hand": null), a lean and glance toward the target,
  * whole-body breathing, sway and an inertia "lurch".

    python plot_switch/presenter.py build  REF.png  OUT_DIR       # rig assets + rig.json
    python plot_switch/presenter.py render OUT_DIR TRACK.json FRAMES_DIR [--scale 0.56]

TRACK.json holds per-frame values: open, width, blink, brow, point, lurch_x, tilt.
"""
import json, math, os, sys
import numpy as np
import cv2
from PIL import Image


# ----------------------------------------------------------------------------- build
def _smooth(a, k=9):
    a = np.asarray(a, float)
    ker = np.ones(k) / k
    pad = np.pad(a, k // 2, mode="edge")
    return np.convolve(pad, ker, mode="valid")


# Face landmarks of the original (hand + globe) reference. A reference with other framing
# supplies its own values in OUT_DIR/rig_config.json (same keys; "hand": null = no hand layer).
DEFAULT_CFG = {
    "lip_prior": [[452, 376], [460, 379], [480, 384], [500, 386], [540, 383], [580, 377], [600, 372], [620, 363], [633, 357]],
    "eye_boxes": [[400, 258, 500, 300], [558, 246, 640, 290]],
    "brows": [[372, 185, 505, 258], [545, 176, 655, 238]],
    "jaw_box": [356, 296, 724, 604], "jaw_bottom": 575, "gap_max": 34,
    "skin_mouth_box": [520, 400, 560, 410],
    "hand": {"bbox": [340, 660, 660, 935], "pivot": [398, 878], "tip": [642, 694], "neck_cols": [452, 640]},
    "lean_point": None,
    "pad_bottom": 0,   # rows of edge-replicated body added below a waist crop, so tilts never expose the cut
}


def build(ref_png, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    cfg = dict(DEFAULT_CFG)
    cp = os.path.join(out_dir, "rig_config.json")
    if os.path.exists(cp):
        cfg.update(json.load(open(cp)))
    im = np.array(Image.open(ref_png).convert("RGBA")).astype(np.uint8)
    if cfg["pad_bottom"]:
        im = np.concatenate([im, np.repeat(im[-1:], cfg["pad_bottom"], 0)], 0)
    rgb = im[..., :3].astype(int)
    R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    skin = (R > 140) & (R - B > 55) & (R >= G)
    if cfg["hand"] is None:
        Image.fromarray(im).save(os.path.join(out_dir, "base_no_hand.png"))
        hp = os.path.join(out_dir, "hand.png")
        if os.path.exists(hp):
            os.remove(hp)
    else:
        _cut_hand(im, skin, cfg["hand"], out_dir)
    _landmarks(im, rgb, skin, cfg, out_dir)


def _cut_hand(im, skin, hcfg, out_dir):

    # --- pointing hand: skin pixels in the hand box, holes closed
    hb = tuple(hcfg["bbox"])  # x0 y0 x1 y1 in reference pixels
    hand = np.zeros(skin.shape, np.uint8)
    hand[hb[1]:hb[3], hb[0]:hb[2]] = skin[hb[1]:hb[3], hb[0]:hb[2]]
    hand = cv2.morphologyEx(hand, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(hand)
    keep = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    hand = (lab == keep).astype(np.uint8)
    cnts, _ = cv2.findContours(hand, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    hand = np.zeros_like(hand); cv2.drawContours(hand, cnts, -1, 1, -1)
    hand_soft = cv2.GaussianBlur(hand.astype(np.float32), (3, 3), 0.8)
    hand_soft = np.maximum(hand_soft, cv2.erode(hand, np.ones((3, 3), np.uint8)).astype(np.float32))
    hand_rgba = im.copy(); hand_rgba[..., 3] = (hand_soft * im[..., 3]).astype(np.uint8)
    # base plate: inpaint the coat/turtleneck behind the hand
    hole = cv2.dilate(hand, np.ones((7, 7), np.uint8))
    base_rgb = cv2.inpaint(np.ascontiguousarray(im[..., :3][..., ::-1]), hole * 255, 9, cv2.INPAINT_TELEA)[..., ::-1]
    base = im.copy(); base[..., :3] = np.where(hole[..., None] > 0, base_rgb, im[..., :3])
    # the turtleneck behind the hand is near-black fabric: fill each row of the hole (inside the
    # turtleneck's column) with that row's own visible fabric shade, then soften vertically
    X0n, X1n = hcfg["neck_cols"]
    fill = base[..., :3].astype(np.float32).copy()
    last = im[640, 520, :3].astype(np.float32)
    rowcol = np.zeros((im.shape[0], 3), np.float32)
    for y in range(im.shape[0]):
        seg = im[y, X0n:X1n, :3].astype(np.float32); hm = hole[y, X0n:X1n] > 0
        vis = seg[~hm]; vis = vis[vis.sum(1) < 240]          # visible dark fabric only
        if len(vis) > 4: last = np.median(vis, 0)
        rowcol[y] = last
    rowcol = cv2.GaussianBlur(rowcol[:, None, :], (1, 0), sigmaX=0.1, sigmaY=6)[:, 0, :] if False else np.stack([np.convolve(np.pad(rowcol[:, k], 12, mode="edge"), np.ones(25) / 25, "valid") for k in range(3)], 1)
    rng = np.random.default_rng(0)
    neck = np.zeros(hole.shape, bool); neck[:, X0n:X1n] = hole[:, X0n:X1n] > 0
    tex = rowcol[:, None, :] + rng.normal(0, 2.5, im.shape[:2] + (1,))
    fill = np.where(neck[..., None], tex, fill)
    base[..., :3] = np.clip(fill, 0, 255).astype(np.uint8)
    Image.fromarray(base).save(os.path.join(out_dir, "base_no_hand.png"))
    Image.fromarray(hand_rgba).save(os.path.join(out_dir, "hand.png"))


def _landmarks(im, rgb, skin, cfg, out_dir):
    # --- lip line: prior curve read off the reference, refined to the darkest pixel within +-4 px
    lp = np.array(cfg["lip_prior"], float)
    xs = np.arange(int(lp[0, 0]), int(lp[-1, 0]) + 1)
    lum = rgb.sum(-1)
    prior = np.interp(xs, lp[:, 0], lp[:, 1])
    line = np.array([int(p) - 4 + np.argmin(lum[int(p) - 4:int(p) + 5, x]) for x, p in zip(xs, prior)], float)
    line = _smooth(line, 9)

    # --- eyes: non-skin pixels inside each eye box -> top / bottom curves per column
    eyes = []
    for (x0, y0, x1, y1) in cfg["eye_boxes"]:
        m = ~skin[y0:y1, x0:x1]
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
        cols = [x for x in range(m.shape[1]) if m[:, x].sum() >= 3]
        top = [int(np.argmax(m[:, x])) + y0 for x in cols]
        bot = [int(m.shape[0] - 1 - np.argmax(m[::-1, x])) + y0 for x in cols]
        lidc = rgb[y0 - 14:y0 - 4, x0 + 10:x1 - 10].reshape(-1, 3).mean(0)  # lid skin above the lash
        cx = np.array(cols, float)
        # smooth eyelid contours: low-order fits keep the lash line clean (pupil shadows make raw edges jagged)
        topf = np.polyval(np.polyfit(cx, top, 3), cx); botf = np.polyval(np.polyfit(cx, bot, 2), cx)
        eyes.append({"x": [x + x0 for x in cols], "top": topf.round(2).tolist(),
                     "bot": botf.round(2).tolist(), "lid_rgb": lidc.round().tolist()})

    rig = {
        "size": [im.shape[1], im.shape[0]],
        "mouth": {"x": xs.tolist(), "line": line.round(2).tolist(), "gap_max": cfg["gap_max"],
                  "jaw_box": cfg["jaw_box"], "jaw_bottom": cfg["jaw_bottom"]},
        "eyes": eyes,
        "brows": cfg["brows"],
        "hand": cfg["hand"],
        "lean_point": cfg["lean_point"],
        "skin_mouth": rgb[cfg["skin_mouth_box"][1]:cfg["skin_mouth_box"][3], cfg["skin_mouth_box"][0]:cfg["skin_mouth_box"][2]].reshape(-1, 3).mean(0).round().tolist(),
    }
    json.dump(rig, open(os.path.join(out_dir, "rig.json"), "w"), indent=1)
    print("rig assets ->", out_dir)


# ----------------------------------------------------------------------------- render
class Rig:
    def __init__(self, d):
        self.rig = json.load(open(os.path.join(d, "rig.json")))
        self.base = np.array(Image.open(os.path.join(d, "base_no_hand.png"))).astype(np.float32)
        hp = os.path.join(d, "hand.png")
        self.hand = np.array(Image.open(hp)).astype(np.float32) if self.rig.get("hand") and os.path.exists(hp) else None
        m = self.rig["mouth"]
        self.mx = np.array(m["x"]); self.mline = np.array(m["line"])
        x0, y0, x1, y1 = m["jaw_box"]
        self.jaw = (x0, y0, x1, y1)
        gy, gx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        self.gx, self.gy = gx, gy
        self.line_full = np.interp(np.arange(x0, x1), self.mx, self.mline)  # extends flat past corners
        self.mc = (self.mx[0] + self.mx[-1]) / 2; self.mhw = (self.mx[-1] - self.mx[0]) / 2

    # mouth/jaw ------------------------------------------------------------
    def _mouth(self, img, open_, width):
        if open_ < 0.02 and width > 0.97:
            return
        x0, y0, x1, y1 = self.jaw
        gx, gy = self.gx, self.gy
        D = self.rig["mouth"]["gap_max"] * open_
        line = self.line_full[None, :]
        hw = self.mhw * (0.82 * (0.45 + 0.55 * width))
        u = (gx - self.mc) / hw
        prof = np.clip(1 - u ** 2, 0, 1) ** 0.55                 # lip-opening profile
        wx = np.clip(1 - ((gx - self.mc) / 168.0) ** 2, 0, 1) ** 1.2  # jaw falls off toward ears
        jb = self.rig["mouth"]["jaw_bottom"]
        below = gy >= line
        t = np.clip((gy - line) / (jb - line), 0, 1)
        v_below = 1 - (3 * t ** 2 - 2 * t ** 3)
        ta = np.clip((gy - (line - 40)) / 40, 0, 1)
        ps = np.clip(1 - (u / 1.35) ** 2, 0, 1) ** 1.2                 # smooth width falloff (no seam at the corners)
        v_above = (1 - ps) * (3 * ta ** 2 - 2 * ta ** 3)
        V = np.where(below, v_below, v_above)
        dy = D * wx * V
        # rounding: pull lips toward the centre
        p = (1 - width) * 0.5
        rad = np.clip(1 - (((gx - self.mc) / 150) ** 2 + ((gy - line - 5) / 55) ** 2), 0, 1)
        sx = gx + (gx - self.mc) * p * rad
        sy = gy - dy
        roi = img[y0:y1, x0:x1].copy()
        warped = cv2.remap(roi, (sx - x0).astype(np.float32), (sy - y0).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        # mouth interior between the (fixed) upper lip and the dropped lower lip
        xr = gx[0]
        gap = D * prof[0] * wx[0]
        # lip line moves inward with rounding too
        top = self.line_full + 0.5
        yy = gy
        a = np.clip(yy - top[None, :] + 0.5, 0, 1) * np.clip(top[None, :] + gap[None, :] - yy + 0.5, 0, 1)
        a *= np.clip((gap[None, :] - 0.6) / 4.0, 0, 1) * np.clip(0.55 + D / 12.0, 0, 1)  # small openings fade in, no hard sliver
        if a.max() > 0:
            rel = np.clip((yy - top[None, :]) / np.maximum(gap[None, :], 1), 0, 1)
            inner = np.zeros(roi.shape[:2] + (3,), np.float32)
            dark = np.array([62, 24, 26], np.float32); tongue = np.array([150, 62, 64], np.float32)
            inner[:] = dark
            # tongue: lower part, centred
            tmask = np.clip((rel - 0.62) / 0.15, 0, 1) * np.clip(1 - np.abs(u[0][None, :]) / 0.75, 0, 1) * (D > 9)
            inner = inner * (1 - tmask[..., None]) + tongue * tmask[..., None]
            # upper teeth: band under the upper lip, inside 80% of the width
            th = np.clip(0.30 * gap - 1.5, 0, 9)[None, :]
            tm = np.clip((th - (yy - top[None, :])) / 1.2, 0, 1) * np.clip((0.7 - np.abs(u[0][None, :])) / 0.12, 0, 1) * (D > 10)
            teeth = np.array([226, 218, 206], np.float32) * (0.86 + 0.14 * np.clip(1 - np.abs(u[0][None, :]) / 0.7, 0, 1))[..., None]
            inner = inner * (1 - tm[..., None]) + teeth * tm[..., None]
            # soft shadow under the upper lip and above the lower lip
            sh = np.clip(1 - np.minimum(rel, 1 - rel) * 6, 0, 1) * 0.35
            inner *= (1 - sh[..., None])
            warped[..., :3] = warped[..., :3] * (1 - a[..., None]) + inner * a[..., None]
            warped[..., 3] = np.maximum(warped[..., 3], 255 * a)
        img[y0:y1, x0:x1] = warped

    # brows -------------------------------------------------------------------
    def _brows(self, img, amt):
        if amt < 0.02:
            return
        for (x0, y0, x1, y1) in self.rig["brows"]:
            pad = 26
            X0, Y0, X1, Y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
            gy, gx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            r = np.clip(1 - (((gx - cx) / ((x1 - x0) / 2 + pad)) ** 2 + ((gy - cy) / ((y1 - y0) / 2 + pad)) ** 2), 0, 1)
            dy = -9 * amt * (3 * r ** 2 - 2 * r ** 3)
            roi = img[Y0:Y1, X0:X1].copy()
            img[Y0:Y1, X0:X1] = cv2.remap(roi, gx - X0, (gy - dy - Y0).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    # eyelids -------------------------------------------------------------------
    def _blink(self, img, c):
        if c < 0.03:
            return
        S = 4  # supersample for smooth edges
        for e in self.rig["eyes"]:
            xs = np.array(e["x"], float); top = np.array(e["top"]); bot = np.array(e["bot"])
            x0, x1 = int(xs[0]) - 3, int(xs[-1]) + 4
            y0, y1 = int(top.min()) - 6, int(bot.max()) + 5
            W, H = (x1 - x0) * S, (y1 - y0) * S
            fx = x0 + (np.arange(W) + 0.5) / S
            t = np.interp(fx, xs, top, left=np.nan, right=np.nan)
            b = np.interp(fx, xs, bot, left=np.nan, right=np.nan)
            edge = t + c * (b - t) + c * 1.5
            fy = y0 + (np.arange(H) + 0.5) / S
            Y = fy[:, None]
            valid = ~np.isnan(t)[None, :]
            lid = (Y >= t[None, :] - 5) & (Y <= edge[None, :]) & valid
            lash = (np.abs(Y - edge[None, :]) <= (0.8 + 1.6 * c) * (0.6 + 0.8 * np.clip((fx - xs[0]) / (xs[-1] - xs[0]), 0, 1))[None, :]) & valid & (c > 0.25)
            crease = (np.abs(Y - (t[None, :] - 3 + 0.3 * (edge[None, :] - t[None, :]))) <= 1.0) & (c > 0.6) & valid
            def down(m):
                return m.reshape(H // S, S, W // S, S).mean((1, 3))
            a_lid, a_lash, a_cr = down(lid.astype(np.float32)), down(lash.astype(np.float32)), down(crease.astype(np.float32))
            roi = img[y0:y1, x0:x1]
            # lid colour per column, sampled from the skin just above the lash in the reference
            ref = self.base
            tc = np.interp(np.arange(x0, x1) + 0.5, xs, top)
            colc = np.stack([ref[int(tt) - 9:int(tt) - 6, xx, :3].mean(0) for xx, tt in zip(range(x0, x1), tc)])
            colc = cv2.GaussianBlur(colc[None].astype(np.float32), (1, 9), 3)[0]
            sh = np.linspace(0.97, 0.84, roi.shape[0])[:, None, None]
            lidc = colc[None, :, :] * sh
            # feather the lid's top edge so it melts into the skin above
            fe = np.clip((np.arange(y0, y1)[:, None] - (tc[None, :] - 7)) / 4.0, 0, 1)
            a_lid = a_lid * fe
            roi[..., :3] = roi[..., :3] * (1 - a_lid[..., None]) + lidc * a_lid[..., None]
            lashc = np.array([38, 24, 20], np.float32)
            roi[..., :3] = roi[..., :3] * (1 - a_lash[..., None]) + lashc * a_lash[..., None]
            roi[..., :3] = roi[..., :3] * (1 - 0.07 * a_cr[..., None] * a_lid[..., None])

    # full frame ----------------------------------------------------------------
    def frame(self, st):
        img = self.base.copy()
        self._mouth(img, st.get("open", 0), st.get("width", 1))
        self._brows(img, st.get("brow", 0))
        self._blink(img, st.get("blink", 0))
        Hh, Ww = img.shape[:2]
        br = st.get("breath", 0)
        tilt = st.get("tilt", 0)
        lurch = st.get("lurch_x", 0)
        if self.hand is None:
            # hands-free reference: "point" = lean and glance toward the target on the right
            lp = self.rig.get("lean_point") or {"tilt": -3.0, "dx": 14.0, "brow": 0.35}
            p = st.get("point", 0)
            tilt += p * lp["tilt"]; lurch += p * lp["dx"]
            if p > 0.02:
                self._brows(img, min(1.0, p * lp["brow"]))
            M = cv2.getRotationMatrix2D((Ww * 0.5, Hh), tilt, 1.0 + 0.006 * br)
            M[0, 2] += lurch; M[1, 2] += st.get("bob", 0)
            img = cv2.warpAffine(img, M, (Ww, Hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
            return np.clip(img, 0, 255).astype(np.uint8)
        # pointing hand: rotate about the wrist, upward (negative angle = counter-clockwise on screen)
        ang = st.get("point", 0) * 22.0
        jab = st.get("point", 0) * 14.0
        px, py = self.rig["hand"]["pivot"]
        M = cv2.getRotationMatrix2D((px, py), ang, 1.0)
        M[0, 2] += jab * math.cos(math.radians(-ang)); M[1, 2] += jab * math.sin(math.radians(-ang))
        hand = cv2.warpAffine(self.hand, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        ha = hand[..., 3:4] / 255.0
        img[..., :3] = img[..., :3] * (1 - ha) + hand[..., :3] * ha
        img[..., 3:4] = np.maximum(img[..., 3:4], hand[..., 3:4])
        # whole body: breathing scale, tilt and lurch (pivot at bottom centre)
        M = cv2.getRotationMatrix2D((Ww * 0.5, Hh), tilt, 1.0 + 0.006 * br)
        M[0, 2] += st.get("lurch_x", 0); M[1, 2] += st.get("bob", 0)
        img = cv2.warpAffine(img, M, (Ww, Hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        return np.clip(img, 0, 255).astype(np.uint8)

    def fingertip(self, st):
        """Reference-pixel position of the index fingertip for a given state."""
        if self.hand is None:
            ex = self.rig["eyes"][-1]
            return ex["x"][-1] + st.get("lurch_x", 0), float(np.mean(ex["top"]))
        ang = st.get("point", 0) * 22.0; jab = st.get("point", 0) * 14.0
        px, py = self.rig["hand"]["pivot"]; tx, ty = self.rig["hand"].get("tip", [642, 694])
        a = math.radians(-ang)
        x = px + (tx - px) * math.cos(a) - (ty - py) * math.sin(a) + jab * math.cos(a)
        y = py + (tx - px) * math.sin(a) + (ty - py) * math.cos(a) + jab * math.sin(a)
        return x + st.get("lurch_x", 0), y



# ----------------------------------------------------------------------------- sprite rig
# Hand-drawn sprites (presenter/sprites/*.png, same canvas as the reference) replace the warped mouth and the
# hands-free lean: mouth shapes are blended inside a soft mouth mask, gesture poses are whole-body sprites.
# Blinks and brows are still drawn by the rig on the neutral face, then carried onto whichever pose is showing
# through an affine fitted (ECC) between that pose's face and the neutral face.
VISEMES = {"closed": "neutral", "small": "mouth_small_teeth", "teeth": "mouth_smile_teeth",
           "wide": "mouth_wide", "round": "mouth_round"}
POSES = {"neutral": "neutral", "point": "pose_point", "explain": "pose_explain_two", "present": "pose_present"}
FACE_BOX = (470, 150, 890, 620)


class SpriteRig(Rig):
    def __init__(self, d):
        super().__init__(d)
        sd = os.path.join(d, "sprites")
        Ww, Hh = self.rig["size"]
        def load(n):
            im = np.array(Image.open(os.path.join(sd, n + ".png")).convert("RGBA")).astype(np.float32)
            out = np.zeros((Hh, Ww, 4), np.float32); out[:im.shape[0], :im.shape[1]] = im[:Hh, :Ww]
            return out
        self.spr = {n: load(n) for n in set(VISEMES.values()) | set(POSES.values())}
        self.base = self.spr["neutral"].copy()
        N = self.base
        # soft mouth mask: union of where any mouth sprite differs from neutral
        mm = np.zeros(N.shape[:2], np.uint8)
        for v in VISEMES.values():
            if v == "neutral": continue
            d = (np.abs(self.spr[v][..., :3] - N[..., :3]).max(-1) > 10).astype(np.uint8)
            d[:340] = 0; mm |= d
        mm = cv2.dilate(mm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23)))
        self.mmask = cv2.GaussianBlur(mm.astype(np.float32), (0, 0), 6)[..., None]
        ys, xs = np.nonzero(self.mmask[..., 0] > 0.002)
        self.mbox = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        # neutral -> pose affine for each pose (cached)
        cp = os.path.join(sd, "align.json")
        cache = json.load(open(cp)) if os.path.exists(cp) else {}
        g0 = cv2.cvtColor(N[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
        x0, y0, x1, y1 = FACE_BOX
        mask = np.zeros_like(g0, np.uint8); mask[y0:y1, x0:x1] = 255
        self.W = {}
        for k, n in POSES.items():
            if n in cache:
                self.W[k] = np.array(cache[n], np.float32); continue
            if n == "neutral":
                W = np.eye(2, 3, dtype=np.float32)
            else:
                g = cv2.cvtColor(self.spr[n][..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
                r = cv2.matchTemplate(g, g0[y0:y1, x0:x1], cv2.TM_CCOEFF_NORMED); _, _, _, ml = cv2.minMaxLoc(r)
                W = np.array([[1, 0, ml[0] - x0], [0, 1, ml[1] - y0]], np.float32)
                _, W = cv2.findTransformECC(g0, g, W, cv2.MOTION_AFFINE,
                                            (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-7), mask, 5)
            self.W[k] = W; cache[n] = W.tolist()
        json.dump(cache, open(cp, "w"), indent=1)
        self.tip = tuple(self.rig.get("point_tip") or (1206, 445))

    def _face(self, st):
        """Neutral-pose face with the current mouth shape, brows and lids; and where it differs from neutral."""
        img = self.base.copy()
        vis = st.get("vis") or {"closed": 1.0}
        if any(k != "closed" and w > 0.001 for k, w in vis.items()):
            x0, y0, x1, y1 = self.mbox
            mix = sum(w * self.spr[VISEMES[k]][y0:y1, x0:x1] for k, w in vis.items()) / max(1e-6, sum(vis.values()))
            m = self.mmask[y0:y1, x0:x1]
            img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m) + mix * m
        self._brows(img, max(st.get("brow", 0), 0.35 * st.get("point", 0)))
        self._blink(img, st.get("blink", 0))
        return img

    def frame(self, st):
        face = self._face(st)
        Hh, Ww = face.shape[:2]
        poses = st.get("poses") or {"neutral": 1.0}
        x0, y0, x1, y1 = FACE_BOX
        diff = None
        acc = np.zeros_like(face); tot = 0.0
        for k, w in poses.items():
            if w <= 0.001: continue
            if k == "neutral":
                body = face
            else:
                body = self.spr[POSES[k]].copy()
                if diff is None:
                    d = (np.abs(face[y0:y1, x0:x1, :3] - self.base[y0:y1, x0:x1, :3]).max(-1) > 2).astype(np.uint8)
                    d = cv2.dilate(d, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
                    diff = np.zeros((Hh, Ww), np.float32); diff[y0:y1, x0:x1] = cv2.GaussianBlur(d.astype(np.float32), (0, 0), 4)
                if diff.max() > 0:
                    fw = cv2.warpAffine(face, self.W[k], (Ww, Hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                    aw = cv2.warpAffine(diff, self.W[k], (Ww, Hh), flags=cv2.INTER_LINEAR)[..., None]
                    body[..., :3] = body[..., :3] * (1 - aw) + fw[..., :3] * aw
            acc += w * body; tot += w
        img = acc / max(tot, 1e-6)
        # whole body: breathing, small tilt, the lurch, and a little scale pop on gesture changes
        M = cv2.getRotationMatrix2D((Ww * 0.5, Hh), st.get("tilt", 0), 1.0 + 0.006 * st.get("breath", 0) + 0.018 * st.get("pop", 0))
        M[0, 2] += st.get("lurch_x", 0); M[1, 2] += st.get("bob", 0)
        img = cv2.warpAffine(img, M, (Ww, Hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        return np.clip(img, 0, 255).astype(np.uint8)

    def fingertip(self, st):
        w = (st.get("poses") or {}).get("point", 0)
        if w > 0.5:
            return self.tip[0] + st.get("lurch_x", 0), self.tip[1]
        return super().fingertip(st)


def make_rig(d):
    """SpriteRig when the presenter folder holds sprites, else the warp rig."""
    return SpriteRig(d) if os.path.exists(os.path.join(d, "sprites", "neutral.png")) else Rig(d)


def render(rig_dir, track_json, frames_dir, scale=0.56):
    os.makedirs(frames_dir, exist_ok=True)
    rig = make_rig(rig_dir)
    track = json.load(open(track_json))
    W, H = rig.rig["size"]
    size = (int(round(W * scale)), int(round(H * scale)))
    for i, st in enumerate(track["frames"]):
        p = os.path.join(frames_dir, f"{i + 1:04d}.png")
        if os.path.exists(p):
            continue
        fr = rig.frame(st)
        fr = cv2.resize(fr, size, interpolation=cv2.INTER_AREA)
        Image.fromarray(fr).save(p, compress_level=1)
        if i % 300 == 0:
            print("presenter frame", i + 1)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "build":
        build(sys.argv[2], sys.argv[3])
    elif cmd == "render":
        sc = float(sys.argv[sys.argv.index("--scale") + 1]) if "--scale" in sys.argv else 0.56
        render(sys.argv[2], sys.argv[3], sys.argv[4], sc)
