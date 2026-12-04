"""Per-note comparison of two (or three) renders of the SAME MIDI: did a clean re-render change anything?

usage: rerender_compare.py GEN.json OLD.wav CLEAN.wav [CLEAN_B.wav] [--json OUT.json] [--label TRACK]

GEN.json is gen/<iteration>/<TRACK>.json (notes in beats at 60 BPM from bar 1 = seconds, plan with latency
shift). Keyswitch notes (pitch < 40) are ignored. Each note's window starts at its sounding time (on + shift)
and ends at the next note's sounding time or its own note-off + shift + 0.1 s. The body skips 80 ms after the
onset and 100 ms before the end (20-80 % for windows under 0.3 s).

Per note and render:
  lev     power-mean RMS dB of the body (30 ms frames, 5 ms hop)
  hf      energy above 2.5 kHz relative to the total in the body (dB)  -> brightness index
  cent    spectral centroid of the body (Hz)
  dip     deepest 30 ms frame in the body minus the body median (dB)
  t3      ms from the sounding time until the level first reaches body median - 3 dB (attack timing)
Pairwise (B vs A, after removing the global offset = median per-note level difference, e.g. a moved fader):
  dlev, dhf, dt3, env = largest |envelope difference| inside the body held for >= 30 ms (local dip or bump)
Flags: |dlev| > 1.5 dB, |dhf| > 1.5 dB, dip <= -6 dB in one render and >= 4 dB shallower in the other,
|dt3| > 40 ms, env > 4 dB.
With CLEAN_B the same flags are computed for CLEAN vs CLEAN_B: the pass-to-pass baseline (round robins,
modelled randomness) against which OLD vs CLEAN is judged.
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d, minimum_filter1d
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db

HOP = 0.005
NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def pname(p):
    return f'{NAMES[p % 12]}{p // 12 - 1}'


def windows(gen):
    it = gen['item']; plan = gen.get('plan') or []
    base = (it.get('bar', 1) - 1) * 4.0
    notes = [n for n in it['notes'] if n['pitch'] >= 40]
    out = []
    for k, n in enumerate(notes):
        sh = 0.0
        if k < len(plan) and plan[k].get('pitch') == n['pitch']:
            sh = float(plan[k].get('shift') or 0.0)
        s = base + n['beat'] + sh
        out.append({'k': k, 'pitch': n['pitch'], 'vel': n['vel'], 's': s, 'off': base + n['beat'] + n['len'] + sh})
    for k, w in enumerate(out):
        nxt = out[k + 1]['s'] if k + 1 < len(out) else 1e9
        w['e'] = min(nxt, w['off'] + 0.1)
        L = w['e'] - w['s']
        if L < 0.3:
            w['b0'], w['b1'] = w['s'] + 0.2 * L, w['s'] + 0.8 * L
        else:
            w['b0'], w['b1'] = w['s'] + 0.08, w['e'] - 0.10
    return out


class Render:
    def __init__(self, path):
        x, sr = load(path)
        self.sr = sr
        self.t, self.db = rms_db(x, sr, HOP, 0.03)
        f, tt, Z = signal.stft(x, sr, nperseg=2048, noverlap=2048 - int(sr * HOP), boundary=None, padded=False)
        P = np.abs(Z) ** 2
        self.tt = tt; self.tot = P.sum(0) + 1e-20; self.hi = P[f > 2500].sum(0); self.fp = (f[:, None] * P).sum(0)

    def idx(self, t0, t1, tt=None):
        tt = self.t if tt is None else tt
        return np.where((tt >= t0) & (tt < t1))[0]

    def note(self, w):
        bi = self.idx(w['b0'], w['b1'])
        if len(bi) < 3:
            return None
        d = self.db[bi]
        lev = 10 * np.log10(np.mean(10 ** (d / 10)))
        med = np.median(d)
        si = self.idx(w['b0'], w['b1'], self.tt)
        hf = 10 * np.log10(self.hi[si].sum() / self.tot[si].sum()) if len(si) else np.nan
        cent = self.fp[si].sum() / self.tot[si].sum() if len(si) else np.nan
        ai = self.idx(w['s'] - 0.05, w['b1'])
        reach = np.where(self.db[ai] >= med - 3)[0]
        t3 = (self.t[ai[reach[0]]] - w['s']) * 1000 if len(reach) else np.nan
        return {'lev': lev, 'hf': hf, 'cent': cent, 'dip': float(d.min() - med), 't3': t3, 'med': med}


def pair(A, B, W, MA, MB):
    dl = np.array([mb['lev'] - ma['lev'] if ma and mb else np.nan for ma, mb in zip(MA, MB)])
    audible = np.array([bool(ma and mb and ma['lev'] > -75 and mb['lev'] > -75) for ma, mb in zip(MA, MB)])
    off = float(np.nanmedian(dl[audible])) if audible.any() else 0.0
    env = B.db - A.db - off
    rows = []
    for w, ma, mb, ok in zip(W, MA, MB, audible):
        if not ok:
            rows.append(None); continue
        bi = A.idx(w['b0'], w['b1'])
        e = env[bi]
        held = 0.0
        if len(e) >= 6:
            ab = np.abs(e)
            held = float(minimum_filter1d(ab, 6).max())  # largest deviation held for >= 30 ms
        r = {'dlev': mb['lev'] - ma['lev'] - off, 'dhf': mb['hf'] - ma['hf'], 'dcent': mb['cent'] - ma['cent'],
             'dipA': ma['dip'], 'dipB': mb['dip'], 'dt3': mb['t3'] - ma['t3'], 'env': held,
             'levA': ma['lev'], 'levB': mb['lev']}
        f = []
        if abs(r['dlev']) > 1.5: f.append('nivel')
        if abs(r['dhf']) > 1.5: f.append('brillo')
        if r['dipA'] <= -6 and r['dipB'] - r['dipA'] >= 4: f.append('bache solo en A')
        if r['dipB'] <= -6 and r['dipA'] - r['dipB'] >= 4: f.append('bache solo en B')
        if np.isfinite(r['dt3']) and abs(r['dt3']) > 40: f.append('ataque')
        if held > 4: f.append('envolvente')
        r['flags'] = f
        rows.append(r)
    return off, rows


def summary(rows):
    v = [r for r in rows if r]
    if not v:
        return {}
    a = lambda k: np.array([r[k] for r in v], float)
    return {'n': len(v), 'flagged': sum(1 for r in v if r['flags']),
            'dlev_rms': float(np.sqrt(np.nanmean(a('dlev') ** 2))), 'dlev_max': float(np.nanmax(np.abs(a('dlev')))),
            'dhf_rms': float(np.sqrt(np.nanmean(a('dhf') ** 2))), 'env_med': float(np.nanmedian(a('env'))),
            'dt3_med_abs': float(np.nanmedian(np.abs(a('dt3'))))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('gen'); ap.add_argument('old'); ap.add_argument('clean'); ap.add_argument('clean_b', nargs='?')
    ap.add_argument('--json'); ap.add_argument('--label', default='')
    a = ap.parse_args()
    W = windows(json.load(open(a.gen)))
    O, C = Render(a.old), Render(a.clean)
    MO = [O.note(w) for w in W]; MC = [C.note(w) for w in W]
    off, rows = pair(O, C, W, MO, MC)
    res = {'label': a.label, 'notes': len(W), 'old_vs_clean': {'offset_db': off, 'summary': summary(rows)}}
    base = None
    if a.clean_b:
        CB = Render(a.clean_b); MB = [CB.note(w) for w in W]
        boff, base = pair(C, CB, W, MC, MB)
        res['clean_vs_cleanB'] = {'offset_db': boff, 'summary': summary(base)}
    per = []
    for i, (w, r) in enumerate(zip(W, rows)):
        e = {'n': i + 1, 'pitch': pname(w['pitch']), 'vel': w['vel'], 't': round(w['s'], 3), 'dur': round(w['e'] - w['s'], 3)}
        if r:
            e.update({k: (round(float(v), 2) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()})
        if base and base[i]:
            e['base'] = {k: (round(float(v), 2) if isinstance(v, (float, np.floating)) else v) for k, v in base[i].items()}
        per.append(e)
    res['per_note'] = per
    if a.json:
        json.dump(res, open(a.json, 'w'), indent=1)
    s = res['old_vs_clean']['summary']
    print(f"{a.label}: {len(W)} notas | antiguo vs limpio: desfase {off:+.2f} dB, marcadas {s.get('flagged')}/{s.get('n')}, "
          f"dlev rms {s.get('dlev_rms', 0):.2f} max {s.get('dlev_max', 0):.2f}, dhf rms {s.get('dhf_rms', 0):.2f}, "
          f"env med {s.get('env_med', 0):.2f}, |dt3| med {s.get('dt3_med_abs', 0):.0f} ms")
    if base:
        b = res['clean_vs_cleanB']['summary']
        print(f"{'':{len(a.label)}}  limpio vs limpioB: desfase {res['clean_vs_cleanB']['offset_db']:+.2f} dB, marcadas {b.get('flagged')}/{b.get('n')}, "
              f"dlev rms {b.get('dlev_rms', 0):.2f} max {b.get('dlev_max', 0):.2f}, dhf rms {b.get('dhf_rms', 0):.2f}, "
              f"env med {b.get('env_med', 0):.2f}, |dt3| med {b.get('dt3_med_abs', 0):.0f} ms")
    for e in per:
        if e.get('flags'):
            bf = ','.join(e['base']['flags']) if e.get('base') else ''
            print(f"  #{e['n']:3d} {e['pitch']:4s} t={e['t']:7.2f} dlev {e['dlev']:+5.2f} dhf {e['dhf']:+5.2f} dip {e['dipA']:+5.1f}/{e['dipB']:+5.1f} "
                  f"dt3 {e['dt3']:+5.0f} env {e['env']:4.1f} {e['flags']}  | base: {bf}")


if __name__ == '__main__':
    main()
