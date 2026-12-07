"""Corpus-wide orchestration statistics from reference-scores/catalog/features/*.json.

  python -I scripts/score-library/stats.py                 # all groups, text tables
  python -I scripts/score-library/stats.py --group romantic --table doubling
  python -I scripts/score-library/stats.py --json          # also write reference-scores/catalog/stats.json

Groups: baroque (Bach), classical (Haydn, Schubert, Beethoven), romantic (Brahms, Bruckner, Beach, Boulanger),
orchestra (all three), quartets: these are the OpenScore editions. The user uploads screened from PDMX are kept
apart as pdmx-baroque, pdmx-classical, pdmx-romantic and pdmx-late ('pdmx' for all of them), because nobody has
proof-read them. Any composer name also works as a group. Numbers are shares of written sounding time unless a
table says otherwise.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mxl  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CAT = os.path.join(ROOT, "reference-scores", "catalog")
ORDER = {c: i for i, c in enumerate(mxl.SCORE_ORDER)}
ERA = {"Bach": "baroque", "Haydn": "classical", "Schubert": "classical", "Beethoven": "classical",
       "Brahms": "romantic", "Bruckner": "romantic", "Beach": "romantic", "Boulanger": "romantic"}
LEVELS = ["1", "2", "3", "4", "5", "6"]
LNAME = {"0": "ppp", "1": "pp", "2": "p", "3": "mp", "4": "mf", "5": "f", "6": "ff", "7": "fff"}


def group_of(m):
    if m["corpus"] == "openscore-string-quartets":
        return "quartets"
    if m["corpus"] == "openscore-orchestra":
        for k, v in ERA.items():
            if k in m["composer"]:
                return v
    if m["corpus"] == "pdmx":
        return "pdmx-" + m.get("era", "other")
    return m["corpus"]


def load(group):
    rows = [json.loads(l) for l in open(os.path.join(CAT, "movements.jsonl"), encoding="utf-8")]
    out = []
    for m in rows:
        g = group_of(m)
        if group == g or (group == "orchestra" and g in ("baroque", "classical", "romantic")) or group == "all" \
                or group == m["corpus"] or group.lower() in m["composer"].lower():
            f = json.load(open(os.path.join(CAT, "features", m["id"] + ".json"), encoding="utf-8"))
            f["_m"] = m
            out.append(f)
    return out


def addc(dst, src, scale=1.0):
    for k, v in src.items():
        dst[k] += v * scale


def pct(x, tot):
    return f"{100 * x / tot:5.1f}%" if tot else "   - "


def codes_sorted(keys):
    return sorted(keys, key=lambda c: ORDER.get(c, 99))


def quantile_hist(hist, qs):
    items = sorted((int(k), v) for k, v in hist.items())
    tot = sum(v for _, v in items)
    out = []
    for q in qs:
        acc = 0
        val = None
        for k, v in items:
            acc += v
            if acc >= q * tot:
                val = k
                break
        out.append(val)
    return out


# ---------------------------------------------------------------------------------------------------------

def t_tessitura(F):
    """Sounding range actually used per instrument: lowest, 5 %, median, 95 %, highest; soft vs loud medians."""
    hist = defaultdict(Counter)
    soft = defaultdict(list)
    loud = defaultdict(list)
    lens = defaultdict(list)
    extra = defaultdict(lambda: Counter())
    for f in F:
        for c, e in f["codes"].items():
            addc(hist[c], e["pitch_hist"])
            if "pitch_soft" in e:
                soft[c].append(e["pitch_soft"][1])
            if "pitch_loud" in e:
                loud[c].append(e["pitch_loud"][1])
            lens[c].append(e["note_len_q"][1])
            for k in ("pizz", "trem", "slurred", "stacc"):
                extra[c][k] += e[k] * e["notes"]
            extra[c]["notes"] += e["notes"]
    rows = []
    for c in codes_sorted(hist):
        lo, p5, p25, p50, p75, p95, hi = quantile_hist(hist[c], (0.0001, 0.05, 0.25, 0.5, 0.75, 0.95, 0.9999))
        n = extra[c]["notes"] or 1
        rows.append({"code": c, "low": mxl.pname(lo), "p05": mxl.pname(p5), "p25": mxl.pname(p25),
                     "p50": mxl.pname(p50), "p75": mxl.pname(p75), "p95": mxl.pname(p95), "high": mxl.pname(hi),
                     "soft_med": mxl.pname(int(sorted(soft[c])[len(soft[c]) // 2])) if soft[c] else "",
                     "loud_med": mxl.pname(int(sorted(loud[c])[len(loud[c]) // 2])) if loud[c] else "",
                     "len_med_q": sorted(lens[c])[len(lens[c]) // 2],
                     "slurred": round(extra[c]["slurred"] / n, 3), "stacc": round(extra[c]["stacc"] / n, 3),
                     "pizz": round(extra[c]["pizz"] / n, 3), "trem": round(extra[c]["trem"] / n, 3),
                     "scores": len(lens[c])})
    return rows


def t_presence(F):
    """P(instrument is sounding | written dynamic level), only over scores that include the instrument."""
    num = defaultdict(Counter)
    den = defaultdict(Counter)
    glob = defaultdict(lambda: Counter())
    for f in F:
        have = set(f["codes"])
        for lv, b in f["by_level"].items():
            g = glob[lv]
            g["q"] += b["q"]
            for k in ("players", "span", "low", "high", "distinct"):
                g[k] += b[k] * b["q"]
            for fam_, x in b["fam"].items():
                g["fam_" + fam_] += x * b["q"]
            for c in have:
                den[c][lv] += b["q"]
                num[c][lv] += b["code"].get(c, 0) * b["q"]
    rows = {"levels": {}, "codes": {}}
    for lv in sorted(glob):
        g = glob[lv]
        q = g["q"]
        rows["levels"][LNAME.get(lv, lv)] = {
            "quarters": round(q), "players": round(g["players"] / q, 1), "span_st": round(g["span"] / q, 1),
            "low": mxl.pname(int(round(g["low"] / q))), "high": mxl.pname(int(round(g["high"] / q))),
            "distinct_pitches": round(g["distinct"] / q, 1),
            **{k[4:]: round(v / q, 2) for k, v in g.items() if k.startswith("fam_")}}
    for c in codes_sorted(num):
        rows["codes"][c] = {LNAME.get(lv, lv): round(num[c][lv] / den[c][lv], 2) for lv in sorted(den[c])
                            if den[c][lv] > 0}
    return rows


def t_doubling(F, min_share=0.03):
    """For each instrument A: who plays the same line at the same time, and at which octave.

    share = quarters of A's notes inside a doubling run with B / all quarters of A's notes.
    Offsets are B relative to A in semitones; same-code rows are the two players of a pair.
    """
    q = Counter()
    strict = Counter()
    line = Counter()
    for f in F:
        addc(q, f["doubling"]["q"])
        addc(strict, f["doubling"]["strict_q"])
        addc(line, f["doubling"]["line_q"])
    out = {}
    for c in codes_sorted(line):
        partners = []
        for k, v in q.items():
            a, b, lab = k.split("|")
            if a != c or line[c] <= 0:
                continue
            sh = v / line[c]
            if sh >= min_share:
                partners.append((b, lab, round(sh, 3), round(strict[k] / v, 2)))
        partners.sort(key=lambda x: -x[2])
        out[c] = partners[:14]
    return out


def t_melody(F):
    car = Counter()
    lvl = Counter()
    combo = Counter()
    doubler = Counter()
    top = Counter()
    ndoub = Counter()
    rel = Counter()
    ca, cb_ = [], []
    acc = defaultdict(list)
    pitch = defaultdict(list)
    n = 0
    for f in F:
        m = f.get("melody")
        if not m:
            continue
        n += 1
        addc(car, m["carrier_q"])
        addc(lvl, m["carrier_level"])
        addc(combo, m["combo"])
        addc(doubler, m["doubler"])
        addc(top, m["top_share"])
        addc(ndoub, m["n_doublers"])
        addc(rel, m["rel_level"])
        if m["clear_above"][2] is not None:
            ca.append(m["clear_above"])
        if m["clear_below"][2] is not None:
            cb_.append(m["clear_below"])
        for k, v in m["accomp_players"].items():
            acc[k].append(v[1])
        for k, v in m["pitch"].items():
            pitch[k].append(v)
    tot = sum(car.values())
    out = {"scores": n, "quarters": round(tot)}
    out["carrier"] = {c: round(car[c] / tot, 3) for c in sorted(car, key=lambda c: -car[c]) if car[c] / tot >= 0.004}
    by_cls = defaultdict(Counter)
    for k, v in lvl.items():
        c, cls = k.split("|")
        by_cls[cls][c] += v
    out["carrier_by_class"] = {cls: {c: round(v / sum(d.values()), 3) for c, v in d.most_common(10)}
                               for cls, d in by_cls.items()}
    pos = defaultdict(Counter)
    for k, v in top.items():
        c, where = k.split("|")
        pos[c][where] += v
    out["position"] = {c: {w: round(v / sum(d.values()), 2) for w, v in d.items()}
                       for c, d in sorted(pos.items(), key=lambda kv: -sum(kv[1].values()))[:14]}
    nd = defaultdict(Counter)
    for k, v in ndoub.items():
        cls, k2 = k.split("|")
        nd[cls][int(k2)] += v
    out["n_doublers"] = {cls: {str(k): round(v / sum(d.values()), 3) for k, v in sorted(d.items())}
                         for cls, d in nd.items()}
    out["mean_doublers"] = {cls: round(sum(k * v for k, v in d.items()) / sum(d.values()), 2)
                            for cls, d in nd.items()}
    rt = sum(rel.values())
    out["melody_minus_accomp_level"] = {k: round(v / rt, 3) for k, v in sorted(rel.items(), key=lambda kv: int(kv[0]))}
    # who doubles each carrier, by dynamic class
    dd = defaultdict(Counter)
    for k, v in doubler.items():
        c, b, off, cls = k.split("|")
        dd[(c, cls)][f"{b}{off if off != '0' else '='}"] += v
    out["doublers"] = {}
    for (c, cls), d in sorted(dd.items(), key=lambda kv: -lvl.get(f"{kv[0][0]}|{kv[0][1]}", 0)):
        base = lvl.get(f"{c}|{cls}", 0)
        if base < 0.004 * tot:
            continue
        out["doublers"][f"{c}|{cls}"] = {"quarters": round(base),
                                         "with": {b: round(v / base, 2) for b, v in d.most_common(10)
                                                  if v / base >= 0.05}}
    cc = defaultdict(Counter)
    for k, v in combo.items():
        c, cls, comb = k.split("|", 2)
        cc[(c, cls)][comb] += v
    out["combos"] = {}
    for (c, cls), d in sorted(cc.items(), key=lambda kv: -sum(kv[1].values()))[:16]:
        s = sum(d.values())
        out["combos"][f"{c}|{cls}"] = {comb: round(v / s, 2) for comb, v in d.most_common(6)}
    import statistics as st
    if ca:
        out["clear_above_st"] = [round(st.median(x[i] for x in ca), 1) for i in range(4)]
    if cb_:
        out["clear_below_st"] = [round(st.median(x[i] for x in cb_), 1) for i in range(4)]
    out["accomp_players_median"] = {k: round(st.median(v), 1) for k, v in acc.items()}
    out["melody_pitch"] = {c: [mxl.pname(int(st.median(x[i] for x in v))) for i in range(3)]
                           for c, v in sorted(pitch.items(), key=lambda kv: -len(kv[1])) if len(v) >= 3}
    return out


def t_chords(F):
    q = Counter()
    member = Counter()
    mfam = Counter()
    bass = Counter()
    top = Counter()
    third = Counter()
    for f in F:
        c = f["chords"]
        addc(q, c["q"])
        addc(member, c["member"])
        addc(mfam, c["member_fam"])
        addc(bass, c["bass"])
        addc(top, c["top"])
        addc(third, c["third"])
    out = {"quarters": {k: round(v) for k, v in q.most_common()}}

    def split(counter):
        d = defaultdict(Counter)
        for k, v in counter.items():
            a, b = k.split("|")
            d[a][b] += v
        return {a: {b: round(v / sum(x.values()), 3) for b, v in sorted(x.items())} for a, x in d.items()}

    out["member_share"] = {k: v for k, v in split(member).items() if k in ("maj", "min", "dom7", "dim7", "min7")}
    out["member_by_family"] = split(mfam)
    out["bass_member"] = {k: v for k, v in split(bass).items() if k in ("maj", "min", "dom7")}
    out["top_member"] = {k: v for k, v in split(top).items() if k in ("maj", "min", "dom7")}
    t = defaultdict(Counter)
    for k, v in third.items():
        qual, bassm, state = k.split("|")
        t[f"{qual} bass={bassm}"][state] += v
    out["third_state"] = {k: {s: round(v / sum(d.values()), 3) for s, v in sorted(d.items())}
                          for k, d in sorted(t.items())}
    return out


def t_spacing(F):
    sp = defaultdict(Counter)
    for f in F:
        for k, v in f["spacing"].items():
            b, iv = k.split("|")
            sp[b][int(iv)] += v
    out = {}
    names = {"1": "C1-B1", "2": "C2-B2", "3": "C3-B3", "4": "C4-B4", "5": "C5-B5", "6": "C6+"}
    for b in sorted(sp):
        d = sp[b]
        tot = sum(d.values())
        med = quantile_hist(d, (0.25, 0.5, 0.75))
        out[names[b]] = {"quarters": round(tot), "q25": med[0], "median": med[1], "q75": med[2],
                         "seconds(1-2)": round(sum(v for k, v in d.items() if k <= 2) / tot, 3),
                         "thirds(3-4)": round(sum(v for k, v in d.items() if 3 <= k <= 4) / tot, 3),
                         "4th-5th(5-7)": round(sum(v for k, v in d.items() if 5 <= k <= 7) / tot, 3),
                         "6th-7th(8-11)": round(sum(v for k, v in d.items() if 8 <= k <= 11) / tot, 3),
                         "octave+(12+)": round(sum(v for k, v in d.items() if k >= 12) / tot, 3)}
    return out


def _iv_name(iv):
    a = abs(iv)
    base = {0: "unison", 1: "m2", 2: "M2", 3: "m3", 4: "M3", 5: "P4", 6: "TT", 7: "P5", 8: "m6", 9: "M6", 10: "m7",
            11: "M7", 12: "8ve"}.get(a if a <= 12 else None)
    if base is None:
        base = f"{a}st"
    return ("-" if iv < 0 else "") + base


def t_pairs(F):
    pv = defaultdict(Counter)
    adj = defaultdict(Counter)
    wp = defaultdict(Counter)
    for f in F:
        for k, v in f["pair_intervals"].items():
            c, iv = k.split("|")
            pv[c][int(iv)] += v
        for k, v in f["adjacent_strings"].items():
            c, iv = k.split("|")
            adj[c][int(iv)] += v
        for k, v in f["wind_pairs"].items():
            pair, pat, shared = k.split("|")
            wp[pair][(pat, int(shared))] += v
    out = {"same_instrument_pair": {}, "adjacent_strings": {}, "wind_pair_voicing": {}}
    for c in codes_sorted(pv):
        d = pv[c]
        tot = sum(d.values())
        cls = Counter()
        for iv, v in d.items():
            a = abs(iv)
            name = ("unison" if a == 0 else "2nd" if a <= 2 else "3rd" if a <= 4 else "4th" if a == 5 else
                    "tritone" if a == 6 else "5th" if a == 7 else "6th" if a <= 9 else "7th" if a <= 11 else
                    "octave" if a == 12 else ">8ve")
            cls[name] += v
            if iv < 0:
                cls["(2nd player above)"] += v
        out["same_instrument_pair"][c] = {"quarters": round(tot),
                                          **{k: round(v / tot, 3) for k, v in cls.most_common()}}
    for c in ("vn1>vn2", "vn2>va", "va>vc", "vc>cb"):
        d = adj.get(c)
        if not d:
            continue
        tot = sum(d.values())
        q = quantile_hist(d, (0.1, 0.25, 0.5, 0.75, 0.9))
        out["adjacent_strings"][c] = {
            "quarters": round(tot), "p10": q[0], "q25": q[1], "median": q[2], "q75": q[3], "p90": q[4],
            "crossed": round(sum(v for k, v in d.items() if k < 0) / tot, 3),
            "unison": round(d.get(0, 0) / tot, 3), "octave": round(d.get(12, 0) / tot, 3),
            "third_or_sixth": round(sum(v for k, v in d.items() if k in (3, 4, 8, 9)) / tot, 3),
            "top5": [(_iv_name(k), round(v / tot, 3)) for k, v in d.most_common(5)]}
    label = {"AABB": "A above B (juxtaposed)", "BBAA": "B above A (juxtaposed)", "ABAB": "interlocked, A on top",
             "BABA": "interlocked, B on top", "ABBA": "A encloses B", "BAAB": "B encloses A"}
    for pair, d in sorted(wp.items(), key=lambda kv: -sum(kv[1].values())):
        tot = sum(d.values())
        if tot < 50:
            continue
        agg = Counter()
        for (pat, shared), v in d.items():
            agg[label.get(pat, pat) + (f" [{shared} shared]" if shared else "")] += v
        out["wind_pair_voicing"][pair] = {"quarters": round(tot),
                                          **{k: round(v / tot, 3) for k, v in agg.most_common(6)}}
    return out


def t_outer(F):
    bass = Counter()
    top = Counter()
    uni = multi = 0.0
    for f in F:
        t = f["texture"]
        addc(bass, t["bass_code"])
        addc(top, t["top_code"])
        uni += t["unison_share"] * t["multi_q"]
        multi += t["multi_q"]
    bt, tt = sum(bass.values()), sum(top.values())
    return {"bass_holder": {c: round(v / bt, 3) for c, v in bass.most_common(8)},
            "top_holder": {c: round(v / tt, 3) for c, v in top.most_common(8)},
            "unison_texture_share": round(uni / multi, 4) if multi else 0}


TABLES = {"tessitura": t_tessitura, "presence": t_presence, "doubling": t_doubling, "melody": t_melody,
          "chords": t_chords, "spacing": t_spacing, "pairs": t_pairs, "outer": t_outer}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default=None)
    ap.add_argument("--table", default=None, choices=sorted(TABLES))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    groups = [args.group] if args.group else ["baroque", "classical", "romantic", "orchestra", "quartets",
                                              "pdmx-baroque", "pdmx-classical", "pdmx-romantic", "pdmx-late"]
    res = {}
    for g in groups:
        F = load(g)
        if not F:
            continue
        res[g] = {"scores": len(F)}
        for name, fn in TABLES.items():
            if args.table and name != args.table:
                continue
            res[g][name] = fn(F)
    if args.json:
        with open(os.path.join(CAT, "stats.json"), "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
    sys.stdout.reconfigure(encoding="utf-8")
    json.dump(res, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
