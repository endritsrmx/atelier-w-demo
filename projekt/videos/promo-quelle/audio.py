"""Musik und Sounddesign (48 kHz, Stereo, 30 s) – vollständig synthetisch."""
import numpy as np
from scipy import signal
import wave

SR = 48000
DUR = 30.0
N = int(SR * DUR)
rng = np.random.default_rng(3)


def note_hz(n):
    names = {'C': -9, 'C#': -8, 'Db': -8, 'D': -7, 'D#': -6, 'Eb': -6, 'E': -5, 'F': -4, 'F#': -3, 'Gb': -3, 'G': -2, 'G#': -1, 'Ab': -1, 'A': 0, 'A#': 1, 'Bb': 1, 'B': 2}
    p, o = n[:-1], int(n[-1])
    return 440.0 * 2 ** ((names[p] + (o - 4) * 12) / 12)


def buf(): return np.zeros((N, 2), np.float64)


def add(dst, x, t0, gain=1.0, pan=0.0):
    i0 = int(t0 * SR)
    if x.ndim == 1: x = np.stack([x * np.sqrt(0.5 * (1 - pan)), x * np.sqrt(0.5 * (1 + pan))], 1)
    i1 = min(N, i0 + len(x))
    if i1 > i0: dst[i0:i1] += x[:i1 - i0] * gain


def env_adsr(n, a, d, s, r_start, r):
    t = np.arange(n) / SR
    e = np.where(t < a, t / a, s + (1 - s) * np.exp(-(t - a) / max(d, 1e-3)))
    rel = np.clip(1 - (t - r_start) / r, 0, 1)
    return e * np.where(t > r_start, rel, 1)


# ── Streicher-Fläche ──
def pad_note(f, dur, amp=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for k, det in enumerate([-0.07, 0.0, 0.065]):
        ff = f * 2 ** (det / 12)
        vib = 1 + 0.0025 * np.sin(2 * np.pi * (4.6 + k * 0.3) * t + k)
        ph = 2 * np.pi * np.cumsum(ff * vib) / SR
        s = np.zeros(n)
        for h in range(1, 14):
            if ff * h > 7000: break
            s += np.sin(h * ph + rng.uniform(0, 6.28)) / h * (0.92 ** h)
        pan = (-0.5, 0.0, 0.5)[k]
        out[:, 0] += s * np.sqrt(0.5 * (1 - pan)); out[:, 1] += s * np.sqrt(0.5 * (1 + pan))
    e = env_adsr(n, 1.6, 1.0, 0.85, dur - 1.8, 1.8)
    b, a = signal.butter(2, 1500 / (SR / 2))
    out = signal.lfilter(b, a, out, axis=0)
    return out * e[:, None] * amp


# ── weiches Klavier (additiv, leicht inharmonisch, Filzanschlag) ──
def piano(f, dur=4.0, vel=0.6):
    n = int(dur * SR); t = np.arange(n) / SR
    B = 0.00035
    s = np.zeros(n)
    for h in range(1, 16):
        fh = f * h * np.sqrt(1 + B * h * h)
        if fh > 9000: break
        amp = (1 / h ** 1.25) * (0.55 + 0.45 * vel) ** (h * 0.3)
        dec = 0.9 + 0.55 * h * (f / 440) ** 0.5
        s += amp * np.sin(2 * np.pi * fh * t + rng.uniform(0, 6.28)) * np.exp(-t * dec)
    s *= np.minimum(1, t / 0.004)
    ham = rng.standard_normal(n) * np.exp(-t * 300) * 0.05
    b, a = signal.butter(2, [300 / (SR / 2), 3000 / (SR / 2)], 'band')
    s += signal.lfilter(b, a, ham)
    b, a = signal.butter(2, (1800 + 2500 * vel) / (SR / 2))
    s = signal.lfilter(b, a, s)
    return s * vel


def pulse(f0=58, dur=0.6):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f0 + 30 * np.exp(-t * 30)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.exp(-t * 7.5) * np.minimum(1, t / 0.006)
    return s


# ── Geräusche ──
def bandnoise(n, lo, hi, order=2):
    b, a = signal.butter(order, [lo / (SR / 2), hi / (SR / 2)], 'band')
    return signal.lfilter(b, a, rng.standard_normal(n))


def click(sharp=1.0, ping=6800):
    n = int(0.12 * SR); t = np.arange(n) / SR
    s = bandnoise(n, 2500, 14000) * np.exp(-t * 900) * 0.9
    s += np.sin(2 * np.pi * ping * t) * np.exp(-t * 70) * 0.18 * sharp
    s += np.sin(2 * np.pi * ping * 1.47 * t) * np.exp(-t * 110) * 0.08 * sharp
    return s


def tick(v=1.0):
    n = int(0.05 * SR); t = np.arange(n) / SR
    s = bandnoise(n, 1800, 9000) * np.exp(-t * 1400)
    s += np.sin(2 * np.pi * 4200 * t) * np.exp(-t * 260) * 0.25
    return s * v


def metal_on_stone():
    n = int(1.4 * SR); t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * 120 * t) * np.exp(-t * 28) * 0.8 + bandnoise(n, 80, 900) * np.exp(-t * 60) * 0.6
    modes = [(2210, 6), (3480, 8), (5020, 11), (6710, 15), (8930, 20)]
    ring = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * d) * (0.35 / (i + 1) ** 0.6) for i, (f, d) in enumerate(modes))
    tap = bandnoise(n, 1500, 12000) * np.exp(-t * 500) * 0.7
    return (thud + ring * 0.55 + tap) * np.minimum(1, t / 0.0008)


def engrave(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = bandnoise(n, 2200, 7500, 3)
    # Mikro-Striche: unregelmässige Amplitude ~ 18–30 Hz
    m = np.zeros(n); i = 0
    while i < n:
        L = int(SR * rng.uniform(0.025, 0.06)); g = rng.uniform(0.4, 1.0)
        seg = np.sin(np.linspace(0, np.pi, min(L, n - i))) ** 0.7 * g
        m[i:i + len(seg)] = seg; i += L + int(SR * rng.uniform(0.0, 0.012))
    res = np.sin(2 * np.pi * 3300 * t + 2 * np.sin(2 * np.pi * 7 * t)) * 0.12
    e = np.minimum(1, t / 0.05) * np.minimum(1, (dur - t) / 0.08)
    return (s * 0.8 + res) * m * e


def shimmer(dur, f0=2637.0):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for k, r in enumerate([1, 1.5, 2.0, 2.52, 3.0]):
        s += np.sin(2 * np.pi * f0 * r * t + k) * np.exp(-t * (1.6 + k * 0.6)) / (k + 1)
    sw = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    return s * sw * np.minimum(1, t / 0.02)


def air_swell(dur, lo=200, hi=2500):
    n = int(dur * SR); t = np.arange(n) / SR
    s = bandnoise(n, lo, hi)
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    return s * e


def reverb_ir(rt=2.6, pre=0.02):
    n = int(rt * 1.2 * SR); t = np.arange(n) / SR
    ir = np.zeros((n, 2))
    for c in range(2):
        nz = rng.standard_normal(n) * np.exp(-6.9 * t / rt)
        b, a = signal.butter(1, 5200 / (SR / 2)); nz = signal.lfilter(b, a, nz)
        ir[:, c] = nz
    ir[:int(pre * SR)] = 0
    for (d, g) in [(0.011, 0.5), (0.019, 0.35), (0.027, 0.3), (0.041, 0.22)]:
        ir[int((pre + d) * SR), 0] += g; ir[int((pre + d * 1.13) * SR), 1] += g
    return ir / np.sqrt((ir ** 2).sum(0)).max()


def main(path):
    music = buf(); fx = buf()
    # Harmonik
    chords = [
        (0.0, 7.4, ['D3', 'A3', 'E4', 'F4', 'C5']),          # Dm9
        (7.0, 7.4, ['Bb2', 'F3', 'D4', 'A4', 'C5']),         # Bbmaj9
        (14.0, 7.4, ['G2', 'D3', 'Bb3', 'F4', 'A4']),        # Gm9
        (21.0, 4.4, ['A2', 'E3', 'D4', 'G4', 'A4']),         # A7sus4
        (25.0, 5.0, ['D3', 'A3', 'F#4', 'A4', 'E5']),        # D(add9) – Aufhellung zum Schluss
    ]
    for (t0, d, notes) in chords:
        for i, n_ in enumerate(notes):
            add(music, pad_note(note_hz(n_), d, 0.028 if i else 0.03), t0)
    # Klavier: wenige Töne, auf den Schnitten
    pn = [(0.25, 'D4', .32), (1.2, 'A4', .30), (2.2, 'E5', .28), (3.15, 'F5', .30), (4.1, 'D5', .26), (5.6, 'A4', .22),
          (7.0, 'F4', .42), (7.0, 'D5', .34), (9.0, 'C5', .26), (11.0, 'A4', .36), (12.0, 'D5', .24), (14.0, 'Bb4', .34), (16.0, 'F5', .26),
          (18.0, 'D5', .34), (19.0, 'F5', .32), (20.0, 'A5', .32), (21.0, 'E5', .32), (22.5, 'D5', .24), (23.5, 'A4', .22),
          (25.0, 'D4', .40), (25.0, 'A4', .32), (27.0, 'F#5', .32), (27.0, 'D5', .28), (28.5, 'A5', .30), (28.5, 'D5', .30), (28.5, 'D3', .40)]
    for (t0, n_, v) in pn:
        add(music, piano(note_hz(n_), 4.5, v), t0, 0.55, pan=(note_hz(n_) - 440) / 1200)
    # tiefer Puls ab 7 s, im Takt (60 BPM), sanft
    for b in np.arange(7.0, 25.0, 1.0):
        add(music, pulse(), b, 0.12 if b % 2 == 1 else 0.085)
    for b in [25.0, 27.0, 28.5]:
        add(music, pulse(52, 1.2), b, 0.30)
    # ── Sounddesign ──
    add(fx, air_swell(4.2, 150, 1800), 0.0, 0.035)
    add(fx, shimmer(2.0, 2349.3), 0.9, 0.04, pan=0.4)
    add(fx, metal_on_stone(), 7.0, 0.30, pan=-0.1)
    add(fx, air_swell(0.6, 2000, 9000), 6.75, 0.02)
    # Pinzette: zwei Klicks beim Scharfstellen, danach leises Ticken
    add(fx, click(1.0, 7200), 11.62, 0.55, pan=0.25); add(fx, click(0.6, 6400), 11.74, 0.40, pan=0.2)
    for k, tt in enumerate(np.arange(11.95, 13.95, 1 / 6)):
        add(fx, tick(0.9 if k % 2 == 0 else 0.6), tt, 0.30, pan=0.1)
    # Gravur
    add(fx, engrave(1.48), 14.38, 0.34, pan=-0.2)
    add(fx, engrave(1.08), 16.03, 0.30, pan=0.15)
    add(fx, air_swell(1.6, 600, 5000), 14.0, 0.02)
    # Anlässe: Kronen-Klick auf jedem Schnitt
    for tt in [18.0, 19.0, 20.0]:
        add(fx, click(0.8, 5600), tt, 0.40)
    # Tourbillon-Ticken
    for k, tt in enumerate(np.arange(21.1, 24.95, 1 / 6)):
        add(fx, tick(0.8 if k % 2 == 0 else 0.55), tt, 0.26, pan=-0.1)
    add(fx, air_swell(4.0, 3000, 9000), 21.0, 0.012)
    # Endkarten
    add(fx, metal_on_stone() * 0.5, 25.0, 0.16)
    add(fx, shimmer(1.1, 2793.8), 27.25, 0.08, pan=0.2)
    add(fx, click(0.5, 6000), 28.5, 0.16)

    ir = reverb_ir(2.8)
    wet_m = signal.fftconvolve(music, ir, axes=0)[:N]
    wet_f = signal.fftconvolve(fx, reverb_ir(1.2, 0.01), axes=0)[:N]
    mix = music * 0.75 + wet_m * 0.55 + fx * 0.9 + wet_f * 0.18
    # sanfter Hochpass, Ende ausblenden
    b, a = signal.butter(2, 28 / (SR / 2), 'high'); mix = signal.lfilter(b, a, mix, axis=0)
    t = np.arange(N) / SR
    mix *= np.minimum(1, t / 0.15)[:, None] * np.clip((DUR - t) / 0.9, 0, 1)[:, None] ** 1.5
    mix /= np.abs(mix).max() / 0.89
    pcm = (mix * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


if __name__ == '__main__':
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else 'out/sound.wav')
    print('ok')
