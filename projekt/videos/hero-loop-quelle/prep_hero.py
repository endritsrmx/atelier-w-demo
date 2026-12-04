"""Freisteller (x4) für den Hero-Loop: Classico, W-Sport Stahl, W-Sport Rosé, blauer Rotor."""
import sys, os
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'promo-quelle'))
from cutout import matte

os.makedirs('assets', exist_ok=True)


def defringe(img, a, sigma=12):
    """Hintergrundfarbe lokal schätzen und aus halbtransparenten Kanten herausrechnen."""
    w = (1 - a)[..., None]
    B = cv2.GaussianBlur(img * w, (0, 0), sigma) / np.maximum(cv2.GaussianBlur(w, (0, 0), sigma), 1e-3)[..., None] if w.ndim == 3 else None
    B = cv2.GaussianBlur(img * w, (0, 0), sigma) / np.maximum(cv2.GaussianBlur(w[..., 0], (0, 0), sigma), 1e-3)[..., None]
    al = a[..., None]
    fg = np.where(al > 0.97, img, (img - (1 - al) * B) / np.maximum(al, 0.08))
    return fg.clip(0, 1)


def make(src1x, up4, out, tweak=None, crop=None):
    rgb1 = np.asarray(Image.open(src1x).convert('RGB'))
    a1 = matte(rgb1)
    a1 = np.clip((a1 - 0.05) / 0.9, 0, 1)
    if tweak: a1 = tweak(a1, rgb1)
    up = np.asarray(Image.open(up4).convert('RGB')).astype(np.float32) / 255
    a4 = cv2.resize(a1, (up.shape[1], up.shape[0]), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    # Kante etwas straffen (x4-Hochskalierung macht sie weich)
    a4 = np.clip((a4 - 0.5) * 1.35 + 0.5, 0, 1)
    fg = defringe(up, a4)
    rgba = np.dstack([fg, a4])
    if crop: rgba = rgba[crop[1]:crop[3], crop[0]:crop[2]]
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), 'RGBA').save(out)
    sm = cv2.resize(rgba, (rgba.shape[1] // 4, rgba.shape[0] // 4), interpolation=cv2.INTER_AREA)
    bg = np.zeros_like(sm[..., :3]); bg[:] = (0.06, 0.1, 0.16)
    Image.fromarray(((sm[..., :3] * sm[..., 3:] + bg * (1 - sm[..., 3:])) * 255).astype(np.uint8)).save(out.replace('.png', '-check.jpg'))
    print(out, rgba.shape)


def blue_rotor(a1, rgb1):
    """nur den blauen Rotor behalten (Komponente mit blauer Farbe um das Lager)."""
    f = rgb1.astype(np.float32)
    blue = (f[..., 2] > f[..., 0] + 25) & (a1 > 0.4)
    m = (a1 > 0.4).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    best = max(range(1, n), key=lambda i: (blue & (lab == i)).sum())
    keep = cv2.dilate((lab == best).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
    return a1 * keep


def with_strap(a1, rgb1):
    """oberes hellblaues Armband ergänzen (IS-Net lässt es weg)."""
    f = rgb1.astype(np.float32)
    mx, mn = f.max(2), f.min(2); sat = (mx - mn) / np.maximum(mx, 1)
    strap = (f[..., 2] > f[..., 0] + 22) & (sat > 0.13) & (mx > 140)
    strap = cv2.morphologyEx(strap.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    strap = cv2.morphologyEx(strap, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(strap, 8)
    core = cv2.dilate((a1 > 0.5).astype(np.uint8), np.ones((15, 15), np.uint8))
    keep = np.zeros_like(strap)
    for i in range(1, n):
        if st[i, 4] > 800 and (core[lab == i] > 0).any(): keep[lab == i] = 1
    sm = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 1.0)
    return np.maximum(a1, sm)


if __name__ == '__main__':
    which = sys.argv[1:]
    if 'classico' in which:
        make('work/classico-ohne-sekunde.png', 'up/classico-x4.png', 'assets/classico.png', tweak=with_strap)
    if 'stahl' in which:
        make('in2/w-sport-stahl.png', 'up/wsport-stahl-x4.png', 'assets/wsport-stahl.png')
    if 'rose' in which:
        make('in2/w-sport-rosegold.png', 'up/wsport-rose-x4.png', 'assets/wsport-rose.png')
    if 'rotor' in which:
        make('in2/rotoren-farben.png', 'up/rotoren-x4.png', 'assets/rotor-blau.png', tweak=blue_rotor, crop=(4 * 160, 4 * 180, 4 * 300, 4 * 345))
