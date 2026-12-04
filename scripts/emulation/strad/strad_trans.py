"""Per-transition pitch diagnosis of a mono violin render against the reference and the MIDI that produced it.

usage: strad_trans.py REF_FEAT.json MIDI.json TRACK OUT.json AUDIO [AUDIO ...] [--offset 0] [--ks-max 54] [--fmin 180]
  REF_FEAT.json  ref_features.py output of the reference (notes + frames 'midi')
  MIDI.json      rpp_midi.py output (or a gen plan JSON with item.notes, beat/len/vel; pass --gen)
  TRACK          track name inside MIDI.json
  AUDIO          one or more renders of the same MIDI (Strad is random between passes: give 2-3)
Per transition k (pitch change, k >= 1):
  glide_ms  time between leaving the old pitch (>35 c) and reaching the new one (<35 c), glides.py rule
  arr_on    ms from the MIDI note-on to the first frame that stays within 35 c of the new pitch for 30 ms
  arr_ref   same instant relative to the reference onset t_k (+ = late)
  out_c     largest excursion (cents) outside the [old, new] pitch span during the transition (wrong-pitch blip)
  dip_db    deepest 30 ms level in [arrival-0.25, arrival+0.05] minus the median level of the 0.3 s after arrival
MIDI columns: vel, gap (note-on minus previous note-off; negative = overlap), len, interval.
"""
import sys, os, json, argparse
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db, yin, hz_to_midi

ap = argparse.ArgumentParser()
ap.add_argument('ref'); ap.add_argument('midi'); ap.add_argument('track'); ap.add_argument('out'); ap.add_argument('audio', nargs='+')
ap.add_argument('--offset', type=float, default=0.0, help='project time = reference time + offset')
ap.add_argument('--ks-max', type=int, default=54, help='notes at or below this pitch are keyswitches')
ap.add_argument('--fmin', type=float, default=180); ap.add_argument('--gen', action='store_true')
ap.add_argument('--tol', type=float, default=0.35, help='semitones: "on pitch" tolerance')
ap.add_argument('--tune', type=float, default=0.0, help='cents: tuning of the render (Strad A=440 -> 0)')
ap.add_argument('--ref-tune', type=float, default=None, help='cents: reference tuning (default: median of notes cents_med)')
a = ap.parse_args()

R = json.load(open(a.ref))
rn = R['notes']
if a.gen:
    mn = [{'pitch': n['pitch'], 't': n['beat'], 'len': n['len'], 'vel': n['vel']} for n in json.load(open(a.midi))['item']['notes']]
else:
    mn = [n for it in json.load(open(a.midi))[a.track]['items'] for n in it['notes']]
mn = sorted([n for n in mn if n['pitch'] > a.ks_max], key=lambda n: n['t'])
assert len(mn) == len(rn), f'MIDI notes {len(mn)} != ref notes {len(rn)}'
rtune = a.ref_tune if a.ref_tune is not None else float(np.nanmedian([n.get('cents_med') or np.nan for n in rn] or [0]))
if not np.isfinite(rtune):
    rtune = 0.0

rt = np.array(R['frames']['t']); rm = np.array([np.nan if v is None else v for v in R['frames']['midi']], float) - rtune / 100


def track(path):
    T0 = max(0, rn[0]['t'] + a.offset - 1.5); T1 = rn[-1]['t'] + rn[-1]['dur'] + a.offset + 1.0
    x, sr = load(path, T0, T1, sr_out=44100)
    t, db = rms_db(x, sr, win_s=0.03)
    tf, f0, _ = yin(x, sr, fmin=a.fmin, fmax=3000)
    n = min(len(t), len(tf))
    m = hz_to_midi(np.where(np.isfinite(f0) & (f0 > 0), f0, np.nan))[:n] - a.tune / 100
    return t[:n] + T0 - a.offset, db[:n], m  # times in reference seconds


def on_pitch(mm, p, other):
    """Frames on pitch p, counting the tracker's sub-harmonic errors (p-12, p-19, p-24) unless they are the other note."""
    ok = np.abs(mm - p) < a.tol
    for d in (12, 19, 24):
        if abs(p - d - other) > 1:
            ok |= np.abs(mm - (p - d)) < a.tol
    return ok


def glide(t, m, k, t_lo, t_hi):
    p0 = rn[k - 1]['pitch']; p1 = rn[k]['pitch']
    w = (t > t_lo) & (t < t_hi)
    tt = t[w]; mm = m[w]
    on_old = np.where(on_pitch(mm, p0, p1))[0]; on_new = np.where(on_pitch(mm, p1, p0))[0]
    if len(on_old) == 0 or len(on_new) == 0:
        return None, None, None
    last_old = on_old[on_old < on_new[-1]]
    if len(last_old) == 0:
        return None, None, None
    lo = last_old[-1]; fn = on_new[on_new > lo]
    if len(fn) == 0:
        return None, None, None
    seg = mm[lo:fn[0] + 1]
    lo_p, hi_p = min(p0, p1), max(p0, p1)
    # slide: frames with a valid pitch strictly between the two notes (a continuous path = portamento);
    # tracker failures (nan, octave jumps) do not count, unlike the glide time
    between = np.isfinite(seg) & (seg > lo_p + a.tol) & (seg < hi_p - a.tol)
    slide = 5.0 * int(between.sum())
    seg = seg[np.isfinite(seg) & (np.abs(seg - (lo_p + hi_p) / 2) < 6 + (hi_p - lo_p) / 2)]  # ignore octave errors
    out = float(max(0.0, np.max(seg) - hi_p, lo_p - np.min(seg)) * 100) if len(seg) else 0.0
    return 1000 * (tt[fn[0]] - tt[lo]), out, slide


def arrival(t, m, k, t_from, t_hi):
    p1 = rn[k]['pitch']
    w = np.where((t >= t_from) & (t < t_hi))[0]
    ok = on_pitch(m[w], p1, rn[k - 1]['pitch'])
    need = 6  # 30 ms
    run = 0
    for j, o in zip(w, ok):
        run = run + 1 if o else 0
        if run >= need:
            return t[j - need + 1]
    return None


renders = [(os.path.basename(p), *track(p)) for p in a.audio]
rows = []
for k in range(1, len(rn)):
    if rn[k]['pitch'] == rn[k - 1]['pitch']:
        continue
    tk = rn[k]['t']; on = mn[k]['t'] - a.offset; poff = mn[k - 1]['t'] + mn[k - 1]['len'] - a.offset
    t_next = rn[k + 1]['t'] if k + 1 < len(rn) else tk + rn[k]['dur']
    on_next = (mn[k + 1]['t'] - a.offset) if k + 1 < len(mn) else t_next
    lo = max(rn[k - 1]['t'] + 0.03, min(tk, on) - 0.45)
    hi = min(max(tk, on) + 0.5, max(t_next, on_next + 0.12))
    rg, rout, rsl = glide(rt, rm, k, max(rn[k - 1]['t'] + 0.03, tk - 0.45), min(tk + 0.4, t_next + 0.05))
    row = {'k': k, 'pitch': rn[k]['pitch'], 'iv': rn[k]['pitch'] - rn[k - 1]['pitch'], 't_ref': round(tk, 3),
           'on': round(on + a.offset, 4), 'vel': mn[k]['vel'], 'gap_ms': round(1000 * (on - poff)),
           'len': round(mn[k]['len'], 3), 'ref_glide': None if rg is None else round(rg), 'ref_slide': rsl, 'ref_gap': (rn[k].get('trans') or {}).get('gap'),
           'ref_dip': (rn[k].get('trans') or {}).get('dip_db'), 'r': []}
    for nm, t, db, m in renders:
        g, out, sl = glide(t, m, k, lo, hi)
        ar = arrival(t, m, k, on - 0.02, hi + 0.2)
        dip = None
        if ar is not None:
            wd = (t >= ar - 0.25) & (t <= ar + 0.05); wb = (t >= ar) & (t <= ar + 0.3)
            if wd.any() and wb.any():
                dip = round(float(db[wd].min() - np.median(db[wb])), 1)
        row['r'].append({'glide': None if g is None else round(g), 'slide': sl, 'out_c': None if out is None else round(out),
                         'arr_on': None if ar is None else round(1000 * (ar - on)),
                         'arr_ref': None if ar is None else round(1000 * (ar - tk)), 'dip': dip})
    rows.append(row)

json.dump({'track': a.track, 'renders': [r[0] for r in renders], 'rows': rows}, open(a.out, 'w'), indent=0)
print(f"{a.track}: {len(rows)} transitions; renders: {', '.join(r[0] for r in renders)}")
hdr = '   k   t_ref  iv vel  gap  len  | REF gl  sl |' + ''.join(f' {"glide slide arrOn arrRef out  dip":>36s} |' for _ in renders)
print(hdr)
for r in rows:
    s = f"{r['k']:4d} {r['t_ref']:7.2f} {r['iv']:+3d} {r['vel']:3d} {r['gap_ms']:+5d} {r['len']:5.2f} | {str(r['ref_glide']):>6s} {str(r['ref_slide']):>4s} |"
    for x in r['r']:
        s += f" {str(x['glide']):>5s} {str(x['slide']):>5s} {str(x['arr_on']):>5s} {str(x['arr_ref']):>6s} {str(x['out_c']):>4s} {str(x['dip']):>6s} |"
    print(s)
