"""Vorbereitung: Oberflächen-Texturen, Freisteller der Matterhorn-Uhr ohne Ständer, Bildausschnitte."""
import os, json
import numpy as np, cv2
from PIL import Image
from common import *

os.makedirs('assets', exist_ok=True)
rng = np.random.default_rng(11)
P = 'photos_in/uhren-fotos/'
NAMES = ['1-monogramm-es', '2-matterhorn-tourbillon', '3-eishockey-blau', '4-eishockey-rot', '5-eishockey-gelb-chrono', '6-schweizerkreuz']


def fbm(h, w, octaves, base_sigma, seed):
    r = np.random.default_rng(seed); acc = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        s = base_sigma / (2 ** o)
        n = r.standard_normal((h, w)).astype(np.float32)
        n = cv2.GaussianBlur(n, (0, 0), max(s, 0.6)); n /= n.std() + 1e-6
        acc += n * amp; tot += amp; amp *= 0.55
    return acc / tot


def stone(h, w):
    """heller Kalkstein: warmes Off-White, weiche Wolken, feine Poren, zarte Adern."""
    c = np.array([0.955, 0.945, 0.920], np.float32)
    cl = fbm(h, w, 5, 90, 1) * 0.022
    pores = np.random.default_rng(2).random((h, w)).astype(np.float32)
    pores = cv2.GaussianBlur((pores > 0.9965).astype(np.float32), (0, 0), 0.9) * -0.35
    v = fbm(h, w, 4, 60, 3); vein = np.exp(-(np.abs(v) * 9) ** 2) * -0.025
    t = 1 + cl + pores + vein
    return np.clip(c[None, None] * t[..., None], 0, 1)


def linen(h, w):
    """Leinen: feine, unregelmässige Fäden mit Noppen, warmes Off-White."""
    c = np.array([0.962, 0.945, 0.910], np.float32)
    r = np.random.default_rng(4)
    th = cv2.GaussianBlur(r.standard_normal((h, w)).astype(np.float32), (0, 0), sigmaX=9, sigmaY=0.55)
    tv = cv2.GaussianBlur(r.standard_normal((h, w)).astype(np.float32), (0, 0), sigmaX=0.55, sigmaY=9)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    checker = np.sin(xx * 1.9 + 0.7 * th) * np.sin(yy * 1.9 + 0.7 * tv)
    t = 1 + 0.010 * (th + tv) / 2 + 0.006 * checker + fbm(h, w, 3, 140, 5) * 0.012
    return np.clip(c[None, None] * t[..., None], 0, 1)


def ice(h, w):
    """kühles Eis-Weiss mit feinen Kufen-Kratzern."""
    c = np.array([0.935, 0.955, 0.975], np.float32)
    base = 1 + fbm(h, w, 4, 110, 6) * 0.02
    sc = np.zeros((h, w), np.float32); r = np.random.default_rng(7)
    for i in range(140):
        cx, cy = r.uniform(-0.3, 1.3) * w, r.uniform(-0.2, 1.2) * h
        rad = r.uniform(600, 2600); a0 = r.uniform(0, 2 * np.pi); span = r.uniform(0.08, 0.35)
        pts = [(cx + rad * np.cos(a), cy + rad * np.sin(a)) for a in np.linspace(a0, a0 + span, 60)]
        cv2.polylines(sc, [np.int32(np.array(pts) * 4)], False, float(r.uniform(0.3, 1.0)), 1, lineType=cv2.LINE_AA, shift=2)
    sc = cv2.GaussianBlur(sc, (0, 0), 0.5)
    t = base - sc * 0.045
    return np.clip(c[None, None] * t[..., None], 0, 1)


H, W = IH, IW
np.save('assets/tex_stone.npy', stone(H, W).astype(np.float16))
np.save('assets/tex_linen.npy', linen(H, W).astype(np.float16))
np.save('assets/tex_ice.npy', ice(H, W).astype(np.float16))

# Bildausschnitte (Uhr + Ständer + Schatten = alles, was nicht reinweiss ist)
boxes = {}
for n in NAMES:
    a = np.asarray(Image.open(P + n + '.jpg').convert('RGB')).min(2)
    ys, xs = np.where(a < 246)
    boxes[n] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
json.dump(boxes, open('assets/boxes.json', 'w'), indent=1)
print(boxes)

# Matterhorn-Uhr ohne Ständer (Alpha in Originalauflösung, dann auf x4-Ausschnitt)
rgb = np.asarray(Image.open(P + NAMES[1] + '.jpg').convert('RGB')).astype(np.float32)
alpha = np.asarray(Image.open('cut/' + NAMES[1] + '.png'))[..., 3].astype(np.float32) / 255
mx, mn = rgb.max(2), rgb.min(2); sat = (mx - mn) / np.maximum(mx, 1)
yy, xx = np.mgrid[0:1024, 0:1024].astype(np.float32)
protect = (((xx - 480) / 210) ** 2 + ((yy - 380) / 226) ** 2) < 1
for (x0, y0, x1, y1) in [(375, 115, 425, 175), (640, 128, 685, 190), (300, 555, 355, 635), (545, 575, 605, 675), (672, 362, 735, 455), (732, 380, 778, 470)]:
    protect[y0:y1, x0:x1] = True
cand = (mn > 132) & (sat < 0.17) & ~protect & ((xx > 600) | (yy > 640))
cand = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
cand = cv2.dilate(cand, np.ones((3, 3), np.uint8)).astype(np.float32)
cand = cv2.GaussianBlur(cand, (0, 0), 1.2)
a2 = alpha * (1 - cand)
a2[yy > 835] = 0
a2[a2 < 0.1] = 0
m = (a2 > 0.5).astype(np.uint8); n_, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
keep = 1 + np.argmax(st[1:, 4]); a2 *= cv2.dilate((lab == keep).astype(np.uint8), np.ones((5, 5), np.uint8))
Image.fromarray((a2 * 255 + .5).astype(np.uint8)).save('assets/p2-alpha-1x.png')
# auf den x4-Ausschnitt (260,40)-(800,850)
ac = a2[40:850, 260:800]
ac4 = cv2.resize(ac, (ac.shape[1] * 4, ac.shape[0] * 4), interpolation=cv2.INTER_CUBIC).clip(0, 1)
up = np.asarray(Image.open('up/p2-x4.png').convert('RGB')).astype(np.float32) / 255
# weissen Hintergrund aus den Kanten rechnen
al = ac4[..., None]
fg = np.where(al > 0.98, up, ((up - (1 - al)) / np.maximum(al, 0.06)).clip(0, 1))
out = np.dstack([fg, ac4])
Image.fromarray((out * 255 + .5).astype(np.uint8), 'RGBA').save('assets/p2-x4-cut.png')
prev = cv2.resize(out, (out.shape[1] // 4, out.shape[0] // 4), interpolation=cv2.INTER_AREA)
bg = np.zeros_like(prev[..., :3]); bg[:] = (0.05, 0.07, 0.1)
pv = prev[..., :3] * prev[..., 3:] + bg * (1 - prev[..., 3:])
Image.fromarray((pv * 255).astype(np.uint8)).save('out/p2-cut-check.png')
print('ok')
