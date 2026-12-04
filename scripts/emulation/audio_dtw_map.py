"""Map times of recording A onto recording B by chroma DTW (A segment fully used, B start/end free).

usage: audio_dtw_map.py A.wav A_T0 A_T1 B.wav B_T0 B_T1 OUT.json
OUT.json: {"a": [...], "b": [...]} monotonic time pairs (0.1 s grid of A) for np.interp.
"""
import sys, os, json
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_tools import load

aw, a0, a1, bw, b0, b1, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], float(sys.argv[5]), float(sys.argv[6]), sys.argv[7]
HOP = 0.1


def chroma(path, t0, t1):
    x, sr = load(path, t0, t1, sr_out=11025)
    hop = int(HOP * sr); nfft = 4096
    f, tt, Z = signal.stft(x, sr, nperseg=nfft, noverlap=nfft - hop, boundary=None)
    S = np.log1p(50 * np.abs(Z) / (np.abs(Z).max() + 1e-9))
    v = (f > 60) & (f < 4000); mf = 69 + 12 * np.log2(f[v] / 440); pc = np.round(mf).astype(int) % 12
    C = np.zeros((12, S.shape[1]))
    for k in range(12):
        C[k] = S[v][pc == k].sum(0)
    C = uniform_filter1d(C, 5, axis=1)
    C /= np.linalg.norm(C, axis=0, keepdims=True) + 1e-9
    return tt + t0, C


ta, CA = chroma(aw, a0, a1); tb, CB = chroma(bw, b0, b1)
D = 1 - CA.T @ CB
na, nb = D.shape
acc = np.full((na, nb), np.inf); acc[0, :] = D[0, :]  # free start on B
back = np.zeros((na, nb), int)
for i in range(1, na):
    p = acc[i - 1]
    c_diag = np.concatenate([[np.inf], p[:-1]]) + D[i]          # (1,1)
    c_skip = np.concatenate([[np.inf, np.inf], p[:-2]]) + 1.2 * D[i]  # (1,2): B faster
    c_stay = p + 1.2 * D[i]                                      # (1,0): A slower
    st = np.vstack([c_diag, c_skip, c_stay]); k = np.argmin(st, axis=0)
    acc[i] = st[k, np.arange(nb)]; back[i] = k
j = int(np.argmin(acc[-1])); path = []
for i in range(na - 1, -1, -1):
    path.append((i, j))
    if i == 0:
        break
    j = j - (1 if back[i, j] == 0 else 2 if back[i, j] == 1 else 0)
path.reverse()
A = [float(ta[i]) for i, _ in path]; B = [float(tb[j]) for _, j in path]
Bs = np.maximum.accumulate(np.array(B))
json.dump({'a': A, 'b': Bs.tolist()}, open(out, 'w'))
print(f'A {a0}-{a1} s -> B {Bs[0]:.2f}-{Bs[-1]:.2f} s; mean cost {acc[-1].min()/na:.3f}; tempo ratio {(Bs[-1]-Bs[0])/(A[-1]-A[0]):.3f}')
