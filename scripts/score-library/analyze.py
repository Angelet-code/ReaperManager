"""Orchestration features of one score (MusicXML) -> plain dict.

Everything is measured on the written score: sounding pitches, who plays with whom, how chords are spread,
which instruments are present at each written dynamic, who carries the annotated main line and who doubles
it. No audio. Run with `python -I`.

Vocabulary used in the output
  code     canonical instrument: picc fl ob eh cl bcl bn cbn hn tpt tbn tba timp perc harp kbd vn1 vn2 va vc cb
  level    written dynamic in force: 1=pp 2=p 3=mp 4=mf 5=f 6=ff 7=fff (0=ppp); class soft<=2, mid 3-4, loud>=5
  offset   semitones from A to B (B minus A); doubling offsets are multiples of 12
"""
from __future__ import annotations

import os
import sys
from collections import Counter, defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mxl  # noqa: E402
import hauptstimme  # noqa: E402

TPQ = 10080  # ticks per quarter: divisible by 2^5, 3^2, 5, 7


def tick(fr) -> int:
    return int(round(float(fr) * TPQ))


def dyn_class(level):
    if level is None or level < 0:
        return "none"
    return "soft" if level <= 2 else ("mid" if level <= 4 else "loud")


LEVEL_NAME = {0: "ppp", 1: "pp", 2: "p", 3: "mp", 4: "mf", 5: "f", 6: "ff", 7: "fff"}

_TEMPLATES = {
    "maj": (0, 4, 7), "min": (0, 3, 7), "dim": (0, 3, 6), "aug": (0, 4, 8),
    "dom7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "min7": (0, 3, 7, 10), "hdim7": (0, 3, 6, 10),
    "dim7": (0, 3, 6, 9), "dom7no5": (0, 4, 10),
}
_MEMBER = {0: "R", 3: "3", 4: "3", 6: "5", 7: "5", 8: "5", 9: "7", 10: "7", 11: "7"}
CHORDS = {}
for _q, _ivs in _TEMPLATES.items():
    for _r in range(12):
        CHORDS.setdefault(frozenset((_r + i) % 12 for i in _ivs), []).append((_r, _q))


def identify_chord(pcs: frozenset, bass_pc: int):
    """Exact pitch-class-set match. Symmetric chords (aug, dim7) take the bass as root."""
    cands = CHORDS.get(pcs)
    if not cands:
        return None
    if len(cands) > 1:
        for r, q in cands:
            if r == bass_pc:
                return r, q
        return None
    return cands[0]


def band(midi: int) -> str:
    """Register band of a pitch by octave (C-based): '1' = C1..B1 ... '6' = C6 and above."""
    o = midi // 12 - 1
    return str(max(1, min(6, o)))


def wq(values, weights, qs):
    """Weighted quantiles."""
    if len(values) == 0:
        return [None] * len(qs)
    v = np.asarray(values, dtype=float)
    w = np.asarray(weights, dtype=float)
    order = np.argsort(v)
    v, w = v[order], w[order]
    c = np.cumsum(w)
    if c[-1] <= 0:
        return [None] * len(qs)
    return [float(v[min(len(v) - 1, int(np.searchsorted(c, q * c[-1])))]) for q in qs]


def _j(counter):
    """Counter with tuple keys -> dict with 'a|b|c' keys, values rounded."""
    out = {}
    for k, v in counter.items():
        key = "|".join(str(x) for x in k) if isinstance(k, tuple) else str(k)
        out[key] = round(float(v), 3)
    return out


def analyze(path: str, annotation_base: str | None = None, passages: bool = True) -> dict:
    score = mxl.parse(path)
    codes = mxl.instrument_codes(score)
    nparts = len(score.parts)
    fam = [mxl.FAMILY.get(c, "?") for c in codes]
    # player number inside each code, in score order
    seen = Counter()
    player = []
    for c in codes:
        seen[c] += 1
        player.append(seen[c])

    rows = []
    for p in score.parts:
        for n in p.notes:
            if n.midi is None or n.grace or n.dur <= 0:
                continue
            lv = mxl.DYN_LEVEL.get(n.dyn, -1) if n.dyn else -1
            rows.append((p.index, tick(n.onset), tick(n.onset + n.dur), n.midi, lv, int(n.pizz),
                         int(n.trem > 0), int(n.in_slur), int("staccato" in n.artic or "staccatissimo" in n.artic
                                                              or "spiccato" in n.artic)))
    total_q = float(score.total)
    out = {
        "path": path.replace("\\", "/"), "title": score.title, "composer": score.composer,
        "parts": [{"name": p.name, "code": codes[p.index], "player": player[p.index]} for p in score.parts],
        "bars": len(score.measures), "quarters": round(total_q, 3),
        "time_sigs": sorted({f"{m.time_sig[0]}/{m.time_sig[1]}" for m in score.measures if m.time_sig}),
        "key_fifths": next((m.key_fifths for m in score.measures if m.key_fifths is not None), None),
        "tempos": [(round(float(t), 2), round(b, 1)) for t, b in score.tempos][:40],
        "tempo_words": [(round(float(t), 2), w) for t, w in score.tempo_words][:40],
        "notes": len(rows),
    }
    if not rows:
        out["empty"] = True
        return out

    a = np.array(rows, dtype=np.int64)
    n_part, n_on, n_off, n_midi, n_lv, n_pizz, n_trem, n_slur, n_stacc = a.T
    dur_q = (n_off - n_on) / TPQ

    # --- per-code basics ---------------------------------------------------------------------------------
    code_arr = np.array(codes)
    per_code = {}
    for c in sorted(set(codes), key=lambda c: mxl.SCORE_ORDER.index(c) if c in mxl.SCORE_ORDER else 99):
        idx = np.isin(n_part, [i for i in range(nparts) if codes[i] == c])
        if not idx.any():
            continue
        m, w, lv = n_midi[idx], dur_q[idx], n_lv[idx]
        ent = {
            "players": int(sum(1 for x in codes if x == c)), "notes": int(idx.sum()),
            "sounding_q": round(float(w.sum()), 2),
            "pitch": [int(m.min())] + [int(x) for x in wq(m, w, (0.05, 0.25, 0.5, 0.75, 0.95))] + [int(m.max())],
            "note_len_q": [round(x, 3) for x in wq(w, np.ones_like(w), (0.25, 0.5, 0.75))],
            "pizz": round(float(n_pizz[idx].mean()), 4), "trem": round(float(n_trem[idx].mean()), 4),
            "slurred": round(float(n_slur[idx].mean()), 4), "stacc": round(float(n_stacc[idx].mean()), 4),
        }
        for cls, sel in (("soft", (lv >= 0) & (lv <= 2)), ("loud", lv >= 5)):
            if sel.sum() >= 20:
                ent[f"pitch_{cls}"] = [int(x) for x in wq(m[sel], w[sel], (0.05, 0.5, 0.95))]
        hist = np.bincount(m, weights=w, minlength=128)
        ent["pitch_hist"] = {str(i): round(float(hist[i]), 2) for i in np.nonzero(hist)[0]}
        per_code[c] = ent
    out["codes"] = per_code

    # --- slices -----------------------------------------------------------------------------------------
    bounds = np.unique(np.concatenate([n_on, n_off]))
    s0 = np.searchsorted(bounds, n_on)
    s1 = np.searchsorted(bounds, n_off)
    rep = s1 - s0
    tot = int(rep.sum())
    note_of_cell = np.repeat(np.arange(len(a)), rep)
    starts = np.cumsum(rep) - rep
    cell_slice = np.repeat(s0, rep) + (np.arange(tot) - np.repeat(starts, rep))
    order = np.argsort(cell_slice, kind="stable")
    cell_slice = cell_slice[order]
    note_of_cell = note_of_cell[order]
    nsl = len(bounds) - 1
    cut = np.searchsorted(cell_slice, np.arange(nsl + 1))
    sl_w = np.diff(bounds) / TPQ
    meas_start = np.array([tick(m.start) for m in score.measures], dtype=np.int64)
    sl_bar = np.clip(np.searchsorted(meas_start, bounds[:-1], side="right") - 1, 0, len(score.measures) - 1)

    spacing = Counter()          # (band of lower note, interval capped at 24) -> quarters
    by_level = defaultdict(lambda: {"q": 0.0, "players": 0.0, "span": 0.0, "low": 0.0, "high": 0.0,
                                    "distinct": 0.0, "fam": Counter(), "code": Counter()})
    chord_member = Counter()     # (quality, member) -> instrument-quarters
    chord_member_fam = Counter()  # (family, member)
    chord_bass = Counter()       # (quality, bass member)
    chord_top = Counter()        # (quality, top member)
    chord_third_inv = Counter()  # (quality, bass member, 'doubled'|'single'|'absent' for the third)
    chord_q = Counter()          # quality -> quarters
    bass_code = Counter()        # code holding the lowest pitch (texture >= 4 players)
    top_code = Counter()
    pair_iv = Counter()          # (code, interval player1 - player2) -> quarters, codes with 2 players sounding
    adj_iv = Counter()           # ('vn1>vn2', interval) -> quarters
    wind_pairs = Counter()       # ('fl/ob', pattern, shared) -> quarters
    unison_q = 0.0               # >= 3 players, one pitch class
    multi_q = 0.0                # >= 3 players sounding
    sl_players = np.zeros(nsl, dtype=np.int32)
    sl_level = np.full(nsl, -1.0)
    sl_low = np.zeros(nsl, dtype=np.int32)
    sl_high = np.zeros(nsl, dtype=np.int32)
    sl_top = {}                  # slice -> {part: top pitch}
    ADJ = (("vn1", "vn2"), ("vn2", "va"), ("va", "vc"), ("vc", "cb"))
    WP = (("fl", "ob"), ("fl", "cl"), ("ob", "cl"), ("cl", "bn"), ("ob", "bn"), ("hn", "bn"), ("cl", "hn"),
          ("tpt", "hn"), ("hn", "tbn"), ("tpt", "tbn"))

    for s in range(nsl):
        lo, hi = cut[s], cut[s + 1]
        if lo == hi:
            continue
        w = float(sl_w[s])
        ni = note_of_cell[lo:hi]
        ps = n_part[ni]
        ms = n_midi[ni]
        lv = n_lv[ni]
        tops = {}
        for p_, m_ in zip(ps.tolist(), ms.tolist()):
            if m_ > tops.get(p_, -1):
                tops[p_] = m_
        sl_top[s] = tops
        nplay = len(tops)
        sl_players[s] = nplay
        known = lv[lv >= 0]
        level = float(np.median(known)) if len(known) else -1.0
        sl_level[s] = level
        mlow, mhigh = int(ms.min()), int(ms.max())
        sl_low[s], sl_high[s] = mlow, mhigh
        distinct = sorted(set(ms.tolist()))
        if level >= 0:
            b = by_level[int(round(level))]
            b["q"] += w
            b["players"] += w * nplay
            b["span"] += w * (mhigh - mlow)
            b["low"] += w * mlow
            b["high"] += w * mhigh
            b["distinct"] += w * len(distinct)
            for f_ in {fam[p_] for p_ in tops}:
                b["fam"][f_] += w
            for c_ in {codes[p_] for p_ in tops}:
                b["code"][c_] += w
        if nplay >= 3:
            multi_q += w
            pcs = frozenset(m_ % 12 for m_ in distinct)
            if len(pcs) == 1:
                unison_q += w
            if nplay >= 4:
                for p_, m_ in tops.items():
                    if m_ == mhigh:
                        top_code[codes[p_]] += w
                lows = {}
                for p_, m_ in zip(ps.tolist(), ms.tolist()):
                    if m_ == mlow:
                        lows[p_] = 1
                for p_ in lows:
                    bass_code[codes[p_]] += w
            if len(distinct) >= 3:
                for x, y in zip(distinct, distinct[1:]):
                    spacing[(band(x), min(24, y - x))] += w
                ch = identify_chord(pcs, mlow % 12)
                if ch:
                    root, q = ch
                    chord_q[q] += w
                    memb = Counter()
                    for p_, m_ in zip(ps.tolist(), ms.tolist()):
                        mb = _MEMBER.get((m_ - root) % 12, "?")
                        memb[mb] += 1
                        chord_member[(q, mb)] += w
                        chord_member_fam[(fam[p_], mb)] += w
                    chord_bass[(q, _MEMBER.get((mlow - root) % 12, "?"))] += w
                    chord_top[(q, _MEMBER.get((mhigh - root) % 12, "?"))] += w
                    if q in ("maj", "min"):
                        n3 = memb.get("3", 0)
                        chord_third_inv[(q, _MEMBER.get((mlow - root) % 12, "?"),
                                         "absent" if n3 == 0 else ("single" if n3 == 1 else "doubled"))] += w
        # pairs of the same instrument, adjacent strings, wind pairs
        bycode = defaultdict(list)
        for p_, m_ in tops.items():
            bycode[codes[p_]].append((player[p_], m_))
        for c_, lst in bycode.items():
            if len(lst) == 2 and fam[next(i for i in range(nparts) if codes[i] == c_)] in ("ww", "br"):
                lst.sort()
                pair_iv[(c_, max(-24, min(24, lst[0][1] - lst[1][1])))] += w
        for up, dn in ADJ:
            if up in bycode and dn in bycode and len(bycode[up]) == 1 and len(bycode[dn]) == 1:
                adj_iv[(f"{up}>{dn}", max(-12, min(36, bycode[up][0][1] - bycode[dn][0][1])))] += w
        for A, B in WP:
            if A in bycode and B in bycode and len(bycode[A]) == 2 and len(bycode[B]) == 2:
                pa = sorted((m_ for _, m_ in bycode[A]), reverse=True)
                pb = sorted((m_ for _, m_ in bycode[B]), reverse=True)
                if pa[0] == pa[1] or pb[0] == pb[1]:
                    continue  # one pair in unison: not a four-note voicing
                tagged = sorted([(m_, 0, "A") for m_ in pa] + [(m_, 1, "B") for m_ in pb],
                                key=lambda x: (-x[0], x[1]))
                pattern = "".join(t[2] for t in tagged)
                shared = len(set(pa) & set(pb))
                wind_pairs[(f"{A}/{B}", pattern, shared)] += w

    out["texture"] = {
        "unison_share": round(unison_q / multi_q, 4) if multi_q else 0,
        "multi_q": round(multi_q, 2),
        "bass_code": _j(bass_code), "top_code": _j(top_code),
    }
    out["spacing"] = _j(spacing)
    out["by_level"] = {
        str(k): {"q": round(v["q"], 2), "players": round(v["players"] / v["q"], 2),
                 "span": round(v["span"] / v["q"], 2), "low": round(v["low"] / v["q"], 2),
                 "high": round(v["high"] / v["q"], 2), "distinct": round(v["distinct"] / v["q"], 2),
                 "fam": {f_: round(x / v["q"], 4) for f_, x in v["fam"].items()},
                 "code": {c_: round(x / v["q"], 4) for c_, x in v["code"].items()}}
        for k, v in sorted(by_level.items()) if v["q"] > 0}
    out["chords"] = {"q": _j(chord_q), "member": _j(chord_member), "member_fam": _j(chord_member_fam),
                     "bass": _j(chord_bass), "top": _j(chord_top), "third": _j(chord_third_inv)}
    out["pair_intervals"] = _j(pair_iv)
    out["adjacent_strings"] = _j(adj_iv)
    out["wind_pairs"] = _j(wind_pairs)

    # --- melodic doubling between parts -----------------------------------------------------------------
    attacks = [defaultdict(list) for _ in range(nparts)]
    notedur = [dict() for _ in range(nparts)]
    for p_, on, off, m_ in zip(n_part.tolist(), n_on.tolist(), n_off.tolist(), n_midi.tolist()):
        attacks[p_][on].append(m_)
        if m_ >= max(attacks[p_][on]):
            notedur[p_][on] = (off - on) / TPQ
    onsets = [sorted(d) for d in attacks]
    topat = [{t: max(v) for t, v in d.items()} for d in attacks]
    doubling = Counter()       # (codeA, codeB, label) -> quarters of A doubled by B
    doubling_n = Counter()
    doubling_strict = Counter()
    line_q = Counter()         # code -> quarters of its notes (denominator)
    for p_ in range(nparts):
        line_q[codes[p_]] += sum(notedur[p_].values())

    def close(run, A, B, label):
        cnt, pitches, dq, first, last = run
        need = 3 if label.lstrip("+-").isdigit() and int(label) % 12 == 0 else 4
        if cnt >= need and len(pitches) >= 2:
            key = (codes[A], codes[B], label)
            doubling[key] += dq
            doubling_n[key] += cnt
            ob = onsets[B]
            i0 = np.searchsorted(ob, first)
            i1 = np.searchsorted(ob, last, side="right")
            if i1 - i0 == cnt:
                doubling_strict[key] += dq

    for A in range(nparts):
        if not onsets[A]:
            continue
        for B in range(nparts):
            if A == B or not onsets[B]:
                continue
            atB = attacks[B]
            runs = {}
            for t in onsets[A]:
                pa = topat[A][t]
                labels = set()
                pbs = atB.get(t)
                if pbs:
                    for pb in pbs:
                        d = pb - pa
                        ad = abs(d) % 12
                        if ad == 0 and abs(d) <= 36:
                            labels.add(f"{d:+d}" if d else "0")
                        elif ad in (3, 4):
                            labels.add("+3rd" if d > 0 else "-3rd")
                        elif ad in (8, 9):
                            labels.add("+6th" if d > 0 else "-6th")
                for k in [k for k in runs if k not in labels]:
                    close(runs.pop(k), A, B, k)
                dq = notedur[A].get(t, 0.0)
                for k in labels:
                    r = runs.get(k)
                    if r is None:
                        runs[k] = [1, {pa}, dq, t, t]
                    else:
                        r[0] += 1
                        r[1].add(pa)
                        r[2] += dq
                        r[4] = t
            for k, r in runs.items():
                close(r, A, B, k)
    out["doubling"] = {"q": _j(doubling), "n": _j(doubling_n), "strict_q": _j(doubling_strict),
                       "line_q": _j(line_q)}

    # --- annotated main line (Hauptstimme) ---------------------------------------------------------------
    segs = hauptstimme.melody_segments(score, annotation_base) if annotation_base else []
    mel = None
    seg_ticks = []
    if segs:
        mel = {"carrier_q": Counter(), "carrier_level": Counter(), "combo": Counter(), "doubler": Counter(),
               "top_share": Counter(), "clear_above": [], "clear_below": [], "pitch": defaultdict(list),
               "rel_level": Counter(), "n_doublers": Counter(), "accomp_players": defaultdict(list)}
        bounds_l = bounds
        for (st, en, part, label) in segs:
            t0, t1 = tick(st), tick(en)
            seg_ticks.append((t0, t1, part))
            on_m = [t for t in onsets[part] if t0 <= t < t1]
            if len(on_m) < 2:
                continue
            c_m = codes[part]
            dq = sum(notedur[part].get(t, 0.0) for t in on_m)
            mel["carrier_q"][c_m] += dq
            lvs = n_lv[(n_part == part) & (n_on >= t0) & (n_on < t1)]
            lvs = lvs[lvs >= 0]
            mlv = int(np.median(lvs)) if len(lvs) else -1
            mel["carrier_level"][(c_m, dyn_class(mlv))] += dq
            doublers = []
            for B in range(nparts):
                if B == part or not onsets[B]:
                    continue
                cnt = Counter()
                for t in on_m:
                    pbs = attacks[B].get(t)
                    if not pbs:
                        continue
                    pa = topat[part][t]
                    for d in {pb - pa for pb in pbs}:
                        if d % 12 == 0 and abs(d) <= 36:
                            cnt[d] += 1
                if cnt:
                    k, c = cnt.most_common(1)[0]
                    if c >= max(3, 0.6 * len(on_m)):
                        doublers.append((B, k))
            dset = {B for B, _ in doublers}
            for cB, k in {(codes[B], k) for B, k in doublers}:   # two flutes at the octave count once
                mel["doubler"][(c_m, cB, f"{k:+d}" if k else "0", dyn_class(mlv))] += dq
            combo = "+".join(sorted({f"{codes[B]}{k:+d}" if k else f"{codes[B]}=" for B, k in doublers},
                                    key=lambda x: x))
            mel["combo"][(c_m, dyn_class(mlv), combo or "alone")] += dq
            mel["n_doublers"][(dyn_class(mlv), min(8, len(doublers)))] += dq
            # register relation to the accompaniment, slice by slice
            i0 = int(np.searchsorted(bounds_l, t0, side="left"))
            i1 = int(np.searchsorted(bounds_l, t1, side="left"))
            acc_lv = []
            for s in range(i0, min(i1, nsl)):
                tp = sl_top.get(s)
                if not tp or part not in tp:
                    continue
                w = float(sl_w[s])
                pm = tp[part]
                mel["pitch"][c_m].append((pm, w))
                lo, hi = cut[s], cut[s + 1]
                ni = note_of_cell[lo:hi]
                others = [(int(n_midi[i]), int(n_lv[i])) for i in ni
                          if n_part[i] != part and n_part[i] not in dset]
                if not others:
                    mel["top_share"][(c_m, "alone")] += w
                    continue
                op = [o for o, _ in others]
                acc_lv += [l for _, l in others if l >= 0]
                above = [o for o in op if o > pm]
                below = [o for o in op if o < pm]
                mel["top_share"][(c_m, "top" if not above else "inside")] += w
                if above:
                    mel["clear_above"].append((min(above) - pm, w))
                if below:
                    mel["clear_below"].append((pm - max(below), w))
                mel["accomp_players"][dyn_class(mlv)].append(
                    (len({int(n_part[i]) for i in ni if n_part[i] != part and n_part[i] not in dset}), w))
            if mlv >= 0 and acc_lv:
                mel["rel_level"][max(-4, min(4, mlv - int(np.median(acc_lv))))] += dq
        out["melody"] = {
            "carrier_q": _j(mel["carrier_q"]), "carrier_level": _j(mel["carrier_level"]),
            "combo": _j(mel["combo"]), "doubler": _j(mel["doubler"]), "top_share": _j(mel["top_share"]),
            "n_doublers": _j(mel["n_doublers"]), "rel_level": _j(mel["rel_level"]),
            "clear_above": [round(x, 1) if x is not None else None
                            for x in wq([v for v, _ in mel["clear_above"]], [w for _, w in mel["clear_above"]],
                                        (0.1, 0.25, 0.5, 0.75))],
            "clear_below": [round(x, 1) if x is not None else None
                            for x in wq([v for v, _ in mel["clear_below"]], [w for _, w in mel["clear_below"]],
                                        (0.1, 0.25, 0.5, 0.75))],
            "pitch": {c_: [int(x) for x in wq([v for v, _ in lst], [w for _, w in lst], (0.05, 0.5, 0.95))]
                      for c_, lst in mel["pitch"].items() if lst},
            "accomp_players": {k: [round(x, 1) for x in wq([v for v, _ in lst], [w for _, w in lst],
                                                           (0.25, 0.5, 0.75))]
                               for k, lst in mel["accomp_players"].items() if lst},
            "segments": len(segs),
        }

    # --- passages ----------------------------------------------------------------------------------------
    if passages:
        out["passages"] = _passages(score, codes, fam, player, a, dur_q, bounds, sl_w, sl_bar, sl_players,
                                    sl_level, sl_low, sl_high, sl_top, cut, note_of_cell, seg_ticks, onsets,
                                    attacks, topat)
    return out


def _passages(score, codes, fam, player, a, dur_q, bounds, sl_w, sl_bar, sl_players, sl_level, sl_low,
              sl_high, sl_top, cut, note_of_cell, seg_ticks, onsets, attacks, topat):
    """Cut the movement where the set of playing instruments or the dynamic class changes."""
    nb = len(score.measures)
    nparts = len(score.parts)
    n_part, n_on, n_off, n_midi, n_lv, n_pizz, n_trem, n_slur, n_stacc = a.T
    blen = np.array([float(m.length) for m in score.measures])
    share = np.zeros((nb, nparts))
    lev_sum = np.zeros(nb)
    lev_w = np.zeros(nb)
    nsl = len(sl_w)
    for s in range(nsl):
        tp = sl_top.get(s)
        if not tp:
            continue
        b = sl_bar[s]
        w = sl_w[s]
        for p_ in tp:
            share[b, p_] += w
        if sl_level[s] >= 0:
            lev_sum[b] += w * sl_level[s]
            lev_w[b] += w
    share /= np.maximum(blen, 1e-9)[:, None]
    bar_level = np.where(lev_w > 0, lev_sum / np.maximum(lev_w, 1e-9), -1)
    bar_set = [frozenset(codes[p_] for p_ in range(nparts) if share[b, p_] >= 0.2) for b in range(nb)]
    marks = {score.measure_at(t) for t, _ in score.rehearsals}
    marks |= {score.measure_at(t) for t, _ in score.tempo_words if t > 0}
    for m in score.measures:
        if m.double_bar and m.index + 1 < nb:
            marks.add(m.index + 1)

    _peak = 0
    for m in score.measures:
        digits = "".join(ch for ch in m.number if ch.isdigit())
        num = int(digits) if digits else _peak
        if not m.number.startswith("X") and num + 8 < _peak:
            marks.add(m.index)
            _peak = 0
        _peak = max(_peak, num)

    def jac(x, y):
        return len(x & y) / len(x | y) if (x or y) else 1.0

    cuts = [0]
    cur_set = set(bar_set[0])
    cur_cls = dyn_class(bar_level[0])
    for b in range(1, nb):
        cls = dyn_class(bar_level[b])
        new = False
        if b in marks:
            new = True
        elif jac(frozenset(cur_set), bar_set[b]) < 0.55 and jac(bar_set[b - 1], bar_set[b]) < 0.6:
            new = True
        elif cls != cur_cls and cls != "none" and cur_cls != "none":
            new = True
        elif b - cuts[-1] >= 16:
            new = True
        if new:
            cuts.append(b)
            cur_set = set(bar_set[b])
            cur_cls = cls
        else:
            cur_set |= bar_set[b]
            if cur_cls == "none":
                cur_cls = cls
    # merge one-bar passages into the more similar neighbour (not across marks)
    # a one-bar passage joins the neighbour with the same dynamic class (the next one if both fit)
    changed = True
    while changed:
        changed = False
        for i, c in enumerate(cuts):
            end = cuts[i + 1] if i + 1 < len(cuts) else nb
            if end - c != 1 or len(cuts) < 2:
                continue
            cls = dyn_class(bar_level[c])
            nxt_ok = i + 1 < len(cuts) and end not in marks and dyn_class(bar_level[end]) in (cls, "none")
            prv_ok = i > 0 and c not in marks
            if nxt_ok:
                del cuts[i + 1]
            elif prv_ok:
                del cuts[i]
            else:
                continue
            changed = True
            break

    # movement index inside multi-movement files: the bar count starts again
    mov_of_bar = []
    mov, peak = 1, 0
    for m in score.measures:
        digits = "".join(ch for ch in m.number if ch.isdigit())
        num = int(digits) if digits else peak
        if not m.number.startswith("X") and num + 8 < peak:
            mov += 1
            peak = 0
        peak = max(peak, num)
        mov_of_bar.append(mov)
    bar_tick = np.array([tick(m.start) for m in score.measures] + [tick(score.total)], dtype=np.int64)
    tempo_marks = sorted(score.tempo_words)
    res = []
    order = {c: i for i, c in enumerate(mxl.SCORE_ORDER)}
    for i, c in enumerate(cuts):
        end = cuts[i + 1] if i + 1 < len(cuts) else nb
        t0, t1 = int(bar_tick[c]), int(bar_tick[end])
        if t1 <= t0:
            continue
        sel = (n_on < t1) & (n_off > t0)
        if not sel.any():
            res.append({"i": len(res), "bar0": c, "bar1": end - 1,
                        "bars": f"{score.measures[c].number}-{score.measures[end - 1].number}",
                        "q0": round(t0 / TPQ, 3), "len_q": round((t1 - t0) / TPQ, 3), "silent": True})
            continue
        pshare = share[c:end].mean(axis=0)
        active = [p_ for p_ in range(nparts) if pshare[p_] >= 0.2]
        ccount = Counter(codes[p_] for p_ in active)
        s_i0 = int(np.searchsorted(bounds, t0, side="left"))
        s_i1 = int(np.searchsorted(bounds, t1, side="left"))
        ws = sl_w[s_i0:s_i1]
        lv = sl_level[s_i0:s_i1]
        ok = lv >= 0
        level = float(np.average(lv[ok], weights=ws[ok])) if ok.any() and ws[ok].sum() > 0 else -1
        snd = sl_players[s_i0:s_i1] > 0
        low = wq(sl_low[s_i0:s_i1][snd], ws[snd], (0.1,))[0] if snd.any() else None
        high = wq(sl_high[s_i0:s_i1][snd], ws[snd], (0.9,))[0] if snd.any() else None
        # who holds the bass / the top, and unison texture
        bassc, topc = Counter(), Counter()
        uni = multi = 0.0
        for s in range(s_i0, s_i1):
            tp = sl_top.get(s)
            if not tp:
                continue
            w = float(sl_w[s])
            lo_, hi_ = cut[s], cut[s + 1]
            ms = n_midi[note_of_cell[lo_:hi_]]
            mn, mx = int(ms.min()), int(ms.max())
            if len(tp) >= 3:
                multi += w
                if len({int(x) % 12 for x in ms}) == 1:
                    uni += w
            for p_, m_ in tp.items():
                if m_ == mx:
                    topc[codes[p_]] += w
            for i_ in note_of_cell[lo_:hi_]:
                if n_midi[i_] == mn:
                    bassc[codes[int(n_part[i_])]] += w
        lq = (t1 - t0) / TPQ
        # melody carriers in this passage (annotation), with their doublers
        melody = Counter()
        mel_parts = Counter()
        for (m0, m1, part) in seg_ticks:
            ov = min(t1, m1) - max(t0, m0)
            if ov > 0:
                melody[codes[part]] += ov / TPQ
                mel_parts[part] += ov / TPQ
        doublers = Counter()
        for part, q in mel_parts.items():
            on_m = [t for t in onsets[part] if t0 <= t < t1]
            if len(on_m) < 3:
                continue
            for B in range(nparts):
                if B == part:
                    continue
                cnt = Counter()
                for t in on_m:
                    pbs = attacks[B].get(t)
                    if pbs:
                        pa = topat[part][t]
                        for d in {pb - pa for pb in pbs}:
                            if d % 12 == 0 and abs(d) <= 36:
                                cnt[d] += 1
                if cnt:
                    k, n_ = cnt.most_common(1)[0]
                    if n_ >= max(3, 0.5 * len(on_m)):
                        doublers[f"{codes[B]}{k:+d}" if k else f"{codes[B]}="] += 1
        ons = n_on[sel & (n_on >= t0)]
        fam_on = Counter(fam[int(p_)] for p_ in n_part[sel & (n_on >= t0)])
        strs = sel & np.isin(n_part, [p_ for p_ in range(nparts) if fam[p_] == "str"])
        tags = []
        fams = {fam[p_] for p_ in active}
        nplay = len(active)
        if nplay >= 0.8 * nparts and nparts >= 8:
            tags.append("tutti")
        if fams == {"str"}:
            tags.append("strings-only")
        elif fams and fams <= {"ww"}:
            tags.append("winds-only")
        elif fams and fams <= {"br", "perc"}:
            tags.append("brass-only")
        elif fams and fams <= {"ww", "br", "perc"}:
            tags.append("winds+brass")
        if nplay <= 2:
            tags.append("solo")
        if multi > 0 and uni / multi > 0.6:
            tags.append("unison")
        if strs.any() and n_pizz[strs].mean() > 0.5:
            tags.append("pizz")
        if strs.any() and n_trem[strs].mean() > 0.3:
            tags.append("tremolo")
        tw = [w_ for t_, w_ in tempo_marks if tick(t_) <= t0]
        res.append({
            "i": len(res), "bar0": c, "bar1": end - 1, "mov": mov_of_bar[c],
            "bars": f"{score.measures[c].number}-{score.measures[end - 1].number}",
            "q0": round(t0 / TPQ, 3), "len_q": round(lq, 3), "nbars": end - c,
            "level": round(level, 2), "dyn": LEVEL_NAME.get(int(round(level)), "?") if level >= 0 else "?",
            "cls": dyn_class(level),
            "inst": " ".join(f"{k}{('x' if k[-1].isdigit() else '') + str(v) if v > 1 else ''}" for k, v in
                             sorted(ccount.items(), key=lambda kv: order.get(kv[0], 99))),
            "codes": sorted(ccount, key=lambda k: order.get(k, 99)),
            "players": nplay, "fams": sorted(fams),
            "melody": {k: round(v / lq, 2) for k, v in melody.most_common(3)},
            "doublers": sorted(doublers),
            "bass": [k for k, v in bassc.most_common(3) if v >= 0.25 * max(bassc.values())],
            "top": [k for k, v in topc.most_common(2) if v >= 0.25 * max(topc.values())],
            "low": int(low) if low is not None else None, "high": int(high) if high is not None else None,
            "onsets_per_q": round(len(ons) / lq, 2),
            "fam_onsets": {k: round(v / lq, 2) for k, v in fam_on.items()},
            "tags": tags, "tempo": tw[-1] if tw else "",
        })
    return res


if __name__ == "__main__":
    import json
    p = sys.argv[1]
    base = p[:-4] if len(sys.argv) < 3 else sys.argv[2]
    r = analyze(p, base)
    r.pop("passages_full", None)
    for c in r.get("codes", {}).values():
        c.pop("pitch_hist", None)
    json.dump(r, sys.stdout, indent=1, ensure_ascii=False)
