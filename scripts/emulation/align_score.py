"""Score-to-audio alignment (chroma DTW, open end) + onset refinement by spectral flux.

usage: align_score.py AUDIO.wav SCORE.mid OUT.json --tracks 0,1 --qn0 0 --qn1 96 --t0 0 --t1 45 [--unit 0.25]
Score notes between quarter notes qn0..qn1 of the chosen MIDI tracks are aligned to AUDIO between t0..t1 (s).
OUT.json: {"notes": [{"qn","len_qn","pitch","track","t" (aligned onset s),"t_dtw","dur"}], "path": [[score_step, audio_frame],...]}
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_tools import load
from midi_io import read_midi

ap = argparse.ArgumentParser()
ap.add_argument('audio'); ap.add_argument('score'); ap.add_argument('out')
ap.add_argument('--tracks', default=None); ap.add_argument('--qn0', type=float, default=0); ap.add_argument('--qn1', type=float, default=1e9)
ap.add_argument('--t0', type=float, default=0); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--unit', type=float, default=0.25, help='score step in quarter notes')
ap.add_argument('--open-end', action='store_true')
ap.add_argument('--refine-ms', type=float, default=60)
a = ap.parse_args()

if a.score.lower().endswith('.json'):
    sc = json.load(open(a.score))
    mid = {'tracks': [{'name': p['name'], 'notes': [{'qn': n['qn'], 'len_qn': n['len_qn'], 'pitch': n['pitch']} for n in p['notes']]} for p in sc['parts']]}
else:
    mid = read_midi(a.score)
trs = [int(x) for x in a.tracks.split(',')] if a.tracks else [i for i, t in enumerate(mid['tracks']) if t['notes']]
notes = []
for ti in trs:
    for n in mid['tracks'][ti]['notes']:
        if a.qn0 <= n['qn'] < a.qn1:
            notes.append({'qn': n['qn'], 'len_qn': n['len_qn'], 'pitch': n['pitch'], 'track': ti, 'part': mid['tracks'][ti].get('name', str(ti))})
notes.sort(key=lambda n: (n['qn'], n['pitch']))

# audio chroma (log-magnitude, 10 ms hop)
x, sr = load(a.audio, a.t0, a.t1, sr_out=22050)
hop = 220; nfft = 4096
f, tt, Z = signal.stft(x, sr, nperseg=nfft, noverlap=nfft - hop, boundary=None)
S = np.abs(Z)
valid = (f > 120) & (f < 5000)
midi_f = 69 + 12 * np.log2(np.maximum(f[valid], 1) / 440)
pc = np.round(midi_f).astype(int) % 12
w = np.exp(-((midi_f - np.round(midi_f)) ** 2) / (2 * 0.25 ** 2))
C = np.zeros((12, S.shape[1]))
Sv = np.log1p(100 * S[valid] / (S[valid].max() + 1e-9))
for k in range(12):
    C[k] = (Sv[pc == k] * w[pc == k, None]).sum(axis=0)
C /= (np.linalg.norm(C, axis=0, keepdims=True) + 1e-9)
t_audio = tt + a.t0
# spectral flux for onsets
flux = np.maximum(0, np.diff(np.log1p(S), axis=1)).sum(axis=0); flux = np.concatenate([[0], flux])
flux = flux / (flux.max() + 1e-9)

# score chroma in steps of `unit`
q0 = min(n['qn'] for n in notes); q1 = max(n['qn'] + n['len_qn'] for n in notes)
steps = np.arange(q0, q1, a.unit)
Q = np.zeros((12, len(steps)))
for n in notes:
    s0 = int(round((n['qn'] - q0) / a.unit)); s1 = max(s0 + 1, int(round((n['qn'] + n['len_qn'] - q0) / a.unit)))
    for s in range(s0, min(s1, len(steps))):
        Q[n['pitch'] % 12, s] += 1.0 if s == s0 else 0.85
Q /= (np.linalg.norm(Q, axis=0, keepdims=True) + 1e-9)

D = 1 - Q.T @ C  # score steps x audio frames
ns, na = D.shape
# DTW with steps (1,1),(1,0),(0,1) weighted; open end on the audio side if requested
acc = np.full((ns + 1, na + 1), np.inf); acc[0, 0] = 0
if a.open_end:
    pass
for i in range(1, ns + 1):
    row = D[i - 1]
    prev = acc[i - 1]
    cur = acc[i]
    # vectorised over j is awkward due to the horizontal dependency; do a cumulative pass
    diag = prev[:-1] + row
    up = prev[1:] + row * 3.0 + 0.3
    best = np.minimum(diag, up)
    # horizontal moves (stay on score step, advance audio)
    c = np.empty(na)
    run = np.inf
    for j in range(na):
        run = min(best[j], run + row[j])
        c[j] = run
    cur[1:] = c
jend = int(np.argmin(acc[ns, 1:] / (ns + np.arange(1, na + 1)))) + 1 if a.open_end else na
# backtrack
i, j = ns, jend; path = []
while i > 0 and j > 0:
    path.append((i - 1, j - 1))
    cands = [(acc[i - 1, j - 1], i - 1, j - 1), (acc[i - 1, j], i - 1, j), (acc[i, j - 1], i, j - 1)]
    _, i, j = min(cands)
path.reverse()
first_frame = {}
for si, fj in path:
    first_frame.setdefault(si, fj)

# onset per note: DTW frame of its first step, refined to the strongest flux peak within +-refine
R = int(a.refine_ms / 1000 * sr / hop)
out = []
for n in notes:
    s0 = int(round((n['qn'] - q0) / a.unit))
    fj = first_frame.get(s0)
    if fj is None:
        continue
    lo, hi = max(0, fj - R), min(len(flux), fj + R + 1)
    pk = lo + int(np.argmax(flux[lo:hi]))
    out.append({**n, 't_dtw': round(float(t_audio[fj]), 4), 't': round(float(t_audio[pk]), 4)})
# monotonic fix and durations
for k in range(1, len(out)):
    if out[k]['t'] <= out[k - 1]['t'] and out[k]['qn'] > out[k - 1]['qn']:
        out[k]['t'] = round(out[k - 1]['t'] + 0.02, 4)
for k, n in enumerate(out):
    nxt = next((m for m in out[k + 1:] if m['qn'] >= n['qn'] + n['len_qn'] - 1e-6), None)
    n['dur'] = round((nxt['t'] if nxt else n['t'] + 0.3) - n['t'], 4)
json.dump({'audio': a.audio, 'score': a.score, 'unit': a.unit, 'notes': out, 'end_t': float(t_audio[jend - 1])}, open(a.out, 'w'))
ioi = np.diff([n['t'] for n in out])
print(f'{len(out)} notes aligned; audio end {t_audio[jend-1]:.2f}s; IOI median {np.median(ioi)*1000:.0f} ms, p5 {np.percentile(ioi,5)*1000:.0f}, p95 {np.percentile(ioi,95)*1000:.0f}')
