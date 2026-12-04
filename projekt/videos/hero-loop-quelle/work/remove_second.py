import numpy as np, cv2
from PIL import Image
im = np.asarray(Image.open('in2/classico-titanio-hellblau.png').convert('RGB')).copy()
H, W = im.shape[:2]
f = im.astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
P = (215.0, 345.0); k = 0.037
d = np.abs(yy - (P[1] + (xx - P[0]) * k))
r_ = np.sqrt((xx - P[0]) ** 2 + (yy - P[1]) ** 2)
band = (d < 6.5) & (xx > 168) & (xx < 356)
blueness = f[..., 2] - f[..., 0]
hand = band & ((blueness < 38) | (f.mean(2) < 165)) & (r_ >= 9)
idx = (xx > 320) & (xx < 349)
hand = np.where(idx, d < 3.6, hand)
ang = np.degrees(np.arctan2(yy - P[1], xx - P[0]))
def near(a0, w=20):
    dd = np.abs(((ang - a0) + 180) % 360 - 180); return dd < w
others = near(136) | near(-44) | near(-128) | near(52)
hand = np.where(r_ < 42, (d < 3.4) & (r_ >= 10) & ~others, hand)   # nahe der Achse: Zeiger samt Schatten, andere Zeiger ausgespart
m = cv2.dilate(hand.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
def rot(ang, sc, dy):
    M = cv2.getRotationMatrix2D(P, float(ang), sc); M[1, 2] += dy
    return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
rotR = rot(-28.0, 1.03, 2); rotL = rot(25.0, 0.985, 2)
tel = cv2.inpaint(im, (m > 0).astype(np.uint8) * 255, 3, cv2.INPAINT_TELEA).astype(np.float32)
w_tel = np.clip((30 - r_) / 6, 0, 1)[..., None]
fill = np.where((xx > P[0])[..., None], rotR, rotL)
fill = fill * (1 - w_tel) + tel * w_tel
feather = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8)), (0, 0), 1.2).clip(0, 1)
out = (f * (1 - feather[..., None]) + fill * feather[..., None]).clip(0, 255).astype(np.uint8)
Image.fromarray(out).save('work/classico-ohne-sekunde.png')
