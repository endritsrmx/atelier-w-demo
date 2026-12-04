"""Freisteller mit IS-Net (rembg-Modell isnet-general-use) → RGBA-PNG."""
import os, sys, glob
import numpy as np, cv2
import onnxruntime as ort
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sess = ort.InferenceSession(os.path.join(HERE, 'models/isnet.onnx'), providers=['CPUExecutionProvider'])


def matte(rgb):
    h, w = rgb.shape[:2]
    x = cv2.resize(rgb, (1024, 1024), interpolation=cv2.INTER_LANCZOS4).astype(np.float32) / 255.0
    x = (x - np.array([0.485, 0.456, 0.406], np.float32)) / np.array([1.0, 1.0, 1.0], np.float32)
    p = sess.run(None, {sess.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
    p = (p - p.min()) / (p.max() - p.min() + 1e-8)
    return cv2.resize(p, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def defringe(rgb, a):
    """Weissen Hintergrund aus halbtransparenten Kanten herausrechnen (Hintergrund = Weiss)."""
    f = rgb.astype(np.float32) / 255.0
    al = a[..., None]
    fg = (f - (1 - al) * 1.0) / np.maximum(al, 0.05)
    fg = np.where(al > 0.98, f, fg)
    return (fg.clip(0, 1) * 255 + 0.5).astype(np.uint8)


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(src, '*.jpg'))):
        rgb = np.asarray(Image.open(f).convert('RGB'))
        a = matte(rgb)
        a = np.clip((a - 0.04) / 0.92, 0, 1)
        out = np.dstack([defringe(rgb, a), (a * 255 + 0.5).astype(np.uint8)])
        n = os.path.splitext(os.path.basename(f))[0]
        Image.fromarray(out, 'RGBA').save(os.path.join(dst, n + '.png'))
        print(n)
