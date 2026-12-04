import sys, os, time
import numpy as np
from common import frame, Encoder, FPS
import epic as scenes
os.makedirs('out/escenes', exist_ok=True)
idx = [int(x) for x in sys.argv[1].split(',')]
sc = scenes.all_scenes()
for i in idx:
    s = sc[i]; n = int(round((s.t1 - s.t0) * FPS)); t = time.time()
    enc = Encoder(f'out/escenes/{i:02d}.mp4')
    for k in range(n):
        enc.write(frame(s.render(s.t0 + k / FPS)))
    enc.close(); print(i, type(s).__name__, n, 'frames', round(time.time() - t, 1), 's', flush=True)
