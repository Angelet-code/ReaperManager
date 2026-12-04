"""Diagnostic PNGs for reference-audio/analysis/diag_sso_solistas.md (paths fixed to the 25 Nov study).

usage: make_plots.py MIDI_DIR   (folder holding rpp_01.json and rpp_03.json written by rpp_midi.py)
"""
import sys, os, json
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from plot_pil import Panel, canvas
from audio_tools import load, rms_db, midi_to_hz

ST = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias'
RA = 'A:/PROYECTOS/OPENCODE/Reaper Manager/reference-audio'
OUT = RA + '/analysis'
MIDI = sys.argv[1]


def cc_series(midi, track, cc):
    p = midi[track]['items'][0]['cc'][str(cc)]
    return np.array([q[0] for q in p]), np.array([q[1] for q in p], float)


def frame_bright(path, notes, t0, t1):
    x, sr = load(path, t0, t1)
    nper = 2048; hop = int(sr * 0.01)
    f, ts, Z = signal.stft(x, sr, nperseg=nper, noverlap=nper - hop, boundary=None, padded=False)
    ts = ts + t0; P = np.abs(Z) ** 2 + 1e-14
    br = np.full(len(ts), np.nan)
    for j, tt in enumerate(ts):
        cur = [n for n in notes if n['t'] <= tt < n['t'] + n['dur']]
        if not cur:
            continue
        f0 = midi_to_hz(cur[-1]['pitch'])
        br[j] = 10 * np.log10(P[f > 4.5 * f0, j].sum() / P[(f > 0.5 * f0) & (f < 2.5 * f0), j].sum())
    ok = np.isfinite(br)
    sm = uniform_filter1d(np.where(ok, br, np.nanmedian(br)), 6, mode='nearest')
    return ts, np.where(ok, sm, np.nan)


# 1) trumpet: written CC1 vs brightness of the SSO render and of the reference
m3 = json.load(open(MIDI + '/rpp_03.json'))
R3 = json.load(open(RA + '/analysis/silenzio_feat.json'))['notes']
t0, t1 = 53.4, 59.6
img = canvas(1100, 640)
p = Panel(img, (80, 40, 1060, 270), (t0, t1), (0, 127), 'Il Silenzio, SSO TPT PERF (it2, la MIDI del proyecto): CC1 y CC11 escritos', '', 'CC')
p.vlines([n['t'] for n in R3])
ts, vs = cc_series(m3, 'SSO TPT PERF', 1); p.line(ts, vs, 1, 3, 'CC1 (dinamica)', step=True)
ts11, vs11 = cc_series(m3, 'SSO TPT PERF', 11); p.line(ts11, vs11, 5, 1, 'CC11 (forma)', step=True)
q = Panel(img, (80, 350, 1060, 590), (t0, t1), (-30, 10), 'Brillo por fotograma: armonicos >4.5 f0 menos 0.5-2.5 f0 (dB). Gris = notas de la referencia', 'segundos del proyecto', 'dB')
q.vlines([n['t'] for n in R3])
tb, b = frame_bright(f'{ST}/03 Il Silenzio/renders/it2_SSO TPT PERF.wav', R3, t0, t1); q.line(tb, b, 1, 2, 'SSO render')
tb, b = frame_bright(RA + '/wav/silenzio_venema.wav', R3, t0, t1); q.line(tb, b, 0, 2, 'Referencia (con orquesta)')
tb, b = frame_bright(f'{ST}/03 Il Silenzio/renders/it2_SWAM TPT.wav', R3, t0, t1); q.line(tb, b, 2, 1, 'SWAM render')
img.save(OUT + '/diag_sso_tpt_cc1_brillo.png')

# 2) violin: level profile around legato transitions (reference time 0)
R1 = json.load(open(RA + '/analysis/pachelbel_feat_0_42.json'))
plan = json.load(open(f'{ST}/01 Pachelbel/gen/it5c/SSO_SVN_PERF.json'))['plan']
sel = [k for k, pp in enumerate(plan) if pp['kind'] in ('slur', 'rebow') and k > 0
       and R1['notes'][k - 1]['dur'] > 0.5 and R1['notes'][k]['dur'] > 0.4]
rel = np.arange(-0.6, 0.6001, 0.005)


def prof(F):
    t = np.array(F['frames']['t']); d = uniform_filter1d(np.array(F['frames']['db']), 6, mode='nearest')
    rows = []
    for k in sel:
        v = np.interp(R1['notes'][k]['t'] + rel, t, d)
        rows.append(v - np.median(v))
    return np.median(np.array(rows), 0)


img = canvas(1000, 420)
p = Panel(img, (80, 40, 960, 360), (-600, 600), (-6, 4), f'Pachelbel: nivel mediano alrededor de {len(sel)} transiciones ligadas (0 = nota de la referencia)', 'ms respecto a la nota de la referencia (banda naranja = note-on SSO, ~ -175 ms)', 'dB')
p.vspan(-200, -150); p.vlines([0], (120, 120, 120))
for c, (nm, f) in enumerate([('Referencia', RA + '/analysis/pachelbel_feat_0_42.json'),
                             ('SSO SVN PERF (it5c)', f'{ST}/01 Pachelbel/meas/it5c_SSO_SVN_PERF.json'),
                             ('SSO SVN PERF B (it6)', f'{ST}/01 Pachelbel/meas/it6_SSO_SVN_PERF_B.json'),
                             ('SWAM VN (it3)', f'{ST}/01 Pachelbel/meas/it3_SWAM_VN.json')]):
    p.line(1000 * rel, prof(json.load(open(f))), c, 2, nm)
img.save(OUT + '/diag_sso_svn_transiciones.png')

# 3) violin: CC21 written vs vibrato measured in the render
m1 = json.load(open(MIDI + '/rpp_01.json'))
X = json.load(open(f'{ST}/01 Pachelbel/meas/it5c_SSO_SVN_PERF.json'))
t = np.array(X['frames']['t']); v = np.array([np.nan if q is None else q for q in X['frames']['vib']], float)
ts, vs = cc_series(m1, 'SSO SVN PERF', 21)
ok = np.isfinite(v)
cc = np.array([np.mean(vs[np.clip(np.searchsorted(ts, np.linspace(tt - 0.125, tt + 0.125, 6), side='right') - 1, 0, len(vs) - 1)]) for tt in t[ok]])
edges = [36, 44, 50, 56, 62, 68, 74, 80, 90, 104, 128]
img = canvas(1000, 440)
p = Panel(img, (80, 40, 960, 380), (0, 128), (0, 30), 'SSO Solo Violin (it5c): CC21 escrito -> vibrato medido en el render (cents)', 'CC21', 'cents')
share = [np.mean((cc >= a) & (cc < b)) * 100 for a, b in zip(edges[:-1], edges[1:])]
p.bars(edges[:-1], edges[1:], [s * 30 / 40 for s in share], 3, 'barras: % de ventanas (40 % = tope)')
mids = [(a + b) / 2 for a, b in zip(edges[:-1], edges[1:])]
med = [np.median(v[ok][(cc >= a) & (cc < b)]) if np.sum((cc >= a) & (cc < b)) >= 5 else np.nan for a, b in zip(edges[:-1], edges[1:])]
p.line(mids, med, 1, 2); p.points(mids, med, 1, 5, 'vibrato medido (mediana)')
model = [[0, 0], [45, 1.5], [56, 5], [66, 9.5], [77, 13.5], [100, 15.5], [127, 15.5]]
p.line([q[0] for q in model], [q[1] for q in model], 0, 2, 'tabla supuesta por perform.py')
p.points([0, 25, 50, 75, 100, 127], [1.7, 1.7, 1.8, 15.3, 15.3, 15.3], 2, 5, 'calibracion (notas sueltas)')
img.save(OUT + '/diag_sso_svn_cc21_vibrato.png')

# 4) trumpet calibration: CC1 -> level and brightness at three pitches
sched = json.load(open(f'{ST}/00 Calibracion/trumpet/schedule.json'))['SSO TPT PERF']['segments']
stem = f'{ST}/00 Calibracion/trumpet/renders/cal_SSO TPT PERF.wav'
dyn = {}
for s in sched:
    if s['kind'] != 'dyn':
        continue
    pch, tn, du, _ = s['notes'][0]
    x, sr = load(stem, tn + 0.6, tn + du - 0.2)
    _, d = rms_db(x, sr, hop_s=0.01, win_s=0.05)
    f, _, Z = signal.stft(x, sr, nperseg=2048, noverlap=2048 - 480, boundary=None, padded=False)
    P = np.abs(Z) ** 2 + 1e-14; f0 = midi_to_hz(pch)
    b = np.median(10 * np.log10(P[f > 4.5 * f0].sum(0) / P[(f > 0.5 * f0) & (f < 2.5 * f0)].sum(0)))
    dyn.setdefault(pch, []).append((s['value'], float(np.median(d)), float(b)))
img = canvas(1100, 420)
p = Panel(img, (80, 40, 520, 360), (0, 127), (-60, -25), 'SSO TPT: nivel por CC1 (calibracion, notas sueltas)', 'CC1', 'dB')
q = Panel(img, (620, 40, 1060, 360), (0, 127), (-35, 15), 'SSO TPT: brillo por CC1', 'CC1', 'dB')
for c, (pch, rows) in enumerate(sorted(dyn.items())):
    p.line([r[0] for r in rows], [r[1] for r in rows], c, 2, f'nota {pch}'); p.points([r[0] for r in rows], [r[1] for r in rows], c, 3)
    q.line([r[0] for r in rows], [r[2] for r in rows], c, 2, f'nota {pch}'); q.points([r[0] for r in rows], [r[2] for r in rows], c, 3)
img.save(OUT + '/diag_sso_tpt_calibracion_cc1.png')
print('ok')
