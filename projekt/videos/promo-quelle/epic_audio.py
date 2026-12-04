"""Epischer Score: d-Moll, 120 BPM – Braams, Taikos, Streicher-Ostinato, Riser in die Stille, grosser Logo-Schlag."""
import numpy as np
from scipy import signal
from scipy.ndimage import maximum_filter1d
import wave
from audio import SR, N, DUR, note_hz, buf, add, pad_note, piano, pulse, bandnoise, click, tick, metal_on_stone, engrave, shimmer, reverb_ir

rng = np.random.default_rng(17)
BEAT = 0.5


def saw_stack(freqs, dur, nh=24):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for f in freqs:
        for d in (-0.08, 0.08):
            ff = f * 2 ** (d / 12); ph = rng.uniform(0, 6.28)
            for h in range(1, nh + 1):
                if ff * h > 12000: break
                s += np.sin(2 * np.pi * ff * h * t + ph * h) / h
    return s / len(freqs)


def braam(notes, dur=2.4, bright=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    raw = saw_stack([note_hz(x) for x in notes], dur)
    b1, a1 = signal.butter(2, 380 / (SR / 2)); dark = signal.lfilter(b1, a1, raw)
    b2, a2 = signal.butter(2, 2800 * bright / (SR / 2)); br = signal.lfilter(b2, a2, raw)
    op = np.minimum(1, t / 0.05) * (0.25 + 0.75 * np.exp(-t / 0.35))
    s = dark + (br - dark) * op
    s = np.tanh(s * 1.8) / 1.8
    env = np.minimum(1, t / 0.015) * (0.45 + 0.55 * np.exp(-t / 0.5)) * np.clip((dur - t) / (dur * 0.6), 0, 1)
    return s * env


def sub_drop(f0=66, f1=31, dur=1.8):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.35)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.75) * np.minimum(1, t / 0.004)


def taiko(v=1.0, f0=96, f1=58, body=0.26):
    n = int(0.9 * SR); t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.035)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / body)
    b, a = signal.butter(2, 700 / (SR / 2)); s += signal.lfilter(b, a, rng.standard_normal(n)) * np.exp(-t / 0.09) * 0.9
    s += bandnoise(n, 900, 5000) * np.exp(-t / 0.008) * 0.5
    return np.tanh(s * 1.3 * v) / 1.3


def crash(dur=2.2):
    n = int(dur * SR); t = np.arange(n) / SR
    s = bandnoise(n, 3500, 15000) * np.exp(-t / 0.7) * np.minimum(1, t / 0.002)
    s += bandnoise(n, 6000, 12000) * np.exp(-t / 0.25) * 0.6
    return s


def boom(dur=1.2):
    n = int(dur * SR); t = np.arange(n) / SR
    b, a = signal.butter(3, 180 / (SR / 2))
    return signal.lfilter(b, a, rng.standard_normal(n)) * np.exp(-t / 0.25) * 4


def string_stac(f, dur=0.22, bright=2200):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for d in (-0.06, 0.05):
        ff = f * 2 ** (d / 12)
        for h in range(1, 18):
            if ff * h > 9000: break
            s += np.sin(2 * np.pi * ff * h * t + h) / h
    b, a = signal.butter(2, bright / (SR / 2)); s = signal.lfilter(b, a, s)
    return s * np.minimum(1, t / 0.006) * np.exp(-t / 0.085)


def tv_filter_noise(dur, f_from, f_to, q=1.2, curve=2.0):
    """Rauschen durch ein mitlaufendes Bandpass (Riser/Whoosh)."""
    n = int(dur * SR); x = rng.standard_normal(n); y = np.zeros(n); blk = 512
    zi = None
    for i in range(0, n, blk):
        p = (i / n) ** curve
        fc = f_from * (f_to / f_from) ** p
        lo, hi = fc / (1 + 1 / q), min(fc * (1 + 1 / q), SR / 2 * 0.95)
        b, a = signal.butter(2, [lo / (SR / 2), hi / (SR / 2)], 'band')
        if zi is None: zi = signal.lfilter_zi(b, a) * 0
        y[i:i + blk], zi = signal.lfilter(b, a, x[i:i + blk], zi=zi)
    return y


def riser(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    nz = tv_filter_noise(dur, 250, 9000, 1.0, 1.6)
    f = 110 * 2 ** (3.0 * (t / dur) ** 1.4)
    tone = sum(np.sin(2 * np.pi * np.cumsum(f * k * (1 + 0.004 * np.sin(2 * np.pi * 6 * t))) / SR) / k for k in (1, 2, 3))
    env = (t / dur) ** 2.2
    return (nz * 0.8 + tone * 0.25) * env


def whoosh(dur=0.42, up=True):
    n = int(dur * SR); t = np.arange(n) / SR
    nz = tv_filter_noise(dur, 400 if up else 4000, 4000 if up else 400, 1.4, 1.0)
    return nz * np.sin(np.pi * t / dur) ** 2


def reverse_swell(dur=0.7):
    n = int(dur * SR); t = np.arange(n) / SR
    s = bandnoise(n, 300, 9000) * np.exp(-t / 0.18)
    return s[::-1] * 0.9


def drone(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = saw_stack([f], dur, 10)
    b, a = signal.butter(2, 160 / (SR / 2)); s = signal.lfilter(b, a, s)
    s += np.sin(2 * np.pi * f / 2 * t) * 0.6
    return s * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.8


def limiter(x, thr=0.5, release=0.08, look=0.004):
    L = int(look * SR)
    pk = maximum_filter1d(np.abs(x).max(1), size=2 * L + 1)
    g = np.minimum(1, thr / np.maximum(pk, 1e-9))
    # Release glätten (nur Erholung verzögern)
    a = np.exp(-1 / (release * SR)); out = np.empty_like(g); cur = 1.0
    for i in range(len(g)):
        cur = g[i] if g[i] < cur else a * cur + (1 - a) * g[i]
        out[i] = cur
    return x * out[:, None]


def main(path):
    music = buf(); drums = buf(); fx = buf()
    CH = {'Dm': ['D3', 'F3', 'A3', 'D4'], 'Bb': ['Bb2', 'F3', 'Bb3', 'D4'], 'Gm': ['G2', 'D3', 'G3', 'Bb3'], 'A': ['A2', 'E3', 'A3', 'C#4'], 'D': ['D3', 'F#3', 'A3', 'D4']}
    # ── Kaltstart 0–3 ──
    add(music, drone(note_hz('D2'), 3.4) * np.linspace(0.25, 1, int(3.4 * SR)) ** 1.5, 0.0, 0.11)
    add(fx, bandnoise(int(3.0 * SR), 30, 140) * np.linspace(0, 1, int(3.0 * SR)) ** 2.5, 0.0, 0.10)
    add(music, piano(note_hz('D5'), 3.0, 0.32), 0.3, 0.5, pan=0.2)
    add(music, piano(note_hz('A4'), 3.0, 0.28), 1.3, 0.5, pan=-0.1)
    add(drums, pulse(50, 0.8), 1.0, 0.45); add(drums, pulse(50, 0.8), 2.0, 0.55)
    add(fx, reverse_swell(0.75), 2.25, 0.35)
    # ── Schlag 3.0 ──
    def hit(t, chord, big=1.0, crash_g=0.18):
        add(music, braam(chord, 2.6 if big > 0.8 else 1.6), t, 0.26 * big)
        add(drums, sub_drop(), t, 0.75 * big); add(drums, boom(), t, 0.22 * big)
        add(drums, taiko(1.2), t, 0.8 * big)
        add(fx, crash(), t, crash_g * big)
    hit(3.0, ['D2', 'A2', 'D3', 'F3', 'A3'], 1.15)
    for (t0, d, ch) in [(3.0, 2.6, 'Dm')]:
        for n_ in CH[ch]: add(music, pad_note(note_hz(n_), d, 0.03), t0)
    add(music, piano(note_hz('F5'), 2.0, 0.3), 4.0, 0.4)
    add(drums, taiko(0.7), 4.0, 0.35)
    add(fx, reverse_swell(0.45), 5.05, 0.25)
    # ── Karte 5.5–7 ──
    hit(5.5, ['D2', 'A2', 'D3', 'F3'], 0.6, 0.1)
    for k, t0 in enumerate(np.arange(5.5, 7.0, 0.25)):
        add(music, string_stac(note_hz('D2' if k % 2 == 0 else 'D3'), bright=1400), t0, 0.16 + 0.03 * k)
    add(fx, riser(1.5), 5.5, 0.12)
    # ── Ostinato 7–23.75 ──
    prog = [(7.0, 'Bb'), (9.0, 'Gm'), (11.0, 'Dm'), (13.0, 'Bb'), (14.0, 'Dm'), (15.0, 'Bb'), (16.0, 'Gm'), (17.0, 'Gm'), (19.0, 'A'), (20.0, 'Bb'), (21.0, 'Gm'), (22.0, 'A')]
    pat = [0, 0, 2, 0, 1, 0, 2, 3]
    for i, (t0, ch) in enumerate(prog):
        t1 = prog[i + 1][0] if i + 1 < len(prog) else 23.75
        notes = CH[ch]
        for k, tt in enumerate(np.arange(t0, t1 - 1e-6, 0.25)):
            f = note_hz(notes[pat[k % 8]])
            g = 0.13 if 11.0 <= tt < 14.0 else 0.20
            g *= 1 + 0.6 * max(0, (tt - 17) / 6.75) if tt >= 17 else 1
            add(music, string_stac(f, bright=2400), tt, g, pan=-0.3)
            if tt >= 17.0: add(music, string_stac(f * 2, bright=3200), tt, g * 0.5, pan=0.3)
        for n_ in notes: add(music, pad_note(note_hz(n_), t1 - t0 + 0.6, 0.026), t0)
        add(music, pad_note(note_hz(notes[0]) / 2, t1 - t0 + 0.6, 0.05), t0)
    # Trommeln
    for tt in np.arange(7.0, 11.0, 0.5):
        add(drums, taiko(1.0 if (tt * 2) % 2 == 0 else 0.8), tt, 0.40)
        if (tt * 2) % 4 == 3: add(drums, taiko(0.6, 150, 95, 0.12), tt + 0.25, 0.3)
    for tt in np.arange(11.0, 14.0, 1.0): add(drums, taiko(0.7), tt, 0.35)
    for tt in np.arange(14.0, 17.0, 0.5): add(drums, taiko(0.9), tt, 0.5 if tt % 1 == 0 else 0.32)
    for tt in np.arange(17.0, 19.0, 0.5): add(drums, taiko(0.9), tt, 0.4 + 0.05 * (tt - 17))
    for tt in np.arange(19.0, 22.0, 0.25): add(drums, taiko(0.8, 120, 70, 0.18), tt, 0.32 + 0.06 * (tt - 19))
    for tt in np.arange(22.0, 23.75, 0.125): add(drums, taiko(0.7, 150, 90, 0.10), tt, 0.25 + 0.2 * (tt - 22))
    # Schläge im Mittelteil
    hit(7.0, ['Bb1', 'F2', 'Bb2', 'D3'], 0.38, 0.10)
    hit(9.0, ['G1', 'D2', 'G2', 'Bb2'], 0.35, 0.06)
    hit(11.0, ['D2', 'A2', 'D3', 'F3'], 0.30, 0.07)
    hit(14.0, ['D2', 'A2', 'D3', 'F3'], 0.30, 0.07)
    hit(17.0, ['G1', 'D2', 'G2', 'Bb2'], 0.30, 0.07)
    hit(20.0, ['Bb1', 'F2', 'Bb2', 'D3'], 0.36, 0.09)
    hit(22.0, ['A1', 'E2', 'A2', 'C#3'], 0.36, 0.09)
    # Whooshes auf den Reissschwenks
    for tt in [7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 15.0, 16.0]:
        add(fx, whoosh(0.34, up=(tt * 2) % 2 == 0), tt - 0.17, 0.10, pan=0.4 if (tt * 2) % 2 else -0.4)
    # Gravur + Glanz
    add(fx, engrave(0.85), 11.2, 0.42, pan=-0.2); add(fx, engrave(0.6), 12.2, 0.38, pan=0.2)
    add(fx, shimmer(1.0, 3136.0), 13.0, 0.10)
    add(fx, click(1.0, 7200), 11.0, 0.3)
    # Tourbillon
    for k, tt in enumerate(np.arange(17.05, 19.95, 1 / 6)):
        add(fx, tick(0.8 if k % 2 == 0 else 0.55), tt, 0.20)
    # Kollektion: sechs Treffer
    for k in range(6):
        add(fx, metal_on_stone() * 0.6, 20.0 + 0.25 * k, 0.22, pan=-0.3 if k % 2 == 0 else 0.3)
    # Riser in die Stille
    add(fx, riser(6.75), 17.0, 0.30)
    add(fx, reverse_swell(0.5), 23.25, 0.3)
    # ── Stille 23.75–24.0, dann der grosse Schlag ──
    gate = np.ones(N); i0, i1 = int(23.74 * SR), int(24.0 * SR)
    gate[i0 - int(0.03 * SR):i0] = np.linspace(1, 0, int(0.03 * SR)); gate[i0:i1] = 0
    for b_ in (music, drums, fx): b_ *= gate[:, None]
    hit(24.0, ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4'], 1.3, 0.3)
    add(drums, taiko(1.3, 80, 45, 0.5), 24.0, 0.9)
    for n_ in CH['D']: add(music, pad_note(note_hz(n_), 6.0, 0.035), 24.0)
    add(music, pad_note(note_hz('A5'), 5.5, 0.02), 24.2)
    add(fx, shimmer(1.2, 2793.8), 24.35, 0.16, pan=0.2)
    # ── Schluss ──
    add(music, piano(note_hz('D2'), 3.0, 0.5), 27.0, 0.6)
    for n_, d in [('D4', 0), ('F#4', 0.02), ('A4', 0.04), ('D5', 0.5), ('A5', 1.0)]:
        add(music, piano(note_hz(n_), 3.0, 0.32), 27.0 + d, 0.45)
    add(drums, pulse(46, 1.4), 27.0, 0.5)

    mix_dry = music * 0.8 + drums * 0.9 + fx * 0.85
    wet = signal.fftconvolve(music * 0.7 + drums * 0.35 + fx * 0.3, reverb_ir(3.2), axes=0)[:N]
    mix = mix_dry + wet * 0.38
    b, a = signal.butter(2, 26 / (SR / 2), 'high'); mix = signal.lfilter(b, a, mix, axis=0)
    t = np.arange(N) / SR
    mix *= np.minimum(1, t / 0.05)[:, None] * np.clip((DUR - t) / 1.0, 0, 1)[:, None] ** 1.4
    mix /= np.abs(mix).max()
    mix = limiter(mix, thr=0.42)
    mix /= np.abs(mix).max() / 0.89
    pcm = (mix * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


if __name__ == '__main__':
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else 'out/epic.wav'); print('ok')
