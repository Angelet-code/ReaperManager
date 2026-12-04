"""Transition vs sustain level and brightness per legato note (25 nov 2026).
usage: trans_timbre.py SCHEDULE.json AUDIO.wav MEASURE.json
For the inner notes of every segment (MEASURE = fast_lab_measure.py output): arrival, transition peak level and
brightness (2-8 kHz share, dB) between note-on and arrival+40 ms, minus the same on the settled note
(arrival+150 ms .. next note-on). Positive bright_jump = the transition is brighter than the note it lands on."""
import sys, os, json
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db
S = json.load(open(sys.argv[1])); x, sr = load(sys.argv[2]); M = json.load(open(sys.argv[3]))
x = x.mean(1) if x.ndim > 1 else x
t, db = rms_db(x, sr, hop_s=0.005, win_s=0.02)
hi = signal.sosfilt(signal.butter(4, [2000, 8000], btype='band', fs=sr, output='sos'), x)
th, dbh = rms_db(hi, sr, hop_s=0.005, win_s=0.02)
def win(a, b, arr, tt):
    m = (tt >= a) & (tt <= b); return arr[m] if m.any() else np.array([np.nan])
print('%-11s %6s %7s %7s %7s %7s' % ('seg', 'arr', 'lvl_jmp', 'brt_jmp', 'hsd', 'plat'))
for row in M:
    s = S['segments'][row['seg']]; ns = sorted(s['notes'], key=lambda q: q[1]); res = []
    for k, n in enumerate(row['notes'][1:-1], start=1):
        on = ns[k][1]; nxt = ns[k + 1][1]; arr = n.get('arr_ms')
        if arr is None or arr < 0: continue
        a = on + arr / 1000
        tl = np.nanmax(win(on, a + 0.04, db, t)); sl = np.nanmedian(win(a + 0.15, nxt, db, t))
        tb = np.nanmedian(win(on + 0.01, a + 0.04, dbh, th) - win(on + 0.01, a + 0.04, db, t)[:len(win(on + 0.01, a + 0.04, dbh, th))])
        sb = np.nanmedian(win(a + 0.15, nxt, dbh, th) - win(a + 0.15, nxt, db, t)[:len(win(a + 0.15, nxt, dbh, th))])
        res.append((arr, tl - sl, tb - sb))
    if res:
        r = np.array(res, float)
        print('%-11s %6.0f %7.1f %7.1f %7s %7s' % (s['kind'], np.median(r[:, 0]), np.median(r[:, 1]), np.median(r[:, 2]),
              row.get('heard_ioi_sd'), row.get('plat_med')))
