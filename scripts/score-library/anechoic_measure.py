"""Measure single players of the Aalto anechoic orchestra note by note, labelled from the score.

Material (reference-audio/anechoic/, git-ignored):
  aalto/beethoven/*.mp3                 one player per track, no room, all recorded with the same gain
  phenicx/PHENICX-Anechoic/annotations  hand-aligned onset/offset of every note, per instrument group
Score: Beethoven, Symphony 7, I, bars 1-53 (OpenScore Orchestra), which gives each note its written
dynamic, slur and staccato.

  python -I scripts/score-library/anechoic_measure.py            # measure, write notes JSON, print summary
  python -I scripts/score-library/anechoic_measure.py --summary  # only re-print from the JSON
  python -I scripts/score-library/anechoic_measure.py --compare fl1_6 LABEL=RENDER.wav [LABEL=RENDER.wav ...]
        # one player against other renditions of the same part played at the same times (a sample patch
        # rendered from patch_lab.py passage), side by side

Levels are dB FS of the frontal microphone (mic 6). Because every track shares the same gain, level
differences between instruments are real differences at the microphone (one player each, ~2 m, on axis).
"""
from __future__ import annotations

import json
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "emulation"))
import mxl  # noqa: E402
import audio_tools as at  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
AN = os.path.join(ROOT, "reference-audio", "anechoic")
SCORE = os.path.join(ROOT, "reference-scores", "raw", "openscore-orchestra", "repo", "data",
                     "Beethoven,_Ludwig_van", "Symphony_No.7,_Op.92", "1", "Beethoven_Op.92_1.mxl")
OUT = os.path.join(AN, "analysis", "beethoven7_notes.json")
# track file stem -> (score part name, annotation group, YIN range Hz)
TRACKS = {
    "fl1_6": ("Flute 1", "flute", (220, 2400)), "fl2_6": ("Flute 2", "flute", (220, 2400)),
    "ob1_6": ("Oboe 1", "oboe", (200, 2000)), "ob2_6": ("Oboe 2", "oboe", (200, 2000)),
    "cl1_6": ("A Clarinet 1", "clarinet", (120, 1800)), "cl2_6": ("A Clarinet 2", "clarinet", (120, 1800)),
    "bsn1_6": ("Bassoon 1", "bassoon", (50, 700)), "bsn2_6": ("Bassoon 2", "bassoon", (50, 700)),
    "corno1_6": ("A Horn 1", "horn", (60, 900)), "corno2_6": ("A Horn 2", "horn", (60, 900)),
    "tr1_6": ("D Trumpet 1", "trumpet", (140, 1200)), "tr2_6": ("D Trumpet 2", "trumpet", (140, 1200)),
    "vl1a_6": ("Violin 1", "violin", (180, 2800)), "vl1b_6": ("Violin 1", "violin", (180, 2800)),
    "vl2a_6": ("Violin 2", "violin", (180, 2800)), "vl2b_6": ("Violin 2", "violin", (180, 2800)),
    "vlaa_6": ("Viola", "viola", (120, 1600)), "vlab_6": ("Viola", "viola", (120, 1600)),
    "vc_6": ("Violoncello", "cello", (60, 900)), "kb_6": ("Contrabass", "doublebass", (35, 400)),
}
INSTR = {"fl": "flute", "ob": "oboe", "cl": "clarinet", "bsn": "bassoon", "corno": "horn", "tr": "trumpet",
         "vl1": "violin", "vl2": "violin", "vla": "viola", "vc": "cello", "kb": "double bass"}
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
ORDER_TOL = 0.6       # quarters between a note and a row it takes by order (the errors seen are 0.25-0.5)
SCORE_BPM_O = 100.0   # tempo of the unaligned '_o' annotation files
LEAD_Q = 4.0          # and their lead-in, in quarters


def name_to_midi(s):
    v = NAMES[s[0]]
    i = 1
    while s[i] in "#b":
        v += 1 if s[i] == "#" else -1
        i += 1
    return 12 * (int(s[i:]) + 1) + v


def read_ann(group):
    d = os.path.join(AN, "phenicx", "PHENICX-Anechoic", "annotations", "beethoven")
    al = [l.strip().split(",") for l in open(os.path.join(d, group + ".txt")) if l.strip()]
    un = [l.strip().split(",") for l in open(os.path.join(d, group + "_o.txt")) if l.strip()]
    rows = []
    for a, u in zip(al, un):
        rows.append({"t0": float(a[0]), "t1": float(a[1]), "midi": name_to_midi(a[2]),
                     "q": float(u[0]) / (60 / SCORE_BPM_O) - LEAD_Q,
                     "qdur": (float(u[1]) - float(u[0])) / (60 / SCORE_BPM_O)})
    return rows


def changing_spans(part):
    """Stretches where the written level is moving (hairpins, 'cresc.', 'dim.') until the next dynamic."""
    spans = [(float(s), float(e)) for s, e, _ in part.wedges]
    marks = sorted(float(t) for t, m in part.dynamics if m in mxl.DYN_LEVEL and m not in mxl.ACCENT_ONLY)
    for t, w in part.words:
        wl = w.lower()
        if "cresc" in wl or "dim" in wl or "decresc" in wl or "calando" in wl or "morendo" in wl:
            nxt = next((m for m in marks if m > float(t)), float(t) + 64)
            spans.append((float(t), nxt))
    return spans


END_Q = 53 * 4     # the annotated excerpt: bars 1-53


def events(part, score):
    """Score notes of one part as sounding events: chords collapse to their top note, and notes written with
    tremolo strokes (the abbreviation for repeated eighths/sixteenths) are expanded into the repeats."""
    by_on = defaultdict(list)
    for n in part.notes:
        if n.midi is not None and not n.grace and float(n.onset) < END_Q:
            by_on[float(n.onset)].append(n)
    ev = []
    for on in sorted(by_on):
        grp = sorted(by_on[on], key=lambda n: n.midi)
        top = grp[-1]
        dur = float(top.dur)
        # MusicXML writes the marks of a chord (tremolo strokes, staccato, accent, slur) on one of its notes,
        # usually the first, which is not the top one: read them from the whole chord
        artic = {a for n in grp for a in n.artic}
        trem = max(n.trem for n in grp)
        base = {"midi": top.midi, "midis": [n.midi for n in grp], "chord": len(grp), "dyn": top.dyn,
                "written_q": dur,
                "accent": top.accent_dyn or ("accent" if ("accent" in artic or "strong-accent" in artic) else None),
                "slur": any(n.in_slur for n in grp), "slur_start": any(n.slur_start for n in grp),
                "stacc": any(a in artic for a in ("staccato", "staccatissimo", "spiccato")),
                "bar": int(score.measure_at(top.onset)) + 1}
        unit = 0.5 / 2 ** (trem - 1) if 1 <= trem <= 3 else None
        if unit and dur > unit + 1e-6:
            for i in range(int(round(dur / unit))):
                ev.append(dict(base, on=on + i * unit, dur=unit, rep=True))
        else:
            ev.append(dict(base, on=on, dur=dur, rep=False))
    return ev


def trough(te, env, t, before=0.08, after=0.04):
    a, b = np.searchsorted(te, [t - before, t + after])
    b = max(b, a + 1)
    return a + int(np.argmin(env[a:b]))


def match_report(stem, ev, file=None, limit=12):
    """Say on stderr which score events got no annotation row: their time is not a measured one."""
    file = file or sys.stderr
    n_pos = sum(1 for e in ev if e["src"] == "position")
    n_ord = sum(1 for e in ev if e["src"] == "order")
    un = [e for e in ev if e["row"] is None]
    head = (f"[timed_events] {stem} {TRACKS[stem][0]}: {len(ev)} score notes, {n_pos + n_ord} on an annotation row "
            f"({n_pos} by position, {n_ord} by order)")
    if not un:
        print(head, file=file)
        return
    out = sum(1 for e in un if e["extrap"])
    print(f"{head}, {len(un)} WITHOUT a row: their time is interpolated, not measured"
          + (f" ({out} of them lie outside the annotated stretch and all get its first or last time)" if out else ""),
          file=file)
    print("    " + "; ".join(f"bar {e['bar']} q {e['on']:g} {mxl.pname(e['midi'])}" for e in un[:limit])
          + (f"; ... {len(un) - limit} more" if len(un) > limit else ""), file=file)
    print(f"    check: python -I -X utf8 scripts/score-library/anechoic_check.py {stem} --audio", file=file)


def timed_events(stem, score, report=True):
    """Score events of the part a track plays, each with the time the annotation gives it ('t') and whether a
    row of the annotation matched it ('row'). Also returns the score-time -> audio-time function.

    'src' says where the time of an event comes from: 'position' (a row with the same pitch at the same place in
    the score), 'order' (a row taken by order between matched neighbours) or 'interpolated' (no row: the time is
    read off the score-time -> audio-time line and is NOT a measured time; 'extrap' marks the ones outside the
    annotated stretch, where that line is flat). A summary of what did not match goes to stderr unless report is
    False. The annotation's score positions are wrong in places, so a matched row is not proof either:
    anechoic_check.py checks every time against the written rhythm and against the player's own recording."""
    part_name, group, _ = TRACKS[stem]
    part = next(p for p in score.parts if p.name == part_name)
    ann = read_ann(group)
    ev = events(part, score)
    at_q = {}
    for r in ann:
        at_q.setdefault(round(r["q"], 3), []).append(r["t0"])
    aq = np.array(sorted(at_q))
    tq = np.array([np.median(at_q[q]) for q in aq])

    def q_to_t(q):
        return float(np.interp(q, aq, tq))

    rows_by = defaultdict(list)
    for i, r in enumerate(ann):
        rows_by[r["midi"]].append(i)
    used = set()
    for e in ev:   # annotation row of every event: same pitch, same place in the score
        tol = 0.13 if e["dur"] <= 0.5 else 0.3
        cand = [(abs(ann[i]["q"] - e["on"]), i) for i in rows_by[e["midi"]]
                if i not in used and abs(ann[i]["q"] - e["on"]) <= tol]
        e["row"] = min(cand)[1] if cand else None
        e["src"] = "position" if cand else "interpolated"
        if cand:
            used.add(e["row"])
    # The annotation's score positions are wrong in places (two notes given the same position, the rest of the
    # bar a sixteenth early), which leaves a run of events unmatched. Its order and its audio times are right, so
    # a run of unmatched events takes the unused rows that lie between its matched neighbours when their pitches
    # are the same sequence. Only rows the annotation places within ORDER_TOL of the event: when the neighbours
    # are themselves on a wrong row, a row of the same pitch from another bar would fit the count (it put an
    # oboe and a bassoon note two seconds early).
    k = 0
    while k < len(ev):
        if ev[k]["row"] is not None:
            k += 1
            continue
        j = k
        while j < len(ev) and ev[j]["row"] is None:
            j += 1
        lo = max((e["row"] for e in ev[:k] if e["row"] is not None), default=-1)
        hi = next((e["row"] for e in ev[j:] if e["row"] is not None), len(ann))
        free = [i for i in range(lo + 1, hi) if i not in used]
        if len(free) == j - k and all(ann[i]["midi"] == e["midi"] and abs(ann[i]["q"] - e["on"]) <= ORDER_TOL
                                      for i, e in zip(free, ev[k:j])):
            for i, e in zip(free, ev[k:j]):
                e["row"] = i
                e["src"] = "order"
                used.add(i)
        k = j
    for e in ev:
        e["t"] = ann[e["row"]]["t0"] if e["row"] is not None else q_to_t(e["on"])
        e["extrap"] = e["row"] is None and not (aq[0] <= e["on"] <= aq[-1])
    if report:
        match_report(stem, ev)
    return part, ev, q_to_t


def measure_track(stem, score, codes, path=None):
    """Measure every note of one track. 'path' replaces the anechoic recording with another rendition of the
    same part played at the same times (a sample-library render), measured the same way."""
    part_name, group, (fmin, fmax) = TRACKS[stem]
    part, ev, q_to_t = timed_events(stem, score)
    path = path or os.path.join(AN, "aalto", "beethoven", f"beethoven_{stem}.mp3")
    x, sr = at.load(path)
    te, env = at.rms_db(x, sr, hop_s=0.005, win_s=0.02)
    xl, srl = at.load(path, sr_out=16000)
    ty, f0, ap = at.yin(xl, srl, fmin=fmin, fmax=fmax, win_s=max(0.025, 2.2 / fmin))
    yhop = float(np.median(np.diff(ty)))
    floor = max(float(np.percentile(env, 5)), -110.0)
    spans = changing_spans(part)

    out = []
    # why a score note has no row in the JSON: counted, written to the JSON and printed, never dropped silently
    skipped = {"no_annotation_row": 0, "window_too_short": 0, "not_sounding": 0, "onset_too_late": 0}
    prev_ref = None
    prev_end_q = None
    for k, e in enumerate(ev):
        on, dur = e["on"], e["dur"]
        adjacent = prev_end_q is not None and prev_end_q >= on - 0.05
        p_ref, prev_ref, prev_end_q = prev_ref, None, on + dur
        if e["row"] is None:
            skipped["no_annotation_row"] += 1
            continue
        t_exp = e["t"]
        nxt = ev[k + 1] if k + 1 < len(ev) else None
        t_next = nxt["t"] if nxt else None
        written_s = q_to_t(on + dur) - q_to_t(on)
        if written_s <= 0.03:
            written_s = dur * 0.6
        rest_after = nxt is None or (nxt["on"] - (on + dur)) > 0.2
        a = int(np.searchsorted(te, t_exp + 0.01))
        b_t = t_exp + written_s + 0.3
        if t_next is not None:
            b_t = min(b_t, t_next - 0.03)
        b = int(np.searchsorted(te, b_t))
        if b - a < 4:
            skipped["window_too_short"] += 1
            continue
        ref = float(np.percentile(env[a:b], 90))
        if ref < floor + 12:      # the player is not sounding here
            skipped["not_sounding"] += 1
            continue
        prev_ref = ref
        i_tr = trough(te, env, t_exp)
        depth = ref - float(env[i_tr])
        attack_ms = None
        separated = depth >= 22
        if separated:
            up20 = np.where(env[i_tr:b] >= ref - 20)[0]
            i20 = i_tr + (int(up20[0]) if len(up20) else 0)
            up3 = np.where(env[i20:b] >= ref - 3)[0]
            t_on = float(te[i20])
            if len(up3):
                attack_ms = float((te[i20 + int(up3[0])] - te[i20]) * 1000)
        elif depth >= 6:
            t_on = float(te[i_tr])
        else:
            t_on = t_exp
        t_rise = None             # when the note is within 6 dB of its level: readable with shallow dips too
        if depth >= 8:
            up6 = np.where(env[i_tr:b] >= ref - 6)[0]
            if len(up6):
                t_rise = float(te[i_tr + int(up6[0])])
        i_on = int(np.searchsorted(te, t_on))
        if b - i_on < 4:
            skipped["onset_too_late"] += 1
            continue
        ip = i_on + int(np.argmax(env[i_on:b]))
        i_lim = int(np.searchsorted(te, (t_next + 0.04) if t_next is not None else t_exp + written_s + 2.0))
        i_lim = min(i_lim, len(te) - 1)
        fall = np.where(env[ip:i_lim] < ref - 20)[0]
        ended = bool(len(fall))
        if ended:
            i_end = ip + int(fall[0])
        elif t_next is not None:
            i_end = max(ip + 1, trough(te, env, t_next))
        else:
            i_end = i_lim
        hold = np.where(env[i_on:i_end + 1] >= ref - 6)[0]
        i_drv = i_on + (int(hold[-1]) if len(hold) else 0)
        sounded = float(te[i_end] - t_on)
        driven = float(te[i_drv] - t_on)
        release_ms = None
        if rest_after and ended:
            f2 = np.where(env[i_drv:i_lim] <= ref - 26)[0]
            if len(f2):
                release_ms = float((te[i_drv + int(f2[0])] - te[i_drv]) * 1000)
        dip = (min(p_ref, ref) - float(env[i_tr])) if adjacent and p_ref is not None else None
        s0, s1 = int(t_on * sr), int(max(t_on + 0.03, float(te[i_drv])) * sr)
        xs = x[s0:s1].astype("float64")
        level = 10 * np.log10(np.mean(xs ** 2) + 1e-14)
        seg = env[i_on:i_end]
        peak_pos = float(np.argmax(seg) / max(1, len(seg) - 1)) if len(seg) > 3 else None
        shape = None
        if len(seg) >= 12:
            pk = seg.max()
            shape = [round(float(seg[int(f * (len(seg) - 1))] - pk), 1) for f in (0.1, 0.3, 0.5, 0.7, 0.9)]
        # pitch and vibrato (single notes only)
        cents = vib_ext = vib_rate = vib_delay = None
        if e["chord"] == 1:
            y0, y1 = np.searchsorted(ty, [t_on + 0.04, float(te[i_drv]) - 0.02])
            f = f0[y0:y1]
            ok = np.isfinite(f)
            if ok.sum() >= 8:
                c = 100 * (at.hz_to_midi(f[ok]) - e["midi"])
                c = c[np.abs(c - np.median(c)) < 150]
                if len(c) >= 8:
                    cents = float(np.median(c))
                    n_min = int(0.4 / yhop)
                    if len(c) >= n_min:
                        w = max(8, int(0.3 / yhop))
                        base = np.convolve(np.pad(c, w // 2, mode="edge"), np.ones(w) / w, mode="same")
                        base = base[w // 2:w // 2 + len(c)]
                        d = c - base
                        core = d[int(0.1 / yhop):-int(0.05 / yhop)] if len(d) > int(0.3 / yhop) else d
                        vib_ext = float((np.percentile(core, 95) - np.percentile(core, 5)) / 2)
                        sp = np.abs(np.fft.rfft((core - core.mean()) * np.hanning(len(core)), 4096))
                        fr = np.fft.rfftfreq(4096, yhop)
                        band = (fr >= 3.5) & (fr <= 9)
                        if sp[band].max() > 4 * np.median(sp[(fr > 1) & (fr < 20)]) and \
                                sp[band].max() >= sp[(fr > 1) & (fr < 20)].max() * 0.99:
                            vib_rate = float(fr[band][np.argmax(sp[band])])
                            ww = max(4, int(0.16 / yhop))
                            if len(d) >= int(0.8 / yhop):
                                ext = np.array([(d[i:i + ww].max() - d[i:i + ww].min()) / 2
                                                for i in range(0, len(d) - ww)])
                                target = float(np.median(ext[len(ext) // 2:]))
                                reach = np.where(ext >= 0.7 * target)[0]
                                if len(reach):
                                    vib_delay = float(reach[0] * yhop + 0.04)
        # brightness: spectral centroid of the held part
        cen = None
        h0, h1 = int((t_on + 0.03) * sr), int((float(te[i_drv]) - 0.01) * sr)
        if h1 - h0 >= 2048:
            xb = x[h0:h1].astype("float64")
            nfr = max(1, (len(xb) - 2048) // 1024)
            mag = np.zeros(1025)
            for q in range(nfr):
                mag += np.abs(np.fft.rfft(xb[q * 1024:q * 1024 + 2048] * np.hanning(2048)))
            fr = np.fft.rfftfreq(2048, 1 / sr)
            sel = (fr > 80) & (fr < 12000)
            cen = float((fr[sel] * mag[sel]).sum() / (mag[sel].sum() + 1e-12))
        r3 = (lambda v, nd=1: None if v is None else round(v, nd))
        out.append({
            "track": stem, "part": part_name, "bar": e["bar"], "q": on, "midi": e["midi"], "chord": e["chord"],
            # where t_on's reference comes from: 'position' or 'order' (an annotation row; 'order' is the weaker
            # match). The end of the window can come from an interpolated next note: next_interpolated.
            "src": e["src"], "next_interpolated": bool(nxt and nxt["row"] is None),
            "qdur": dur, "written_q": e["written_q"], "rep": e["rep"], "dyn": e["dyn"], "accent": e["accent"],
            "changing": any(s <= on < t for s, t in spans), "slur": e["slur"], "slur_start": e["slur_start"],
            "stacc": e["stacc"], "t_on": round(t_on, 4), "ann_on": t_exp, "separated": separated,
            "t_rise": None if t_rise is None else round(t_rise, 4),
            "adjacent": adjacent, "rest_after": rest_after, "ended": ended,
            "level_db": round(float(level), 2), "ref_db": round(ref, 2), "attack_ms": r3(attack_ms),
            "release_ms": r3(release_ms), "sounded_s": round(sounded, 4), "driven_s": round(driven, 4),
            "written_s": round(written_s, 4), "peak_pos": peak_pos, "shape": shape, "dip_db": r3(dip),
            "cents": r3(cents), "vib_ext": r3(vib_ext), "vib_rate": r3(vib_rate, 2), "vib_delay": r3(vib_delay, 3),
            "centroid": None if cen is None else round(cen),
        })
    return out, floor, len(ev), skipped


def med(v):
    v = [x for x in v if x is not None]
    return float(np.median(v)) if v else None


def fmt(x, nd=1):
    return "   -  " if x is None else f"{x:6.{nd}f}"


def instr_of(track):
    for prefix in sorted(INSTR, key=len, reverse=True):
        if track.startswith(prefix):
            return INSTR[prefix]
    return track


ORDER = ["flute", "oboe", "clarinet", "bassoon", "horn", "trumpet", "violin", "viola", "cello", "double bass"]
ARTIC = (("slurred", lambda n: n["slur"] and not n["stacc"] and not n["rep"]),
         ("plain", lambda n: not n["slur"] and not n["stacc"] and not n["rep"]),
         ("staccato", lambda n: n["stacc"] and not n["rep"]),
         ("repeated", lambda n: n["rep"]))
LENGTHS = (("16th", 0, 0.26), ("8th", 0.26, 0.51), ("quarter", 0.51, 1.01), ("long", 1.01, 99))


def tables(notes):
    """Aggregates per instrument, as plain data (also written to the JSON)."""
    by = defaultdict(list)
    for n in notes:
        by[instr_of(n["track"])].append(n)
    t = {}
    for ins in ORDER:
        ns = by[ins]
        steady = [n for n in ns if not n["changing"]]
        row = {"notes": len(ns)}
        row["level"] = {d: [med([n["level_db"] for n in steady if n["dyn"] == d and n["qdur"] >= 0.5]),
                            sum(1 for n in steady if n["dyn"] == d and n["qdur"] >= 0.5)]
                        for d in ("pp", "p", "f", "ff")}
        row["centroid"] = {"soft": med([n["centroid"] for n in steady if n["dyn"] in ("pp", "p")]),
                           "loud": med([n["centroid"] for n in steady if n["dyn"] in ("f", "ff")])}
        att = [n["attack_ms"] for n in ns if n["attack_ms"] is not None]
        row["attack"] = {"n": len(att), "q25": pct(att, 25), "med": pct(att, 50), "q75": pct(att, 75),
                         "soft": med([n["attack_ms"] for n in ns if n["dyn"] in ("pp", "p")]),
                         "loud": med([n["attack_ms"] for n in ns if n["dyn"] in ("f", "ff")])}
        rel = [n["release_ms"] for n in ns if n["release_ms"] is not None]
        row["release"] = {"n": len(rel), "q25": pct(rel, 25), "med": pct(rel, 50), "q75": pct(rel, 75)}
        gate = {}
        for lab, sel in ARTIC:
            for ln, lo, hi in LENGTHS:
                v = [n for n in ns if sel(n) and lo < n["qdur"] <= hi and n["written_s"] > 0.05]
                if len(v) >= 4:
                    gate[f"{lab} {ln}"] = {"n": len(v),
                                           "driven": med([n["driven_s"] / n["written_s"] for n in v]),
                                           "audible": med([n["sounded_s"] / n["written_s"] for n in v]),
                                           "written_s": med([n["written_s"] for n in v])}
        row["gate"] = gate
        row["join"] = {lab: [med(v), len(v)] for lab, v in (
            ("slurred", [n["dip_db"] for n in ns if n["dip_db"] is not None and n["slur"] and not n["slur_start"]
                         and not n["rep"]]),
            ("tongued/bowed", [n["dip_db"] for n in ns if n["dip_db"] is not None and not n["slur"]
                               and not n["rep"]]),
            ("repeated", [n["dip_db"] for n in ns if n["dip_db"] is not None and n["rep"]]))}
        longn = [n for n in ns if n["vib_ext"] is not None]
        vib = [n for n in longn if n["vib_rate"] is not None and n["vib_ext"] >= 8]
        row["vibrato"] = {"long_notes": len(longn), "share": len(vib) / len(longn) if longn else None,
                          "extent": med([n["vib_ext"] for n in vib]), "rate": med([n["vib_rate"] for n in vib]),
                          "delay": med([n["vib_delay"] for n in vib]),
                          "still": med([n["vib_ext"] for n in longn if n not in vib])}
        held = [n for n in steady if n["shape"] and n["qdur"] >= 1 and not n["rep"]]
        row["shape"] = {"n": len(held),
                        "curve": [round(float(v), 1) for v in np.median(np.array([n["shape"] for n in held]), axis=0)]
                        if len(held) >= 4 else None, "peak_pos": med([n["peak_pos"] for n in held])}
        row["cents"] = med([n["cents"] for n in ns])
        t[ins] = row
    return t


def pct(v, p):
    v = [x for x in v if x is not None]
    return float(np.percentile(v, p)) if v else None


def summary(notes):
    sys.stdout.reconfigure(encoding="utf-8")
    t = tables(notes)
    print(f"{len(notes)} measured notes\n")
    print("LEVEL by written dynamic, steady notes of an eighth or longer (dB FS at the mic; n in brackets)")
    print(f"{'':12}" + "".join(f"{d:>14}" for d in ("pp", "p", "f", "ff")) + "   ff-p  ff-pp")
    for ins in ORDER:
        lv = t[ins]["level"]
        dif = (lambda a, b: None if lv[a][0] is None or lv[b][0] is None else lv[a][0] - lv[b][0])
        print(f"{ins:12}" + "".join(f"{fmt(lv[d][0])} [{lv[d][1]:>3}] " for d in ("pp", "p", "f", "ff"))
              + f"{fmt(dif('ff', 'p'))} {fmt(dif('ff', 'pp'))}")
    print("\nBALANCE: one player relative to one violin at the same written dynamic (dB, n >= 5)")
    for d in ("pp", "p", "ff"):
        ref = t["violin"]["level"][d][0]
        print(f"  {d:>2}: " + "  ".join(f"{ins} {t[ins]['level'][d][0] - ref:+.1f}" for ins in ORDER
                                      if t[ins]["level"][d][0] is not None and t[ins]["level"][d][1] >= 5))
    print("\nBRIGHTNESS: spectral centroid (Hz), soft (pp, p) vs loud (f, ff)")
    for ins in ORDER:
        c = t[ins]["centroid"]
        print(f"  {ins:12} soft {fmt(c['soft'], 0)}  loud {fmt(c['loud'], 0)}  ratio "
              f"{fmt(c['loud'] / c['soft'] if c['soft'] and c['loud'] else None, 2)}")
    print("\nATTACK: ms from -20 dB to -3 dB of the note level, notes starting from silence (resolution ~10 ms)")
    print("RELEASE: ms for a 20 dB fall once the player lets go, notes followed by a rest")
    for ins in ORDER:
        a, r = t[ins]["attack"], t[ins]["release"]
        print(f"  {ins:12} attack q25 {fmt(a['q25'])} med {fmt(a['med'])} q75 {fmt(a['q75'])} (n={a['n']:>3}) soft "
              f"{fmt(a['soft'])} loud {fmt(a['loud'])} | release q25 {fmt(r['q25'])} med {fmt(r['med'])} q75 "
              f"{fmt(r['q75'])} (n={r['n']})")
    print("\nNOTE LENGTH as a share of the written value: driven (level within 6 dB of the note) / audible (until "
          "20 dB down or the next note); written length in s")
    for ins in ORDER:
        print(f"  {ins}")
        for k, g in t[ins]["gate"].items():
            print(f"      {k:18} driven {g['driven']:.2f}  audible {g['audible']:.2f}  ({g['written_s']:.2f} s, "
                  f"n={g['n']})")
    print("\nJOIN between two consecutive notes: depth of the level dip (dB)")
    for ins in ORDER:
        print(f"  {ins:12} " + "   ".join(f"{k} {fmt(v[0])} (n={v[1]})" for k, v in t[ins]["join"].items()))
    print("\nVIBRATO on notes of 0.4 s or more: share with vibrato, extent (+-cents), rate (Hz), delay (s)")
    for ins in ORDER:
        v = t[ins]["vibrato"]
        print(f"  {ins:12} {fmt(100 * v['share'] if v['share'] is not None else None, 0)}% of {v['long_notes']:>3} | "
              f"extent {fmt(v['extent'])} rate {fmt(v['rate'], 2)} delay {fmt(v['delay'], 2)} | notes without: "
              f"wobble {fmt(v['still'])}")
    print("\nSHAPE of held notes (a quarter or longer, steady dynamic): level at 10/30/50/70/90 % of the note, dB "
          "below its peak; where the peak falls (0-1)")
    for ins in ORDER:
        sh = t[ins]["shape"]
        if sh["curve"]:
            print(f"  {ins:12} " + " ".join(f"{v:6.1f}" for v in sh["curve"]) + f" | peak at {sh['peak_pos']:.2f} "
                  f"(n={sh['n']})")
    print("\nTUNING: median deviation from equal temperament at A=440 (cents)")
    print("  " + "  ".join(f"{ins} {fmt(t[ins]['cents'])}" for ins in ORDER))


def compare(stem, sources):
    """Side by side: the anechoic player of one track and other renditions of the same part (LABEL=WAV)."""
    sys.stdout.reconfigure(encoding="utf-8")
    score = mxl.parse(SCORE)
    codes = mxl.instrument_codes(score)
    real = measure_track(stem, score, codes)[0]
    cols = {"real": real}
    for src in sources:
        label, _, wav = src.partition("=")
        cols[label] = measure_track(stem, score, codes, path=wav)[0]
    by_q = {round(n["q"], 3): n for n in real}
    labels = list(cols)

    def row(name, fn, nd=1):
        vals = [fn(cols[k]) for k in labels]
        print(f"  {name:<44}" + "".join(f"{'-' if v is None else format(v, f'.{nd}f'):>12}" for v in vals))

    print(f"{'':46}" + "".join(f"{k:>12}" for k in labels))
    row("notes measured", lambda ns: float(len(ns)), 0)
    steady = (lambda ns, d: [n["level_db"] for n in ns if n["dyn"] == d and not n["changing"] and n["qdur"] >= 0.5])
    row("level at written p (dB FS)", lambda ns: med(steady(ns, "p")))
    row("level at written ff", lambda ns: med(steady(ns, "ff")))
    row("ff minus p (dB)", lambda ns: None if not steady(ns, "ff") or not steady(ns, "p")
        else med(steady(ns, "ff")) - med(steady(ns, "p")))

    # the same thing note against note (a median over a mark mixes registers and is good to 1 dB at best):
    # how far a rendition sits above the player on the held notes of each mark, and the gap between the two
    def over(ns, d):
        return [n["level_db"] - by_q[round(n["q"], 3)]["level_db"] for n in ns
                if n["dyn"] == d and not n["changing"] and n["qdur"] >= 0.5 and round(n["q"], 3) in by_q]
    row("above the player on the p notes (dB)", lambda ns: med(over(ns, "p")))
    row("above the player on the ff notes (dB)", lambda ns: med(over(ns, "ff")))
    row("   p-to-ff range against the player's (dB)", lambda ns: None if not over(ns, "ff") or not over(ns, "p")
        else med(over(ns, "ff")) - med(over(ns, "p")))
    row("   spread of one mark, p notes (q75 - q25, dB)", lambda ns: None if len(steady(ns, "p")) < 4
        else pct(steady(ns, "p"), 75) - pct(steady(ns, "p"), 25))
    cen = (lambda ns, ds: med([n["centroid"] for n in ns if n["dyn"] in ds and not n["changing"]]))
    row("brightness loud / soft", lambda ns: None if not cen(ns, ("f", "ff")) or not cen(ns, ("pp", "p"))
        else cen(ns, ("f", "ff")) / cen(ns, ("pp", "p")), 2)
    row("attack -20 to -3 dB (ms)", lambda ns: med([n["attack_ms"] for n in ns]))
    row("   notes it could be read on", lambda ns: float(sum(1 for n in ns if n["attack_ms"] is not None)), 0)

    def late(ns, sel):
        v = [1000 * (n["t_on"] - by_q[round(n["q"], 3)]["t_on"]) for n in ns
             if round(n["q"], 3) in by_q and sel(by_q[round(n["q"], 3)])]
        return v
    row("onset vs the player, tongued (ms, median)", lambda ns: med(late(ns, lambda r: r["separated"])))
    row("   spread (q75 - q25)", lambda ns: None if len(late(ns, lambda r: r["separated"])) < 4 else
        pct(late(ns, lambda r: r["separated"]), 75) - pct(late(ns, lambda r: r["separated"]), 25))
    row("onset vs the player, slurred (ms, median)", lambda ns: med(late(ns, lambda r: not r["separated"])))

    # the onset above is the bottom of the dip when a hall fills the gaps, so it reads early on a render; the
    # moment a note comes within 6 dB of its level is defined the same way on both
    def rise(ns, sel):
        return [1000 * (n["t_rise"] - by_q[round(n["q"], 3)]["t_rise"]) for n in ns
                if n["t_rise"] is not None and round(n["q"], 3) in by_q
                and by_q[round(n["q"], 3)]["t_rise"] is not None and sel(by_q[round(n["q"], 3)])]
    for lab, sel in (("tongued, long", lambda r: r["separated"] and r["driven_s"] >= 0.2),
                     ("tongued, short", lambda r: r["separated"] and r["driven_s"] < 0.2),
                     ("slurred", lambda r: not r["separated"])):
        row(f"speaks vs the player, {lab} (ms)", lambda ns, sel=sel: med(rise(ns, sel)))
        row("   spread (q75 - q25) / notes", lambda ns, sel=sel: None if len(rise(ns, sel)) < 4 else
            pct(rise(ns, sel), 75) - pct(rise(ns, sel), 25))
        row("   notes", lambda ns, sel=sel: float(len(rise(ns, sel))), 0)
    short = (lambda ns, d: [n["level_db"] for n in ns if n["dyn"] == d and not n["changing"] and n["qdur"] <= 0.25])
    row("short notes, level at p (dB FS)", lambda ns: med(short(ns, "p")))
    row("short notes, level at ff", lambda ns: med(short(ns, "ff")))
    row("short notes, level at f", lambda ns: med(short(ns, "f")))
    row("long notes, level at f", lambda ns: med(steady(ns, "f")))
    for lab, sel in ARTIC:
        for ln, lo, hi in LENGTHS:
            pick = (lambda ns: [n for n in ns if sel(n) and lo < n["qdur"] <= hi and n["written_s"] > 0.05])
            if len(pick(real)) >= 4:
                row(f"held share, {lab} {ln} (n={len(pick(real))})",
                    lambda ns: med([n["driven_s"] / n["written_s"] for n in pick(ns)]), 2)
    row("dip at a slurred join (dB)", lambda ns: med([n["dip_db"] for n in ns if n["dip_db"] is not None
                                                      and n["slur"] and not n["slur_start"] and not n["rep"]]))
    row("dip at a tongued join (dB)", lambda ns: med([n["dip_db"] for n in ns if n["dip_db"] is not None
                                                      and not n["slur"]]))
    longn = (lambda ns: [n for n in ns if n["vib_ext"] is not None])
    vib = (lambda ns: [n for n in longn(ns) if n["vib_rate"] is not None and n["vib_ext"] >= 8])
    row("long notes with vibrato (%)", lambda ns: 100 * len(vib(ns)) / len(longn(ns)) if longn(ns) else None, 0)
    row("vibrato width (+- cents)", lambda ns: med([n["vib_ext"] for n in vib(ns)]))
    row("vibrato rate (Hz)", lambda ns: med([n["vib_rate"] for n in vib(ns)]), 2)
    row("vibrato reaches its width after (s)", lambda ns: med([n["vib_delay"] for n in vib(ns)]), 2)
    row("width on the notes without vibrato", lambda ns: med([n["vib_ext"] for n in longn(ns) if n not in vib(ns)]))
    held = (lambda ns: [n for n in ns if n["shape"] and n["qdur"] >= 1 and not n["rep"] and not n["changing"]])
    for i, f in enumerate((10, 30, 50, 70, 90)):
        row(f"held note level at {f} % (dB below peak)", lambda ns, i=i: med([n["shape"][i] for n in held(ns)]))
    row("tuning (cents from A=440)", lambda ns: med([n["cents"] for n in ns]))
    return cols


def main():
    if "--compare" in sys.argv:
        i = sys.argv.index("--compare")
        compare(sys.argv[i + 1], sys.argv[i + 2:])
        return
    if "--summary" not in sys.argv:
        score = mxl.parse(SCORE)
        codes = mxl.instrument_codes(score)
        allnotes = []
        floors = {}
        skipped = {}
        for stem in TRACKS:
            ns, floor, total, skip = measure_track(stem, score, codes)
            floors[stem] = floor
            skipped[stem] = {"score_notes": total, "measured": len(ns), **skip}
            allnotes += ns
            why = ", ".join(f"{k} {v}" for k, v in skip.items() if v)
            print(f"{stem:10} {len(ns):4} of {total:4} score notes measured, noise floor {floor:.1f} dB"
                  + (f" (not measured: {why})" if why else ""), flush=True)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        json.dump({"floors": floors, "skipped": skipped, "notes": allnotes, "tables": tables(allnotes)},
                  open(OUT, "w", encoding="utf-8"))
    data = json.load(open(OUT, encoding="utf-8"))
    summary(data["notes"])


if __name__ == "__main__":
    main()
