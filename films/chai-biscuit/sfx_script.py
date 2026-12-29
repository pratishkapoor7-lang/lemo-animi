"""Sound for the written-script version; reuses the synth helpers in sfx.py. Writes sfx-script.wav."""
from pathlib import Path

src = Path(__file__).with_name("sfx.py").read_text()
exec(src[:src.index("add(0, noise")].replace("12.8", "12.3"))

add(0, noise(12.0, 80, 500), 0.012)
for i in range(4):                                                     # clock
    add(0.02 + i * 0.5, decay(noise(0.05, 2000, 6000), 140), 0.55)
add(0.9, env(noise(0.7, 700, 3500) * (0.55 + 0.45 * np.sin(2 * np.pi * 17 * t_(0.7))), 0.15, 0.15), 0.5)  # slurp
for at, g in [(2.2, 0.6), (2.4, 0.9)]:                                 # tiny cracks
    add(at, decay(noise(0.12, 1200, 9000), 60), g)
s = t_(0.35)                                                           # record scratch
sweep = 500 + 900 * np.abs(np.sin(2 * np.pi * 5 * s))
add(2.62, env((tone(sweep, 0.35) * 0.5 + noise(0.35, 800, 5000)) * np.abs(np.sin(2 * np.pi * 5 * s)), 0.005, 0.05), 0.45)
add(3.0, env(noise(1.6, 60, 700) * np.sin(np.pi * t_(1.6) / 1.6), 0.1, 0.2), 0.55)   # deep whoosh
for at in (3.3, 3.55, 4.05, 4.3):                                      # heartbeat
    add(at, decay(tone(58, 0.25), 18), 0.85)
add(4.45, decay(noise(0.25, 300, 3000), 20), 0.5)                      # fingers hit the chai
for at, f in [(5.25, 900), (5.45, 1100)]:                              # drips
    add(at, env(tone(np.linspace(f, f * 1.9, len(t_(0.09))), 0.09), 0.004, 0.05), 0.35)
add(5.55, env(noise(0.45, 300, 2400) * np.linspace(1, 0.1, len(t_(0.45))), 0.08, 0.2), 0.3)  # exhale
for start, f, d in [(6.35, 440.0, 1.0), (7.3, 523.25, 1.0), (8.25, 493.88, 0.75)]:   # soft violin
    s = t_(d)
    ph = np.cumsum(f * (1 + 0.008 * np.sin(2 * np.pi * 5.5 * s) * np.minimum(1, s / 0.3))) / SR
    add(start, env(sum(np.sin(2 * np.pi * k * ph) / k ** 1.4 for k in range(1, 9)), 0.18, 0.2), 0.16)
for i, f in enumerate([1046.5, 1318.5, 1568.0, 2093.0]):               # "aww" chime
    add(8.5 + i * 0.09, decay(tone(f, 0.7), 5), 0.16)
add(9.4, env(noise(0.7, 400, 1600), 0.15, 0.25), 0.22)                 # blow
add(10.58, decay(tone(np.linspace(420, 110, len(t_(0.25))), 0.25), 10), 0.9)          # plop
add(10.6, decay(noise(0.3, 500, 6000), 14), 0.35)
for start, f, d in [(11.25, 233.1, 0.2), (11.48, 220.0, 0.2), (11.71, 207.7, 0.38)]:  # sad trombone
    s = t_(d)
    freq = f * (1 + (0.03 * np.sin(2 * np.pi * 6 * s) if d > 0.3 else 0))
    ph = np.cumsum(np.broadcast_to(freq, s.shape)) / SR
    add(start, env(sum(np.sin(2 * np.pi * k * ph) / k for k in range(1, 7)), 0.03, 0.05), 0.24)

mix[int(SR * 12.2):] = 0
mix *= 0.89 / np.abs(mix).max()
with wave.open(str(Path(__file__).with_name("sfx-script.wav")), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
