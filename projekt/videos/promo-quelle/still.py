import sys, numpy as np
from PIL import Image
from common import frame
import scenes
sc = scenes.all_scenes()
times = [float(x) for x in sys.argv[1:]]
ims = []
for t in times:
    s = [x for x in sc if x.t0 <= t < x.t1][0]
    im = frame(s.render(t)); Image.fromarray(im).save(f'out/still-{t:05.2f}.jpg', quality=92); ims.append(im)
# Kontaktbogen
k = 4; w, h = 1080 // 3, 1920 // 3
rows = (len(ims) + k - 1) // k
sheet = Image.new('RGB', (k * w, rows * h), 'black')
for i, im in enumerate(ims):
    sheet.paste(Image.fromarray(im).resize((w, h), Image.LANCZOS), ((i % k) * w, (i // k) * h))
sheet.save('out/sheet.jpg', quality=90)
