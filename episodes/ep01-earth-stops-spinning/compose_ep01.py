"""Episode 01 compositor: 3D plates + globe graphics + presenter + captions -> frames.

    .venv/bin/python episodes/ep01-earth-stops-spinning/compose_ep01.py [--frames 1 300 ...] [--out DIR]
    (default: all 1800 frames -> build/frames/%04d.png, resumable)

Layer order: background shot -> shot graphics -> presenter (separate layer, also saved
as build/presenter_layer/%04d.png RGBA) -> captions -> optional corner label (episode.json "label").
"""
import argparse, json, math, os, re, sys
import numpy as np
import cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "plot_switch"))
import gfx
from gfx import W, H, ease, ease_out, back_out
from presenter import make_rig

B = os.path.join(HERE, "build")
EP = json.load(open(os.path.join(HERE, "episode.json")))
TL = json.load(open(os.path.join(B, "timeline.json")))
TRACK = json.load(open(os.path.join(B, "presenter_track.json")))["frames"]
WORDS = json.load(open(os.path.join(B, "words.json")))["words"]
FPS = TL["fps"]; N = TL["frames"]
SH = TL["shots"]
ORDER = ["city_fly", "earth_diagram", "street_stop", "toy_car", "globe_latitudes", "presenter_globe", "vote_card"]
XF = 7  # crossfade frames

YELLOW = (1.0, 0.80, 0.10); CYAN = (0.25, 0.88, 1.0); WHITE = (1, 1, 1); INK = (0.02, 0.03, 0.06)
ORANGE = (1.0, 0.52, 0.12); RED = (1.0, 0.28, 0.25); GREEN = (0.35, 0.95, 0.45); AIR = (0.55, 0.85, 1.0)

TEX = gfx.earth_texture(os.path.join(ROOT, "assets", "geo", "ne_50m_land.geojson"))
GLOBE = gfx.Globe(TEX)
STARS = gfx.stars(5)
RIG = make_rig(os.path.join(HERE, "presenter"))
VOTE = EP["vote"]["choices"]


# ----------------------------------------------------------------------------- helpers
def plate(shot, lf):
    """3D plate for a shot at local frame lf (0-based) upscaled to 1080x1920."""
    n = SH[shot]["render_frames"]
    p = os.path.join(B, "shots", shot, f"{min(lf, n - 1) + 1:04d}.png")
    if not os.path.exists(p):
        c = gfx.canvas((0.15, 0.17, 0.2)); gfx.text(c, f"[{shot} {lf}]", 540, 900, 40, anchor="mm"); return c
    im = cv2.imread(p, cv2.IMREAD_COLOR)[..., ::-1]  # plates are opaque; drop any alpha (BGRA[::-1] would give ARGB)
    im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
    blur = cv2.GaussianBlur(im, (0, 0), 1.2)
    im = cv2.addWeighted(im, 1.35, blur, -0.35, 0)
    return gfx.from_rgba8(im)


def lat_circle(c, lat, cx, cy, color, width=6, alpha=1.0, back_alpha=0.28):
    lon = np.linspace(-180, 180, 721)
    x, y, z = GLOBE.project(lat, lon, cx, cy)
    pts = np.stack([x, y], 1)
    vis = z > 0
    # split into runs of equal visibility
    runs, start = [], 0
    for i in range(1, len(vis) + 1):
        if i == len(vis) or vis[i] != vis[start]:
            runs.append((vis[start], pts[max(0, start - 1):i + 1 if i < len(vis) else i])); start = i
    for v, seg in runs:
        if len(seg) < 2: continue
        if v: gfx.poly(c, seg, color, width, alpha=alpha)
        elif back_alpha > 0: gfx.poly(c, seg, color, max(2, width * 0.5), alpha=alpha * back_alpha, dash=(10, 9))


def dot(c, x, y, r, color, alpha=1.0, ring=None):
    L = np.zeros((H, W, 4), np.float32)
    if ring: cv2.circle(L, (int(x * 16), int(y * 16)), int((r + ring[1]) * 16), (*ring[0], 1), -1, cv2.LINE_AA, 4)
    cv2.circle(L, (int(x * 16), int(y * 16)), int(r * 16), (*color, 1), -1, cv2.LINE_AA, 4)
    L[..., :3] *= L[..., 3:4] if False else 1
    gfx.over(c, L * alpha)


def pill(c, x, y, s, size=34, fg=WHITE, bg=INK, bga=0.72, anchor="mm", fname="Montserrat-ExtraBold", padx=24, pady=12, alpha=1.0, border=None):
    w = gfx.text_width(s, size, fname); h = size * 1.05
    x0 = {"l": x, "m": x - w / 2 - padx, "r": x - w - 2 * padx}[anchor[0]]
    y0 = y - h / 2 - pady
    gfx.rounded_rect(c, x0, y0, x0 + w + 2 * padx, y0 + h + 2 * pady, (h + 2 * pady) / 2, bg, bga * alpha, border=border)
    gfx.text(c, s, x0 + padx, y0 + pady + h * 0.52, size, fname, fg, anchor="lm", alpha=alpha)
    return x0, y0, x0 + w + 2 * padx, y0 + h + 2 * pady


def fade(t, t0, d=0.25):
    return ease((t - t0) / d)


def readout(c, t, value, label="GROUND SPEED", sub="AT THE EQUATOR", color=WHITE, alpha=1.0, live=True, y=780, pulse=0.0, left=40):
    """Live speed readout, left side at mid-height (unboxed, like a broadcast lower-third). value in mph."""
    if alpha <= 0: return None
    v = value if isinstance(value, str) else f"{int(round(value)):,}"
    vw = gfx.text_width(v, 104, "Montserrat-Black"); uw = gfx.text_width(" mph", 48, "Montserrat-ExtraBold")
    sw = gfx.text_width(sub, 24, "Montserrat-ExtraBold") + 5 * len(sub)
    x0, y0, x1, y1 = left, y - 70, left + max(vw + uw, 420, sw) + 48, y + 112
    # soft legibility scrim, no hard box
    gfx.rounded_rect(c, x0, y0, x1, y1, 28, INK, 0.38 * alpha)
    if pulse > 0:
        gfx.rounded_rect(c, x0 - 6 * pulse, y0 - 6 * pulse, x1 + 6 * pulse, y1 + 6 * pulse, 32, YELLOW, 0.22 * pulse * alpha)
    lx = left + 24
    if live:
        on = 0.55 + 0.45 * math.sin(t * 6)
        dot(c, lx + 8, y - 40, 8, RED, alpha * on); lx += 28
    gfx.text(c, label, lx, y - 40, 30, "Montserrat-ExtraBold", (0.92, 0.95, 1.0), anchor="lm", alpha=alpha, tracking=5, shadow=4)
    gfx.text(c, v, left + 20, y + 60, 104, "Montserrat-Black", color, anchor="ls", alpha=alpha, shadow=6)
    gfx.text(c, " mph", left + 20 + vw, y + 60, 48, "Montserrat-ExtraBold", color, anchor="ls", alpha=alpha, shadow=4)
    gfx.text(c, sub, left + 24, y + 90, 24, "Montserrat-ExtraBold", (0.85, 0.88, 0.95), anchor="lm", alpha=alpha, tracking=5, shadow=3)
    return (x0, y0, x1, y1)


# ----------------------------------------------------------------------------- shots
def sh_city_fly(t, lf):
    c = plate("city_fly", lf)
    a = fade(t, 0.15) * (1 - fade(t, SH["city_fly"]["end"] - 0.35, 0.3))
    readout(c, t, 1040, sub="AT THE EQUATOR · YOU", alpha=a)
    # guess chips during the beat
    tg = 3.55
    if t > tg:
        k = back_out((t - tg) / 0.35)
        gfx.text(c, "LOCK IN YOUR GUESS", 540, 440, 50, "Montserrat-Black", YELLOW, anchor="mm", alpha=min(1, k), stroke=6, stroke_color=INK)
        for i, (lab, col) in enumerate((("You stop too", (0.95, 0.35, 0.3)), ("You keep moving", (0.25, 0.7, 1.0)))):
            kk = back_out((t - tg - 0.12 * (i + 1)) / 0.35)
            if kk <= 0: continue
            pill(c, 540, 530 + i * 92, lab, 40, WHITE, col, 0.92, alpha=min(1, kk))
        # 1-second ring timer
        pr = min(1, (t - tg - 0.3) / 1.2)
        if pr > 0:
            ang = np.linspace(-math.pi / 2, -math.pi / 2 + 2 * math.pi * pr, 80)
            gfx.poly(c, np.stack([540 + 28 * np.cos(ang), 722 + 28 * np.sin(ang)], 1), YELLOW, 8)
    return c


def globe_zoom(t, t0, R0, R1, d):
    k = ease_out((t - t0) / d)
    return R0 * (R1 / R0) ** k  # exponential zoom feels like a pull-back


def sh_earth_diagram(t, lf):
    S = SH["earth_diagram"]; lt = t - S["start"]
    c = STARS.copy()
    R = globe_zoom(lt, 0.0, 2600, 310, 1.6)
    lon0 = -78 - 9 * lt              # surface moves east (screen right)
    cx, cy = 540, 862 + (1 - ease_out(lt / 1.6)) * 600
    sp = GLOBE.render(R, lon0, 14); n = sp.shape[0]
    gfx.over(c, sp, int(cx - n / 2), int(cy - n / 2))
    GLOBE.last.update(R=R)
    ea = fade(lt, 1.2, 0.5)
    if ea > 0:
        lat_circle(c, 0, cx, cy, YELLOW, 7, ea, 0.25)
        x, y, z = GLOBE.project(0, np.array([lon0 + 10]), cx, cy)
        gfx.text(c, "EQUATOR", cx - R * 0.98, cy + 24, 30, "Montserrat-ExtraBold", YELLOW, anchor="lt", alpha=ea, stroke=4, stroke_color=INK)
    # east arrow along the front of the equator
    tea = S.get("t_east", 2.1)
    ka = fade(lt, tea - 0.2, 0.4)
    if ka > 0:
        lons = np.linspace(lon0 - 50, lon0 - 50 + 100 * ease_out((lt - tea + 0.2) / 0.7), 60)
        x, y, z = GLOBE.project(-9, lons, cx, cy)
        pts = np.stack([x, y], 1)
        if len(pts) > 3 and np.linalg.norm(pts[-1] - pts[0]) > 40:
            gfx.curved_arrow(c, pts, WHITE, 12, 40, ka)
        gfx.text(c, "EAST", cx + R * 0.55, cy + R * 0.32, 44, "Montserrat-Black", WHITE, anchor="mm", alpha=ka, stroke=5, stroke_color=INK)
        # "you" marker riding the equator
        yl = lon0 - 25 + 0 * lt
        x, y, z = GLOBE.project(0, np.array([lon0 + 8 - 0]), cx, cy)
    # "you are here" pin on the equator, riding east with the surface
    pin_lon = -78 + 8 - 9 * 1.2
    if lt > 1.2:
        px, py, pz = GLOBE.project(0, np.array([pin_lon]), cx, cy)
        if pz[0] > 0.05:
            pa = fade(lt, 1.4, 0.4)
            dot(c, px[0], py[0], 12, RED, pa, ring=(WHITE, 4))
            pill(c, px[0], py[0] - 52, "YOU", 30, WHITE, RED, 0.95, alpha=pa)
    # banner (exact wording from the brief)
    tb = 2.55
    kb = back_out((lt - tb) / 0.4)
    if kb > 0:
        a = min(1, kb)
        gfx.rounded_rect(c, 90, 262, 990, 412, 36, INK, 0.75 * a, border=(YELLOW, 3))
        gfx.text(c, "Ground speed at equator:", 540, 304, 42, "Montserrat-ExtraBold", (0.9, 0.93, 1), anchor="mm", alpha=a)
        gfx.text(c, "~1,040 mph", 540, 368, 92, "Montserrat-Black", YELLOW, anchor="mm", alpha=a, scale=0.85 + 0.15 * min(1, kb))
    # ground, air, you: all moving east together (equal arrows = same speed)
    tf = S.get("t_feel", 5.6)
    for i, (lab, colr) in enumerate((("GROUND", GREEN), ("AIR", AIR), ("YOU", YELLOW))):
        k = back_out((lt - tf - 0.25 * i - 0.6) / 0.35)
        if k <= 0: continue
        x = 105 + i * 300
        pill(c, x, 462, lab + " →", 34, INK, colr, 0.95, anchor="lm", alpha=min(1, k))
    kk = fade(lt, tf + 1.6, 0.4)
    if kk > 0:
        gfx.text(c, "moving together, so you don't feel it", 540, 512, 30, "Montserrat-SemiBold", (0.85, 0.9, 1), anchor="mm", alpha=kk)
    # closing push-in toward street level
    tz = S["end"] - S["start"] - 0.45
    if lt > tz:
        k = ease((lt - tz) / 0.45)
        c2 = cv2.resize(c, None, fx=1 + 1.2 * k, fy=1 + 1.2 * k, interpolation=cv2.INTER_LINEAR)
        hh, ww = c2.shape[:2]; y0, x0 = (hh - H) // 2 + int(100 * k), (ww - W) // 2
        c = np.ascontiguousarray(c2[y0:y0 + H, x0:x0 + W])
    return c


def guide_line(c, tip, target, alpha):
    if alpha <= 0: return
    p0, p1 = np.array(tip, float), np.array(target, float)
    mid = (p0 + p1) / 2 + np.array([180, 0])
    s = np.linspace(0, 1, 60)[:, None]
    pts = (1 - s) ** 2 * p0 + 2 * (1 - s) * s * mid + s ** 2 * p1
    gfx.poly(c, pts[4:], YELLOW, 6, alpha=alpha, dash=(16, 12))
    dot(c, p1[0], p1[1], 10, YELLOW, alpha)


def sh_street_stop(t, lf, pstate=None):
    S = SH["street_stop"]; lt = t - S["start"]
    c = plate("street_stop", lf)
    td = lt - S["t_drop"]
    v = 1040.0 if td < 0 else 1040.0 * (1 - ease(min(1, td)))
    col = WHITE if td < 0 else (RED if td >= 1 else tuple(np.array(WHITE) * (1 - td) + np.array(RED) * td))
    pulse = 0.0
    tw = S["t_watch"]
    if tw - 0.1 < lt < S["t_drop"] + 1.2:
        pulse = 0.5 + 0.5 * math.sin((lt - tw) * 7)
    sub = "SOLID GROUND · EQUATOR" if td < 1 else "GROUND HAS STOPPED"
    box = readout(c, t, v, sub=sub, color=col, alpha=fade(lt, 0.0, 0.3), pulse=pulse * 0.8, live=td < 1, y=820, left=448)
    if td >= 0 and td < 1.1:  # motion streak on the dropping number
        pass
    # presenter guide line from fingertip to the counter (while pointing)
    # (the host's raised point aims up-right at this readout; no guide line over his face)
    # separate eastward arrows: air (sky) and loose objects (street)
    ka = back_out((td - 0.25) / 0.45)
    if ka > 0:
        a = min(1, ka)
        for i, y in enumerate((560, 640, 720)):
            off = ((lt * 520 + i * 170) % 900) - 300
            gfx.arrow(c, (80 + off, y), (80 + off + 260, y), AIR, 9, 30, a * 0.85)
        pill(c, 300, 820 - 330, "AIR: keeps moving east →", 34, INK, AIR, 0.95, alpha=a)
    ko = back_out((td - 0.55) / 0.45)
    if ko > 0:
        a = min(1, ko)
        gfx.arrow(c, (330, 1000), (330 + 470 * min(1, ko), 1000), ORANGE, 16, 46, a, outline=(INK, 3))
        pill(c, 540, 1068, "LOOSE OBJECTS: keep moving east →", 34, INK, ORANGE, 0.95, alpha=a)
    return c


def sh_toy_car(t, lf):
    S = SH["toy_car"]; lt = t - S["start"]
    c = plate("toy_car", lf)
    ti = S.get("t_inertia", 2.5)
    k = back_out((lt - ti) / 0.4)
    if k > 0 and lt < S["t_brake"] - 0.3:
        a = min(1, k) * (1 - fade(lt, S["t_brake"] - 0.6, 0.3))
        gfx.text(c, "INERTIA", 540, 420, 120, "Montserrat-Black", YELLOW, anchor="mm", alpha=a, stroke=8, stroke_color=INK, scale=0.8 + 0.2 * min(1, k))
        gfx.text(c, "moving things keep moving", 540, 520, 40, "Montserrat-ExtraBold", WHITE, anchor="mm", alpha=a, stroke=5, stroke_color=INK)
        gfx.text(c, "until something slows them", 540, 572, 40, "Montserrat-ExtraBold", WHITE, anchor="mm", alpha=a, stroke=5, stroke_color=INK)
    tb = S["t_brake"]
    if tb - 0.05 < lt < S["t_replay"]:
        kk = back_out((lt - tb + 0.05) / 0.25)
        pill(c, 540, 470, "BRAKES!", 54, WHITE, RED, 0.95, alpha=min(1, kk))
    if lt >= S["t_replay"]:
        a = fade(lt, S["t_replay"], 0.2)
        pill(c, 540, 300, "SLOW MOTION ×0.2", 34, INK, YELLOW, 0.95, alpha=a)
        for key, lab, colr, yy in (("t_car_slows", "The car slows down", RED, 440),
                                   ("t_body", "The block keeps moving →", GREEN, 530),
                                   ("t_hit_target", "Until the bumper slows it", ORANGE, 620)):
            kk = back_out((lt - S[key] + 0.05) / 0.35)
            if kk > 0:
                pill(c, 540, yy, lab, 40, INK, colr, 0.95, alpha=min(1, kk))
    return c


def sh_globe_latitudes(t, lf):
    S = SH["globe_latitudes"]; lt = t - S["start"]
    c = STARS.copy()
    R = 330 + 15 * ease(lt / 1.0)
    cx, cy = 540, 790
    lon0 = -40 - 7 * lt
    tilt = 26
    sp = GLOBE.render(R, lon0, tilt); n = sp.shape[0]
    gfx.over(c, sp, int(cx - n / 2), int(cy - n / 2))
    tp = S["t_poles"] - 1.0
    a60 = fade(lt, tp, 0.4); aeq = fade(lt, S["t_point"] - 0.3, 0.4)
    lat_circle(c, 0, cx, cy, YELLOW, 7 if aeq > 0 else 4, 0.45 + 0.55 * aeq, 0.3)
    if a60 > 0:
        lat_circle(c, 60, cx, cy, CYAN, 7, a60, 0.35)
        x, y, z = GLOBE.project(90, np.array([0.0]), cx, cy)
        gfx.text(c, "N", x[0], y[0] - 4, 34, "Montserrat-Black", WHITE, anchor="mm", alpha=a60, stroke=4, stroke_color=INK)
        pill(c, 70, 330, "60°N  ≈ 520 mph", 40, INK, CYAN, 0.95, anchor="lm", alpha=a60 * (1 - fade(lt, S["t_bigger"] - 0.3, 0.2)))
    if aeq > 0:
        pill(c, 70, 412, "Equator  ≈ 1,040 mph", 40, INK, YELLOW, 0.95, anchor="lm", alpha=aeq * (1 - fade(lt, S["t_bigger"] - 0.3, 0.2)))
    # two points start together and ride their circles for the same time
    t0 = S["t_point"] - 0.2
    if lt > t0:
        el = lt - t0
        start_lon = lon0 + (lt - t0) * 7 - 40     # fixed on the surface
        trail = min(el * 7 * 2.2, 300)
        for lat, col in ((0, YELLOW), (60, CYAN)):
            lons = np.linspace(start_lon - 0, start_lon + trail, 80)
            lons_s = np.linspace(start_lon, start_lon + trail, 80)
            x, y, z = GLOBE.project(lat, lons_s, cx, cy)
            vis = z > -0.05
            pts = np.stack([x, y], 1)[vis]
            if len(pts) > 2: gfx.poly(c, pts, col, 14, alpha=0.75)
            if z[-1] > -0.1:
                dot(c, x[-1], y[-1], 14, col, 1.0, ring=(INK, 4))
        # schematic: same turn, different circle sizes
    tbg = S["t_bigger"] - 0.2
    kb = back_out((lt - tbg) / 0.4)
    if kb > 0:
        a = min(1, kb)
        gfx.rounded_rect(c, 70, 276, 1010, 452, 30, INK, 0.8 * a)
        gfx.text(c, "Same turn, same time (23 h 56 min)", 540, 312, 36, "Montserrat-ExtraBold", WHITE, anchor="mm", alpha=a)
        gfx.text(c, "Equator: 24,901 mi around · ~1,040 mph", 540, 365, 33, "Montserrat-ExtraBold", YELLOW, anchor="mm", alpha=a)
        gfx.text(c, "60°N: ~12,450 mi around · ~520 mph", 540, 415, 33, "Montserrat-ExtraBold", CYAN, anchor="mm", alpha=a)
    return c


def sh_presenter_globe(t, lf):
    S = SH["presenter_globe"]; lt = t - S["start"]
    c = STARS.copy()
    k = ease(lt / 0.8)
    R = 345 * (1 - k) + 240 * k
    cx, cy = 540 * (1 - k) + 650 * k, 790 * (1 - k) + 570 * k
    lon0 = -40 - 7 * (lt + (S["start"] - SH["globe_latitudes"]["start"]))
    sp = GLOBE.render(R, lon0, 26 * (1 - k) + 12 * k); n = sp.shape[0]
    gfx.over(c, sp, int(cx - n / 2), int(cy - n / 2))
    lat_circle(c, 0, cx, cy, YELLOW, 5, 0.6 * (1 - k) + 0.25 * k, 0.2)
    tg = S["t_gravity"] - 0.15
    kg = back_out((lt - tg) / 0.4)
    if kg > 0:
        a = min(1, kg)
        for ang in range(0, 360, 45):
            u = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
            p0 = np.array([cx, cy]) + u * (R + 85)
            p1 = np.array([cx, cy]) + u * (R + 18)
            gfx.arrow(c, p0, p0 + (p1 - p0) * min(1, kg), GREEN, 9, 28, a, outline=(INK, 2))
        pill(c, 56, 300, "Gravity: still pulling", 38, INK, GREEN, 0.95, anchor="lm", alpha=a)
    tc = S["t_changed"] - 0.1
    for i, (lab, colr) in enumerate((("Changed: the ground's motion", YELLOW), ("Not changed: Earth's pull", GREEN))):
        kk = back_out((lt - tc - 0.9 * i) / 0.4)
        if kk > 0:
            pill(c, 540, 948 + 72 * i, lab, 36, INK, colr, 0.95, alpha=min(1, kk))
    return c


_ICONS = {}


def vote_icon(kind, R=118):
    if kind in _ICONS: return _ICONS[kind]
    sp = GLOBE.render(R, -20, 22)
    n = sp.shape[0]; pad = 90
    L = np.zeros((n + 2 * pad, n + 2 * pad, 4), np.float32)
    cx = cy = (n + 2 * pad) / 2
    def ring(front):
        M = np.zeros_like(L)
        th = np.linspace(0, 2 * math.pi, 240)
        for rr, w_, col in ((1.75, 22, (0.85, 0.78, 0.6)), (1.45, 10, (0.95, 0.9, 0.75))):
            x = cx + R * rr * np.cos(th); y = cy + R * rr * 0.28 * np.sin(th) - R * rr * 0.12 * np.cos(th)
            sel = (np.sin(th) > 0) if front else (np.sin(th) <= 0)
            pts = np.stack([x, y], 1)
            idx = np.where(sel)[0]
            if len(idx) > 1:
                seg = pts[idx[0]:idx[-1] + 1]
                cv2.polylines(M, [np.round(seg * 16).astype(np.int32)], False, (*col, 1), w_, cv2.LINE_AA, 4)
        return M
    if kind == "A":
        gfx.over(L, ring(False)); gfx.over(L, sp, pad, pad); gfx.over(L, ring(True))
    else:
        gfx.over(L, sp, pad, pad)
        for i, (dx, dy) in enumerate(((-0.55, -1.15), (0.1, -1.3), (0.7, -1.05))):  # meltwater drops
            x, y = cx + dx * R, cy + dy * R + 40
            r = 20 - 3 * i
            cv2.circle(L, (int(x * 16), int(y * 16)), int(r * 16), (0.35, 0.75, 1.0, 1), -1, cv2.LINE_AA, 4)
            tri = np.array([[x - r * 0.95, y - r * 0.3], [x + r * 0.95, y - r * 0.3], [x, y - r * 2.2]])
            cv2.fillPoly(L, [np.round(tri * 16).astype(np.int32)], (0.35, 0.75, 1.0, 1), cv2.LINE_AA, 4)
    _ICONS[kind] = L
    return L


def sh_vote_card(t, lf):
    S = SH["vote_card"]; lt = t - S["start"]
    c = gfx.vgrad((0.05, 0.07, 0.2), (0.02, 0.02, 0.07))
    gfx.over(c, STARS * 0.45)
    gfx.text(c, "NEXT EPISODE", 540, 312, 40, "Montserrat-ExtraBold", (0.8, 0.85, 1), anchor="mm", tracking=6)
    gfx.text(c, "YOU PICK", 540, 384, 80, "Montserrat-Black", WHITE, anchor="mm")
    for i, (key, colr) in enumerate((("A", (1.0, 0.62, 0.15)), ("B", (0.25, 0.7, 1.0)))):
        k = min(1.0, 0.9 + 0.1 * back_out((lt - 0.08 * i) / 0.3))  # visible from the first frame
        y0 = 452 + i * 306; y1 = y0 + 282
        gfx.rounded_rect(c, 80, y0, 930, y1, 40, (0.07, 0.09, 0.2), 0.92, border=(colr, 5))
        ic = vote_icon(key)
        s = 0.85 * k
        icr = cv2.resize(ic, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        gfx.over(c, icr, int(250 - icr.shape[1] / 2), int((y0 + y1) / 2 - icr.shape[0] / 2))
        gfx.rounded_rect(c, 430, y0 + 34, 530, y0 + 134, 50, colr, 1.0)
        gfx.text(c, key, 480, y0 + 86, 72, "Montserrat-Black", INK, anchor="mm")
        words_ = VOTE[key].split()
        line1 = " ".join(words_[:2]); line2 = " ".join(words_[2:])
        gfx.text(c, line1, 430, y0 + 180, 50, "Montserrat-Black", WHITE, anchor="lm")
        if line2: gfx.text(c, line2, 430, y0 + 236, 50, "Montserrat-Black", WHITE, anchor="lm")
    pul = 0.5 + 0.5 * math.sin(lt * 5)
    pill(c, 540, 1086, "Comment A or B", 50, INK, YELLOW, 0.95, border=(WHITE, 2 + 2 * pul))
    return c


SHOT_FN = {"city_fly": sh_city_fly, "earth_diagram": sh_earth_diagram, "street_stop": sh_street_stop,
           "toy_car": sh_toy_car, "globe_latitudes": sh_globe_latitudes, "presenter_globe": sh_presenter_globe,
           "vote_card": sh_vote_card}


# ----------------------------------------------------------------------------- presenter placement
# lower-left, waist-up (bottom of the PNG runs off-frame); shared with qa.py via episode.json
BASE_SCALE, BASE_X, BASE_Y = EP["presenter_place"]["base"]
BIG_SCALE, BIG_X, BIG_Y = EP["presenter_place"]["big"]


def presenter_place(t):
    s = SH["presenter_globe"]
    k = ease((t - s["start"]) / 0.7) * (1 - ease((t - s["end"] + 0.1) / 0.5))
    return (BASE_SCALE + (BIG_SCALE - BASE_SCALE) * k, BASE_X + (BIG_X - BASE_X) * k, BASE_Y + (BIG_Y - BASE_Y) * k)


def caption_y(t):
    s = SH["presenter_globe"]
    k = ease((t - s["start"]) / 0.7) * (1 - ease((t - s["end"] + 0.1) / 0.5))
    return 1182 - 70 * k


# ----------------------------------------------------------------------------- captions
def caption_chunks():
    """Balanced 2-4 word chunks; breaks at sentence ends first, then commas/colons, never a 1-word tail."""
    import math as _m
    # merge multi-word units first: display replacements (e.g. a spoken number -> numerals) and keep-together phrases
    units = dict(EP.get("caption_display", {})); units.update({k: k for k in EP.get("caption_keep", [])})
    toks, i = [], 0
    while i < len(WORDS):
        for src, dst in units.items():
            n = len(src.split())
            seg = WORDS[i:i + n]
            if len(seg) == n and [re.sub(r"[^a-z0-9]", "", w["w"].lower()) for w in seg] == [re.sub(r"[^a-z0-9]", "", x.lower()) for x in src.split()]:
                punct = re.sub(r"[A-Za-z0-9']+$", "", seg[-1]["w"][::-1])[::-1] if False else re.findall(r"[^A-Za-z0-9']*$", seg[-1]["w"])[0]
                toks.append({"w": dst + punct, "start": seg[0]["start"], "end": seg[-1]["end"], "n": n}); i += n; break
        else:
            toks.append(dict(WORDS[i], n=1)); i += 1
    phrases, cur = [], []
    for w in toks:
        cur.append(w)
        if w["w"][-1] in ".?!,:;":
            phrases.append(cur); cur = []
    if cur: phrases.append(cur)
    # merge 1-word phrases into a neighbour inside the same sentence
    merged = []
    for ph in phrases:
        if merged and (len(ph) == 1 or len(merged[-1]) == 1) and merged[-1][-1]["w"][-1] not in ".?!" and len(merged[-1]) + len(ph) <= 4:
            merged[-1] = merged[-1] + ph
        else:
            merged.append(ph)
    WEAK = {"the", "a", "an", "and", "of", "to", "in", "at", "on", "is", "was", "only", "one", "much", "near",
            "your", "you", "when", "but", "or", "all", "so", "just", "with", "until", "about", "thousand", "are"}
    def cost(ch):
        n = len(ch); c = {1: 3.2, 2: 0, 3: 0.2, 4: 1.6, 5: 9.0}.get(n, 99)
        last = re.sub(r"[^a-z]", "", ch[-1]["w"].lower())
        if last in WEAK and ch[-1]["w"][-1] not in ".?!,:": c += 4
        return c
    chunks = []
    for ph in merged:   # DP split of each phrase into chunks of 1-5 words with minimum cost
        n = len(ph); best = [0.0] + [1e9] * n; prev = [0] * (n + 1)
        for j in range(1, n + 1):
            for k in range(1, 6):
                if j - k >= 0 and best[j - k] + cost(ph[j - k:j]) < best[j]:
                    best[j] = best[j - k] + cost(ph[j - k:j]); prev[j] = j - k
        cuts, j = [], n
        while j > 0: cuts.append((prev[j], j)); j = prev[j]
        for a_, b_ in reversed(cuts): chunks.append(ph[a_:b_])
    out = []
    for i, ch in enumerate(chunks):
        s = ch[0]["start"]; e = ch[-1]["end"]
        nxt = chunks[i + 1][0]["start"] if i + 1 < len(chunks) else e + 0.6
        out.append({"start": round(s, 3), "end": round(min(nxt, e + 0.5), 3), "words": ch})
    return out


CAPS = caption_chunks()


def draw_caption(c, t):
    y = caption_y(t)
    for cp in CAPS:
        if cp["start"] - 0.02 <= t < cp["end"]:
            ws = [w["w"] for w in cp["words"]]
            size = 80
            full = " ".join(ws)
            while gfx.text_width(full, size, "Montserrat-BlackItalic") > 820: size -= 2
            k = back_out((t - cp["start"]) / 0.16)
            x = 540 - gfx.text_width(full, size, "Montserrat-BlackItalic") / 2
            for w in cp["words"]:
                active = w["start"] - 0.02 <= t
                col = YELLOW if (w["start"] - 0.02 <= t < w["end"] + 0.05) else WHITE
                gfx.text(c, w["w"], x, y, size, "Montserrat-BlackItalic", col, anchor="lm", stroke=8, stroke_color=INK,
                         alpha=min(1, k) * (1.0 if active else 0.92))
                x += gfx.text_width(w["w"] + " ", size, "Montserrat-BlackItalic")
            return


def write_srt(path):
    def ts(x):
        h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
        return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"
    with open(path, "w") as f:
        for i, cp in enumerate(CAPS, 1):
            f.write(f"{i}\n{ts(cp['start'])} --> {ts(cp['end'])}\n{' '.join(w['w'] for w in cp['words'])}\n\n")


# ----------------------------------------------------------------------------- frame
def shot_at(f):
    for s in ORDER:
        if SH[s]["f0"] <= f < SH[s]["f1"]:
            return s


def render_frame(f, save_presenter=None):
    t = f / FPS
    s = shot_at(f)
    st = TRACK[f]
    sc, px, py = presenter_place(t)
    tip = RIG.fingertip(st); tip = (px + tip[0] * sc, py + tip[1] * sc)
    pw = (st.get("poses") or {}).get("point")
    pstate = (tip, ease((pw - 0.5) / 0.4) if pw is not None else ease((st["point"] - 0.35) / 0.4)) if s == "street_stop" else None
    fn = SHOT_FN[s]
    c = fn(t, f - SH[s]["f0"], pstate) if s == "street_stop" else fn(t, f - SH[s]["f0"])
    i = ORDER.index(s)
    if i > 0 and f - SH[s]["f0"] < XF and s not in ("presenter_globe", "vote_card"):
        prev = ORDER[i - 1]
        k = (f - SH[s]["f0"] + 1) / (XF + 1)
        pf = f - SH[prev]["f0"]
        pc = SHOT_FN[prev](t, pf) if prev != "street_stop" else sh_street_stop(t, pf, None)
        c = pc * (1 - ease(k)) + c * ease(k)
    # presenter layer
    fr = RIG.frame(st)
    w_, h_ = int(round(fr.shape[1] * sc)), int(round(fr.shape[0] * sc))
    fr = cv2.resize(fr, (w_, h_), interpolation=cv2.INTER_AREA)
    if save_presenter:
        Image.fromarray(fr).save(save_presenter, compress_level=1)
    pl = gfx.from_rgba8(fr)
    # soft contact shadow behind the presenter for separation
    sh = cv2.GaussianBlur(pl[..., 3], (0, 0), 14)
    shadow = np.zeros_like(pl); shadow[..., 3] = sh * 0.45
    gfx.over(c, shadow, int(px) + 14, int(py) + 8)
    gfx.over(c, pl, int(px), int(py))
    draw_caption(c, t)
    # label
    if EP.get("label"):  # optional corner label; null in episode.json turns it off
        gfx.rounded_rect(c, 40, 196, 40 + gfx.text_width(EP["label"], 28, "Montserrat-SemiBold") + 44, 244, 24, INK, 0.55)
        gfx.text(c, EP["label"], 62, 220, 28, "Montserrat-SemiBold", (0.95, 0.95, 0.95), anchor="lm")
    return gfx.to_rgb8(c)


def render_cover(path):
    S = SH["street_stop"]
    lf = int((S["t_drop"] + 1.6) * FPS)
    c = plate("street_stop", lf)
    shade = gfx.vgrad((0.0, 0.0, 0.05), (0.0, 0.0, 0.05)); shade[..., 3] = np.linspace(0.75, 0.0, H)[:, None] ** 1.4
    shade[..., :3] *= shade[..., 3:4]; gfx.over(c, shade)
    gfx.text(c, "PLOT SWITCH · EP 01", 540, 300, 40, "Montserrat-ExtraBold", YELLOW, anchor="mm", tracking=6, stroke=4, stroke_color=INK)
    for k, line in enumerate(("WHAT IF EARTH", "STOPPED", "SPINNING?")):
        gfx.text(c, line, 540, 420 + k * 128, 118 if k else 104, "Montserrat-Black", WHITE, anchor="mm", stroke=10, stroke_color=INK, shadow=12)
    pill(c, 540, 830, "in ONE second", 54, INK, YELLOW, 0.97)
    gfx.rounded_rect(c, 210, 900, 870, 1060, 34, INK, 0.78, border=(RED, 4))
    gfx.text(c, "GROUND SPEED", 540, 940, 32, "Montserrat-ExtraBold", (0.85, 0.9, 1.0), anchor="mm", tracking=4)
    gfx.text(c, "1,040 → 0 mph", 540, 1008, 78, "Montserrat-Black", RED, anchor="mm")
    st = dict(TRACK[0]); st.update(open=0.75, width=0.55, brow=1.0, blink=0, point=0.0, vis={"wide": 1.0}, poses={"point": 1.0}, pop=0)
    fr = RIG.frame(st); sc = 0.62
    fr = cv2.resize(fr, (int(fr.shape[1] * sc), int(fr.shape[0] * sc)), interpolation=cv2.INTER_AREA)
    pl = gfx.from_rgba8(fr)
    shd = np.zeros_like(pl); shd[..., 3] = cv2.GaussianBlur(pl[..., 3], (0, 0), 14) * 0.45
    gfx.over(c, shd, -22, 1150); gfx.over(c, pl, -36, 1140)
    if EP.get("label"):  # optional corner label; null in episode.json turns it off
        gfx.rounded_rect(c, 40, 196, 40 + gfx.text_width(EP["label"], 28, "Montserrat-SemiBold") + 44, 244, 24, INK, 0.55)
        gfx.text(c, EP["label"], 62, 220, 28, "Montserrat-SemiBold", (0.95, 0.95, 0.95), anchor="lm")
    Image.fromarray(gfx.to_rgb8(c)).save(path)
    print("cover ->", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, nargs="*"); ap.add_argument("--out")
    ap.add_argument("--start", type=int, default=0); ap.add_argument("--end", type=int, default=N)
    ap.add_argument("--srt", action="store_true"); ap.add_argument("--cover", action="store_true")
    a = ap.parse_args()
    if a.srt:
        write_srt(os.path.join(HERE, "captions.srt")); print("captions.srt written", len(CAPS)); sys.exit()
    if a.cover:
        render_cover(os.path.join(HERE, "cover.png")); sys.exit()
    out = a.out or os.path.join(B, "frames"); os.makedirs(out, exist_ok=True)
    pdir = None  # reusable presenter layer is exported separately (plot_switch/presenter.py render)
    if pdir: os.makedirs(pdir, exist_ok=True)
    frames = a.frames if a.frames is not None else range(a.start, a.end)
    import time
    t0 = time.time()
    for k, f in enumerate(frames):
        p = os.path.join(out, f"{f + 1:04d}.png")
        if os.path.exists(p) and a.frames is None: continue
        img = render_frame(f, os.path.join(pdir, f"{f + 1:04d}.png") if pdir else None)
        cv2.imwrite(p, img[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])
        if k % 60 == 0: print(f"frame {f + 1} ({time.time() - t0:.0f}s)", flush=True)
