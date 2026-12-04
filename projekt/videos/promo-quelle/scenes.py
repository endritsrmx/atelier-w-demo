"""Alle Szenen des Atelier-W-Films. Jede Szene: (start, end, setup(), render(t_global) -> IHxIWx3 float)."""
import json, functools
import numpy as np, cv2
from PIL import Image
from common import *

P = 'photos_in/uhren-fotos/'
NAMES = ['1-monogramm-es', '2-matterhorn-tourbillon', '3-eishockey-blau', '4-eishockey-rot', '5-eishockey-gelb-chrono', '6-schweizerkreuz']
BLACK = np.array([0.006, 0.008, 0.012], np.float32)


def black():
    out = np.empty((IH, IW, 3), np.float32); out[:] = BLACK; return out


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


@functools.lru_cache(None)
def tex(name):
    return np.load(f'assets/tex_{name}.npy').astype(np.float32)


@functools.lru_cache(None)
def photo(n):
    return load_rgb(P + n + '.jpg')


@functools.lru_cache(None)
def photo_alpha(n):
    return np.asarray(Image.open('cut/' + n + '.png'))[..., 3].astype(np.float32) / 255


BOXES = json.load(open('assets/boxes.json'))

# ───────────────────────────── 1 · Reveal (0–4 s) ─────────────────────────────
class Reveal:
    t0, t1 = 0.0, 4.0
    def __init__(self):
        cut = load_rgba('assets/p2-x4-cut.png')
        cut = cv2.resize(cut, (cut.shape[1] // 2, cut.shape[0] // 2), interpolation=cv2.INTER_AREA)
        rgb, a = cut[..., :3], cut[..., 3]
        h, w = a.shape
        self.hc = (440.0, 680.0)  # Gehäusemitte im halben x4-Ausschnitt
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        L = np.array([0.56, -0.83], np.float32)
        proj = ((xx - self.hc[0]) * L[0] + (yy - self.hc[1]) * L[1]) / 520
        lm = 0.05 + 1.08 * smooth(-0.70, 0.85, proj)
        g = np.power(np.clip(rgb, 0, 1), 1.22) * lm[..., None] * 0.92
        g = g * np.array([0.93, 0.97, 1.04], np.float32)  # kühl
        # Randlicht auf der Lichtseite
        ab = cv2.GaussianBlur(a, (0, 0), 3)
        gx = cv2.Sobel(ab, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(ab, cv2.CV_32F, 0, 1, ksize=3)
        nrm = np.sqrt(gx * gx + gy * gy) + 1e-6
        facing = np.clip(-(gx * L[0] + gy * L[1]) / nrm, 0, 1) * np.clip(nrm * 4, 0, 1)
        rim = facing * smooth(-0.3, 0.9, proj)
        g += (rim * 0.55)[..., None] * np.array([0.85, 0.92, 1.0], np.float32)
        self.wrgb, self.wa = g.astype(np.float32), a.astype(np.float32)
        # Oberfläche: dunkler gebürsteter Stahl (Maserung quer), perspektivisch
        r = np.random.default_rng(21)
        tw, th = 2400, 900
        n = r.standard_normal((th, tw)).astype(np.float32)
        n = cv2.GaussianBlur(n, (0, 0), sigmaX=60, sigmaY=0.7); n /= n.std()
        n2 = cv2.GaussianBlur(r.standard_normal((th, tw)).astype(np.float32), (0, 0), 30); n2 /= n2.std()
        self.surf_tex = (0.5 + 0.18 * n + 0.08 * n2).astype(np.float32)
        self.y_contact = None
        self.dust = r.random((70, 4)).astype(np.float32)

    def watch_layer(self, s, cx, cy):
        M = np.float32([[s, 0, cx - s * self.hc[0]], [0, s, cy - s * self.hc[1]]])
        rgb = cv2.warpAffine(self.wrgb, M, (IW, IH), flags=cv2.INTER_CUBIC, borderValue=(0, 0, 0))
        a = cv2.warpAffine(self.wa, M, (IW, IH), flags=cv2.INTER_CUBIC, borderValue=0).clip(0, 1)
        bottom = cy + s * (self.wa.shape[0] - 1 - self.hc[1] - 52)  # Unterkante Band
        return rgb, a, bottom

    def _polar_maps(self, Lp):
        maxR = 2600.0; RW, AH = 900, 1440
        ang = np.linspace(0, 2 * np.pi, AH, endpoint=False).astype(np.float32)[:, None]
        rad = np.linspace(0, maxR, RW).astype(np.float32)[None, :]
        fx = (Lp[0] + rad * np.cos(ang)).astype(np.float32); fy = (Lp[1] + rad * np.sin(ang)).astype(np.float32)
        yy, xx = np.mgrid[0:IH, 0:IW].astype(np.float32)
        dx, dy = xx - Lp[0], yy - Lp[1]
        ix = (np.sqrt(dx * dx + dy * dy) / maxR * (RW - 1)).astype(np.float32)
        iy = (np.mod(np.arctan2(dy, dx), 2 * np.pi) / (2 * np.pi) * AH).astype(np.float32)
        self._pm = (Lp, fx, fy, ix, iy, ang, rad, AH, RW)

    def rays(self, occ, t, Lp):
        if getattr(self, '_pm', None) is None or self._pm[0] != Lp: self._polar_maps(Lp)
        _, fx, fy, ix, iy, ang, rad, AH, RW = self._pm
        pol = cv2.remap(occ, fx, fy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        sh = np.maximum.accumulate(np.clip(pol, 0, 1), axis=1)
        sh = cv2.GaussianBlur(sh, (0, 0), sigmaX=1.5, sigmaY=1.2)
        beams = np.zeros((AH, 1), np.float32)
        for (c, wdt, k, sp) in [(2.20, 0.05, 1.0, 0.07), (2.05, 0.035, 0.7, -0.05), (2.36, 0.04, 0.55, 0.04), (1.95, 0.08, 0.45, 0.03), (2.50, 0.06, 0.35, -0.06)]:
            cc = c + sp * np.sin(t * 0.6 + k * 3)
            beams += k * np.exp(-((ang - cc) / wdt) ** 2)
        beams += 0.18 * np.exp(-((ang - 2.2) / 0.35) ** 2)
        fall = np.exp(-rad / 1700.0) * smooth(250, 900, rad)
        I = (beams * fall * (1 - 0.92 * sh)).astype(np.float32)
        return cv2.remap(I, ix, iy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)

    def render(self, t):
        lt = t - self.t0
        p = ease_inout_sine(np.clip(lt / 4.0, 0, 1))
        s = 0.765 + 0.045 * p
        cx, cy = 486.0, 975.0 - 18 * p
        out = black()
        yy = np.arange(IH, dtype=np.float32)[:, None]
        rgb, a, bottom = self.watch_layer(s, cx, cy)
        hz = int(bottom - 120)  # Horizont
        # Hintergrund: Hauch Navy oben rechts
        xx = np.arange(IW, dtype=np.float32)[None, :]
        glow = np.exp(-(((xx - 900) / 700) ** 2 + ((yy + 100) / 900) ** 2))
        out += (glow * 0.05)[..., None] * np.array([0.35, 0.5, 0.75], np.float32)
        # Fläche
        rows = IH - hz
        if rows > 4:
            v = np.linspace(0, 1, rows, dtype=np.float32)
            src_y = (v ** 0.55 * (self.surf_tex.shape[0] - 1)).astype(np.float32)
            xs = np.arange(IW, dtype=np.float32)[None, :]
            widen = 1.0 / (0.25 + 0.75 * v)[:, None]
            src_x = (self.surf_tex.shape[1] / 2 + (xs - IW / 2) * widen * 1.2).astype(np.float32)
            st = cv2.remap(self.surf_tex, src_x, np.repeat(src_y[:, None], IW, 1), cv2.INTER_LINEAR)
            fade = smooth(0, 0.35, v)[:, None]
            base = (0.035 + 0.05 * st) * fade
            surf = np.zeros((IH, IW), np.float32); surf[hz:] = base
            out += surf[..., None] * np.array([0.8, 0.88, 1.0], np.float32)
            self.surf_mask = np.zeros((IH, IW), np.float32); self.surf_mask[hz:] = st * fade
        # Spiegelung (schwach, unscharf)
        if bottom < IH:
            fl = cv2.flip(rgb * a[..., None], 0); fa = cv2.flip(a, 0)
            shift = 2 * bottom - IH
            M = np.float32([[1, 0, 0], [0, 1, shift]])
            fl = cv2.warpAffine(fl, M, (IW, IH)); fa = cv2.warpAffine(fa, M, (IW, IH))
            fl = cv2.GaussianBlur(fl, (0, 0), 5)
            k = (0.10 * np.exp(-np.clip(yy - bottom, 0, None) / 90) * (yy > bottom))
            out += fl * k[..., None]
            # Kontaktschatten
            cs = np.exp(-(((xx - cx) / 210) ** 2 + ((yy - bottom) / 14) ** 2))
            out *= (1 - 0.8 * cs)[..., None]
        # Lichtstrahlen (verdeckt durch die Uhr)
        Lp = (IW + 170.0, -330.0)
        R = self.rays(a, lt, Lp)
        rcol = np.array([0.78, 0.86, 1.0], np.float32)
        out += (R * 0.36)[..., None] * rcol
        # Staub im Licht
        for i, (px, py, sz, ph) in enumerate(self.dust):
            x = (px * IW + 14 * np.sin(lt * 0.5 + ph * 6) - lt * 9 * (0.5 + ph)) % IW
            y = (py * IH * 0.75 + lt * 6 * (0.3 + sz)) % IH
            ix, iy = int(x), int(y)
            if 0 <= iy < IH and 0 <= ix < IW:
                inten = R[iy, ix] * (0.35 + 0.65 * sz) * (0.6 + 0.4 * np.sin(lt * 2 + ph * 9))
                if inten > 0.02:
                    r_ = 1.2 + sz * 2.2
                    cv2.circle(out, (int(x * 4), int(y * 4)), int(r_ * 4), tuple(float(v) for v in rcol * inten * 0.9), -1, lineType=cv2.LINE_AA, shift=2)
        # Licht auf der Fläche
        if hasattr(self, 'surf_mask'):
            out += (R * self.surf_mask * 0.55)[..., None] * rcol
        # Uhr
        out = out * (1 - a[..., None]) + rgb * a[..., None]
        out += (R * a * 0.06)[..., None] * rcol
        out *= vignette(0.55, cx=0.55, cy=0.5, rx=0.8, ry=0.75)
        # Text
        title(out, t, [('Was dich verbindet.', 'serif', 66, 286, 0.07, 0.03, 0.0),
                       ('Für immer am Handgelenk.', 'serifi', 60, 372, 0.07, 0.03, 0.75)], self.t0 + 0.95, fade=1.0)
        out += grain(out.shape, int(t * FPS), 0.010)
        fin = ease_io(seg(lt, 0, 0.9)); fout = 1 - ease_io(seg(lt, 3.5, 4.0))
        return clamp01(out) * fin * fout


# ───────────────────────────── Titelkarten ─────────────────────────────
class Card:
    def __init__(self, t0, t1, lines, fade_in=0.85, fade_out=None, hard_in=False):
        self.t0, self.t1, self.lines, self.fade_in, self.fade_out = t0, t1, lines, fade_in, fade_out
        yy, xx = np.mgrid[0:IH, 0:IW].astype(np.float32)
        d = np.sqrt(((xx - IW / 2) / IW) ** 2 + ((yy - IH * 0.48) / IH) ** 2)
        self.bg = (BLACK[None, None] + (np.exp(-d * d * 7) * 0.022)[..., None] * np.array([0.4, 0.55, 0.8], np.float32)).astype(np.float32)
    def render(self, t):
        out = self.bg.copy()
        title(out, t, self.lines, self.t0, fade=self.fade_in)
        if self.fade_out:
            a, b = self.fade_out
            k = 1 - ease_io(seg(t, a, b)); out = BLACK + (out - BLACK) * k
        out += grain(out.shape, int(t * FPS) + 999, 0.006)
        return clamp01(out)


class Logo:
    t0, t1 = 27.0, 28.5
    def __init__(self):
        lg = load_rgba('assets/logo-white.png')
        a = lg[..., 3]; ys, xs = np.where(a > 0.01)
        a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        w = 470; h = int(round(a.shape[0] * w / a.shape[1]))
        self.a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
        self.x0, self.y0 = (IW - w) // 2, int(IH * 0.47 - h / 2)
        self.bg = Card(0, 0, []).bg
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.diag = (xx + yy * 0.55) / (w + h * 0.55)
    def render(self, t):
        lt = t - self.t0
        out = self.bg.copy()
        k = ease_out(seg(lt, 0.0, 0.35))
        p = ease_inout_sine(seg(lt, 0.30, 1.15))
        band = np.exp(-((self.diag - (-0.15 + 1.3 * p)) / 0.06) ** 2) * (0 < p < 1)
        h, w = self.a.shape
        col = IVORY[None, None] * 0.96 + band[..., None] * 0.35
        reg = out[self.y0:self.y0 + h, self.x0:self.x0 + w]
        aa = (self.a * k)[..., None]
        reg[:] = reg * (1 - aa) + col * aa
        # weicher Schein
        glow = cv2.GaussianBlur(self.a * band * k, (0, 0), 14)
        reg += glow[..., None] * np.array([0.6, 0.72, 0.9], np.float32) * 0.35
        out += grain(out.shape, int(t * FPS) + 555, 0.006)
        return clamp01(out)


# ───────────────────────────── Fotos auf Weiss → Oberfläche ─────────────────────────────
def crop_photo(n, pad=8):
    x0, y0, x1, y1 = BOXES[n]
    x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(1024, x1 + pad), min(1024, y1 + pad)
    return photo(n)[y0:y1, x0:x1], photo_alpha(n)[y0:y1, x0:x1]


@functools.lru_cache(None)
def obj_box(n):
    """sichtbare Uhr inkl. Ständer im Ausschnitt (ohne weiche Schatten)."""
    img, a = crop_photo(n)
    ys, xs = np.where((a > 0.5) | (img.min(2) < 0.85))
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1, a.shape[1], a.shape[0]


def place_obj(n, s, ox, oy, anchor='center'):
    """(name, s, cx, cy) so, dass die Uhr selbst (nicht der Ausschnitt) bei ox/oy sitzt."""
    x0, y0, x1, y1, w, h = obj_box(n)
    cx = ox - s * ((x0 + x1) / 2 - w / 2)
    cy = oy - s * ((y1 if anchor == 'bottom' else (y0 + y1) / 2) - h / 2)
    return (n, s, cx, cy)


def pair_items(names, push_max, bottom=1190, gap=26, margin=60, smax=0.80):
    ws = [obj_box(n)[2] - obj_box(n)[0] for n in names]
    s = min(smax, ((IW - 2 * margin) / push_max - gap) / sum(ws))
    left = IW / 2 - (s * sum(ws) + gap) / 2
    c1 = left + s * ws[0] / 2; c2 = left + s * ws[0] + gap + s * ws[1] / 2
    return [place_obj(names[0], s, c1, bottom, 'bottom'), place_obj(names[1], s, c2, bottom, 'bottom')]


def multiply_layout(items, surface, push=1.0, light=None):
    """items: [(name, scale, cx, cy)] → Fotos multiplikativ auf Weiss, dann Oberfläche (ohne die Uhr selbst)."""
    canvas = np.ones((IH, IW, 3), np.float32); amask = np.zeros((IH, IW), np.float32)
    for (n, s, cx, cy) in items:
        img, a = crop_photo(n)
        s2 = s * push; cx2 = IW / 2 + (cx - IW / 2) * push; cy2 = IH / 2 + (cy - IH / 2) * push
        h, w = a.shape
        M = np.float32([[s2, 0, cx2 - s2 * w / 2], [0, s2, cy2 - s2 * h / 2]])
        interp = cv2.INTER_AREA if s2 < 1 else cv2.INTER_CUBIC
        im = cv2.warpAffine(img, M, (IW, IH), flags=interp, borderValue=(1, 1, 1))
        am = cv2.warpAffine(a, M, (IW, IH), flags=interp, borderValue=0)
        canvas *= np.clip(im, 0, 1); amask = np.maximum(amask, am)
    # Oberfläche nur dort, wo keine Uhr ist (Ständer bleibt Acryl-weiss → leicht getönt)
    k = (1 - amask * 0.92)[..., None]
    out = canvas * (surface * k + (1 - k))
    if light is not None: out *= light
    return out


@functools.lru_cache(None)
def studio_light():
    yy, xx = np.mgrid[0:IH, 0:IW].astype(np.float32)
    g = 1.0 - 0.07 * ((xx / IW - 0.25) ** 2 + (yy / IH - 0.2) ** 2)
    return g[..., None].astype(np.float32)


class Collection:
    t0, t1 = 7.0, 11.0
    def __init__(self):
        sc = 0.60
        cols, rows = [250, 722], [312, 872, 1432]
        order = NAMES
        self.items = [place_obj(order[i], sc, cols[i % 2], rows[i // 2]) for i in range(6)]
        self.img = multiply_layout(self.items, tex('stone'), 1.0, studio_light())
    def render(self, t):
        lt = t - self.t0
        out = self.img.copy()
        out += grain(out.shape, int(t * FPS) + 77, 0.006)
        return clamp01(out)


class Occasion:
    def __init__(self, t0, names, surface, label, tint=None):
        self.t0, self.t1 = t0, t0 + 1.0
        self.names, self.surface, self.label = names, surface, label
        self.cache = {}
    def render(self, t):
        lt = t - self.t0
        push = 1.0 + 0.03 * ease_inout_sine(np.clip(lt / 1.0, 0, 1))
        items = pair_items(self.names, 1.03)
        out = multiply_layout(items, tex(self.surface), push, studio_light())
        m, bo = text_mask(self.label, 'sans5', 38, 0.14)
        k = ease_out(seg(lt, 0.0, 0.22))
        place(out, m, IW / 2, 1560, bo, NAVY * 0.92, k)
        # feine Linie über dem Label
        lw = int(46 * k)
        if lw > 0:
            out[1488:1490, IW // 2 - lw // 2: IW // 2 + lw // 2] = out[1488:1490, IW // 2 - lw // 2: IW // 2 + lw // 2] * 0.5 + NAVY * 0.5
        out += grain(out.shape, int(t * FPS) + 31, 0.006)
        return clamp01(out)


# ───────────────────────────── Gravur auf dem Gehäuseboden ─────────────────────────────
class Engraving:
    t0, t1 = 14.0, 18.0
    def __init__(self):
        S = 1  # Arbeitsauflösung = Zielauflösung
        H, W = IH, IW
        self.cx, self.cy, self.R = IW / 2, 880.0, 840.0
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx, dy = xx - self.cx, yy - self.cy
        self.r = np.sqrt(dx * dx + dy * dy); self.th = np.arctan2(dy, dx)
        # zirkulare Schliff-Textur (polar erzeugt)
        rng = np.random.default_rng(5)
        RR, TT = 1000, 4096
        def wblur(a, sx, sy):
            pad = int(sy * 3) + 1
            big = np.concatenate([a[-pad:], a, a[:pad]], 0)
            return cv2.GaussianBlur(big, (0, 0), sigmaX=sx, sigmaY=sy)[pad:-pad]
        pol = wblur(rng.standard_normal((TT, RR)).astype(np.float32), 0.55, 70); pol /= pol.std()
        pol2 = wblur(rng.standard_normal((TT, RR)).astype(np.float32), 5, 260); pol2 /= pol2.std()
        polt = (pol * 0.65 + pol2 * 0.3)
        self.brush = cv2.warpPolar(polt, (W, H), (self.cx, self.cy), RR, cv2.WARP_POLAR_LINEAR | cv2.WARP_INVERSE_MAP) * smooth(20, 260, self.r)
        # Gravur: Maske + V-Nut-Profil
        m1, b1 = text_mask('FC Muster', 'serif6', 170, 0.02)
        m2, b2 = text_mask('1926 – 2026', 'serif', 92, 0.10)
        self.lines = []
        for (m, bo, y) in [(m1, b1, 830), (m2, b2, 990)]:
            full = np.zeros((H, W), np.float32)
            h, w = m.shape; x0 = int(round(self.cx - w / 2)); y0 = int(round(y - bo))
            full[y0:y0 + h, x0:x0 + w] = m
            ys, xs = np.where(full > 0.5)
            self.lines.append((full, xs.min(), xs.max(), (ys.min() + ys.max()) / 2))
        allm = np.maximum(self.lines[0][0], self.lines[1][0])
        dist = cv2.distanceTransform((allm > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(np.float32)
        wv = 5.0
        depth = -np.minimum(dist, wv) / wv * np.clip(allm * 1.2, 0, 1)
        depth = cv2.GaussianBlur(depth, (0, 0), 0.8)
        self.gx = cv2.Sobel(depth, cv2.CV_32F, 1, 0, ksize=3); self.gy = cv2.Sobel(depth, cv2.CV_32F, 0, 1, ksize=3)
        self.frost = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 0.6) * 0.5
        self.sparks = rng.random((40, 3)).astype(np.float32)
        self.dur, self.phi0, self.phi_span, self.L1, self.L2, self.push, self.spark_gain, self.fin_d, self.glint = 4.0, 205, 50, (0.40, 1.85), (2.05, 3.10), 0.05, 1.0, 0.18, None

    def render(self, t):
        lt = t - self.t0
        p = np.clip(lt / self.dur, 0, 1)
        phi = np.deg2rad(self.phi0 + self.phi_span * ease_inout_sine(p))      # Lichtrichtung in der Ebene
        Lx, Ly = np.cos(phi), np.sin(phi)
        r, th = self.r, self.th
        disc = smooth(self.R + 1.5, self.R - 1.5, r)
        bevel = smooth(self.R - 70, self.R - 64, r) * disc
        flat = disc - bevel
        # anisotrope Glanzkeule (zirkularer Schliff): hell, wo der Radius in Lichtrichtung zeigt
        c = np.cos(th - phi)
        lobe = np.power(np.abs(c), 26) * (0.55 + 0.45 * np.sign(c))
        lobe2 = np.power(np.abs(c), 6) * 0.25
        tex_ = 1 + 0.13 * self.brush
        base = 0.19 + 0.035 * self.brush
        spec = (lobe * 1.05 + lobe2) * tex_ * smooth(40, 420, r)
        steel = np.clip(base + spec * 0.78, 0, 1.4)
        # polierte Fase: breiter, weicher Reflex
        bev = 0.12 + 0.95 * np.power(np.clip(np.cos(th - phi - 0.2), 0, 1), 10) + 0.08 * np.cos(th * 2)
        img = flat * steel + bevel * bev
        # Gravur
        acc_mask = np.zeros_like(img); tip = None
        for i, (m, xa, xb, ymid) in enumerate(self.lines):
            a0, a1 = self.L1 if i == 0 else self.L2
            q = seg(lt, a0, a1)
            if q <= 0: continue
            xf = xa - 30 + (xb - xa + 60) * q
            xx = np.arange(IW, dtype=np.float32)[None, :]
            reveal = smooth(xf + 6, xf - 6, xx)
            acc_mask = np.maximum(acc_mask, m * reveal)
            if 0 < q < 1: tip = (xf, ymid, i)
        if acc_mask.max() > 0:
            wall = -(self.gx * Lx + self.gy * Ly)
            groove = 0.30 + 0.10 * self.frost + np.clip(wall, 0, None) * 1.6 - np.clip(-wall, 0, None) * 0.55
            groove = np.clip(groove, 0.02, 1.25)
            img = img * (1 - acc_mask) + groove * acc_mask
        col = np.ascontiguousarray(img[..., None] * np.array([0.90, 0.94, 1.0], np.float32), dtype=np.float32)
        # Werkzeugspitze
        if tip is not None:
            xf, ym, i = tip
            yy = np.arange(IH, dtype=np.float32)[:, None]; xx = np.arange(IW, dtype=np.float32)[None, :]
            gl = np.exp(-(((xx - xf) / 26) ** 2 + ((yy - ym) / 26) ** 2))
            col += gl[..., None] * np.array([1.0, 0.96, 0.9], np.float32) * 0.55 * self.spark_gain
            for k, (sx, sy, sp) in enumerate(self.sparks):
                age = (lt * 3 + sp) % 1
                ang = sx * 2 * np.pi; dist = 8 + age * 70 * (0.4 + sy)
                px, py = xf + np.cos(ang) * dist, ym + np.sin(ang) * dist * 0.7 + age * age * 30
                inten = float((1 - age) * 0.8 * self.spark_gain)
                cv2.circle(col, (int(px * 4), int(py * 4)), 4, (inten, inten * 0.95, inten * 0.85), -1, lineType=cv2.LINE_AA, shift=2)
        # Kamera: langsamer Push-in, Makro-Tiefenschärfe
        if self.glint is not None:
            g0 = self.glint; q = seg(lt, g0, g0 + 0.45)
            if 0 < q < 1:
                xx_ = np.arange(IW, dtype=np.float32)[None, :]; yy_ = np.arange(IH, dtype=np.float32)[:, None]
                band = np.exp(-(((xx_ + yy_ * 0.35) - (-300 + 1700 * ease_out(q))) / 70) ** 2)
                col += (band * np.clip(self.lines[0][0] + self.lines[1][0], 0, 1) * 1.2)[..., None] + (band * 0.12)[..., None]
        s = 1.0 + self.push * ease_inout_sine(p)
        col = affine(col, s, IW / 2, 900, IW / 2, 900 - 10 * p, rot_deg=-1.2 * (1 - p))
        bl = cv2.GaussianBlur(col, (0, 0), 7)
        yy = np.arange(IH, dtype=np.float32)[:, None]
        dof = smooth(330, 760, np.abs(yy - 910))[..., None]
        col = col * (1 - dof) + bl * dof
        col *= vignette(0.55, cx=0.5, cy=0.52, rx=0.7, ry=0.62)
        col += grain(col.shape, int(t * FPS) + 13, 0.010)
        fin = ease_io(seg(lt, 0, self.fin_d))
        return clamp01(col * fin)


# ───────────────────────────── Makro: Zifferblatt rot ─────────────────────────────
class DialMacro:
    t0, t1 = 11.0, 14.0
    def __init__(self):
        up = load_rgb('up/p4-x4.png')
        self.img = up
        self.c = np.array(self.find_center(), np.float32)
        h, w = up.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.th = np.arctan2(yy - self.c[1], xx - self.c[0]); self.rr = np.sqrt((xx - self.c[0]) ** 2 + (yy - self.c[1]) ** 2)
        red = (up[..., 0] > 0.35) & (up[..., 0] > up[..., 1] * 1.8)
        self.dialm = cv2.GaussianBlur(red.astype(np.float32), (0, 0), 2)
    def find_center(self):
        return (DIAL_CENTER_P4[0], DIAL_CENTER_P4[1])
    def render(self, t):
        lt = t - self.t0
        p = np.clip(lt / 3.0, 0, 1)
        phi = 1.2 + 0.9 * ease_inout_sine(p)
        sun = np.power(np.clip(np.cos(2 * (self.th - phi)), 0, 1), 6) * self.dialm * smooth(30, 160, self.rr)
        img = self.img + sun[..., None] * np.array([0.28, 0.06, 0.05], np.float32) * 1.0
        s = MACRO_SCALE_P4 * (1.0 + 0.06 * ease_inout_sine(p))
        tx, ty = MACRO_TARGET_P4
        out = affine(img, s, tx, ty, IW / 2, IH / 2, rot_deg=-4 + 4 * ease_inout_sine(p))
        # Schärfeverlagerung
        f = 1 - ease_out(seg(lt, 0.10, 0.75))
        sig = 0.3 + 11 * f
        sharp = out
        blur = cv2.GaussianBlur(out, (0, 0), sig)
        yy = np.arange(IH, dtype=np.float32)[:, None]
        dof = (smooth(380, 860, np.abs(yy - IH / 2)) * 0.85)[..., None]
        blur2 = cv2.GaussianBlur(out, (0, 0), 6)
        out = sharp * (1 - dof) + blur2 * dof
        if sig > 0.5: out = blur * min(1, f * 3) + out * (1 - min(1, f * 3))
        out *= vignette(0.35)
        out += grain(out.shape, int(t * FPS) + 3, 0.008)
        return clamp01(out)


# ───────────────────────────── Makro: Matterhorn + Tourbillon ─────────────────────────────
class MatterhornMacro:
    t0, t1 = 21.0, 25.0
    def __init__(self):
        self.img = load_rgb('up/p2-x4.png')
        self.tc = np.array(TOURB_CENTER_P2X4, np.float32); self.tr = TOURB_R_P2X4
        h, w = self.img.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.rr = np.sqrt((xx - self.tc[0]) ** 2 + (yy - self.tc[1]) ** 2)
        lum = self.img.mean(2)
        self.snow = cv2.GaussianBlur(smooth(0.55, 0.9, lum), (0, 0), 1.0)
        self.dur, self.spin, self.push, self.fin_d = 4.0, 6.0, 0.04, 0.2
    def render(self, t):
        lt = t - self.t0
        p = ease_inout_sine(np.clip(lt / self.dur, 0, 1))
        img = self.img
        # Tourbillon-Käfig dreht (1 Umdrehung / Minute)
        ang = self.spin * lt + 20
        x0, y0 = int(self.tc[0] - self.tr - 4), int(self.tc[1] - self.tr - 4); sz = int(2 * self.tr + 8)
        sub = img[y0:y0 + sz, x0:x0 + sz]
        cxs, cys = float(self.tc[0] - x0), float(self.tc[1] - y0)
        subr = cv2.warpAffine(sub, cv2.getRotationMatrix2D((cxs, cys), -ang, 1.0), (sz, sz), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        mask = smooth(self.tr, self.tr - 3, self.rr[y0:y0 + sz, x0:x0 + sz])[..., None]
        img = img.copy(); img[y0:y0 + sz, x0:x0 + sz] = sub * (1 - mask) + subr * mask
        # Lichtband über das Relief
        h, w = img.shape[:2]
        xs = np.arange(w, dtype=np.float32)[None, :]; ys = np.arange(h, dtype=np.float32)[:, None]
        bandpos = MM_X0 - 300 + (MM_X1 - MM_X0 + 600) * (0.15 + 0.7 * p)
        band = np.exp(-(((xs + ys * 0.45) - (bandpos + MM_CY * 0.45)) / 260) ** 2)
        img = img + (band * self.snow * 0.22)[..., None] * np.array([0.95, 0.98, 1.0], np.float32)
        cx = MM_X0 + (MM_X1 - MM_X0) * p
        s = MM_SCALE * (1.0 + self.push * p)
        out = affine(img, s, cx, MM_CY, IW / 2, IH / 2, rot_deg=2.0 - 3.0 * p)
        out = np.power(np.clip(out, 0, 1.2), 1.12)
        yy = np.arange(IH, dtype=np.float32)[:, None]
        bl = cv2.GaussianBlur(out, (0, 0), 7)
        dof = (smooth(300, 820, np.abs(yy - IH / 2)) * 0.9)[..., None]
        out = out * (1 - dof) + bl * dof
        out *= vignette(0.6, rx=0.7, ry=0.6)
        out += grain(out.shape, int(t * FPS) + 5, 0.009)
        fin = ease_io(seg(lt, 0, self.fin_d))
        return clamp01(out * fin)


# Kalibrierwerte (werden in calib.py ermittelt/geprüft)
DIAL_CENTER_P4 = (820.0, 800.0)
MACRO_SCALE_P4 = 0.95
MACRO_TARGET_P4 = (760.0, 880.0)
TOURB_CENTER_P2X4 = (820.0, 1420.0)
TOURB_R_P2X4 = 190
MM_X0, MM_X1, MM_CY, MM_SCALE = 420.0, 1340.0, 1300.0, 1.25
try:
    exec(open('calib_values.py').read())
except FileNotFoundError:
    pass


def all_scenes():
    return [
        Reveal(),
        Card(4.0, 7.0, [('Keine Uhr von der Stange.', 'serif', 72, 900, 0.07, 0.035, 0.35)], fade_in=0.9, fade_out=(6.45, 6.95)),
        Collection(),
        DialMacro(),
        Engraving(),
        Occasion(18.0, [NAMES[3], NAMES[4]], 'ice', 'Vereine & Clubs'),
        Occasion(19.0, [NAMES[2], NAMES[5]], 'stone', 'Unternehmen'),
        Occasion(20.0, [NAMES[0], NAMES[1]], 'linen', 'Privat'),
        MatterhornMacro(),
        Card(25.0, 27.0, [('Personalisierte Uhren', 'serif', 70, 848, 0.06, 0.03, 0.0),
                          ('aus der Schweiz.', 'serif', 70, 938, 0.06, 0.03, 0.18)], fade_in=0.55),
        Logo(),
        Card(28.5, 30.0, [('Gestalte deine Uhr.', 'serif6', 76, 862, 0.05, 0.025, 0.0),
                          ('ATELIER AW', 'sans6', 24, 952, 0.42, 0.34, 0.25)], fade_in=0.45, fade_out=(29.72, 30.0)),
    ]
