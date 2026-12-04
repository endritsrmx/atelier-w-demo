"""Gemeinsame Bausteine: Masse, Easing, Typografie, Rahmen, Encoder."""
import os, subprocess, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
OW, OH = 1080, 1920            # Ausgabe
IW, IH = 972, 1728             # inneres 9:16-Bild
IX, IY = (OW - IW) // 2, (OH - IH) // 2
RADIUS = 18

NAVY = np.array([0x1F, 0x3A, 0x5F]) / 255
DEEP = np.array([0x14, 0x28, 0x3F]) / 255
STEEL = np.array([0x28, 0x49, 0x6F]) / 255
IVORY = np.array([0xF3, 0xF0, 0xE8]) / 255

FONTS = {
    'serif': 'fonts/cormorant-garamond-latin-500-normal.ttf',
    'serif6': 'fonts/cormorant-garamond-latin-600-normal.ttf',
    'serifi': 'fonts/cormorant-garamond-latin-500-italic.ttf',
    'sans': 'fonts/source-sans-3-latin-400-normal.ttf',
    'sans5': 'fonts/source-sans-3-latin-500-normal.ttf',
    'sans6': 'fonts/source-sans-3-latin-600-normal.ttf',
}


def clamp01(x): return np.clip(x, 0, 1)
def seg(t, a, b): return float(min(1, max(0, (t - a) / (b - a))))
def ease_io(x): return x * x * (3 - 2 * x)
def ease_out(x): return 1 - (1 - x) ** 3
def ease_inout_sine(x): return 0.5 - 0.5 * np.cos(np.pi * x)


@functools.lru_cache(maxsize=64)
def font(name, px):
    return ImageFont.truetype(os.path.join(HERE, FONTS[name]), px, layout_engine=ImageFont.Layout.RAQM)


def text_mask(txt, fname, size, tracking_em=0.0, ss=4):
    """Graustufen-Maske (float 0..1) einer Textzeile mit Laufweite, 4x überabgetastet → glatte Subpixel-Laufweite."""
    f = font(fname, size * ss)
    tr = tracking_em * size * ss
    xs = [f.getlength(txt[:i]) + tr * i for i in range(len(txt))]
    total = (f.getlength(txt) + tr * (len(txt) - 1)) if txt else 0
    asc, desc = f.getmetrics()
    pad = 4 * ss
    w = int(np.ceil(total)) + 2 * pad
    h = asc + desc + 2 * pad
    w += (-w) % ss; h += (-h) % ss
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    for ch, x in zip(txt, xs):
        d.text((pad + x, pad), ch, font=f, fill=255)
    m = np.asarray(im, np.float32) / 255
    m = cv2.resize(m, (w // ss, h // ss), interpolation=cv2.INTER_AREA)
    # Grundlinie (für Ausrichtung) in Zielpixeln
    return m, (pad + asc) / ss


def place(dst, mask, cx, baseline_y, baseline_off, color, alpha=1.0):
    """Maske zentriert bei cx, Grundlinie bei baseline_y einfügen (Subpixel per warpAffine)."""
    if alpha <= 0: return dst
    h, w = mask.shape
    x0 = cx - w / 2; y0 = baseline_y - baseline_off
    M = np.float32([[1, 0, x0], [0, 1, y0]])
    m = cv2.warpAffine(mask, M, (dst.shape[1], dst.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)
    a = (m * alpha)[..., None]
    dst[:] = dst * (1 - a) + np.asarray(color, np.float32) * a
    return dst


def title(dst, t, lines, t0, fade=0.9, color=IVORY):
    """lines: [(text, fontname, size, y_baseline, tracking_start, tracking_end, delay)]"""
    for (txt, fn, size, y, tr0, tr1, dl) in lines:
        p = seg(t, t0 + dl, t0 + dl + fade)
        if p <= 0: continue
        e = ease_out(p)
        tr = tr0 + (tr1 - tr0) * ease_out(seg(t, t0 + dl, t0 + dl + fade * 2.2))
        m, bo = text_mask(txt, fn, size, tr)
        place(dst, m, IW / 2, y + (1 - e) * 6, bo, color, ease_io(p))
    return dst


# ── Rahmen: weicher, mattierter Rand in Metallblau ──
_border_cache = {}
def _border_base():
    if 'b' in _border_cache: return _border_cache['b']
    yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
    u = (xx / OW * 0.55 + yy / OH * 0.45)
    g = DEEP[None, None] * (1 - u[..., None]) + STEEL[None, None] * u[..., None]
    # sanfte Silberlichter oben links und unten rechts
    for (cx, cy, r, k) in [(0.12, 0.08, 0.55, 0.20), (0.92, 0.88, 0.5, 0.14), (0.95, 0.2, 0.35, 0.07)]:
        d = np.sqrt(((xx / OW - cx) / r) ** 2 + ((yy / OH - cy) / (r * 0.75)) ** 2)
        g += (np.exp(-d * d * 2.2) * k)[..., None] * np.array([0.78, 0.84, 0.92], np.float32)
    rng = np.random.default_rng(7)
    frost = cv2.GaussianBlur(rng.standard_normal((OH, OW)).astype(np.float32), (0, 0), 1.2) * 0.018
    g = g + frost[..., None]
    # Maske des inneren Bildes (abgerundet) + weicher Schatten
    m = np.zeros((OH, OW), np.uint8)
    cv2.rectangle(m, (IX + RADIUS, IY), (IX + IW - 1 - RADIUS, IY + IH - 1), 255, -1)
    cv2.rectangle(m, (IX, IY + RADIUS), (IX + IW - 1, IY + IH - 1 - RADIUS), 255, -1)
    for (cx, cy) in [(IX + RADIUS, IY + RADIUS), (IX + IW - 1 - RADIUS, IY + RADIUS), (IX + RADIUS, IY + IH - 1 - RADIUS), (IX + IW - 1 - RADIUS, IY + IH - 1 - RADIUS)]:
        cv2.circle(m, (cx, cy), RADIUS, 255, -1, lineType=cv2.LINE_AA)
    big = cv2.resize(m, (OW * 4, OH * 4), interpolation=cv2.INTER_LINEAR)
    m = cv2.resize(big, (OW, OH), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    sh = cv2.GaussianBlur(m, (0, 0), 22)
    edge = clamp01(cv2.GaussianBlur(m, (0, 0), 1.0) - cv2.GaussianBlur(m, (0, 0), 3.0)) * 2.0  # feine Lichtkante
    _border_cache['b'] = (g.astype(np.float32), m, sh, edge)
    return _border_cache['b']


def frame(inner):
    """inner: IHxIWx3 float 0..1 → OHxOWx3 uint8 mit Rahmen."""
    g, m, sh, edge = _border_base()
    small = cv2.resize(inner, (OW // 8, OH // 8), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 6)
    bl = cv2.resize(small, (OW, OH), interpolation=cv2.INTER_LINEAR)
    lum = bl.mean(2, keepdims=True)
    tint = lum * np.array([0.62, 0.74, 0.92], np.float32) + bl * 0.25
    out = g * 0.80 + tint * 0.30
    out = out * (1 - 0.45 * sh[..., None])                 # Schatten unter dem Bild
    full = np.zeros((OH, OW, 3), np.float32)
    full[IY:IY + IH, IX:IX + IW] = inner
    out = out * (1 - m[..., None]) + full * m[..., None]
    out += edge[..., None] * np.array([0.75, 0.82, 0.9], np.float32) * 0.10
    return (clamp01(out) * 255 + 0.5).astype(np.uint8)


class Encoder:
    """Schreibt eine Szene als eigene MP4 (gleiche Einstellungen für alle), Umbenennung erst bei Erfolg."""
    def __init__(self, path):
        self.path = path; self.tmp = path[:-4] + '.part.mp4'
        self.p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}',
                                   '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16',
                                   '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                                   '-movflags', '+faststart', self.tmp], stdin=subprocess.PIPE)
        self.n = 0
    def write(self, rgb8):
        self.p.stdin.write(rgb8.tobytes()); self.n += 1
    def close(self):
        self.p.stdin.close(); rc = self.p.wait()
        if rc == 0: os.replace(self.tmp, self.path)
        else: raise RuntimeError('ffmpeg failed ' + self.path)


def load_rgba(path):
    im = Image.open(path).convert('RGBA')
    return np.asarray(im, np.float32) / 255


def load_rgb(path):
    return np.asarray(Image.open(path).convert('RGB'), np.float32) / 255


def affine(img, scale, cx_src, cy_src, cx_dst, cy_dst, rot_deg=0.0, size=(IW, IH), border=0.0, interp=cv2.INTER_CUBIC):
    """Bildpunkt (cx_src,cy_src) landet bei (cx_dst,cy_dst), skaliert/rotiert."""
    a = np.deg2rad(rot_deg); c, s = np.cos(a) * scale, np.sin(a) * scale
    M = np.float32([[c, -s, cx_dst - (c * cx_src - s * cy_src)], [s, c, cy_dst - (s * cx_src + c * cy_src)]])
    bv = (border,) * img.shape[2] if img.ndim == 3 else border
    return cv2.warpAffine(img, M, size, flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=bv)


def grain(shape, seed, amt=0.012):
    rng = np.random.default_rng(seed)
    n = rng.standard_normal(shape[:2]).astype(np.float32)
    n = cv2.GaussianBlur(n, (0, 0), 0.7)
    return n[..., None] * amt


def vignette(strength=0.35, size=(IW, IH), cx=0.5, cy=0.5, rx=0.75, ry=0.75):
    yy, xx = np.mgrid[0:size[1], 0:size[0]].astype(np.float32)
    d = np.sqrt(((xx / size[0] - cx) / rx) ** 2 + ((yy / size[1] - cy) / ry) ** 2)
    return (1 - strength * np.clip(d, 0, 1.4) ** 2)[..., None]
