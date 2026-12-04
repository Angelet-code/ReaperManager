"""v2 / v3 C / v4 C metrics against the reference, as in sso_pasajes_rapidos.md section 4 (sso_v4.md).

usage: metrics_vs_ref.py REF_FEAT.json CLEAN_NOTES.json OUT_DIR --ranges slow=0:21,fast=21:50 [--skip 42]
                         [--tune-ref 13] NAME=render.wav [...]
Per render and range:
  arrival error = render arr_ms - REF arr_ms per note (onset_profile.py: first 25 ms within +-45 c); MAD around the
                  median, p10, p90, notes with |error| > 80 ms (notes in --skip excluded; REF artefacts < -150 ms
                  only count when the render shows the same artefact, i.e. repeats whose pitch is already there)
  hf_jump       median 2-8 kHz burst at the arrival (bow 'consonant'), dB
  early_db      median level of the first 150 ms after the arrival vs the note plateau
  dip_db        median transition hole (lowest level in [t-0.10, arrival+0.08] vs plateau)
  level rms     per-note mean level (ref_features.py) vs REF after removing the median offset (compare.py method)
Writes OUT_DIR/metrics.json and prints a markdown table.
"""
import sys, os, json, argparse, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); EMU = os.path.dirname(HERE)
ap = argparse.ArgumentParser()
ap.add_argument('feat'); ap.add_argument('clean'); ap.add_argument('out'); ap.add_argument('items', nargs='+')
ap.add_argument('--ranges', default='all=0:100000'); ap.add_argument('--skip', default='')
ap.add_argument('--tune-ref', type=float, default=13.0)
ap.add_argument('--ref-audio', default=None)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
F = json.load(open(a.feat)); rn = F['notes']
ref_audio = a.ref_audio or os.path.join(os.path.dirname(os.path.dirname(EMU)), F['audio'])
skip = {int(s) for s in a.skip.split(',') if s}
ranges = [(r.split('=')[0], [int(v) for v in r.split('=')[1].split(':')]) for r in a.ranges.split(',')]
items = [s.split('=', 1) for s in a.items]
onset_p = os.path.join(a.out, 'onset.json')
subprocess.run([sys.executable, os.path.join(EMU, 'fast', 'onset_profile.py'), a.feat, onset_p, f'REF={ref_audio}']
               + [f'{n}={w}' for n, w in items] + ['--tune-ref', str(a.tune_ref)], capture_output=True, check=True)
O = json.load(open(onset_p))['res']
REF = {o['i']: o for o in O['REF']}
lr = np.array([n['mean_db'] for n in rn], float)
out = {}
for name, wav in items:
    fp = os.path.join(a.out, f'{name}_feat.json')
    if not os.path.exists(fp):
        subprocess.run([sys.executable, os.path.join(EMU, 'ref_features.py'), wav, a.clean, fp], capture_output=True, check=True)
    X = json.load(open(fp))['notes']
    lx = np.array([np.nan if n['mean_db'] is None else n['mean_db'] for n in X], float)
    off = np.nanmedian(lx - lr); lev_err = lx - off - lr
    G = {o['i']: o for o in O[name]}
    cm = np.array([np.nan if n.get('cents_med') is None else n['cents_med'] for n in X], float)
    dr = np.array([(n.get('trans') or {}).get('dip_db', np.nan) for n in rn[1:]], float)
    dx = np.array([(n.get('trans') or {}).get('dip_db', np.nan) if n.get('trans') else np.nan for n in X[1:]], float)
    res = {'level_err_rms_db': round(float(np.sqrt(np.nanmean(lev_err ** 2))), 2), 'level_offset_db': round(float(off), 1),
           'pitch_ok': f"{int(np.sum(np.abs(cm) < 50))}/{len(cm)}", 'sep_med_db': round(float(np.nanmedian(dx)), 1),
           'sep_ref_db': round(float(np.nanmedian(dr)), 1), 'per_note': {}}
    for rname, (i0, i1) in ranges:
        ks = [k for k in sorted(G) if i0 <= k < i1 and k not in skip]
        e = []
        for k in ks:
            g, r = G[k].get('arr_ms'), REF[k].get('arr_ms')
            if g is None or r is None:
                continue
            e.append(g - r)
        e = np.array(e, float); med = float(np.median(e))
        sel = lambda key, src=G: [src[k][key] for k in ks if src[k].get(key) is not None]
        le = lev_err[[k for k in ks if k < len(lev_err)]]
        res[rname] = {'n': int(len(e)), 'arr_med': round(med), 'arr_mad': round(float(np.median(np.abs(e - med)))),
                      'arr_p10': round(float(np.percentile(e, 10))), 'arr_p90': round(float(np.percentile(e, 90))),
                      'late80': int(np.sum(np.abs(e) > 80)),
                      'hf_jump': round(float(np.median(sel('hf_jump'))), 1), 'early_db': round(float(np.median(sel('early_db'))), 1),
                      'dip_db': round(float(np.median(sel('dip_db'))), 1), 'ghost': round(float(np.median(sel('ghost'))), 3),
                      'level_rms': round(float(np.sqrt(np.nanmean(le ** 2))), 2)}
        if name == items[0][0]:
            out.setdefault('REF', {})[rname] = {'hf_jump': round(float(np.median(sel('hf_jump', REF))), 1),
                                                'early_db': round(float(np.median(sel('early_db', REF))), 1),
                                                'dip_db': round(float(np.median(sel('dip_db', REF))), 1),
                                                'ghost': round(float(np.median(sel('ghost', REF))), 3)}
    for k in sorted(G):
        res['per_note'][k] = {'arr_err': None if G[k].get('arr_ms') is None or REF[k].get('arr_ms') is None else G[k]['arr_ms'] - REF[k]['arr_ms'],
                              'lev_err': None if not np.isfinite(lev_err[k]) else round(float(lev_err[k]), 1),
                              'dip': G[k].get('dip_db'), 'dip_ref': REF[k].get('dip_db'), 'hf': G[k].get('hf_jump'), 'hf_ref': REF[k].get('hf_jump')}
    out[name] = res
json.dump(out, open(os.path.join(a.out, 'metrics.json'), 'w'), indent=1)
for rname, _ in ranges:
    print(f'\n### {rname}')
    print('| | llegada MAD / p10 / p90 / >80 ms | ráfaga arco | inicio | bache | aperiod. | nivel rms |')
    print('|---|---|---|---|---|---|---|')
    r = out['REF'][rname]
    print(f"| REF | — | {r['hf_jump']} | {r['early_db']} | {r['dip_db']} | {r['ghost']} | — |")
    for name, _ in items:
        m = out[name][rname]
        print(f"| {name} | {m['arr_mad']} / {m['arr_p10']} / {m['arr_p90']} / {m['late80']} de {m['n']} | {m['hf_jump']} | {m['early_db']} | {m['dip_db']} | {m['ghost']} | {m['level_rms']} |")
print('\nlevel rms (all notes):', {n: out[n]['level_err_rms_db'] for n, _ in items})
print('pitch ok (+-50 c):', {n: out[n]['pitch_ok'] for n, _ in items})
print('separation between notes, median dB (ref %s):' % out[items[0][0]]['sep_ref_db'], {n: out[n]['sep_med_db'] for n, _ in items})
print('arrival median ms:', {n: {r: out[n][r]['arr_med'] for r, _ in ranges} for n, _ in items})
