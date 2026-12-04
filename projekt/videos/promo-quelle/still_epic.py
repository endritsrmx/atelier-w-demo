import sys, numpy as np
from PIL import Image, ImageDraw
from common import frame
import epic
sc = epic.all_scenes()
times = [float(x) for x in sys.argv[1:]]
ims = []
for t in times:
    s = [x for x in sc if x.t0 <= t < x.t1][0]
    im = frame(s.render(t)); Image.fromarray(im).save(f'out/e-{t:05.2f}.jpg', quality=92); ims.append((t, im))
k = 6; w, h = 1080 // 4, 1920 // 4
rows = (len(ims) + k - 1) // k
sheet = Image.new('RGB', (k * w, rows * h), 'black')
for i, (t, im) in enumerate(ims):
    p = Image.fromarray(im).resize((w, h), Image.LANCZOS); ImageDraw.Draw(p).text((6, 6), f'{t:.2f}', fill=(255, 255, 0))
    sheet.paste(p, ((i % k) * w, (i // k) * h))
sheet.save('out/esheet.jpg', quality=88)
