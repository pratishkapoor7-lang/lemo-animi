"""Shared layout and timing. Units are pixels of a 720x1280 frame, origin at the ring centre, +y up."""
import numpy as np
W, H, FPS, DUR = 720, 1280, 30, 61.7
N = int(round(DUR * FPS))
CX, CY, R = 360, 623, 313                      # ring centre on screen, radius
PW, PH, ROD = 40, 224, 14                      # piston width / height, rod thickness
LIMIT, BURST, RESET = 3000, 59.75, 60.9
CLAPS = [round(0.6 + 1.1 * k, 2) for k in range(54)]      # measured: the reference claps every 1.1 s
# ball count over time, read from the reference at one frame per second
COUNTS = [1,1,1,1,1,1,1,3,5,7,11,11,15,27,35,53,65,71,74,80,94,107,107,119,127,140,155,168,187,210,236,265,301,301,336,376,
          425,475,532,590,662,730,815,910,910,1013,1132,1255,1402,1549,1715,1919,2139,2380,2648,2648,2809,2895,2946,2999]
def target(t): return int(np.interp(t, list(np.arange(len(COUNTS)) + 0.4) + [BURST], COUNTS + [LIMIT]))
OPEN = 231.0
# half-gap in pixels for each of the 33 frames of one stroke, measured from the reference (no gravity, period 1.1 s)
STROKE = [231] * 8 + [226, 216, 199, 173, 139, 95, 41, 8, 3, 0, 0, 0, 9, 21, 36, 55, 77, 100, 123, 146, 168, 188, 205, 219, 227]
def half_gap(t):
    if t > BURST: return OPEN
    if t > RESET: return OPEN
    return float(np.interp((t * 30) % 33, range(34), STROKE + STROKE[:1]))
def radius(n): return float(min(10.0, R * np.sqrt(0.80 / max(n, 1))))
PALETTE = np.array([(255,222,70),(170,240,90),(70,235,200),(90,200,255),(130,140,255),(190,115,255),(255,90,200),(255,150,70)], float) / 255
