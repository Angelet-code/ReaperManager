"""Find passages in the score catalogue, and print any passage as a readable reduction.

Search (reads reference-scores/catalog/passages.jsonl, prints one line per passage):
  python -I scripts/score-library/query.py find --melody hn --dyn loud --has tbn,tba --limit 10
  python -I scripts/score-library/query.py find --tag tutti --dyn ff --composer brahms --min-bars 4
  python -I scripts/score-library/query.py find --corpus quartets --tag pizz --melody vc
  python -I scripts/score-library/query.py find --doubler fl+12 --melody vn1 --dyn soft

Show (parses the score again and prints who plays what, bar by bar):
  python -I scripts/score-library/query.py show orch-beethoven-op-67-1#0
  python -I scripts/score-library/query.py show orch-brahms-op-98-4 --bars 1-8 --parts fl,ob,hn,tbn

Filters: --dyn takes a class (soft|mid|loud) or marks (pp,p,mf,f,ff); codes are fl ob cl bn hn tpt tbn tba timp
vn1 vn2 va vc cb...; --has/--not test the instruments playing in the passage; --doubler is code plus offset in
semitones ('fl+12', 'vn2-12', 'ob=' for unison). Results are spread over different scores unless --dense.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mxl  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CAT = os.path.join(ROOT, "reference-scores", "catalog")


def movements():
    return {r["id"]: r for r in (json.loads(l) for l in open(os.path.join(CAT, "movements.jsonl"), encoding="utf-8"))}


def passages():
    for l in open(os.path.join(CAT, "passages.jsonl"), encoding="utf-8"):
        yield json.loads(l)


def line(p, mv):
    m = mv.get(p["score"], {})
    mel = " ".join(f"{k}:{int(v * 100)}" for k, v in p.get("melody", {}).items()) or "-"
    mov = f" mov{p['mov']}" if p.get("mov", 1) > 1 or m.get("movement") == "all" else ""
    return (f"{p['id']:<34} {m.get('composer', '')[:18]:<18} {m.get('work', '')[:30]:<30}{mov} bars {p['bars']:<9} "
            f"{p['dyn']:<3} {p['players']:>2}pl [{p['inst']}] mel {mel} dbl {','.join(p.get('doublers', [])) or '-'} "
            f"bass {','.join(p.get('bass', []))} {' '.join('#' + t for t in p.get('tags', []))}")


def cmd_find(a):
    mv = movements()
    has = set(filter(None, (a.has or "").split(",")))
    no = set(filter(None, (a.no or "").split(",")))
    dyn = set(filter(None, (a.dyn or "").split(",")))
    tags = set(filter(None, (a.tag or "").split(",")))
    out = []
    for p in passages():
        m = mv.get(p["score"], {})
        if a.corpus and a.corpus not in p["corpus"]:
            continue
        if a.composer and a.composer.lower() not in p["composer"].lower():
            continue
        if a.work and a.work.lower() not in (m.get("work", "") + " " + p["score"]).lower():
            continue
        if dyn and not ({p["cls"], p["dyn"]} & dyn):
            continue
        if tags and not tags <= set(p["tags"]):
            continue
        codes = set(p["codes"])
        if has and not has <= codes:
            continue
        if no and (no & codes):
            continue
        if a.melody and max(p.get("melody", {}).items(), key=lambda kv: kv[1], default=("", 0))[0] != a.melody:
            continue
        if a.doubler and a.doubler not in p.get("doublers", []):
            continue
        if a.bass and a.bass not in p.get("bass", []):
            continue
        if a.top and a.top not in p.get("top", []):
            continue
        if not (a.min_players <= p["players"] <= a.max_players and a.min_bars <= p["nbars"] <= a.max_bars):
            continue
        out.append(p)
    total = len(out)
    if not a.dense:   # one passage per score first, then a second round, so results cover many works
        by = {}
        for p in out:
            by.setdefault(p["score"], []).append(p)
        for lst in by.values():
            lst.sort(key=lambda p: -p["nbars"])
        spread = []
        k = 0
        while len(spread) < min(a.limit, total):
            for lst in by.values():
                if k < len(lst):
                    spread.append(lst[k])
            k += 1
        out = spread
    for p in out[:a.limit]:
        print(line(p, mv))
    print(f"-- {total} passages match, {min(total, a.limit)} shown")


def fmt_dur(d: Fraction) -> str:
    if d.denominator == 1:
        return str(d.numerator)
    if d.denominator in (2, 4, 8):
        return f"{float(d):g}".lstrip("0")
    return f"{d.numerator}/{d.denominator}"


def cmd_show(a):
    mv = movements()
    target = a.target
    bar0 = bar1 = None
    if "#" in target:
        sid = target.split("#")[0]
        for p in passages():
            if p["id"] == target:
                bar0, bar1 = p["bar0"], p["bar1"]
                print(line(p, mv))
                break
        else:
            sys.exit(f"passage {target} not found")
    else:
        sid = target
    m = mv.get(sid)
    if not m:
        sys.exit(f"score {sid} not in catalogue")
    score = mxl.parse(os.path.join(ROOT, m["path"]))
    codes = mxl.instrument_codes(score)
    if a.bars:
        lo, _, hi = a.bars.partition("-")
        hi = hi or lo
        idx = [mm.index for mm in score.measures if mm.number == lo]
        idx2 = [mm.index for mm in score.measures if mm.number == hi]
        if not idx or not idx2:
            sys.exit("bar numbers not found")
        k = max(0, min(a.movement - 1, len(idx) - 1))
        bar0 = idx[k]
        bar1 = next((i for i in idx2 if i >= bar0), idx2[-1])
    if bar0 is None:
        bar0, bar1 = 0, min(len(score.measures) - 1, 7)
    bar1 = min(bar1, bar0 + a.max_bars - 1)
    want = set(filter(None, (a.parts or "").split(",")))
    t0 = score.measures[bar0].start
    t1 = score.measures[bar1].start + score.measures[bar1].length
    ms = score.measures[bar0:bar1 + 1]
    print(f"{m['composer']} - {m['work']} ({m['movement']}), bars {ms[0].number}-{ms[-1].number}, "
          f"{ms[0].time_sig[0]}/{ms[0].time_sig[1] if ms[0].time_sig else ''}; durations in quarters, "
          f"'~' = held from before, r = rest")
    for p in score.parts:
        c = codes[p.index]
        if want and c not in want:
            continue
        notes = [n for n in p.notes if n.midi is not None and not n.grace and n.onset < t1 and n.onset + n.dur > t0]
        if not notes:
            continue
        cells = []
        last_dyn = None
        for mm in ms:
            b0, b1 = mm.start, mm.start + mm.length
            toks = []
            held = [n for n in notes if n.onset < b0 < n.onset + n.dur]
            if held:
                toks.append("~" + "+".join(mxl.pname(n.midi) for n in sorted(held, key=lambda n: n.midi)))
            by_on = {}
            for n in notes:
                if b0 <= n.onset < b1:
                    by_on.setdefault(n.onset, []).append(n)
            pos = b0 if not held else None
            for on in sorted(by_on):
                grp = sorted(by_on[on], key=lambda n: n.midi)
                if pos is not None and on > pos:
                    toks.append(f"r{fmt_dur(on - pos)}")
                n0 = grp[-1]
                mark = ""
                if n0.dyn and n0.dyn != last_dyn:
                    mark = f"[{n0.dyn}]"
                    last_dyn = n0.dyn
                if n0.accent_dyn:
                    mark += f"[{n0.accent_dyn}]"
                art = ("." if any(x in n0.artic for x in ("staccato", "staccatissimo", "spiccato")) else "") + \
                      (">" if "accent" in n0.artic or "strong-accent" in n0.artic else "") + \
                      ("_" if n0.in_slur else "") + ("z" if n0.trem else "") + ("p" if n0.pizz else "")
                toks.append(f"{mark}{'+'.join(mxl.pname(n.midi) for n in grp)}:{fmt_dur(n0.dur)}{art}")
                pos = max(pos or on, on + n0.dur)
            cells.append(" ".join(toks) if toks else "r")
        same = [q.index for q in score.parts if codes[q.index] == c]
        label = c if len(same) == 1 else f"{c}.{same.index(p.index) + 1}"   # fl.1, fl.2; plain vn1
        print(f"{label:<6}| " + " | ".join(cells))
    print("marks: [dyn] new dynamic, . staccato, > accent, _ under a slur, z tremolo, p pizzicato")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find")
    f.add_argument("--corpus")
    f.add_argument("--composer")
    f.add_argument("--work")
    f.add_argument("--dyn")
    f.add_argument("--tag")
    f.add_argument("--has")
    f.add_argument("--not", dest="no")
    f.add_argument("--melody")
    f.add_argument("--doubler")
    f.add_argument("--bass")
    f.add_argument("--top")
    f.add_argument("--min-players", type=int, default=0)
    f.add_argument("--max-players", type=int, default=999)
    f.add_argument("--min-bars", type=int, default=2)
    f.add_argument("--max-bars", type=int, default=999)
    f.add_argument("--limit", type=int, default=12)
    f.add_argument("--dense", action="store_true", help="do not spread results over different scores")
    f.set_defaults(fn=cmd_find)
    s = sub.add_parser("show")
    s.add_argument("target", help="passage id (score#n) or score id")
    s.add_argument("--bars", help="written bar numbers, e.g. 45-52")
    s.add_argument("--movement", type=int, default=1, help="which movement, for files holding several")
    s.add_argument("--parts", help="comma-separated codes to print")
    s.add_argument("--max-bars", type=int, default=12)
    s.set_defaults(fn=cmd_show)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
