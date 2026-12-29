"""Synthesises every sound effect for the film into sfx.wav. Times match film.html."""
import wave
from pathlib import Path
import numpy as np

SR, DUR = 48000, 12.8
mix = np.zeros(int(SR * DUR))
rng = np.random.default_rng(7)


def t_(d):
    return np.arange(int(SR * d)) / SR


def noise(d, lo, hi):
    n = int(SR * d)
    f = np.fft.rfft(rng.standard_normal(n))
    hz = np.fft.rfftfreq(n, 1 / SR)
    f[(hz < lo) | (hz > hi)] = 0
    x = np.fft.irfft(f, n)
    return x / (np.abs(x).max() + 1e-9)


def tone(freq, d):
    """Sine whose frequency may be a number or an array over time."""
    f = np.broadcast_to(freq, t_(d).shape)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def env(x, attack=0.005, release=0.05):
    n = len(x)
    a, r = min(n, int(SR * attack)), min(n, int(SR * release))
    e = np.ones(n)
    e[:a] *= np.linspace(0, 1, a)
    e[n - r:] *= np.linspace(1, 0, r)
    return x * e


def add(at, x, gain=1.0):
    i = int(SR * at)
    x = x[:len(mix) - i]
    mix[i:i + len(x)] += x * gain


def decay(x, rate):
    return x * np.exp(-rate * np.arange(len(x)) / SR)


add(0, noise(12.6, 80, 500), 0.012)                                    # room tone
for i in range(4):                                                     # clock
    add(0.02 + i * 0.5, decay(noise(0.05, 2000, 6000), 140), 0.55)
slurp = noise(0.6, 700, 3500) * (0.55 + 0.45 * np.sin(2 * np.pi * 17 * t_(0.6)))
add(0.75, env(slurp, 0.15, 0.15), 0.5)
add(0.08, env(noise(0.4, 90, 420) * np.sin(np.pi * t_(0.4) / 0.4), 0.05, 0.1), 0.35)        # snore
add(0.52, decay(tone(np.linspace(300, 700, len(t_(0.12))), 0.12), 12), 0.35)                  # jerk awake
add(2.02, env(tone(np.linspace(240, 420, len(t_(0.28))), 0.28) * np.abs(np.sin(2 * np.pi * 23 * t_(0.28))), 0.03, 0.05), 0.3)  # creak
for at, g in [(2.25, 0.6), (2.45, 0.9), (2.68, 0.9)]:                # cracks
    add(at, decay(noise(0.12, 1200, 9000), 60), g)
s = t_(0.5)                                                            # record scratch
sweep = 500 + 900 * np.abs(np.sin(2 * np.pi * 4 * s))
add(2.88, env((tone(sweep, 0.5) * 0.5 + noise(0.5, 800, 5000)) * np.abs(np.sin(2 * np.pi * 4 * s)), 0.005, 0.06), 0.4)
add(3.5, env(tone(np.linspace(1500, 450, len(t_(0.9))), 0.9), 0.05, 0.2), 0.14)   # falling whistle
add(4.35, env(noise(1.0, 60, 700) * np.sin(np.pi * t_(1.0)), 0.1, 0.2), 0.55)     # deep whoosh
for at in (4.5, 4.72, 5.05, 5.27):                                     # heartbeat
    add(at, decay(tone(58, 0.25), 18), 0.85)
add(5.16, decay(noise(0.12, 200, 1800), 40), 0.8)                       # catch
for at, f in [(5.95, 900), (6.2, 1100)]:                              # drips
    add(at, env(tone(np.linspace(f, f * 1.9, len(t_(0.09))), 0.09), 0.004, 0.05), 0.3)
add(6.4, env(noise(0.5, 300, 2400) * np.linspace(1, 0.1, len(t_(0.5))), 0.08, 0.2), 0.22)  # exhale

def sing(freq, d):
    """A small wordless "aah": harmonics shaped by vowel formants, with vibrato."""
    s = t_(d)
    glide = 1 - 0.06 * np.exp(-s / 0.04)
    f = freq * glide * (1 + 0.018 * np.sin(2 * np.pi * 6 * s) * np.clip((s - 0.1) / 0.2, 0, 1))
    ph = np.cumsum(f) / SR
    out = 0
    for k in range(1, 14):
        hz = k * freq
        amp = sum(g * np.exp(-((hz - c) / w) ** 2) for c, w, g in [(850, 220, 1.0), (1250, 260, 0.6), (3000, 500, 0.25)])
        out = out + (amp + 0.25 / k ** 2) * np.sin(2 * np.pi * k * ph)
    out = out / np.abs(out).max()
    return env(out + noise(d, 2000, 5000) * 0.03, 0.06, 0.08)


# the biscuit sings; start times and lengths match SONG in film.html
for start, d, f in [(7.45, 0.4, 523.25), (7.88, 0.4, 659.25), (8.31, 0.72, 880.0), (9.06, 0.26, 783.99), (9.35, 0.5, 659.25)]:
    add(start, sing(f, d), 0.36)
for start, f in [(6.95, 220.0), (8.3, 174.61), (9.05, 196.0)]:          # soft strings underneath
    s = t_(1.2)
    pad = sum(np.sin(2 * np.pi * f * r * k * s) / k ** 1.6 for r in (1, 1.5) for k in range(1, 6))
    add(start, env(pad, 0.4, 0.5), 0.045)
for i, f in enumerate([1046.5, 1318.5, 1568.0, 2093.0]):               # "aww" chime
    add(9.28 + i * 0.09, decay(tone(f, 0.7), 5), 0.12)

add(9.95, env(noise(0.45, 400, 1600), 0.12, 0.2), 0.16)                # blow
add(10.55, decay(noise(0.15, 150, 1500), 30), 0.5)                     # grab
add(10.62, env(tone(np.linspace(700, 1300, len(t_(0.3))), 0.3) * (0.6 + 0.4 * np.sin(2 * np.pi * 30 * t_(0.3))), 0.01, 0.08), 0.18)  # squeak
add(11.0, env(noise(0.3, 500, 3000) * np.linspace(0.1, 1, len(t_(0.3))), 0.05, 0.02), 0.25)  # wind-up
add(11.54, decay(tone(np.linspace(420, 90, len(t_(0.25))), 0.25), 10), 0.9)       # plop
add(11.55, decay(noise(0.5, 500, 7000), 9), 0.55)                      # splash
for start, f, d in [(11.98, 233.1, 0.19), (12.19, 220.0, 0.19), (12.4, 207.7, 0.33)]:  # sad trombone
    s = t_(d)
    freq = f * (1 + (0.03 * np.sin(2 * np.pi * 6 * s) if d > 0.3 else 0))
    ph = np.cumsum(np.broadcast_to(freq, s.shape)) / SR
    add(start, env(sum(np.sin(2 * np.pi * k * ph) / k for k in range(1, 7)), 0.03, 0.05), 0.2)

mix[int(SR * 12.74):] = 0
mix *= 0.89 / np.abs(mix).max()
with wave.open(str(Path(__file__).with_name("sfx.wav")), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
