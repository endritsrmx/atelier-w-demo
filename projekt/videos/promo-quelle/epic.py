"""Atelier AW – epische Fassung (30 s, 120 BPM, Schnitte auf den Schlägen)."""
import functools
import numpy as np, cv2
from common import *
import scenes as S
from scenes import BLACK, black, smooth, tex, multiply_layout, studio_light, NAMES

BEAT = 0.5
# Schläge: (Zeit, Blitz, Wackeln)
HITS = [(3.0, 0.55, 7), (5.5, 0.22, 4), (7.0, 0.18, 3), (9.0, 0.10, 2), (11.0, 0.18, 3), (13.0, 0.0, 2), (14.0, 0.16, 3),
        (17.0, 0.16, 3), (20.0, 0.14, 2), (22.0, 0.12, 2), (24.0, 0.95, 10), (27.0, 0.0, 0)]


def flash_amt(t):
    k = 0.0
    for (h, f, _) in HITS:
        if t >= h: k += f * np.exp(-(t - h) / 0.075)
    return k


def shake_xy(t):
    dx = dy = 0.0
    for i, (h, _, a) in enumerate(HITS):
        if t >= h and a:
            e = a * np.exp(-(t - h) / 0.11)
            dx += e * np.sin(97 * (t - h) + i * 1.7); dy += e * np.cos(83 * (t - h) + i * 2.3)
    return dx, dy


def post(out, t):
    """Blitz + Wackeln auf jedes Bild."""
    f = flash_amt(t)
    if f > 0.004:
        out = out + (1 - out) * f * np.array([0.92, 0.96, 1.0], np.float32)
    dx, dy = shake_xy(t)
    if abs(dx) + abs(dy) > 0.15:
        M = np.float32([[1.012, 0, dx - IW * 0.006], [0, 1.012, dy - IH * 0.006]])
        out = cv2.warpAffine(out, M, (IW, IH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return clamp01(out)


_YY, _XX = np.mgrid[0:IH, 0:IW].astype(np.float32)


def flare(out, x, y, k, length=520, col=(0.55, 0.74, 1.0)):
    """anamorphotischer Lichtstreifen (horizontal) mit heissem Kern."""
    if k <= 0.003: return out
    c = np.array(col, np.float32)
    gx = np.exp(-((_XX - x) / length) ** 2)
    streak = gx * (np.exp(-((_YY - y) / 2.6) ** 2) + 0.25 * np.exp(-((_YY - y) / 14) ** 2))
    core = np.exp(-(((_XX - x) / 60) ** 2 + ((_YY - y) / 60) ** 2))
    out += (streak * k)[..., None] * c + (core * k * 0.6)[..., None] * np.array([1, 0.97, 0.95], np.float32)
    return out


def slam(out, t, txt, fn, size, y, t_in, tracking=0.04, color=IVORY, dur=0.22, amp=0.22, out_t=None):
    if t < t_in: return out
    p = ease_out(min(1.0, (t - t_in) / dur))
    sc = 1 + amp * (1 - p)
    a = ease_out(min(1.0, (t - t_in) / 0.09))
    if out_t is not None and t > out_t[0]:
        q = seg(t, out_t[0], out_t[1]); sc *= 1 + 0.6 * q * q; a *= 1 - ease_io(q)
    sz = max(8, round(size * sc * 4) / 4)
    m, bo = text_mask(txt, fn, sz, tracking)
    bl = 3.0 * (1 - p)
    if bl > 0.3: m = cv2.GaussianBlur(m, (0, 0), bl)
    return place(out, m, IW / 2, y + (sz - size) * 0.35, bo, color, a)


def whip(img, f, n, d_out, d_in):
    """Reissschwenk: letzte 2 Bilder raus, erste 2 Bilder rein (horizontal)."""
    q = 0.0; d = 0
    if f >= n - 2: q = (f - (n - 3)) / 3.0; d = -d_out
    elif f <= 1: q = (2 - f) / 3.0; d = d_in
    if q <= 0: return img
    L = int(10 + 190 * q)
    img = cv2.blur(img, (L, 1))
    M = np.float32([[1, 0, d * q * 360], [0, 1, 0]])
    return cv2.warpAffine(img, M, (IW, IH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def sweep(img, lt, dur, strength=0.28, angle=0.45, width=110, mask=None):
    p = lt / dur
    pos = -500 + (IW + IH * angle + 1000) * p
    band = np.exp(-(((_XX + _YY * angle) - pos) / width) ** 2)
    if mask is not None: band = band * mask
    return img + (band * strength)[..., None] * np.array([0.95, 0.98, 1.0], np.float32)


# ───────────────────── 1+2 · Kaltstart und Titel (0–5.5) ─────────────────────
class Open:
    t0, t1 = 0.0, 5.5
    def __init__(self):
        self.r = S.Reveal()
        h, w = self.r.wa.shape
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.diag = (xx - self.r.hc[0]) * 0.56 - (yy - self.r.hc[1]) * 0.83   # entlang Lichtrichtung
        cut = load_rgba('assets/p2-x4-cut.png')
        cut = cv2.resize(cut, (w, h), interpolation=cv2.INTER_AREA)
        self.raw = np.power(np.clip(cut[..., :3], 0, 1), 1.15) * np.array([0.93, 0.97, 1.04], np.float32)

    def render(self, t):
        r = self.r
        pre = t < 3.0
        if pre:
            p = ease_inout_sine(t / 3.0); s = 0.70 + 0.035 * p; cy = 990 - 10 * p
        else:
            q = ease_out(seg(t, 3.0, 5.5)); s = 0.735 + 0.075 * q; cy = 980 - 25 * q
        cx = 486.0
        # Uhr: vor dem Schlag nur ein wandernder Lichtstreifen, danach Clair-obscur
        if pre:
            pos = 700 - 1500 * ease_inout_sine(seg(t, 0.35, 2.75))
            band = np.exp(-((self.diag - pos) / 150) ** 2) * 1.25 + 0.035
            band *= smooth(0.1, 0.9, np.float32(t))
            wrgb = self.raw * band[..., None] + r.wrgb * 0.06 * seg(t, 1.8, 3.0)
        else:
            wrgb = r.wrgb
        M = np.float32([[s, 0, cx - s * r.hc[0]], [0, s, cy - s * r.hc[1]]])
        rgb = cv2.warpAffine(wrgb, M, (IW, IH), flags=cv2.INTER_CUBIC)
        a = cv2.warpAffine(r.wa, M, (IW, IH), flags=cv2.INTER_CUBIC).clip(0, 1)
        out = black()
        glow = np.exp(-(((_XX - 900) / 700) ** 2 + ((_YY + 100) / 900) ** 2))
        out += (glow * 0.05 * (0.4 if pre else 1))[..., None] * np.array([0.35, 0.5, 0.75], np.float32)
        Lp = (IW + 170.0, -330.0)
        R = r.rays(a, t, Lp)
        rk = 0.36 * (smooth(1.4, 3.0, np.float32(t)) if pre else 1.0 + 0.4 * np.exp(-(t - 3.0) / 0.5))
        rcol = np.array([0.78, 0.86, 1.0], np.float32)
        out += (R * rk)[..., None] * rcol
        for i, (px, py, sz, ph) in enumerate(r.dust):
            x = (px * IW + 14 * np.sin(t * 0.5 + ph * 6) - t * 14 * (0.5 + ph)) % IW
            y = (py * IH * 0.75 + t * 9 * (0.3 + sz)) % IH
            ix, iy = int(x), int(y)
            inten = R[iy, ix] * (0.35 + 0.65 * sz) * rk * 3
            if inten > 0.02:
                cv2.circle(out, (int(x * 4), int(y * 4)), int((1.2 + sz * 2.2) * 4), tuple(float(v) for v in rcol * inten * 0.9), -1, lineType=cv2.LINE_AA, shift=2)
        out = out * (1 - a[..., None]) + rgb * a[..., None]
        out *= vignette(0.55, cx=0.55, cy=0.5, rx=0.8, ry=0.75)
        # Lichtstreifen beim Schlag, auf Höhe der Krone
        if t >= 3.0:
            out = flare(out, 486 + (r.hc[0] * 0 + 0), cy - 10, 0.9 * np.exp(-(t - 3.0) / 0.45), 600)
        out = slam(out, t, 'Was dich verbindet.', 'serif', 70, 286, 3.0, 0.04)
        out = slam(out, t, 'Für immer am Handgelenk.', 'serifi', 60, 372, 4.0, 0.035, amp=0.16)
        out += grain(out.shape, int(t * FPS), 0.010)
        fout = 1 - ease_io(seg(t, 5.22, 5.5))
        return post(clamp01(out) * fout, t)


class EpicCard:
    def __init__(self, t0, t1, lines, suck=None, fade=None, flare_y=None):
        self.t0, self.t1, self.lines, self.suck, self.fade, self.flare_y = t0, t1, lines, suck, fade, flare_y
        self.bg = S.Card(0, 0, []).bg
    def render(self, t):
        out = self.bg.copy()
        z = 1 + 0.03 * seg(t, self.t0, self.t1)
        for (txt, fn, size, y, tin, tr) in self.lines:
            out = slam(out, t, txt, fn, size * z, y, tin, tr, out_t=self.suck)
        if self.flare_y is not None:
            out = flare(out, IW / 2, self.flare_y, 0.55 * np.exp(-(t - self.t0) / 0.35), 700)
        if self.fade:
            k = 1 - ease_io(seg(t, *self.fade)); out = BLACK + (out - BLACK) * k
        out += grain(out.shape, int(t * FPS) + 999, 0.006)
        return post(clamp01(out), t)


# ───────────────────── 4 · Montage der Zifferblätter (7–11) ─────────────────────
@functools.lru_cache(None)
def upimg(key):
    return load_rgb(f'up/{key}-x4.png')


SHOTS = [  # (Bild, Ziel x, y, Massstab von→bis, Drehung von→bis)
    ('p1', 840, 1000, 1.25, 1.42, -6, 2),
    ('p2', 820, 1050, 1.10, 1.28, 4, -3),
    ('p3', 840, 840, 1.05, 1.20, -3, 5),
    ('p4', 760, 930, 1.30, 1.50, 5, -2),
    ('p5', 728, 640, 1.35, 1.55, -4, 3),
    ('p6', 840, 840, 1.25, 1.45, 3, -4),
    ('p2', 824, 1444, 1.70, 1.95, 0, 14),
    ('p5', 728, 896, 0.95, 1.08, -2, 2),
]
try:
    exec(open('epic_calib.py').read())
except FileNotFoundError:
    pass


class Montage:
    t0, t1 = 7.0, 11.0
    def render(self, t):
        lt = t - self.t0
        i = min(len(SHOTS) - 1, int(lt / BEAT)); f = int(round((lt - i * BEAT) * FPS)); n = int(BEAT * FPS)
        key, x, y, s0, s1, r0, r1 = SHOTS[i]
        q = (lt - i * BEAT) / BEAT
        e = ease_out(q)
        img = upimg(key)
        out = affine(img, s0 + (s1 - s0) * e, x, y, IW / 2, IH / 2, rot_deg=r0 + (r1 - r0) * e, border=0.0)
        out = sweep(out, lt - i * BEAT, BEAT, 0.30, 0.5 if i % 2 else -0.5, 120)
        yy = _YY[..., None]
        bl = cv2.GaussianBlur(out, (0, 0), 6)
        dof = (smooth(420, 860, np.abs(_YY - IH / 2)) * 0.85)[..., None]
        out = out * (1 - dof) + bl * dof
        out *= vignette(0.45, rx=0.72, ry=0.62)
        out = whip(out, f, n, 1 if i % 2 == 0 else -1, 1 if i % 2 == 1 else -1) if 0 < i or f >= n - 2 else out
        if i == 0 and f <= 1: out = out  # harter Schnitt in die Montage
        out += grain(out.shape, int(t * FPS) + 41, 0.009)
        return post(clamp01(out), t)


# ───────────────────── 5 · Gravur (11–14) ─────────────────────
class EpicEngraving(S.Engraving):
    def __init__(self):
        super().__init__()
        self.t0, self.t1 = 11.0, 14.0
        self.dur, self.phi0, self.phi_span = 3.0, 195, 85
        self.L1, self.L2 = (0.20, 1.05), (1.20, 1.80)
        self.push, self.spark_gain, self.fin_d, self.glint = 0.09, 1.6, 0.04, 2.0
        rng = np.random.default_rng(9); self.sparks = rng.random((70, 3)).astype(np.float32)
    def render(self, t):
        return post(super().render(t), t)


# ───────────────────── 6 · Anlässe (14–17) ─────────────────────
class EpicOccasions:
    t0, t1 = 14.0, 17.0
    ITEMS = [([NAMES[3], NAMES[4]], 'ice', 'Vereine & Clubs'), ([NAMES[2], NAMES[5]], 'stone', 'Unternehmen'), ([NAMES[0], NAMES[1]], 'linen', 'Privat')]
    def render(self, t):
        lt = t - self.t0
        i = min(2, int(lt)); f = int(round((lt - i) * FPS)); n = FPS
        names, surf, label = self.ITEMS[i]
        q = lt - i
        push = 1.0 + 0.04 * ease_out(q)
        out = multiply_layout(S.pair_items(names, 1.04), tex(surf), push, studio_light())
        out = sweep(out, q, 1.0, 0.10, 0.4, 160)
        m, bo = text_mask(label, 'sans6', 40, 0.16)
        out = slam(out, t, label, 'sans6', 40, 1560, self.t0 + i + 0.04, 0.16, color=NAVY * 0.92, dur=0.18, amp=0.3)
        out = whip(out, f, n, 1 if i % 2 == 0 else -1, 1 if i % 2 == 1 else -1) if (i > 0 or f >= n - 2) and not (i == 2 and f >= n - 2) else out
        out += grain(out.shape, int(t * FPS) + 31, 0.006)
        return post(clamp01(out), t)


# ───────────────────── 7 · Matterhorn (17–20) ─────────────────────
class EpicMatterhorn(S.MatterhornMacro):
    def __init__(self):
        super().__init__()
        self.t0, self.t1 = 17.0, 20.0
        self.dur, self.spin, self.push, self.fin_d = 3.0, 18.0, 0.10, 0.04
    def render(self, t):
        out = super().render(t)
        out = sweep(out, t - self.t0, 3.0, 0.12, -0.35, 200)
        return post(clamp01(out), t)


# ───────────────────── 8 · Kollektion erscheint im Takt (20–22) ─────────────────────
class PopCollection:
    t0, t1 = 20.0, 22.0
    def __init__(self):
        cols, rows = [250, 722], [312, 872, 1432]
        self.items = [(NAMES[i], 0.60, cols[i % 2], rows[i // 2]) for i in range(6)]
        self.surface = tex('stone'); self.light = studio_light()
    def render(self, t):
        lt = t - self.t0
        canvas = np.ones((IH, IW, 3), np.float32); amask = np.zeros((IH, IW), np.float32)
        for k, (n_, s, cx, cy) in enumerate(self.items):
            ti = k * 0.25
            op = ease_out(seg(lt, ti, ti + 0.16))
            if op <= 0: continue
            img, a = S.crop_photo(n_)
            sc = s * (0.86 + 0.14 * ease_out(seg(lt, ti, ti + 0.28)))
            _, _, cx, cy = S.place_obj(n_, sc, cx, cy)
            h, w = a.shape
            M = np.float32([[sc, 0, cx - sc * w / 2], [0, sc, cy - sc * h / 2]])
            im = cv2.warpAffine(img, M, (IW, IH), flags=cv2.INTER_AREA, borderValue=(1, 1, 1))
            am = cv2.warpAffine(a, M, (IW, IH), flags=cv2.INTER_AREA, borderValue=0)
            canvas *= 1 - op * (1 - np.clip(im, 0, 1)); amask = np.maximum(amask, am * op)
        k_ = (1 - amask * 0.92)[..., None]
        out = canvas * (self.surface * k_ + (1 - k_)) * self.light
        z = 1 + 0.04 * ease_inout_sine(lt / 2.0)
        out = affine(out, z, IW / 2, IH / 2, IW / 2, IH / 2, border=1.0, interp=cv2.INTER_LINEAR)
        out = sweep(out, lt - 1.5, 0.5, 0.18, 0.5, 140)
        out += grain(out.shape, int(t * FPS) + 77, 0.006)
        return post(clamp01(out), t)


# ───────────────────── 10 · Logo mit grossem Schlag (24–27) ─────────────────────
class EpicLogo:
    t0, t1 = 24.0, 27.0
    def __init__(self):
        lg = load_rgba('assets/logo-white.png')
        a = lg[..., 3]; ys, xs = np.where(a > 0.01)
        self.a0 = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        self.bg = S.Card(0, 0, []).bg
        rng = np.random.default_rng(12); self.parts = rng.random((120, 4)).astype(np.float32)
    def render(self, t):
        lt = t - self.t0
        out = self.bg.copy()
        pul = np.exp(-(((_XX - IW / 2) / 520) ** 2 + ((_YY - IH * 0.47) / 520) ** 2))
        out += (pul * (0.05 + 0.10 * np.exp(-lt / 0.8)))[..., None] * np.array([0.35, 0.55, 0.95], np.float32)
        w = 500 * (1.0 + 0.06 * ease_out(min(1, lt / 3.0)) + 0.05 * np.exp(-lt / 0.12))
        h = w * self.a0.shape[0] / self.a0.shape[1]
        a = cv2.resize(self.a0, (int(round(w)), int(round(h))), interpolation=cv2.INTER_AREA)
        x0 = int(round(IW / 2 - a.shape[1] / 2)); y0 = int(round(IH * 0.47 - a.shape[0] / 2))
        hh, ww = a.shape
        yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
        diag = (xx + yy * 0.55) / (ww + hh * 0.55)
        p = ease_inout_sine(seg(lt, 0.35, 1.25))
        band = np.exp(-((diag - (-0.15 + 1.3 * p)) / 0.06) ** 2) * (0 < p < 1)
        col = IVORY[None, None] * 0.97 + band[..., None] * 0.4
        reg = out[y0:y0 + hh, x0:x0 + ww]
        aa = a[..., None]
        reg[:] = reg * (1 - aa) + col * aa
        glow = cv2.GaussianBlur(a * (band + 0.6 * np.exp(-lt / 0.35)), (0, 0), 16)
        reg += glow[..., None] * np.array([0.6, 0.75, 1.0], np.float32) * 0.45
        # Funken, die nach aussen fliegen
        for (px, py, sp, ph) in self.parts:
            ang = px * 2 * np.pi; v = 260 + 900 * sp
            d = v * (1 - np.exp(-lt * 2.2)) / 2.2 * 2.2
            x = IW / 2 + np.cos(ang) * (60 + d) * 1.0; y = IH * 0.47 + np.sin(ang) * (40 + d) * 0.75 + 40 * lt * lt * ph
            inten = float(np.exp(-lt / (0.5 + ph * 0.8)) * 0.9)
            if inten > 0.02 and 0 <= x < IW and 0 <= y < IH:
                cv2.circle(out, (int(x * 4), int(y * 4)), int((1.0 + ph * 2.0) * 4), (inten * 0.85, inten * 0.92, inten), -1, lineType=cv2.LINE_AA, shift=2)
        out = flare(out, IW / 2, IH * 0.47, 1.25 * np.exp(-lt / 0.55) + 0.12, 760)
        out += grain(out.shape, int(t * FPS) + 555, 0.006)
        return post(clamp01(out), t)


def all_scenes():
    return [
        Open(),
        EpicCard(5.5, 7.0, [('Keine Uhr von der Stange.', 'serif', 74, 900, 5.5, 0.035)], flare_y=876),
        Montage(),
        EpicEngraving(),
        EpicOccasions(),
        EpicMatterhorn(),
        PopCollection(),
        EpicCard(22.0, 24.0, [('Personalisierte Uhren', 'serif', 72, 848, 22.0, 0.03), ('aus der Schweiz.', 'serif', 72, 940, 22.5, 0.03)], suck=(23.55, 23.92)),
        EpicLogo(),
        EpicCard(27.0, 30.0, [('Gestalte deine Uhr.', 'serif6', 78, 862, 27.0, 0.025), ('ATELIER AW', 'sans6', 26, 954, 27.5, 0.36)], fade=(29.45, 30.0)),
    ]
