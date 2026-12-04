"""Atelier AW – Hero-Loop (12 s, 25 fps), 16:9 und 9:16, ohne Text und Ton."""
import os, sys, functools, subprocess
import numpy as np, cv2
from PIL import Image

FPS, DUR = 25, 12.0
NFR = int(FPS * DUR)
XF = 0.8                     # Überblendung
STARTS = [0.0, 3.0, 6.0, 9.0]

FMT = {
    '16x9': dict(W=1920, H=1080, ax=1300, ay=545, neg='left'),
    '9x16': dict(W=1080, H=1920, ax=540, ay=1290, neg='top'),
}

def c(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
NAVY0, NAVY1, NAVY2, STEEL, IVORY = c('#0A1524'), c('#14283F'), c('#1F3A5F'), c('#28496F'), c('#F3F0E8')


def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def ease(x): x = min(1.0, max(0.0, x)); return 0.5 - 0.5 * np.cos(np.pi * x)


@functools.lru_cache(None)
def rgba(name):
    a = np.asarray(Image.open(f'assets/{name}.png')).astype(np.float32) / 255
    return np.ascontiguousarray(a[..., :3]), np.ascontiguousarray(a[..., 3])


def warp(img, s, src, dst, rot=0.0, W=0, H=0, border=0.0, interp=cv2.INTER_CUBIC):
    a = np.deg2rad(rot); cs, sn = np.cos(a) * s, np.sin(a) * s
    M = np.float32([[cs, -sn, dst[0] - (cs * src[0] - sn * src[1])], [sn, cs, dst[1] - (sn * src[0] + cs * src[1])]])
    if s < 0.7: interp = cv2.INTER_AREA if rot == 0 else cv2.INTER_LINEAR
    bv = (border,) * img.shape[2] if img.ndim == 3 else border
    return cv2.warpAffine(img, M, (W, H), flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=bv), M


def apply_M(M, p):
    return (M[0, 0] * p[0] + M[0, 1] * p[1] + M[0, 2], M[1, 0] * p[0] + M[1, 1] * p[1] + M[1, 2])


class Env:
    """Hintergrund, Schlüssellicht, Negativraum, Staub – je Format."""
    def __init__(self, key):
        f = FMT[key]; self.key = key; self.W, self.H = W, H = f['W'], f['H']; self.ax, self.ay = f['ax'], f['ay']
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.yy, self.xx = yy, xx
        u = xx / W if f['neg'] == 'left' else yy / H        # 0 = Negativraum … 1 = Produktseite
        self.u = u
        base = NAVY0[None, None] * (1 - ss(0.15, 1.0, u))[..., None] + NAVY2[None, None] * ss(0.15, 1.0, u)[..., None]
        # Schlüssellicht oben rechts (weich, metallisch-blau mit Silberhauch)
        kx, ky = (0.86 * W, -0.05 * H)
        d = np.sqrt(((xx - kx) / (0.75 * max(W, H))) ** 2 + ((yy - ky) / (0.7 * max(W, H))) ** 2)
        self.keylight = np.exp(-d * d * 2.2).astype(np.float32)
        base = base * 0.85 + (self.keylight * 0.22)[..., None] * (STEEL * 0.7 + 0.3 * np.array([0.75, 0.8, 0.88], np.float32))
        self.base = base.astype(np.float32)
        # Licht über das Produkt: hell oben rechts, dunkel unten links
        L = np.array([0.62, -0.78], np.float32)
        proj = ((xx - self.ax) * L[0] + (yy - self.ay) * L[1]) / (0.55 * max(W, H))
        self.light = (0.48 + 0.62 * ss(-1.0, 0.9, proj)).astype(np.float32)
        # Negativraum ruhig und dunkler halten
        self.negk = (ss(0.47, 0.18, u) * 0.88).astype(np.float32) if f['neg'] == 'left' else (ss(0.42, 0.12, u) * 0.93).astype(np.float32)
        self.dark = (NAVY0 * 0.85)[None, None]
        rng = np.random.default_rng(3)
        self.dust = rng.random((34, 6)).astype(np.float32)
        self.dither = ((rng.random((H, W, 1)).astype(np.float32) - 0.5) / 255 * 1.4)

    def finish(self, img, t):
        # Staub (periodisch in 12 s) – additiv auf eigener Ebene
        self._dl = np.zeros((self.H, self.W), np.float32)
        for (px, py, sz, ph, ph2, br) in self.dust:
            x = (0.45 + 0.55 * px) * self.W + 28 * np.sin(2 * np.pi * t / 12 + ph * 6.28)
            y = (0.05 + 0.75 * py) * self.H + 34 * np.sin(2 * np.pi * t / 6 + ph2 * 6.28) + 18 * np.sin(2 * np.pi * t / 12 + ph * 3)
            ix, iy = int(x), int(y)
            if 0 <= ix < self.W and 0 <= iy < self.H:
                k = float(self.keylight[iy, ix] * (0.12 + 0.22 * br) * (1 - self.negk[iy, ix]))
                if k > 0.01:
                    r = 1.2 + 2.4 * sz
                    cv2.circle(self._dl, (int(x * 8), int(y * 8)), int(r * 8), k, -1, lineType=cv2.LINE_AA, shift=3)
        dl = cv2.GaussianBlur(self._dl, (0, 0), 0.8)
        img = img + dl[..., None] * np.array([0.9, 0.95, 1.0], np.float32)
        n = self.negk[..., None]
        img = img * (1 - n) + self.dark * n
        return img


# ───────────── 1 · Makro über das Zifferblatt der Classico Titanio ─────────────
PIV_C = (861.5, 1381.5)       # Zeigerachse im x4-Bild
class Dial:
    def __init__(self, env):
        self.e = env
        self.rgb, self.a = rgba('classico')
    def render(self, u):                                # u: lokale Zeit (−0.4 … 3.4)
        e = self.e; W, H = e.W, e.H
        p = (u + 0.8) / 4.2
        if e.key == '16x9':
            s = 1.12 + 0.07 * p; dst = (1360 - 150 * p, 560 + 10 * p)
        else:
            s = 1.02 + 0.07 * p; dst = (600 - 130 * p, 1400 + 10 * p)
        img, M = warp(self.rgb, s, PIV_C, dst, rot=-6 + 3 * p, W=W, H=H)
        a, _ = warp(self.a, s, PIV_C, dst, rot=-6 + 3 * p, W=W, H=H)
        img = np.power(np.clip(img, 0, 1), 1.18) * 0.70
        # Sekundenzeiger (läuft weich, 6°/s)
        P = apply_M(M, PIV_C)
        img = self.second_hand(img, P, s, -6 + 3 * p, -112 + 6.0 * u)
        # Lichtschweif über das Zifferblatt
        pos = -0.35 + 1.5 * ease(p)
        diag = ((e.xx - P[0]) * 0.62 - (e.yy - P[1]) * 0.78) / (600 * s)
        band = np.exp(-((diag - (0.9 - 1.8 * pos)) / 0.22) ** 2)
        img = img + (band * a * 0.16)[..., None] * np.array([0.92, 0.97, 1.0], np.float32)
        img = img * (e.light[..., None] ** 1.25)
        # geringe Schärfentiefe: scharf um die Achse
        dist = np.sqrt((e.xx - P[0]) ** 2 + (e.yy - P[1]) ** 2) / s
        bl = cv2.GaussianBlur(img, (0, 0), 7)
        k = ss(330, 760, dist)[..., None]
        img = img * (1 - k) + bl * k
        out = e.base * (1 - a[..., None]) + img * a[..., None]
        return out

    def second_hand(self, img, P, s, rot, ang_deg):
        th = np.deg2rad(ang_deg + rot)
        Lf = 1 + 0.06 * np.cos(th)                       # leichte Perspektive
        L1, L0 = 535 * s * Lf, 170 * s * Lf               # Spitze / Gegengewicht (x4 → Bild)
        w1, w0 = 2.0 * s, 6.0 * s
        d = np.array([np.cos(th), np.sin(th)]); n = np.array([-d[1], d[0]])
        Pv = np.array(P)
        tip = Pv + d * L1; tail = Pv - d * L0
        poly = np.array([tail + n * w0 * 0.55, Pv + n * w0 * 0.5, tip + n * w1 * 0.25, tip - n * w1 * 0.25, Pv - n * w0 * 0.5, tail - n * w0 * 0.55])
        H, W = img.shape[:2]
        m = np.zeros((H, W), np.uint8)
        cv2.fillPoly(m, [np.int32(poly * 16)], 255, lineType=cv2.LINE_AA, shift=4)
        cv2.circle(m, (int(P[0] * 16), int(P[1] * 16)), int(15 * s * 16), 255, -1, lineType=cv2.LINE_AA, shift=4)
        cv2.circle(m, (int((Pv - d * L0 * 0.82)[0] * 16), int((Pv - d * L0 * 0.82)[1] * 16)), int(11 * s * 16), 255, -1, lineType=cv2.LINE_AA, shift=4)
        mf = m.astype(np.float32) / 255
        shadow = cv2.GaussianBlur(np.roll(np.roll(mf, int(9 * s), 0), -int(7 * s), 1), (0, 0), 3.5 * s)
        img = img * (1 - 0.28 * shadow[..., None])
        # Stahl: hell mit Kantenlicht abhängig vom Winkel zum Licht (oben rechts)
        facing = 0.5 + 0.5 * np.cos(th - np.deg2rad(-50))
        along = np.clip(((self.e.xx - P[0]) * d[0] + (self.e.yy - P[1]) * d[1]) / L1, -0.4, 1)
        shade = (0.62 + 0.30 * facing) * (0.92 + 0.12 * np.cos(along * 7.0 + 1.0))
        colr = np.array([0.80, 0.81, 0.83], np.float32)[None, None] * shade[..., None]
        g = cv2.GaussianBlur(mf, (0, 0), 0.55)
        edge = np.clip(g - cv2.GaussianBlur(mf, (0, 0), 1.4), 0, 1)
        img = img * (1 - g[..., None]) + colr * g[..., None] - (edge * 0.10)[..., None]
        # Nabe
        img = np.ascontiguousarray(img, dtype=np.float32)
        cv2.circle(img, (int(P[0] * 16), int(P[1] * 16)), int(5 * s * 16), (0.42, 0.43, 0.45), -1, lineType=cv2.LINE_AA, shift=4)
        return img


# ───────────── 2 · W-Sport, langsamer Orbit von oben auf gebürstetem Stahl ─────────────
CEN_S = (681.5, 1265.5); RB_OUT, RB_IN = 590.0, 468.0
class WSport:
    def __init__(self, env):
        self.e = env
        self.rgb, self.a = rgba('wsport-stahl')
        r = np.random.default_rng(8)
        T = 2600
        n = r.standard_normal((T, T)).astype(np.float32)
        n = cv2.GaussianBlur(n, (0, 0), sigmaX=40, sigmaY=0.8); n /= n.std()
        n2 = cv2.GaussianBlur(r.standard_normal((T, T)).astype(np.float32), (0, 0), 60); n2 /= n2.std()
        self.tex = (0.5 + 0.10 * n + 0.06 * n2).astype(np.float32)
        h, w = self.a.shape
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        rr = np.sqrt((xx - CEN_S[0]) ** 2 + (yy - CEN_S[1]) ** 2)
        self.bezel = (ss(RB_IN - 6, RB_IN + 6, rr) * ss(RB_OUT + 8, RB_OUT - 8, rr)).astype(np.float32)
        self.crystal = ss(RB_IN + 4, RB_IN - 10, rr).astype(np.float32)
        self.theta = np.arctan2(yy - CEN_S[1], xx - CEN_S[0]).astype(np.float32)

    def render(self, u):
        e = self.e; W, H = e.W, e.H
        p = (u + 0.4) / 3.8
        rot = -9 + 13 * ease(p) + (90 if e.key == '9x16' else 0)
        if e.key == '16x9':
            s = 0.52 + 0.035 * p; dst = (1330 - 40 * p, 540)
        else:
            s = 0.60 + 0.04 * p; dst = (545 - 30 * p, 1300)
        # Fläche (dreht mit)
        surf, _ = warp(self.tex, 1.0, (1300, 1300), (W / 2, H / 2), rot=rot, W=W, H=H, interp=cv2.INTER_LINEAR)
        L = e.light
        surf_col = (0.040 + 0.065 * surf)[..., None] * np.array([0.78, 0.88, 1.0], np.float32)
        # anisotroper Glanzstreifen (quer zur Bürstung), bleibt beim Licht
        rr = np.deg2rad(rot)
        across = (e.xx - e.W * 0.72) * np.cos(rr) + (e.yy - e.H * 0.2) * np.sin(rr)
        streak = np.exp(-(across / (0.16 * max(W, H))) ** 2) * e.keylight
        out = surf_col * (0.6 + 0.8 * L[..., None]) + (streak * surf * 0.28)[..., None] * np.array([0.8, 0.88, 1.0], np.float32)
        # Uhr
        img, M = warp(self.rgb, s, CEN_S, dst, rot=rot, W=W, H=H)
        a, _ = warp(self.a, s, CEN_S, dst, rot=rot, W=W, H=H)
        bz, _ = warp(self.bezel, s, CEN_S, dst, rot=rot, W=W, H=H, interp=cv2.INTER_LINEAR)
        cr, _ = warp(self.crystal, s, CEN_S, dst, rot=rot, W=W, H=H, interp=cv2.INTER_LINEAR)
        th, _ = warp(self.theta, s, CEN_S, dst, rot=rot, W=W, H=H, interp=cv2.INTER_NEAREST)
        sh = cv2.GaussianBlur(a, (0, 0), 16)
        sh = np.roll(np.roll(sh, 26, 0), -20, 1)
        out = out * (1 - 0.62 * sh[..., None])
        img = np.power(np.clip(img, 0, 1), 1.18) * 0.92 * (0.55 + 0.55 * L[..., None])
        # Lünette fängt das Licht: Glanz wandert mit dem Drehwinkel
        world = th + rr                                   # Winkel im Bild
        glint = np.power(np.clip(np.cos(world - np.deg2rad(-48)), 0, 1), 18) * 0.55 + np.power(np.clip(np.cos(world - np.deg2rad(-48)), 0, 1), 4) * 0.12
        img = img + (bz * glint)[..., None] * np.array([0.95, 0.97, 1.0], np.float32)
        # Saphirglas: weicher Reflex, der langsam wandert
        P = apply_M(M, CEN_S)
        gl = ((e.xx - P[0]) * 0.7 - (e.yy - P[1]) * 0.7) / (RB_IN * s)
        refl = np.exp(-((gl - (0.9 - 1.6 * ease(p))) / 0.35) ** 2)
        img = img + (cr * refl * 0.10)[..., None]
        out = out * (1 - a[..., None]) + img * a[..., None]
        return out


# ───────────── 3 · Glasboden: blauer Skelett-Rotor über dem Werk ─────────────
PIV_R = (178.0, 355.0)        # Lager des blauen Rotors im Ausschnitt (x4)
class Rotor:
    def __init__(self, env):
        self.e = env
        self.rgb, self.a = rgba('rotor-blau')
        W, H = env.W, env.H
        if env.key == '16x9':
            self.C = (1330.0, 560.0); self.Rw = 560.0; self.s = 1.22
        else:
            self.C = (560.0, 1310.0); self.Rw = 520.0; self.s = 1.15
        self.mov = self.movement(W, H)

    def movement(self, W, H):
        """dunkles Werk mit Genfer Streifen, gebläuten Schrauben und Steinen – unscharf (Tiefenschärfe)."""
        e = self.e; C, Rw = self.C, self.Rw
        xx, yy = e.xx - C[0], e.yy - C[1]
        r = np.sqrt(xx * xx + yy * yy)
        # Genfer Streifen (diagonal), je Streifen eigener Glanzverlauf
        ang = np.deg2rad(-30)
        v = xx * np.cos(ang) + yy * np.sin(ang)
        period = 34.0
        ph = (v / period) % 1.0
        stripe = 0.5 + 0.5 * np.cos(2 * np.pi * ph)
        glow = np.exp(-(((xx + yy * 0.3) / Rw - 0.35) / 0.6) ** 2)
        plate = (0.07 + 0.05 * stripe * (0.4 + 0.6 * glow))
        # Brücken: zwei dunklere Flächen mit Fasen
        bridges = np.zeros_like(r)
        for (bx, by, rad) in [(-0.35, 0.22, 0.42), (0.38, -0.30, 0.36)]:
            d = np.sqrt((xx - bx * Rw) ** 2 + (yy - by * Rw) ** 2)
            bridges = np.maximum(bridges, ss(rad * Rw + 4, rad * Rw - 4, d))
        plate = plate * (1 - 0.35 * bridges) + 0.05 * bridges * stripe
        col = plate[..., None] * np.array([0.82, 0.86, 0.92], np.float32)
        # Steine und Schrauben
        for (sx, sy, kind) in [(-0.55, -0.15, 'j'), (0.10, 0.62, 'j'), (0.62, 0.18, 'j'), (-0.20, -0.58, 's'), (0.48, -0.55, 's'), (-0.62, 0.40, 's'), (0.30, 0.30, 'j')]:
            px, py = C[0] + sx * Rw, C[1] + sy * Rw
            if kind == 'j':
                cv2.circle(col, (int(px * 8), int(py * 8)), 9 * 8, (0.30, 0.03, 0.06), -1, lineType=cv2.LINE_AA, shift=3)
                cv2.circle(col, (int((px + 3) * 8), int((py - 3) * 8)), 3 * 8, (0.8, 0.5, 0.55), -1, lineType=cv2.LINE_AA, shift=3)
            else:
                cv2.circle(col, (int(px * 8), int(py * 8)), 15 * 8, (0.07, 0.14, 0.32), -1, lineType=cv2.LINE_AA, shift=3)
                cv2.line(col, (int((px - 12) * 8), int((py + 5) * 8)), (int((px + 12) * 8), int((py - 5) * 8)), (0.02, 0.03, 0.06), 3, lineType=cv2.LINE_AA, shift=3)
        col = cv2.GaussianBlur(col, (0, 0), 7.0)
        col *= (0.55 + 0.45 * ss(Rw * 1.05, Rw * 0.2, r))[..., None]
        # Fenster, Gehäuseboden-Ring mit polierter Fase
        win = ss(Rw + 2, Rw - 2, r)
        ring = ss(Rw - 2, Rw + 2, r) * ss(Rw * 1.28 + 2, Rw * 1.28 - 2, r)
        th = np.arctan2(yy, xx)
        bevel = ss(Rw - 1, Rw + 3, r) * ss(Rw + 26, Rw + 18, r)
        steel = 0.10 + 0.05 * np.cos(th * 2) + 0.55 * np.power(np.clip(np.cos(th - np.deg2rad(-50)), 0, 1), 8)
        bev = 0.18 + 0.85 * np.power(np.clip(np.cos(th - np.deg2rad(-45)), 0, 1), 14)
        ringcol = (ring * (1 - bevel) * steel + bevel * bev)[..., None] * np.array([0.82, 0.87, 0.95], np.float32)
        self.win, self.ring = win.astype(np.float32), (ring + bevel).clip(0, 1).astype(np.float32)
        return (col * win[..., None] + ringcol).astype(np.float32)

    def render(self, u):
        e = self.e; W, H = e.W, e.H
        p = (u + 0.4) / 3.8
        ang = -24 + 34 * ease(p)
        zoom = 1.0 + 0.045 * p
        img = e.base.copy()
        out = img * (1 - np.clip(self.win + self.ring, 0, 1)[..., None]) + self.mov
        rg, M = warp(self.rgb, self.s, PIV_R, self.C, rot=ang, W=W, H=H)
        a, _ = warp(self.a, self.s, PIV_R, self.C, rot=ang, W=W, H=H)
        sh = cv2.GaussianBlur(a, (0, 0), 12)
        sh = np.roll(np.roll(sh, 22, 0), -18, 1)
        out = out * (1 - 0.6 * sh[..., None] * self.win[..., None])
        rg = np.power(np.clip(rg, 0, 1), 1.1) * 0.95
        # Licht gleitet über die Rillen
        diag = ((e.xx - self.C[0]) * 0.62 - (e.yy - self.C[1]) * 0.78) / self.Rw
        band = np.exp(-((diag - (1.0 - 2.0 * ease(p))) / 0.35) ** 2)
        rg = rg * (0.62 + 0.55 * e.light[..., None]) + (band * 0.16)[..., None]
        out = out * (1 - a[..., None]) + rg * a[..., None]
        # Saphirglas über allem im Fenster
        gl = ((e.xx - self.C[0]) * 0.75 - (e.yy - self.C[1]) * 0.66) / self.Rw
        refl = np.exp(-((gl - (0.65 - 0.5 * p)) / 0.5) ** 2) * self.win
        out = out + (refl * 0.06)[..., None]
        out = out * e.light[..., None] * 0.95 + out * 0.05
        # leichter Push-in (ganzes Bild)
        out, _ = warp(out, zoom, self.C, self.C, W=W, H=H, interp=cv2.INTER_LINEAR)
        return out


# ───────────── 4 · Beide Uhren nebeneinander auf dunklem Stein ─────────────
HEAD_C = (861.5, 1381.5)      # Classico: Gehäusemitte (x4)
HEAD_R = (840.0, 900.0)       # W-Sport Rosé: Gehäusemitte (x4)
class Pair:
    def __init__(self, env):
        self.e = env
        self.c_rgb, self.c_a = rgba('classico')
        self.r_rgb, self.r_a = rgba('wsport-rose')
        r = np.random.default_rng(14)
        T = 1400
        n = cv2.GaussianBlur(r.standard_normal((T, T * 2)).astype(np.float32), (0, 0), 2.5); n /= n.std()
        n2 = cv2.GaussianBlur(r.standard_normal((T, T * 2)).astype(np.float32), (0, 0), 30); n2 /= n2.std()
        self.stone = (0.5 + 0.07 * n + 0.10 * n2).astype(np.float32)
        if env.key == '16x9':
            self.pc, self.pr, self.sc, self.sr, self.hz = (1080.0, 520.0), (1560.0, 505.0), 0.255, 0.265, 790
        else:
            self.pc, self.pr, self.sc, self.sr, self.hz = (300.0, 1250.0), (790.0, 1235.0), 0.235, 0.245, 1500

    def place(self, rgb, a, src, s, dst, zoom, C):
        d = (C[0] + (dst[0] - C[0]) * zoom, C[1] + (dst[1] - C[1]) * zoom)
        img, M = warp(rgb, s * zoom, src, d, W=self.e.W, H=self.e.H, interp=cv2.INTER_AREA)
        al, _ = warp(a, s * zoom, src, d, W=self.e.W, H=self.e.H, interp=cv2.INTER_AREA)
        return img, al, d

    def render(self, u):
        e = self.e; W, H = e.W, e.H
        p = (u + 0.4) / 3.8
        zoom = 1.10 - 0.10 * ease(p)
        C = (e.ax, e.ay)
        out = e.base.copy()
        # Steinfläche in Perspektive
        hz = int(C[1] + (self.hz - C[1]) * zoom)
        rows = H - hz
        if rows > 4:
            v = np.linspace(0, 1, rows, dtype=np.float32)
            sy = (v ** 0.6 * (self.stone.shape[0] - 1)).astype(np.float32)
            xs = np.arange(W, dtype=np.float32)[None, :]
            sx = (self.stone.shape[1] / 2 + (xs - C[0]) / (0.3 + 0.7 * v)[:, None] * 0.9 / zoom).astype(np.float32)
            st = cv2.remap(self.stone, sx, np.repeat(sy[:, None], W, 1), cv2.INTER_LINEAR)
            fade = ss(0, 0.25, v)[:, None]
            stone = (0.030 + 0.05 * st) * fade
            out[hz:] = out[hz:] * (1 - fade[..., None] * 0.85) + (stone[..., None] * np.array([0.75, 0.85, 1.0], np.float32))
            out[hz:] += (e.keylight[hz:] * st * 0.10 * fade)[..., None] * np.array([0.8, 0.88, 1.0], np.float32)
        layers = []
        for (rgb, a, src, s, dst) in [(self.c_rgb, self.c_a, HEAD_C, self.sc, self.pc), (self.r_rgb, self.r_a, HEAD_R, self.sr, self.pr)]:
            img, al, d = self.place(rgb, a, src, s, dst, zoom, C)
            # Lichtkegel: Bänder und Armbänder laufen ins Dunkel
            spot = ss(560 * zoom, 230 * zoom, np.sqrt((e.xx - d[0]) ** 2 + ((e.yy - d[1]) * 0.9) ** 2))
            img = np.power(np.clip(img, 0, 1), 1.15) * (0.25 + 0.80 * spot[..., None]) * (0.55 + 0.6 * e.light[..., None])
            layers.append((img, al * (0.15 + 0.85 * spot), d))
        # Spiegelung im Stein
        for (img, al, d) in layers:
            fl = cv2.flip(img * al[..., None], 0); fa = cv2.flip(al, 0)
            ax_ = hz + 40 * zoom
            Mv = np.float32([[1, 0, 0], [0, 1, 2 * ax_ - H]])
            fl = cv2.warpAffine(fl, Mv, (W, H)); fa = cv2.warpAffine(fa, Mv, (W, H))
            fl = cv2.GaussianBlur(fl, (0, 0), 6)
            k = 0.16 * np.exp(-np.clip(e.yy - ax_, 0, None) / 110) * (e.yy > hz)
            out = out + fl * k[..., None]
        for (img, al, d) in layers:
            out = out * (1 - al[..., None]) + img * al[..., None]
        # langsam wandernder Lichtschweif
        diag = ((e.xx - C[0]) * 0.62 - (e.yy - C[1]) * 0.78) / max(W, H)
        band = np.exp(-((diag - (0.45 - 0.7 * ease(p))) / 0.08) ** 2)
        alls = np.clip(layers[0][1] + layers[1][1], 0, 1)
        out = out + (band * alls * 0.08)[..., None]
        return out


def shots(env):
    return [Dial(env), WSport(env), Rotor(env), Pair(env)]


WIN = [(-0.8, 0.0, 2.6, 3.4), (2.6, 3.4, 5.6, 6.4), (5.6, 6.4, 8.6, 9.4), (8.6, 9.4, 11.2, 12.0)]
def frame_at(env, S, t):
    acc = np.zeros((env.H, env.W, 3), np.float32); wsum = 0.0
    for k, st in enumerate(STARTS):
        a0, a1, b0, b1 = WIN[k]
        for tau in (t, t - DUR, t + DUR):
            if a0 <= tau < b1:
                w = ss(a0, a1, tau) * (1 - ss(b0, b1, tau)) if a1 > a0 else 1.0
                if w > 1e-4:
                    acc += S[k].render(tau - st) * w; wsum += w
    img = acc / max(wsum, 1e-6)
    img = env.finish(img, t)
    img = img + env.dither
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def render(key, out, frames=None):
    env = Env(key); S = shots(env)
    if frames is not None:
        for fi in frames:
            Image.fromarray(frame_at(env, S, fi / FPS)).save(f'{out}-{fi:03d}.jpg', quality=92)
        return
    tmp = out[:-4] + '.part.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{env.W}x{env.H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', tmp], stdin=subprocess.PIPE)
    for fi in range(NFR):
        p.stdin.write(frame_at(env, S, fi / FPS).tobytes())
        if fi % 25 == 0: print(key, fi, flush=True)
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, out)


if __name__ == '__main__':
    key = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == 'stills':
        os.makedirs('out', exist_ok=True)
        render(key, f'out/{key}', [int(x) for x in sys.argv[3:]])
    else:
        os.makedirs('out', exist_ok=True)
        render(key, f'out/master-{key}.mp4')
