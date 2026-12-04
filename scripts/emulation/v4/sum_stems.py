"""Sum rendered stems (same length/rate) into one WAV: sum_stems.py OUT.wav A.wav B.wav [...] (sso_v4.md)."""
import sys
import numpy as np, soundfile as sf
xs = [sf.read(p, always_2d=True, dtype='float64') for p in sys.argv[2:]]
sr = xs[0][1]; n = max(len(x) for x, _ in xs)
y = np.zeros((n, xs[0][0].shape[1]))
for x, r in xs:
    assert r == sr
    y[:len(x)] += x
sf.write(sys.argv[1], y, sr, subtype='FLOAT')
print('peak dBFS', round(20 * np.log10(np.abs(y).max() + 1e-12), 1))
