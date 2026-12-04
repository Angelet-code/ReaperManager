"""Per-note audio metrics of a mono-line render (or the reference) inside the reference note windows.

usage: render_notes.py AUDIO.wav REF_FEAT.json OUT.json [--fmin 150]
Per note (window = [t_k, min(t_k+dur_k, t_k+1)]; body = window minus 150 ms after the onset and 200 ms before the end (35-80 % for short notes)):
  lev_db      mean RMS dB of the body
  bright_db   pitch-normalised brightness: power above 4.5*f0 minus power in 0.5..2.5*f0 (dB)
  cent_hz     spectral centroid of the body; cent_h = centroid / f0 (in harmonics)
  hf_db       power above 3 kHz minus total power (dB)
  acc_db      peak 30 ms RMS in [t-0.05, t+0.15] minus body median (attack accent)
  t3_ms       time from t-0.05 to reach body median -3 dB
  dip_db      deepest 30 ms RMS inside the body minus body median (dropouts)
  rises       number of >5 dB rises within 40 ms inside the body (double onsets / retriggers)
  clicks      samples whose 8 kHz high-passed magnitude exceeds 14 x the local (10 ms) median high-passed RMS
  aper        median YIN aperiodicity of the body (0 = one clean periodic voice; layering / chorus raises it)
  hf_am_db    std (dB) of the 2-6 kHz band level after removing a 0.3 s trend (fast timbre flutter / comb sweep)
  bright_sd   std of frame brightness inside the body (timbre instability)
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db, yin, midi_to_hz

ap = argparse.ArgumentParser()
ap.add_argument('audio'); ap.add_argument('feat'); ap.add_argument('out')
ap.add_argument('--fmin', type=float, default=150)
ap.add_argument('--tune', type=float, default=0.0, help='cents added to the nominal f0 (reference tuning)')
a = ap.parse_args()
rn = json.load(open(a.feat))['notes']
T0 = max(0, rn[0]['t'] - 1.0); T1 = rn[-1]['t'] + rn[-1]['dur'] + 1.0
x, sr = load(a.audio, T0, T1)
HOP = 0.005
t, db = rms_db(x, sr, hop_s=HOP, win_s=0.03); t = t + T0
tf, f0, aper = yin(x, sr, fmin=a.fmin, fmax=2500, hop_s=HOP)
tf = tf + T0
# STFT for spectral measures
nper = 2048; hop = int(sr * 0.01)
f, ts, Z = signal.stft(x, sr, nperseg=nper, noverlap=nper - hop, boundary=None, padded=False)
ts = ts + T0
P = np.abs(Z) ** 2 + 1e-14
# 2-6 kHz band level per 5 ms
sos = signal.butter(4, [2000, 6000], btype='band', fs=sr, output='sos')
tb, bdb = rms_db(signal.sosfilt(sos, x), sr, hop_s=HOP, win_s=0.02); tb = tb + T0
# clicks: 8 kHz high-pass
soshp = signal.butter(4, 8000, btype='high', fs=sr, output='sos')
hp = np.abs(signal.sosfilt(soshp, x))
loc = np.sqrt(uniform_filter1d(hp.astype('float64') ** 2, int(0.01 * sr), mode='nearest'))
loc = np.maximum(signal.medfilt(loc[::int(sr * 0.002)], 11).repeat(int(sr * 0.002))[:len(hp)] if len(loc) > 0 else loc, 1e-7)
if len(loc) < len(hp):
    loc = np.concatenate([loc, np.full(len(hp) - len(loc), loc[-1])])
click_t = (np.where(hp > 14 * loc)[0] / sr) + T0
x_rms = np.sqrt(np.mean(x ** 2))
loud = np.abs(x) > 0.05 * np.max(np.abs(x))  # ignore 'clicks' in silence-level noise

out = []
for k, n in enumerate(rn):
    s0 = n['t']; s1 = n['t'] + n['dur']
    if k + 1 < len(rn):
        s1 = min(s1, rn[k + 1]['t'])
    b0 = s0 + 0.15; b1 = s1 - 0.2
    if b1 - b0 < 0.2:
        b0 = s0 + 0.35 * (s1 - s0); b1 = s0 + 0.8 * (s1 - s0)
    fr = midi_to_hz(n['pitch']) * 2 ** (a.tune / 1200)
    wb = (t >= b0) & (t <= b1)
    body = db[wb]
    med = float(np.median(body)) if wb.any() else np.nan
    # spectra in the body
    ws = (ts >= b0) & (ts <= b1)
    if not ws.any():
        ws = np.argmin(np.abs(ts - (b0 + b1) / 2)) == np.arange(len(ts))
    Pb = P[:, ws]
    lo = (f > 0.5 * fr) & (f < 2.5 * fr); hi = f > 4.5 * fr
    bright_fr = 10 * np.log10(Pb[hi].sum(0) / Pb[lo].sum(0))
    Pm = Pb.mean(1)
    cent = float((f * Pm).sum() / Pm.sum())
    hf = 10 * np.log10(Pm[f > 3000].sum() / Pm.sum())
    # attack
    wa = (t >= s0 - 0.05) & (t <= s0 + 0.15)
    acc = float(db[wa].max() - med) if wa.any() else np.nan
    t3 = None
    j = np.where(wa & (db >= med - 3))[0]
    if len(j):
        t3 = round(1000 * (t[j[0]] - (s0 - 0.05)))
    # dips and rises in the body (30 ms RMS, already)
    dip = float(body.min() - med) if len(body) else np.nan
    rises = 0
    if len(body) > 10:
        d8 = body[8:] - body[:-8]  # 40 ms
        r = d8 > 5
        rises = int(np.sum(r[1:] & ~r[:-1]) + (1 if r[0] else 0))
    wc = (click_t >= s0 - 0.03) & (click_t <= s1)
    ncl = 0
    if wc.any():
        ci = ((click_t[wc] - T0) * sr).astype(int)
        ncl = int(np.sum(loud[np.clip(ci, 0, len(loud) - 1)]))
    wy = (tf >= b0) & (tf <= b1)
    ap_med = float(np.median(aper[wy])) if wy.any() else np.nan
    wbb = (tb >= b0) & (tb <= b1)
    hfam = np.nan
    if wbb.sum() > 30:
        bb = bdb[wbb]; tr_ = uniform_filter1d(bb, int(0.3 / HOP), mode='nearest')
        hfam = float(np.std(bb - tr_))
    out.append({'i': k, 'pitch': n['pitch'], 't': s0, 'end': s1, 'lev_db': round(med, 2), 'bright_db': round(float(np.median(bright_fr)), 2),
                'bright_sd': round(float(np.std(bright_fr)), 2), 'cent_hz': round(cent), 'cent_h': round(cent / fr, 2), 'hf_db': round(float(hf), 2),
                'acc_db': round(acc, 2), 't3_ms': t3, 'dip_db': round(dip, 2), 'rises': rises, 'clicks': ncl,
                'aper': round(ap_med, 3), 'hf_am_db': None if not np.isfinite(hfam) else round(hfam, 2)})
json.dump(out, open(a.out, 'w'))
A = lambda key: np.array([np.nan if o[key] is None else o[key] for o in out], float)
print(os.path.basename(a.audio), 'notes', len(out), '| bright med %.1f sd(note-to-note) %.1f | |dBright| between notes med %.1f p90 %.1f | aper med %.3f | hf_am med %.2f | dips<-6: %d | rises: %d | clicks: %d' % (
    np.nanmedian(A('bright_db')), np.nanstd(A('bright_db')), np.nanmedian(np.abs(np.diff(A('bright_db')))), np.nanpercentile(np.abs(np.diff(A('bright_db'))), 90),
    np.nanmedian(A('aper')), np.nanmedian(A('hf_am_db')), int(np.nansum(A('dip_db') < -6)), int(np.nansum(A('rises'))), int(np.nansum(A('clicks')))))
