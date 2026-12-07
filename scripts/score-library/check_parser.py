"""Cross-check mxl.py against the corpus' own per-part pitch table (<score>.csv, made with music21).

For every row (qstamp) and part the corpus gives the highest sounding pitch or 'r'. We compare that with
the highest pitch our reader has sounding at that time in the same part.

  python -I scripts/score-library/check_parser.py <dir-with-mxl-and-csv> [...]
"""
import csv
import glob
import os
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mxl  # noqa: E402
from hauptstimme import Locator  # noqa: E402

M21 = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def m21_to_midi(s):
    s = s.strip()
    if not s or s == "r":
        return None
    step = M21[s[0]]
    i = 1
    alter = 0
    while i < len(s) and s[i] in "#-":
        alter += 1 if s[i] == "#" else -1
        i += 1
    return 12 * (int(s[i:]) + 1) + step + alter


def check(mxl_path, csv_path):
    sc = mxl.parse(mxl_path)
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    head = rows[0]
    cols = head[4:]
    if len(cols) != len(sc.parts):
        return {"file": os.path.basename(mxl_path), "error": f"parts {len(sc.parts)} vs csv {len(cols)}"}
    # sounding intervals per part
    per_part = []
    for p in sc.parts:
        ev = sorted(((n.onset, n.onset + n.dur, n.midi) for n in p.notes if n.midi is not None and not n.grace),
                    key=lambda e: e[0])
        per_part.append(ev)
    total = agree = rest_mismatch = pitch_mismatch = 0
    examples = []
    idx = [0] * len(cols)
    active = [[] for _ in cols]
    loc = Locator(sc)
    last_q = None
    for r in rows[1:]:
        try:
            q = loc(r[0], r[2], r[3])
        except (ValueError, ZeroDivisionError):
            continue
        if q is None:
            continue
        if last_q is not None and q < last_q:   # a repeat was unfolded in the table: start over
            idx = [0] * len(cols)
            active = [[] for _ in cols]
        last_q = q
        for pi in range(len(cols)):
            ev = per_part[pi]
            while idx[pi] < len(ev) and ev[idx[pi]][0] <= q:
                active[pi].append(ev[idx[pi]])
                idx[pi] += 1
            active[pi] = [e for e in active[pi] if e[1] > q]
            mine = max((e[2] for e in active[pi]), default=None)
            theirs = m21_to_midi(r[4 + pi]) if 4 + pi < len(r) else None
            total += 1
            if mine == theirs:
                agree += 1
            else:
                if (mine is None) != (theirs is None):
                    rest_mismatch += 1
                else:
                    pitch_mismatch += 1
                if len(examples) < 6:
                    examples.append((float(q), r[2], cols[pi], mine, theirs))
    return {"file": os.path.basename(mxl_path), "parts": len(cols), "measures": len(sc.measures),
            "cells": total, "agree": agree / total if total else 0, "rest_mismatch": rest_mismatch,
            "pitch_mismatch": pitch_mismatch, "examples": examples}


def main():
    dirs = sys.argv[1:]
    worst = []
    tot_cells = tot_agree = 0
    for d in dirs:
        for m in sorted(glob.glob(os.path.join(d, "**", "*.mxl"), recursive=True)):
            if m.endswith("_melody.mxl"):
                continue
            c = m[:-4] + ".csv"
            if not os.path.exists(c):
                continue
            try:
                r = check(m, c)
            except Exception as e:  # report and go on
                r = {"file": os.path.basename(m), "error": repr(e)}
            if "error" in r:
                print(f"ERROR {r['file']}: {r['error']}")
                continue
            tot_cells += r["cells"]
            tot_agree += r["agree"] * r["cells"]
            worst.append(r)
            print(f"{r['agree']*100:6.2f}%  {r['file']:<40} parts={r['parts']:<3} bars={r['measures']:<4} "
                  f"rest_mm={r['rest_mismatch']} pitch_mm={r['pitch_mismatch']}")
    if tot_cells:
        print(f"\nTOTAL agreement {tot_agree / tot_cells * 100:.3f}% over {tot_cells} cells")
    for r in sorted(worst, key=lambda r: r["agree"])[:5]:
        print("\nworst:", r["file"], f"{r['agree']*100:.2f}%")
        for ex in r["examples"]:
            print("   q=%.3f bar=%s part=%s mine=%s theirs=%s" % ex)


if __name__ == "__main__":
    main()
