"""ASMR soundtrack made only from the simulation's recorded impacts.
events: rows of (time s, kind, speed px/s, pan -1..1). kind 0 ball-ball, 1 ring, 2 lever strike, 3 split, 4 levers meet, 5 burst."""
import subprocess, wave
import numpy as np
SR = 48000

def make(events, dur, out):
    rng = np.random.default_rng(1); n = int(dur * SR); x = np.zeros((n, 2))
    def t_(d): return np.arange(int(d * SR)) / SR
    def click(f, dec, noise=0.15):
        t = t_(dec * 6); s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / (dec * 0.4))
        s += noise * rng.standard_normal(len(t)) * np.exp(-t / (dec * 0.15))
        return s * np.exp(-t / dec) * np.minimum(1, t / 0.0006)
    bank = {0: [click(f, 0.006) for f in np.linspace(1900, 3600, 24)],          # marbles
            1: [click(f, 0.012) for f in np.linspace(900, 1500, 12)],            # glass rim
            2: [click(f, 0.018, 0.4) for f in np.linspace(380, 620, 10)],        # paddle
            3: [click(f, 0.030, 0.05) for f in np.linspace(700, 1400, 14)],      # soft pop
            4: [click(f, 0.055, 0.8) for f in np.linspace(120, 170, 4)]}
    level = {0: 0.10, 1: 0.14, 2: 0.22, 3: 0.12, 4: 0.55}
    for t, kind, speed, pan in events:
        kind = int(kind); i = int(t * SR)
        if kind == 6:                                    # rising hum before the burst; `speed` is its length in seconds
            tt = t_(speed); u = tt / speed
            s = 0.16 * u ** 2 * np.sin(2 * np.pi * np.cumsum(90 + 240 * u ** 2) / SR) * np.minimum(1, (speed - tt) / 0.05)
        elif kind == 5:
            tt = t_(1.8); s = rng.standard_normal(len(tt)); s = np.convolve(s, np.ones(24) / 24, 'same') * 3 + np.sin(2 * np.pi * 48 * tt)
            s *= 0.8 * np.exp(-tt / 0.45)
        else:
            s = bank[kind][rng.integers(len(bank[kind]))] * level[kind] * min(1.0, (speed / 700.0)) ** 0.8
        s = s[:max(0, n - i)]; x[i:i + len(s), 0] += s * min(1, 1 - pan * 0.7); x[i:i + len(s), 1] += s * min(1, 1 + pan * 0.7)
    x = np.tanh(x * 1.2)
    raw = out + '.raw.wav'
    with wave.open(raw, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 30000).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=14,aresample=48000', out], check=True)

def strongest(store, t, kind, speeds, xs, keep):
    """Record the hardest `keep` impacts of one substep."""
    if len(speeds) == 0: return
    idx = np.argsort(speeds)[::-1][:keep]
    for i in idx: store.append((t, kind, float(speeds[i]), float(np.clip(xs[i] / 320.0, -1, 1))))
