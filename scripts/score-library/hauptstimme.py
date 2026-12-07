"""Helpers for the OpenScore Orchestra / Hauptstimme corpus (reference-scores/raw/openscore-orchestra).

The corpus' tables (<score>.csv, _annotations.csv, _alignment.csv) use music21 'qstamps': quarter notes from
the start with repeats unfolded, and bars counted from 1 even when the first bar is a pickup. Locator maps
those positions onto the as-written timeline of mxl.parse().
"""
from __future__ import annotations

import csv
import os
from fractions import Fraction


def snap(x) -> Fraction:
    """Decimal qstamp ('5.333') -> exact fraction (16/3)."""
    f = float(x)
    for den in (1, 2, 4, 8, 16, 32, 64, 3, 6, 12, 24, 48, 96, 5, 10, 20, 40, 7, 14, 28, 9, 18):
        c = Fraction(round(f * den), den)
        if abs(float(c) - f) < 6e-4:
            return c
    return Fraction(f).limit_denominator(960)


class Locator:
    """qstamp (unfolded) + bar + beat -> time on our as-written timeline, or None if it cannot be placed.

    The shift between both timelines is re-read at every row on beat 1 of a bar and reused inside the bar.
    """

    def __init__(self, score):
        self.by_number = {}
        pickup = bool(score.measures) and score.measures[0].number == "0"
        for m in score.measures:
            key = str(m.index + 1) if pickup else m.number
            self.by_number.setdefault(key, m)
        self.shift = Fraction(0)
        self.bar = None

    def __call__(self, qstamp, number, beat):
        q = snap(qstamp)
        m = self.by_number.get(str(number).split(".")[0])
        if m is None:
            return None
        if abs(float(beat) - 1.0) < 1e-9:
            self.shift = q - m.start
        self.bar = str(number)
        t = q - self.shift
        if m.start <= t < m.start + max(m.length, Fraction(1, 960)):
            return t
        return None


def read_table(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def melody_segments(score, base_path):
    """Main-melody annotation -> list of (start, end, part_index, label) on our timeline.

    `base_path` is the score path without extension. Each annotation row says which part carries the main
    line from that point; a segment lasts until the next row. Rows that cannot be placed are skipped.
    Returns [] if the score has no annotation file.
    """
    path = base_path + "_annotations.csv"
    if not os.path.exists(path):
        return []
    loc = Locator(score)
    rows = []
    # 'part' is the part abbreviation ("Vln 1"); 'part_num' is its 0-based position in the score
    by_abbrev = {}
    for p in score.parts:
        by_abbrev.setdefault(p.abbrev.strip().lower(), []).append(p.index)
    for r in read_table(path):
        try:
            t = loc(r["qstamp"], r["measure"], r["beat"])
            pn = int(float(r["part_num"]))
        except (ValueError, KeyError):
            continue
        cand = by_abbrev.get((r.get("part") or "").strip().lower(), [])
        if len(cand) == 1:
            pn = cand[0]
        if t is None or not (0 <= pn < len(score.parts)):
            continue
        rows.append((t, pn, r.get("label", "")))
    # Rows follow the unfolded order: after a repeat the same bars come again. A segment runs to the next
    # row; when the next row jumps back (repeat), it runs to the next later annotation instead.
    times = sorted({t for t, _, _ in rows})
    segs = []
    seen = set()
    for i, (t, pn, lab) in enumerate(rows):
        end = rows[i + 1][0] if i + 1 < len(rows) else score.total
        if end <= t:
            later = [x for x in times if x > t]
            end = later[0] if later else score.total
        key = (t, pn)
        if end > t and key not in seen:
            seen.add(key)
            segs.append((t, end, pn, lab))
    segs.sort(key=lambda x: x[0])
    return segs
