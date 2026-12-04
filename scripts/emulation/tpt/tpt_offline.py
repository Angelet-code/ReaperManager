"""Step 1 of the SSO trumpet study: which notes of a trumpet render jump in level or timbre against their neighbours
(beyond what the reference does), and what MIDI sits under each of them.

usage: tpt_offline.py MIDI_ROWS.json REN_FEAT.json REF_FEAT.json REN_NOTES.json REF_NOTES.json OUT.json [--md OUT.md]
  MIDI_ROWS  midi_stats.py --json of the track (per note: vel, kind, overlap, CC1/11/21 at onset / inside the note)
  REN_FEAT / REF_FEAT  ref_features_informed.py features of render / reference (mean_db = harmonic energy of the line)
  REN_NOTES / REF_NOTES  render_notes.py rows of render / reference (bright_db, acc_db, dip_db, rises)
Per note (only notes whose window is >= 0.2 s):
  lev_err   render minus reference level (harmonic energy), global median removed
  lev_jump  lev_err minus the mean lev_err of the two neighbours  -> "de repente muy suave" if <= -4 dB
  br_err / br_jump  the same for pitch-normalised brightness      -> "rompe / metálica" if br_jump >= +5 dB
  acc_x     attack accent of the render minus that of the reference -> "rompe al atacar" if >= +6 dB
  dip       deepest 30 ms dip inside the body (render), reference dip > -4 -> "bache dentro" if <= -6 dB
MIDI tags: CC1 band of the body (<=40 bottom, 41-80 plateau, 81-100 layer change, >100 bright layer), CC1 range
inside the sounding note (>= 30 = crosses layers inside the note), CC1 jump from the previous note (>= 30),
velocity zone (attack 1-9 tenuto / 10-123 staccato / 124+ marcato; overlap 1-84 slur / 85+ tongued), CC21 <= 9
(flutter) or crossing 39/40 or 64/65 inside the note, CC11 range inside the note (>= 40) / max step (>= 20).
"""
import json, argparse
import numpy as np

ap = argparse.ArgumentParser()
for k in ('midi', 'ren_feat', 'ref_feat', 'ren_notes', 'ref_notes', 'out'):
    ap.add_argument(k)
ap.add_argument('--md', default=None)
ap.add_argument('--instr', default='sso', choices=['sso', 'swam'], help='swam: CC11 = dynamics, CC1 = vibrato depth, overlapped velocity = portamento time')
a = ap.parse_args()
M = json.load(open(a.midi))
RF = json.load(open(a.ren_feat))['notes']; FF = json.load(open(a.ref_feat))['notes']
RN = json.load(open(a.ren_notes)); FN = json.load(open(a.ref_notes))
N = len(M)
assert N == len(RF) == len(FF) == len(RN) == len(FN)

win = np.array([min(FF[k]['t'] + FF[k]['dur'], FF[k + 1]['t'] if k + 1 < N else 1e9) - FF[k]['t'] for k in range(N)])
ok = win >= 0.2
le = np.array([RF[k]['mean_db'] - FF[k]['mean_db'] for k in range(N)])
le -= np.median(le[ok])
be = np.array([RN[k]['bright_db'] - FN[k]['bright_db'] for k in range(N)])
be -= np.median(be[ok])


def jump(e):
    out = np.full(N, np.nan)
    for k in range(N):
        if not ok[k]:
            continue
        nb = [e[j] for j in (k - 1, k + 1) if 0 <= j < N and ok[j]]
        if nb:
            out[k] = e[k] - np.mean(nb)
    return out


lj = jump(le); bj = jump(be)
acc_x = np.array([RN[k]['acc_db'] - FN[k]['acc_db'] for k in range(N)])
def rows_sym(k, m, tags, band, vz):
    v = m['vel']; c1 = m['cc1_mean']
    sym = []
    if ok[k] and lj[k] <= -4:
        sym.append(f'suave de golpe {lj[k]:+.1f} dB')
    if ok[k] and lj[k] >= 4:
        sym.append(f'fuerte de golpe {lj[k]:+.1f} dB')
    if ok[k] and bj[k] >= 5:
        sym.append(f'brillo +{bj[k]:.1f} dB (rompe)')
    if ok[k] and bj[k] <= -5:
        sym.append(f'apagada {bj[k]:+.1f} dB')
    if acc_x[k] >= 6:
        sym.append(f'ataque +{acc_x[k]:.1f} dB sobre REF')
    if ok[k] and RN[k]['dip_db'] <= -6 and FN[k]['dip_db'] > -4:
        sym.append(f"bache {RN[k]['dip_db']:+.1f} dB")
    rows.append({'i': k, 't': FF[k]['t'], 'pitch': m['pitch'], 'win': round(float(win[k]), 3), 'kind': m['kind'], 'vel': v, 'vel_zone': vz,
                 'overlap': m['overlap'], 'cc1_mean': c1, 'cc1_min': m['cc1_min'], 'cc1_max': m['cc1_max'], 'cc1_band': band,
                 'cc11_min': m['cc11_min'], 'cc11_max': m['cc11_max'], 'cc21_min': m.get('cc21_min'), 'cc21_max': m.get('cc21_max'),
                 'lev_err': round(float(le[k]), 2), 'lev_jump': None if np.isnan(lj[k]) else round(float(lj[k]), 2),
                 'br_err': round(float(be[k]), 2), 'br_jump': None if np.isnan(bj[k]) else round(float(bj[k]), 2),
                 'acc_x': round(float(acc_x[k]), 2), 'dip': RN[k]['dip_db'], 'sym': sym, 'tags': tags})


rows = []
for k in range(N):
    m = M[k]
    tags = []
    c1 = m['cc1_mean']
    if a.instr == 'swam':
        c11 = m['cc11_mean']
        band = f'CC11 {c11:.0f}'
        if k and abs(c11 - M[k - 1]['cc11_mean']) >= 20:
            tags.append(f"salto CC11 {M[k-1]['cc11_mean']:.0f}->{c11:.0f}")
        if m['cc11_max'] - m['cc11_min'] >= 40:
            tags.append(f"CC11 rango {m['cc11_min']:.0f}-{m['cc11_max']:.0f}")
        if m['cc11_maxstep'] >= 20:
            tags.append(f"CC11 escalón {m['cc11_maxstep']:.0f}")
        if m['cc1_max'] >= 40:
            tags.append(f"vibrato CC1 {m['cc1_max']:.0f} (>=17 c)")
        if m['cc1_max'] - m['cc1_min'] >= 15:
            tags.append(f"vibrato cambia dentro CC1 {m['cc1_min']:.0f}-{m['cc1_max']:.0f}")
        v = m['vel']
        if m['kind'] == 'attack' or (m['overlap'] is not None and m['overlap'] < 0):
            vz = 'ataque'; tags.append(f'ataque vel {v}')
        else:
            vz = 'ligado'
            if v < 70:
                tags.append(f'ligado vel {v} (portamento {"40-80" if v < 40 else "15-45"} ms)')
        rows_sym(k, m, tags, band, vz)
        continue

    band = 'bajo<=40' if c1 <= 40 else ('meseta41-80' if c1 <= 80 else ('cambio81-100' if c1 <= 100 else 'brillante>100'))
    if m['cc1_max'] - m['cc1_min'] >= 30:
        tags.append(f"CC1 cruza dentro ({m['cc1_min']:.0f}-{m['cc1_max']:.0f})")
    if k and abs(c1 - M[k - 1]['cc1_mean']) >= 30:
        tags.append(f"salto CC1 {M[k-1]['cc1_mean']:.0f}->{c1:.0f}")
    if c1 <= 40:
        tags.append(f'CC1 bajo {c1:.0f}')
    if c1 > 100:
        tags.append(f'CC1 capa brillante {c1:.0f}')
    v = m['vel']
    if m['kind'] == 'attack' or (m['overlap'] is not None and m['overlap'] < 0):
        vz = 'tenuto' if v <= 9 else ('staccato' if v <= 123 else 'marcato')
        tags.append(f'ataque vel {v} = {vz}')
    else:
        vz = 'ligado' if v <= 84 else 'picado'
    if m['cc21_min'] <= 9:
        tags.append('CC21<=9 frullato')
    for th in (40, 65):
        if m['cc21_min'] < th <= m['cc21_max']:
            tags.append(f"CC21 cruza {th - 1}/{th} ({m['cc21_min']:.0f}-{m['cc21_max']:.0f})")
    if m['cc11_max'] - m['cc11_min'] >= 40:
        tags.append(f"CC11 rango {m['cc11_min']:.0f}-{m['cc11_max']:.0f}")
    if m['cc11_maxstep'] >= 20:
        tags.append(f"CC11 escalón {m['cc11_maxstep']:.0f}")
    rows_sym(k, m, tags, band, vz)


flag = [r for r in rows if r['sym']]
# attribution: how often each MIDI cause sits under a symptom vs under a clean note
def has(r, s):
    return any(t.startswith(s) for t in r['tags'])
causes = ['CC1 cruza dentro', 'salto CC1', 'CC1 bajo', 'CC1 capa brillante', 'ataque vel', 'CC21 cruza', 'CC21<=9', 'CC11 rango', 'CC11 escalón'] if a.instr == 'sso' else [
    'salto CC11', 'CC11 rango', 'CC11 escalón', 'vibrato CC1', 'vibrato cambia', 'ataque vel', 'ligado vel']
clean = [r for r in rows if not r['sym'] and ok[r['i']]]
attr = {c: {'con_sintoma': sum(has(r, c) for r in flag), 'sin_sintoma': sum(has(r, c) for r in clean)} for c in causes}
lv = lj[ok]; bv = bj[ok]
summary = {'notes': N, 'notes_ge_0.2s': int(ok.sum()), 'flagged': len(flag),
           'suave_de_golpe': sum(1 for r in flag if any(s.startswith('suave') for s in r['sym'])),
           'brillo_rompe': sum(1 for r in flag if any(s.startswith('brillo') for s in r['sym'])),
           'apagada': sum(1 for r in flag if any(s.startswith('apagada') for s in r['sym'])),
           'ataque_fuerte': sum(1 for r in flag if any(s.startswith('ataque') for s in r['sym'])),
           'bache': sum(1 for r in flag if any(s.startswith('bache') for s in r['sym'])),
           'lev_jump_abs_med_p90': [round(float(np.nanmedian(np.abs(lv))), 2), round(float(np.nanpercentile(np.abs(lv), 90)), 2)],
           'br_jump_abs_med_p90': [round(float(np.nanmedian(np.abs(bv))), 2), round(float(np.nanpercentile(np.abs(bv), 90)), 2)],
           'lev_err_rms': round(float(np.sqrt(np.mean(le[ok] ** 2))), 2), 'br_err_rms': round(float(np.sqrt(np.mean(be[ok] ** 2))), 2),
           'attribution': attr}
json.dump({'summary': summary, 'rows': rows}, open(a.out, 'w'), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False))
if a.md:
    L = ['| # | t (s) | nota | tipo/vel | CC1 cuerpo (rango) | CC11 rango | CC21 | síntoma | MIDI debajo |', '|---|---|---|---|---|---|---|---|---|']
    names = ['Do', 'Do#', 'Re', 'Mib', 'Mi', 'Fa', 'Fa#', 'Sol', 'Lab', 'La', 'Sib', 'Si']
    for r in flag:
        nm = f"{names[r['pitch'] % 12]}{r['pitch'] // 12 - 1}"
        L.append(f"| {r['i']} | {r['t']:.2f} | {nm} | {r['kind']} {r['vel']} | {r['cc1_mean']:.0f} ({r['cc1_min']:.0f}–{r['cc1_max']:.0f}) | "
                 f"{r['cc11_min']:.0f}–{r['cc11_max']:.0f} | {'—' if r['cc21_min'] is None else format(r['cc21_min'], '.0f') + '–' + format(r['cc21_max'], '.0f')} | {'; '.join(r['sym'])} | {'; '.join(r['tags']) or '—'} |")
    open(a.md, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
