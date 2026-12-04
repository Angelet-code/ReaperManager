"""Level jumps inside each note, split by where they fall (26 nov 2026, sso_v7.md).

usage: v7_jumps.py NAME=render.wav [NAME=render.wav ...]   (REF is always measured)
micro_compare's jump_db looks at [t + 0.10, t_next - 0.03]; a legato note-on sits 75-115 ms before t_next, so the end
of that window already holds the next transition's crossfade. Here, on the note's own partials (46 ms STFT, hop 5 ms),
largest 50 ms change:
  mid   inside [t + 0.12, t_next - 0.12]: the note itself (what sounds like a bug if it is large)
  tail  inside [t_next - 0.12, t_next - 0.03]: the start of the next transition
Prints median / p90 / max per range (slow = notes 0-15, fast = 16-44) and the notes whose mid jump exceeds the REF's by
more than 3 dB.
"""
import sys, os, json
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
S = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_score_0_42.json')))['notes']
N = len(S)


def jumps(path, tune):
    x, sr = load(path)
    out = {}
    for k in range(N - 1):
        t, tn, p = S[k]['t'], S[k + 1]['t'], S[k]['pitch']
        i0, i1 = int((t - 0.05) * sr), int((tn + 0.05) * sr); nper = int(0.046 * sr)
        f, tt, Z = signal.stft(x[i0:i1], sr, nperseg=nper, noverlap=nper - int(0.005 * sr), nfft=8192, boundary=None, padded=False)
        tt = tt + nper / 2 / sr + t - 0.05; P = np.abs(Z) ** 2
        hz = 440 * 2 ** ((p - 69) / 12) * 2 ** (tune / 1200); m = np.zeros(len(f), bool)
        for h in range(1, 11):
            if h * hz < sr / 2 - 500:
                m |= (f >= h * hz * 2 ** (-40 / 1200)) & (f <= h * hz * 2 ** (40 / 1200))
        E = 10 * np.log10(P[m].sum(0) + 1e-12)
        o = {}
        for nm, a, b in (('mid', t + 0.12, tn - 0.12), ('tail', tn - 0.12, tn - 0.03)):
            w = np.where((tt >= a) & (tt <= b))[0]
            if len(w) > 10:
                e = E[w]; o[nm] = round(float(np.max(np.abs(e[10:] - e[:-10]))), 1)
        out[k] = o
    return out


res = {'REF': jumps(os.path.join(ROOT, 'reference-audio/wav/pachelbel_stringspace.wav'), 13.0)}
for it in sys.argv[1:]:
    nm, p = it.split('=', 1)
    res[nm] = jumps(p, 0.0)
R = res['REF']
for nm, J in res.items():
    line = [nm]
    for lab, rng in (('slow', range(0, 16)), ('fast', range(16, N - 1))):
        for part in ('mid', 'tail'):
            v = [J[k][part] for k in rng if part in J[k]]
            line.append(f'{lab}-{part} {np.median(v):.1f}/{np.percentile(v, 90):.1f}/{max(v):.1f}')
    flag = [f"{k}:{J[k]['mid']}vs{R[k]['mid']}" for k in range(N - 1) if 'mid' in J[k] and 'mid' in R[k] and J[k]['mid'] > R[k]['mid'] + 3]
    print(' | '.join(line), '| mid > REF+3:', len(flag), ' '.join(flag) if nm != 'REF' else '')
