"""Small 2D graphics kit for Plot Switch episodes (numpy + OpenCV + Pillow).

Frames are float32 premultiplied RGBA (0..1), 1080x1920.  Everything drawn here is
original: an orthographic globe renderer (Natural Earth land, public domain),
anti-aliased lines/arrows, panels, text and captions.
"""
import json, math, os
from functools import lru_cache
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "assets", "fonts")
W, H = 1080, 1920


# ----------------------------------------------------------------------------- canvas
def canvas(color=None):
    c = np.zeros((H, W, 4), np.float32)
    if color is not None:
        c[..., :3] = color; c[..., 3] = 1
    return c


def over(dst, src, x=0, y=0, opacity=1.0):
    """Composite premultiplied src (h,w,4 float) onto dst at (x,y)."""
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return dst
    s = src[y0 - y:y1 - y, x0 - x:x1 - x] * opacity
    d = dst[y0:y1, x0:x1]
    d[:] = s + d * (1 - s[..., 3:4])
    return dst


def from_rgba8(img):
    a = np.asarray(img).astype(np.float32) / 255.0
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones(a.shape[:2] + (1,), np.float32)], 2)
    a[..., :3] *= a[..., 3:4]
    return a


def to_rgb8(c):
    return (np.clip(c[..., :3], 0, 1) * 255 + 0.5).astype(np.uint8)


def vgrad(top, bottom, h=H, w=W):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    c = np.empty((h, w, 4), np.float32)
    c[..., :3] = np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t
    c[..., 3] = 1
    return c


# ----------------------------------------------------------------------------- vector
def _layer():
    return np.zeros((H, W, 4), np.uint8)


def poly(dst, pts, color, width=4, closed=False, alpha=1.0, dash=None):
    """Anti-aliased polyline. color = (r,g,b) 0..1."""
    pts = np.asarray(pts, np.float64)
    if len(pts) < 2:
        return
    L = np.zeros((H, W), np.uint8)
    S = 4  # sub-pixel bits
    segs = [pts]
    if dash:
        on, off = dash; segs = []; acc = 0; cur = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            d = np.linalg.norm(b - a); n = max(1, int(d / 2));
            for k in range(1, n + 1):
                p = a + (b - a) * k / n; acc += d / n
                ph = acc % (on + off)
                if ph < on: cur.append(p)
                else:
                    if len(cur) > 1: segs.append(np.array(cur))
                    cur = [p]
        if len(cur) > 1: segs.append(np.array(cur))
    for sgm in segs:
        cv2.polylines(L, [np.round(sgm * (1 << S)).astype(np.int32)], closed, 255, int(round(width)), cv2.LINE_AA, S)
    a = (L.astype(np.float32) / 255.0)[..., None] * alpha
    src = np.concatenate([np.array(color, np.float32)[None, None, :] * a, a], 2)
    dst[:] = src + dst * (1 - a)


def fill_poly(dst, pts, color, alpha=1.0):
    L = np.zeros((H, W), np.uint8); S = 4
    cv2.fillPoly(L, [np.round(np.asarray(pts) * (1 << S)).astype(np.int32)], 255, cv2.LINE_AA, S)
    a = (L.astype(np.float32) / 255.0)[..., None] * alpha
    src = np.concatenate([np.array(color, np.float32)[None, None, :] * a, a], 2)
    dst[:] = src + dst * (1 - a)


def arrow(dst, p0, p1, color, width=10, head=34, alpha=1.0, outline=None):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0; n = np.linalg.norm(d)
    if n < 1: return
    u = d / n; v = np.array([-u[1], u[0]])
    base = p1 - u * head
    tri = [p1 + u * 2, base + v * head * 0.62, base - v * head * 0.62]
    shaft = [p0 + v * width / 2, base + v * width / 2, base - v * width / 2, p0 - v * width / 2]
    if outline:
        oc, ow = outline
        fill_poly(dst, [p1 + u * (2 + ow)] + [base + v * (head * 0.62 + ow * 1.6) - u * ow] + [base - v * (head * 0.62 + ow * 1.6) - u * ow], oc, alpha)
        fill_poly(dst, [p0 + v * (width / 2 + ow) - u * ow, base + v * (width / 2 + ow), base - v * (width / 2 + ow), p0 - v * (width / 2 + ow) - u * ow], oc, alpha)
    fill_poly(dst, shaft, color, alpha); fill_poly(dst, tri, color, alpha)


def curved_arrow(dst, pts, color, width=10, head=30, alpha=1.0):
    pts = np.asarray(pts, float)
    poly(dst, pts[:-2], color, width, alpha=alpha)
    arrow(dst, pts[-3], pts[-1], color, width, head, alpha)


def rounded_rect(dst, x0, y0, x1, y1, r, color, alpha=1.0, border=None):
    L = np.zeros((H, W), np.uint8); S = 4; k = 1 << S
    img = Image.new("L", (W * 2, H * 2), 0) if False else None
    # draw via PIL at 2x on the bbox only (cheap)
    bw, bh = int(x1 - x0) + 4, int(y1 - y0) + 4
    im = Image.new("L", (bw * 3, bh * 3), 0); d = ImageDraw.Draw(im)
    d.rounded_rectangle([(2 * 3, 2 * 3), ((x1 - x0 + 2) * 3, (y1 - y0 + 2) * 3)], r * 3, fill=255)
    m = np.asarray(im.resize((bw, bh), Image.LANCZOS)).astype(np.float32) / 255.0
    a = m[..., None] * alpha
    src = np.concatenate([np.array(color, np.float32)[None, None, :] * a, a], 2)
    over(dst, src, int(x0) - 2, int(y0) - 2)
    if border:
        bc, bwid = border
        im2 = Image.new("L", (bw * 3, bh * 3), 0); d2 = ImageDraw.Draw(im2)
        d2.rounded_rectangle([(2 * 3, 2 * 3), ((x1 - x0 + 2) * 3, (y1 - y0 + 2) * 3)], r * 3, outline=255, width=int(bwid * 3))
        m2 = np.asarray(im2.resize((bw, bh), Image.LANCZOS)).astype(np.float32) / 255.0
        a2 = m2[..., None] * alpha
        over(dst, np.concatenate([np.array(bc, np.float32)[None, None, :] * a2, a2], 2), int(x0) - 2, int(y0) - 2)


def glow(dst, src_layer, radius=18, strength=0.8):
    """Add a soft glow of a premultiplied layer."""
    g = cv2.GaussianBlur(src_layer, (0, 0), radius) * strength
    dst[..., :3] += g[..., :3]
    return dst


# ----------------------------------------------------------------------------- text
@lru_cache(maxsize=64)
def font(name="Montserrat-ExtraBold", size=64):
    for ext in (".ttf", ".otf"):
        p = os.path.join(FONTS, name + ext)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise FileNotFoundError(name)


@lru_cache(maxsize=512)
def text_sprite(text, fname="Montserrat-ExtraBold", size=64, color=(1, 1, 1), stroke=0, stroke_color=(0, 0, 0),
                shadow=0, tracking=0):
    f = font(fname, size)
    pad = stroke + shadow + 8
    if tracking:
        widths = [f.getlength(ch) + tracking for ch in text]
        tw = int(sum(widths) - tracking)
    else:
        tw = int(f.getlength(text))
    asc, desc = f.getmetrics()
    w, h = tw + 2 * pad, asc + desc + 2 * pad
    out = np.zeros((h, w, 4), np.float32)
    def render(fill, strokew, offset=(0, 0)):
        im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
        if tracking:
            x = pad + offset[0]
            for ch, cw in zip(text, widths):
                d.text((x, pad + offset[1]), ch, font=f, fill=255, stroke_width=strokew, stroke_fill=255); x += cw
        else:
            d.text((pad + offset[0], pad + offset[1]), text, font=f, fill=255, stroke_width=strokew, stroke_fill=255)
        return np.asarray(im).astype(np.float32) / 255.0
    if shadow:
        m = cv2.GaussianBlur(render(1, stroke, (shadow // 2, shadow)), (0, 0), shadow * 0.8) * 0.55
        out = np.concatenate([np.zeros((h, w, 3), np.float32), m[..., None]], 2)
    if stroke:
        m = render(1, stroke)[..., None]
        s = np.concatenate([np.array(stroke_color, np.float32) * m, m], 2)
        out = s + out * (1 - m)
    m = render(1, 0)[..., None]
    s = np.concatenate([np.array(color, np.float32) * m, m], 2)
    out = s + out * (1 - m)
    out.setflags(write=False)
    return out, pad


def text(dst, s, x, y, size=64, fname="Montserrat-ExtraBold", color=(1, 1, 1), anchor="lt", alpha=1.0,
         stroke=0, stroke_color=(0, 0, 0), shadow=0, tracking=0, scale=1.0):
    spr, pad = text_sprite(s, fname, size, tuple(color), stroke, tuple(stroke_color), shadow, tracking)
    if scale != 1.0:
        spr = cv2.resize(spr, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR); pad = pad * scale
    h, w = spr.shape[:2]
    asc = font(fname, size).getmetrics()[0] * scale
    ox = {"l": -pad, "m": -w / 2, "r": -w + pad}[anchor[0]]
    oy = {"t": -pad, "m": -h / 2, "b": -h + pad, "s": -pad - asc}[anchor[1]]
    over(dst, spr, int(round(x + ox)), int(round(y + oy)), alpha)
    return w - 2 * pad, h - 2 * pad


def text_width(s, size=64, fname="Montserrat-ExtraBold"):
    return font(fname, size).getlength(s)


# ----------------------------------------------------------------------------- globe
_TEX = {}


def earth_texture(geojson, w=4096, style="bright"):
    key = (geojson, w, style)
    if key in _TEX:
        return _TEX[key]
    h = w // 2
    cache = os.path.join(os.path.dirname(geojson), f"earth_{style}_{w}.png")
    if os.path.exists(cache):
        tex = np.asarray(Image.open(cache)).astype(np.float32) / 255.0
        _TEX[key] = tex; return tex
    gj = json.load(open(geojson))
    mask = Image.new("L", (w * 2, h * 2), 0); d = ImageDraw.Draw(mask)
    def P(lon, lat): return ((lon + 180) / 360 * w * 2, (90 - lat) / 180 * h * 2)
    for ft in gj["features"]:
        g = ft["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for pl in polys:
            d.polygon([P(*c[:2]) for c in pl[0]], fill=255)
            for hole in pl[1:]:
                d.polygon([P(*c[:2]) for c in hole], fill=0)
    m = np.asarray(mask.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0
    lat = np.linspace(90, -90, h)[:, None] * np.ones((1, w))
    lon = np.linspace(-180, 180, w)[None, :] * np.ones((h, 1))
    rng = np.random.default_rng(3)
    noise = cv2.GaussianBlur(rng.random((h // 8, w // 8)).astype(np.float32), (0, 0), 2)
    noise = cv2.resize(noise, (w, h), interpolation=cv2.INTER_CUBIC); noise = (noise - noise.mean()) / (noise.std() + 1e-6)
    ocean_deep = np.array([0.03, 0.22, 0.62]); ocean_shelf = np.array([0.08, 0.42, 0.85])
    shelf = cv2.GaussianBlur(m, (0, 0), 6)
    ocean = ocean_deep * (1 - shelf[..., None] * 0.9) + ocean_shelf * (shelf[..., None] * 0.9)
    green = np.array([0.36, 0.78, 0.18]); dry = np.array([0.72, 0.68, 0.36])
    aridness = np.clip(1 - np.abs(np.abs(lat) - 24) / 12, 0, 1) * np.clip(0.5 + 0.35 * noise, 0, 1)
    land = green * (1 - aridness[..., None] * 0.7) + dry * (aridness[..., None] * 0.7)
    land *= (0.92 + 0.08 * noise[..., None])
    ice = (lat < -62) | ((lat > 60) & (lon > -75) & (lon < -12))  # Antarctica + Greenland ice sheets
    land[ice] = np.array([0.94, 0.97, 1.0])
    tex = ocean * (1 - m[..., None]) + land * m[..., None]
    Image.fromarray((np.clip(tex, 0, 1) * 255).astype(np.uint8)).save(cache)
    tex = tex.astype(np.float32); _TEX[key] = tex
    return tex


class Globe:
    """Orthographic globe. lon0 = longitude facing the viewer, tilt = north pole tipped toward viewer (deg)."""
    def __init__(self, tex):
        self.tex = tex; self.th, self.tw = tex.shape[:2]

    def render(self, R, lon0=0.0, tilt=0.0, light=(-0.45, 0.5, 0.75), atmo=True):
        R = float(R); pad = int(R * 0.12) + 4
        n = int(2 * R) + 2 * pad
        c = n / 2
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        x = (xx + 0.5 - c) / R; y = -(yy + 0.5 - c) / R
        r2 = x * x + y * y
        inside = r2 < 1
        z = np.sqrt(np.clip(1 - r2, 0, 1))
        t = math.radians(tilt)
        ey = y * math.cos(t) + z * math.sin(t)
        ez = -y * math.sin(t) + z * math.cos(t)
        lon = np.degrees(np.arctan2(x, ez)) + lon0
        lat = np.degrees(np.arcsin(np.clip(ey, -1, 1)))
        u = ((lon + 180) % 360) / 360 * self.tw
        v = (90 - lat) / 180 * (self.th - 1)
        col = cv2.remap(self.tex, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        L = np.array(light, np.float32); L /= np.linalg.norm(L)
        ndl = np.clip(x * L[0] + y * L[1] + z * L[2], 0, 1)
        hv = L + np.array([0, 0, 1], np.float32); hv /= np.linalg.norm(hv)
        spec = np.clip(x * hv[0] + y * hv[1] + z * hv[2], 0, 1) ** 40
        water = (col[..., 2] > col[..., 1] + 0.05).astype(np.float32)
        shade = 0.28 + 0.85 * ndl
        rgb = col * shade[..., None] + (spec * water * 0.35)[..., None]
        if atmo:
            rim = (1 - z) ** 2.2
            rgb = rgb * (1 - 0.35 * rim[..., None]) + np.array([0.45, 0.7, 1.0], np.float32) * (0.55 * rim)[..., None]
        rr = np.sqrt(r2)
        a = np.clip((1 - rr) * R + 0.5, 0, 1)
        out = np.zeros((n, n, 4), np.float32)
        out[..., :3] = rgb * a[..., None]; out[..., 3] = a
        if atmo:
            halo = np.clip(1 - (rr - 1) / 0.09, 0, 1) ** 2 * (rr >= 1) * 0.55
            hc = np.array([0.4, 0.65, 1.0], np.float32)
            out[..., :3] += hc * halo[..., None] * (1 - a[..., None])
            out[..., 3] += halo * (1 - a)
        self.last = dict(R=R, lon0=lon0, tilt=tilt, c=c)
        return out

    def project(self, lat, lon, cx, cy, R=None, lon0=None, tilt=None):
        R = R if R is not None else self.last["R"]; lon0 = lon0 if lon0 is not None else self.last["lon0"]
        tilt = tilt if tilt is not None else self.last["tilt"]
        la, lo = np.radians(lat), np.radians(np.asarray(lon) - lon0)
        ex, ey, ez = np.cos(la) * np.sin(lo), np.sin(la) * np.ones_like(lo), np.cos(la) * np.cos(lo)
        t = math.radians(tilt)
        ny = ey * math.cos(t) - ez * math.sin(t); nz = ey * math.sin(t) + ez * math.cos(t)
        return cx + R * ex, cy - R * ny, nz


def stars(seed=1, n=420):
    rng = np.random.default_rng(seed)
    c = vgrad((0.01, 0.02, 0.07), (0.03, 0.06, 0.16))
    xs, ys = rng.integers(0, W, n), rng.integers(0, H, n)
    b = rng.random(n) ** 3
    for x, y, bb in zip(xs, ys, b):
        r = 1 + int(bb * 2)
        cv2.circle(c, (int(x), int(y)), r, (0.5 + 0.5 * bb, 0.55 + 0.45 * bb, 0.7 + 0.3 * bb, 1), -1, cv2.LINE_AA)
    return c


def ease(t):
    t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)


def ease_out(t):
    t = min(max(t, 0.0), 1.0); return 1 - (1 - t) ** 3


def back_out(t, s=1.7):
    t = min(max(t, 0.0), 1.0) - 1; return 1 + t * t * ((s + 1) * t + s)
