"""Micro-tests of a sampled solo patch for the comparison with the anechoic players (60 BPM: 1 beat = 1 s).

  python scripts/score-library/patch_lab.py gen TRACK PATCH PITCH OUT_DIR       # build.json + schedule.json
  python scripts/score-library/patch_lab.py measure OUT_DIR RENDER.wav          # prints and writes measure.json
  python scripts/score-library/patch_lab.py speed TRACK PATCH PITCH OUT_DIR     # fast notes: build.json + schedule.json
  python scripts/score-library/patch_lab.py speed-measure OUT_DIR RENDER.wav [LABEL]
  python scripts/score-library/patch_lab.py passage STEM PATCH TRACK REF.wav OUT_DIR [dyn_table.json [BRIGHT [WIDTH]]]
        # the Beethoven part of one anechoic player (STEM as in anechoic_measure.TRACKS, e.g. fl1_6) as MIDI at
        # the player's own onsets: build.json (reference audio track + patch track with the take 'escrito'),
        # medido.json, puerta.json and fraseo.json (further takes, for scripts/emulation/midi_takes.py).
        # BRIGHT (0.5): loud held notes lean to the brighter recording. WIDTH (0.3): each held note takes the
        # recording whose vibrato is nearest to the player's on that note, the one without vibrato included
        # (the table then needs it: dyn-table ... 25), and short notes go to the band without vibrato.
  python scripts/score-library/patch_lab.py dyn-table TAKE.json OUT_DIR TRACK [RECS]   # items tabla_N.json + render jobs
        # RECS: comma-separated vibrato values, one per recording (default 62,110; 25 = the one without vibrato)
  python scripts/score-library/patch_lab.py dyn-table-measure OUT_DIR [OUT_DIR ...]    # their renders -> dyn_table.json
        # level, brightness and vibrato width of every held pitch of the take per vibrato recording and dynamics
        # value: what 'fraseo' is placed with. Add each item as a temporary take of the lab track, render it,
        # remove it. Several folders (one per dyn-table call) are merged into the table of the first.
  python scripts/score-library/patch_lab.py short-gen OUT_DIR TRACK [VALUES [PITCHES]]   # comma-separated lists
  python scripts/score-library/patch_lab.py short-measure OUT_DIR [OUT_DIR ...]
        # peak of short notes against the dynamics value (the law SHORT_LAW): item.json as a temporary take,
        # render.json sent, then measured

Measure a patch on its close microphone: a hall microphone hides the gaps between notes, the attack and the
length of short notes (see docs/score-library.md).

The speed test (PITCH is the bottom of a major scale up a ninth and back, 16 notes; at two dynamics values):
  tongued  the scale at 215, 150, 107, 90, 75 and 60 ms per note, velocity 110 and 127
  slurred  the same, overlapped, velocity 30, 64, 100 and 127
  rep      one pitch repeated at those spacings, velocity 110 and 127, sent 50 and 90 ms
  measured per run: notes that reach their pitch, how late the pitch arrives and how evenly, share of the time on
  the note, dip between notes; per repetition: depth of the gap, when each note comes within 6 dB, peak spread

The first tests, all on one pitch:
  rep     6 tongued notes 0.22 s apart (the sixteenths of the Beethoven excerpt): velocity x length x dynamics
  stacc   3 notes 0.95 s apart at 0.4 of their value
  step    held notes at fixed dynamics values, close together around the layer changes
  ramp    one held note with the dynamics controller moving 20 -> 127 and 127 -> 20 over 10 s
  att     1.5 s notes at velocity 127 for several dynamics values
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "emulation"))
import audio_tools as at  # noqa: E402

DYN_CC, EXPR_CC, VIB_CC = 1, 11, 21
REP_IOI = 0.22
STEPS = [20, 26, 30, 34, 36, 38, 40, 42, 44, 48, 56, 64, 72, 80, 84, 86, 88, 90, 92, 96, 104, 112, 120, 127]


def gen(track, patch, pitch, out):
    os.makedirs(out, exist_ok=True)
    notes, ccs, segs = [], [{"beat": 0.0, "cc": EXPR_CC, "value": 127}, {"beat": 0.0, "cc": VIB_CC, "value": 25}], []
    t = 1.0

    def cc(tt, c, v):
        ccs.append({"beat": round(max(0.0, tt), 4), "cc": c, "value": int(v)})

    for dyn in (60, 105):
        for vel in (40, 80, 110, 127):
            for gate in (0.3, 0.5, 0.8):
                cc(t - 0.4, DYN_CC, dyn)
                ns = [(t + k * REP_IOI, REP_IOI * gate) for k in range(6)]
                for a, L in ns:
                    notes.append({"pitch": pitch, "beat": round(a, 4), "len": round(L, 4), "vel": vel})
                segs.append({"kind": "rep", "dyn": dyn, "vel": vel, "gate": gate, "notes": ns})
                t += 6 * REP_IOI + 1.4
    for dyn in (60, 105):
        for vel in (80, 127):
            cc(t - 0.4, DYN_CC, dyn)
            ns = [(t + k * 0.95, 0.38) for k in range(3)]
            for a, L in ns:
                notes.append({"pitch": pitch, "beat": round(a, 4), "len": L, "vel": vel})
            segs.append({"kind": "stacc", "dyn": dyn, "vel": vel, "notes": ns})
            t += 3 * 0.95 + 1.5
    for v in STEPS:
        cc(t - 0.4, DYN_CC, v)
        notes.append({"pitch": pitch, "beat": round(t, 4), "len": 1.8, "vel": 110})
        segs.append({"kind": "step", "dyn": v, "notes": [(t, 1.8)]})
        t += 3.0
    for a, b in ((20, 127), (127, 20)):
        cc(t - 0.4, DYN_CC, a)
        notes.append({"pitch": pitch, "beat": round(t, 4), "len": 12.0, "vel": 110})
        for k in range(101):
            cc(t + 1.0 + 0.1 * k, DYN_CC, round(a + (b - a) * k / 100))
        segs.append({"kind": "ramp", "from": a, "to": b, "notes": [(t, 12.0)], "t_ramp": t + 1.0})
        t += 14.5
    for dyn in (30, 45, 60, 80, 100, 120):
        cc(t - 0.4, DYN_CC, dyn)
        notes.append({"pitch": pitch, "beat": round(t, 4), "len": 1.5, "vel": 127})
        segs.append({"kind": "att", "dyn": dyn, "notes": [(t, 1.5)]})
        t += 3.0
    ccs.sort(key=lambda c: c["beat"])
    bars = int(t // 4) + 2
    build = {"type": "build_beat", "tempo": 60, "timesig": [4, 4], "tracks": [
        {"name": track, "fx": [{"patch": patch}],
         "midi": [{"bar": 1, "bars": bars, "name": "LAB", "cc_shape": "square", "notes": notes, "cc": ccs}]}]}
    json.dump(build, open(os.path.join(out, "build.json"), "w"))
    json.dump({"track": track, "pitch": pitch, "bars": bars, "segments": segs}, open(os.path.join(out, "schedule.json"), "w"))
    print(f"{len(notes)} notes, {bars} bars ({t:.0f} s)")


def note_stats(te, env, t0, t_next, ref=None):
    """Onset and length of one note from the level curve; times relative to the note-on."""
    a, b = np.searchsorted(te, [t0 - 0.03, t_next - 0.01])
    seg = env[a:b]
    if len(seg) < 4:
        return None
    pk = float(seg.max()) if ref is None else ref
    lo = float(env[max(0, a - 6):a + 8].min())
    i6 = np.where(seg >= pk - 6)[0]
    i3 = np.where(seg >= pk - 3)[0]
    i20 = np.where(seg >= pk - 20)[0]
    return {"peak": round(float(seg.max()), 1), "before": round(lo, 1),
            "t_m6_ms": round(1000 * float(te[a + i6[0]] - t0)) if len(i6) else None,
            "attack_ms": round(1000 * float(te[a + i3[0]] - te[a + i20[0]])) if len(i3) and len(i20) else None,
            "driven_ms": round(1000 * float(te[a + i6[-1]] - te[a + i6[0]])) if len(i6) else None,
            "dip_db": round(float(seg.max() - env[max(a, b - 8):b + 2].min()), 1)}


def centroid(x, sr, t0, t1):
    s = x[int(t0 * sr):int(t1 * sr)].astype("float64")
    if len(s) < 2048:
        return None
    mag = np.abs(np.fft.rfft(s * np.hanning(len(s))))
    fr = np.fft.rfftfreq(len(s), 1 / sr)
    sel = (fr > 80) & (fr < 12000)
    return round(float((fr[sel] * mag[sel]).sum() / (mag[sel].sum() + 1e-12)))


def measure(out, wav):
    sched = json.load(open(os.path.join(out, "schedule.json")))
    x, sr = at.load(wav)
    te, env = at.rms_db(x, sr, hop_s=0.005, win_s=0.02)
    res = {"rep": [], "stacc": [], "step": [], "ramp": [], "att": []}
    med = (lambda v: None if not [u for u in v if u is not None] else float(np.median([u for u in v if u is not None])))
    for s in sched["segments"]:
        ns = s["notes"]
        if s["kind"] in ("rep", "stacc"):
            ioi = ns[1][0] - ns[0][0]
            st = [note_stats(te, env, a, a + ioi) for a, L in ns]
            st = [u for u in st[1:] if u]          # the first note starts from silence: keep the repeats
            res[s["kind"]].append({k: s[k] for k in s if k != "notes"} | {
                "ioi_ms": round(1000 * ioi), "sent_ms": round(1000 * ns[0][1]),
                "peak": med([u["peak"] for u in st]), "t_m6_ms": med([u["t_m6_ms"] for u in st]),
                "driven_ms": med([u["driven_ms"] for u in st]), "dip_db": med([u["dip_db"] for u in st])})
        elif s["kind"] == "step":
            t0 = ns[0][0]
            w = (te >= t0 + 0.7) & (te < t0 + 1.7)
            res["step"].append({"dyn": s["dyn"], "db": round(float(np.median(env[w])), 1),
                                "centroid": centroid(x, sr, t0 + 0.7, t0 + 1.7)})
        elif s["kind"] == "ramp":
            tr = s["t_ramp"]
            pts = []
            for k in range(0, 100, 2):
                w = (te >= tr + 0.1 * k) & (te < tr + 0.1 * k + 0.2)
                pts.append([round(s["from"] + (s["to"] - s["from"]) * (k + 1) / 100), round(float(np.median(env[w])), 1)])
            res["ramp"].append({"from": s["from"], "to": s["to"], "points": pts})
        elif s["kind"] == "att":
            t0 = ns[0][0]
            u = note_stats(te, env, t0, t0 + 1.4)
            w = (te >= t0 + 0.8) & (te < t0 + 1.4)
            res["att"].append({"dyn": s["dyn"], "sustain": round(float(np.median(env[w])), 1)} | (u or {}))
    json.dump(res, open(os.path.join(out, "measure.json"), "w"))
    print("REPEATED NOTES every 220 ms (median of notes 2-6): sent length -> held within 6 dB, onset delay, dip")
    for r in res["rep"]:
        print(f"  dyn {r['dyn']:>3} vel {r['vel']:>3} sent {r['sent_ms']:>3} ms -> held {r['driven_ms']} ms, "
              f"-6 dB at {r['t_m6_ms']} ms, peak {r['peak']}, dip {r['dip_db']} dB")
    print("STACCATO QUARTERS (sent 380 ms of 950)")
    for r in res["stacc"]:
        print(f"  dyn {r['dyn']:>3} vel {r['vel']:>3} -> held {r['driven_ms']} ms, -6 dB at {r['t_m6_ms']} ms, "
              f"peak {r['peak']}, dip {r['dip_db']} dB")
    print("FIXED DYNAMICS: " + "  ".join(f"{r['dyn']}:{r['db']}/{r['centroid']}" for r in res["step"]))
    for r in res["ramp"]:
        print(f"RAMP {r['from']}->{r['to']}: " + " ".join(f"{c}:{d}" for c, d in r["points"]))
    print("ATTACK at velocity 127")
    for r in res["att"]:
        print(f"  dyn {r['dyn']:>3}: -20 to -3 dB in {r.get('attack_ms')} ms, -6 dB at {r.get('t_m6_ms')} ms, "
              f"peak {r.get('peak')}, sustain {r['sustain']}")


GRID = [24, 36, 44, 48, 60, 72, 100, 112, 124]


def gen2(track, patch, pitch, out, vib=110):
    """Second round, with the vibrato samples on: level and attack on a grid of dynamics values at two pitches,
    sixteenths at four dynamics, and what happens when the vibrato controller moves inside a note."""
    os.makedirs(out, exist_ok=True)
    notes, ccs, segs = [], [{"beat": 0.0, "cc": EXPR_CC, "value": 127}, {"beat": 0.0, "cc": VIB_CC, "value": vib}], []
    t = 1.0

    def cc(tt, c, v):
        ccs.append({"beat": round(max(0.0, tt), 4), "cc": c, "value": int(v)})

    for pt in (pitch, pitch + 7):
        for d in GRID:
            cc(t - 0.4, DYN_CC, d)
            notes.append({"pitch": pt, "beat": round(t, 4), "len": 1.4, "vel": 110})
            segs.append({"kind": "grid", "pitch": pt, "dyn": d, "notes": [(t, 1.4)]})
            t += 2.6
    for d in (24, 44, 100, 124):
        for vel in (80, 110):
            for sent in (0.05, 0.08, 0.11):
                cc(t - 0.4, DYN_CC, d)
                ns = [(t + k * REP_IOI, sent) for k in range(6)]
                for a_, L in ns:
                    notes.append({"pitch": pitch, "beat": round(a_, 4), "len": L, "vel": vel})
                segs.append({"kind": "rep", "dyn": d, "vel": vel, "gate": round(sent / REP_IOI, 2), "notes": ns})
                t += 6 * REP_IOI + 1.4
    for d in (72, 110):
        for v0, v1 in ((25, vib), (50, vib), (vib, vib), (25, 25)):
            cc(t - 0.4, DYN_CC, d)
            cc(t - 0.3, VIB_CC, v0)
            if v1 != v0:
                cc(t + 0.25, VIB_CC, v1)
            notes.append({"pitch": pitch, "beat": round(t, 4), "len": 2.6, "vel": 110})
            segs.append({"kind": "vibsw", "dyn": d, "from": v0, "to": v1, "notes": [(t, 2.6)]})
            t += 4.0
    cc(t, VIB_CC, vib)
    ccs.sort(key=lambda c: c["beat"])
    bars = int(t // 4) + 2
    build = {"type": "build_beat", "tempo": 60, "timesig": [4, 4], "tracks": [
        {"name": track, "fx": [{"patch": patch}],
         "midi": [{"bar": 1, "bars": bars, "name": "LAB2", "cc_shape": "square", "notes": notes, "cc": ccs}]}]}
    json.dump(build, open(os.path.join(out, "build.json"), "w"))
    json.dump({"track": track, "pitch": pitch, "bars": bars, "segments": segs}, open(os.path.join(out, "schedule.json"), "w"))
    print(f"{len(notes)} notes, {bars} bars ({t:.0f} s)")


def measure2(out, wav):
    sched = json.load(open(os.path.join(out, "schedule.json")))
    x, sr = at.load(wav)
    te, env = at.rms_db(x, sr, hop_s=0.005, win_s=0.02)
    xl, srl = at.load(wav, sr_out=16000)
    ty, f0, ap = at.yin(xl, srl, fmin=220, fmax=2400, win_s=0.025)
    hop = float(np.median(np.diff(ty)))
    med = (lambda v: None if not [u for u in v if u is not None] else float(np.median([u for u in v if u is not None])))
    res = {"grid": [], "rep": [], "vibsw": []}
    for s in sched["segments"]:
        ns = s["notes"]
        t0 = ns[0][0]
        if s["kind"] == "grid":
            u = note_stats(te, env, t0, t0 + 1.3) or {}
            w = (te >= t0 + 0.6) & (te < t0 + 1.3)
            res["grid"].append({"pitch": s["pitch"], "dyn": s["dyn"], "sustain": round(float(np.median(env[w])), 1),
                                "peak": u.get("peak"), "attack_ms": u.get("attack_ms"), "t_m6_ms": u.get("t_m6_ms"),
                                "centroid": centroid(x, sr, t0 + 0.6, t0 + 1.3)})
        elif s["kind"] == "rep":
            st = [note_stats(te, env, a_, a_ + REP_IOI) for a_, L in ns]
            st = [u for u in st[1:] if u]
            res["rep"].append({"dyn": s["dyn"], "vel": s["vel"], "sent_ms": round(1000 * ns[0][1]),
                               "peak": med([u["peak"] for u in st]), "t_m6_ms": med([u["t_m6_ms"] for u in st]),
                               "driven_ms": med([u["driven_ms"] for u in st]), "dip_db": med([u["dip_db"] for u in st])})
        else:
            prof = []
            for a_ in (0.05, 0.3, 0.6, 0.9, 1.4, 2.0):
                y0, y1 = np.searchsorted(ty, [t0 + a_, t0 + a_ + 0.35])
                f = f0[y0:y1]
                f = f[np.isfinite(f)]
                if len(f) < 20:
                    prof.append(None)
                    continue
                c = 1200 * np.log2(f / np.median(f))
                c = c - np.convolve(np.pad(c, 20, mode="edge"), np.ones(41) / 41, mode="same")[20:-20]
                prof.append(round(float((np.percentile(c, 95) - np.percentile(c, 5)) / 2), 1))
            lv = [round(float(np.median(env[(te >= t0 + a_) & (te < t0 + a_ + 0.1)])), 1)
                  for a_ in (0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0, 1.5, 2.0)]
            res["vibsw"].append({"dyn": s["dyn"], "from": s["from"], "to": s["to"], "width": prof, "level": lv})
    json.dump(res, open(os.path.join(out, "measure.json"), "w"))
    print("GRID (vibrato samples, velocity 110): dynamics -> sustain dB / first peak / attack ms / -6 dB at / centroid")
    for r in res["grid"]:
        print(f"  pitch {r['pitch']} dyn {r['dyn']:>3}: {r['sustain']:6.1f} / {r['peak']} / {r['attack_ms']} / "
              f"{r['t_m6_ms']} / {r['centroid']}")
    print("SIXTEENTHS every 220 ms: held within 6 dB, onset delay, dip")
    for r in res["rep"]:
        print(f"  dyn {r['dyn']:>3} vel {r['vel']:>3} sent {r['sent_ms']:>3} ms -> held {r['driven_ms']} ms, -6 dB at "
              f"{r['t_m6_ms']} ms, peak {r['peak']}, dip {r['dip_db']} dB")
    print("VIBRATO CONTROLLER INSIDE A NOTE (changed 0.25 s after the start): width at 0.05/0.3/0.6/0.9/1.4/2.0 s; "
          "level at 0.1/0.2/0.3/0.4/0.5/0.7/1.0/1.5/2.0 s")
    for r in res["vibsw"]:
        print(f"  dyn {r['dyn']:>3} vib {r['from']:>3}->{r['to']:>3}: width {r['width']}  level {r['level']}")


SPEED_IOI = [0.215, 0.150, 0.107, 0.090, 0.075, 0.060]
SCALE = [0, 2, 4, 5, 7, 9, 11, 12, 14, 12, 11, 9, 7, 5, 4, 2]


def gen3(track, patch, pitch, out, dyns=(46, 104)):
    """Fast notes: a scale up and down a ninth, tongued and slurred, and one repeated pitch, at spacings from the
    sixteenths of the Beethoven excerpt (0.215 s) down to 0.06 s, at a soft and a loud dynamics value."""
    os.makedirs(out, exist_ok=True)
    notes, ccs, segs = [], [{"beat": 0.0, "cc": EXPR_CC, "value": 127}, {"beat": 0.0, "cc": VIB_CC, "value": 50}], []
    t = 1.0
    for d in dyns:
        for mode, vels in (("tongued", (110, 127)), ("slurred", (30, 64, 100, 127))):
            for vel in vels:
                for ioi in SPEED_IOI:
                    ccs.append({"beat": round(t - 0.4, 4), "cc": DYN_CC, "value": d})
                    ns = []
                    for k, st in enumerate(SCALE):
                        if mode == "tongued":
                            L, v = min(0.09, ioi - 0.015), vel
                        else:
                            L, v = (ioi + 0.03 if k < len(SCALE) - 1 else max(ioi, 0.15)), (110 if k == 0 else vel)
                        ns.append((round(t + k * ioi, 4), round(L, 4), pitch + st))
                        notes.append({"pitch": pitch + st, "beat": ns[-1][0], "len": ns[-1][1], "vel": v})
                    segs.append({"kind": "run", "mode": mode, "dyn": d, "vel": vel, "ioi": ioi, "notes": ns})
                    t += len(SCALE) * ioi + 1.3
        for vel in (110, 127):
            for ioi in SPEED_IOI[:5]:
                for sent in sorted({round(min(s_, ioi - 0.02), 3) for s_ in (0.05, 0.09)}):
                    ccs.append({"beat": round(t - 0.4, 4), "cc": DYN_CC, "value": d})
                    ns = [(round(t + k * ioi, 4), sent, pitch + 12) for k in range(8)]
                    for a_, L, pt in ns:
                        notes.append({"pitch": pt, "beat": a_, "len": L, "vel": vel})
                    segs.append({"kind": "rep", "dyn": d, "vel": vel, "ioi": ioi, "sent": sent, "notes": ns})
                    t += 8 * ioi + 1.3
    ccs.sort(key=lambda c: c["beat"])
    bars = int(t // 4) + 2
    build = {"type": "build_beat", "tempo": 60, "timesig": [4, 4], "tracks": [
        {"name": track, "fx": [{"patch": patch}],
         "midi": [{"bar": 1, "bars": bars, "name": "SPEED", "cc_shape": "square", "notes": notes, "cc": ccs}]}]}
    json.dump(build, open(os.path.join(out, "build.json"), "w"))
    json.dump({"track": track, "pitch": pitch, "bars": bars, "segments": segs}, open(os.path.join(out, "schedule.json"), "w"))
    print(f"{len(notes)} notes, {bars} bars ({t:.0f} s)")


def run_stats(ty, midi, te, env, ns, ioi):
    """A run of changing pitches, read from the pitch curve: for every note after the first, when the sounding
    pitch gets to the note (relative to its note-on), and how much of the time up to the next arrival it stays
    there. A note that never shows up counts as not spoken."""
    hop = float(np.median(np.diff(ty)))
    need = max(2, int(round(0.0075 / hop)))
    arr = [None] * len(ns)
    last = ns[0][0]
    for k in range(1, len(ns)):
        t_k, _, pt = ns[k]
        a, b = np.searchsorted(ty, [max(t_k - 0.03, last + 0.01), t_k + ioi + 0.3])
        ok = np.abs(midi[a:b] - pt) < 0.4
        run = 0
        for i, o in enumerate(ok):
            run = run + 1 if o else 0
            if run >= need:
                arr[k] = float(ty[a + i - need + 1])
                last = arr[k]
                break
    found = [k for k in range(1, len(ns)) if arr[k] is not None]
    lat = [1000 * (arr[k] - ns[k][0]) for k in found]
    share, lev, dips = [], [], []
    for k in found:
        nxt = next((arr[j] for j in range(k + 1, len(ns)) if arr[j] is not None), arr[k] + ioi)
        a, b = np.searchsorted(ty, [arr[k], nxt])
        if b - a >= 2:
            share.append(float(np.mean(np.abs(midi[a:b] - ns[k][2]) < 0.4)))
        ea, eb = np.searchsorted(te, [arr[k], nxt])
        if eb - ea >= 2:
            lev.append(float(np.percentile(env[ea:eb], 90)))
            dips.append(float(np.percentile(env[ea:eb], 90) - env[ea:eb].min()))
    q = (lambda v, p: None if not v else round(float(np.percentile(v, p)), 1))
    return {"spoken": len(found), "of": len(ns) - 1, "late_ms": q(lat, 50),
            "late_spread_ms": None if len(lat) < 4 else round(q(lat, 90) - q(lat, 10), 1),
            "at_pitch": None if not share else round(float(np.mean(share)), 2),
            "level": q(lev, 50), "level_spread": None if len(lev) < 4 else round(q(lev, 90) - q(lev, 10), 1),
            "dip_db": q(dips, 50)}


def rep_stats(te, env, ons, ioi):
    """One pitch tongued again and again, read from the level curve: how deep the gap before each note is, how fast
    the note comes up out of it, when it is within 6 dB of its peak, and how even the peaks are."""
    dip, rise, m6, peaks = [], [], [], []
    for k in range(1, len(ons)):
        t_k = ons[k]
        a, b = np.searchsorted(te, [t_k - 0.03, t_k + 0.045])     # the gap this note comes out of, not the next
        if b - a < 3:
            continue
        i_tr = a + int(np.argmin(env[a:b]))
        e_ = int(np.searchsorted(te, te[i_tr] + ioi))
        seg = env[i_tr:e_]
        if len(seg) < 3:
            continue
        pk = float(seg.max())
        pa, pb = np.searchsorted(te, [ons[k - 1], te[i_tr]])
        prev_pk = float(env[pa:pb].max()) if pb > pa else pk
        dip.append(min(pk, prev_pk) - float(env[i_tr]))
        u3 = np.where(seg >= pk - 3)[0]
        u6 = np.where(seg >= pk - 6)[0]
        rise.append(1000 * float(te[i_tr + int(u3[0])] - te[i_tr]))
        m6.append(1000 * float(te[i_tr + int(u6[0])] - t_k))
        peaks.append(pk)
    q = (lambda v, p: None if not v else round(float(np.percentile(v, p)), 1))
    return {"dip_db": q(dip, 50), "rise_ms": q(rise, 50), "m6_ms": q(m6, 50),
            "m6_spread_ms": None if len(m6) < 4 else round(q(m6, 90) - q(m6, 10), 1),
            "peak": q(peaks, 50), "peak_spread": None if len(peaks) < 4 else round(q(peaks, 90) - q(peaks, 10), 1)}


def measure3(out, wav, label="measure3"):
    sched = json.load(open(os.path.join(out, "schedule.json")))
    x, sr = at.load(wav)
    te, env = at.rms_db(x, sr, hop_s=0.0025, win_s=0.01)
    xl, srl = at.load(wav, sr_out=16000)
    lo = at.midi_to_hz(sched["pitch"] - 3)
    ty, f0, ap = at.yin(xl, srl, fmin=float(lo), fmax=float(at.midi_to_hz(sched["pitch"] + 20)), hop_s=0.0025,
                        win_s=0.012)
    midi = np.where(np.isfinite(f0), at.hz_to_midi(np.where(np.isfinite(f0), f0, 440.0)), -1.0)
    res = {"run": [], "rep": []}
    for s in sched["segments"]:
        head = {k: s[k] for k in s if k != "notes"}
        if s["kind"] == "run":
            res["run"].append(head | run_stats(ty, midi, te, env, s["notes"], s["ioi"]))
        else:
            res["rep"].append(head | rep_stats(te, env, [n[0] for n in s["notes"]], s["ioi"]))
    json.dump(res, open(os.path.join(out, label + ".json"), "w"))
    print("RUNS (scale, 15 notes after the first): spoken / pitch arrives after (ms) +- spread / share of the time "
          "on the note / level spread / dip between notes")
    for r in res["run"]:
        print(f"  dyn {r['dyn']:>3} {r['mode']:8} vel {r['vel']:>3} every {1000 * r['ioi']:3.0f} ms: {r['spoken']:>2}/{r['of']} "
              f" late {r['late_ms']} +- {r['late_spread_ms']}  on-pitch {r['at_pitch']}  level {r['level']} "
              f"+- {r['level_spread']}  dip {r['dip_db']}")
    print("REPEATED PITCH (7 notes after the first): gap depth / rise out of it (ms) / within 6 dB at (ms) +- spread "
          "/ peak +- spread")
    for r in res["rep"]:
        print(f"  dyn {r['dyn']:>3} vel {r['vel']:>3} every {1000 * r['ioi']:3.0f} ms sent {1000 * r['sent']:3.0f}: gap "
              f"{r['dip_db']} dB  rise {r['rise_ms']}  -6 dB at {r['m6_ms']} +- {r['m6_spread_ms']}  peak {r['peak']} "
              f"+- {r['peak_spread']}")


NAIVE = {"pp": 30, "p": 45, "mp": 60, "mf": 70, "f": 95, "ff": 115, "fp": 45}
# dynamics values that give the player's own level steps on the vibrato samples (p -> ff = +8.6 dB)
TUNED = {"pp": 46, "p": 57, "mp": 64, "mf": 72, "f": 104, "ff": 124, "fp": 104}
VIB_NONE, VIB_MILD, VIB_FULL = 25, 50, 110     # no vibrato / +-7 cents / +-12.7 cents
GATE = 0.15                                    # run-up of a gated start (take 'puerta')
GATE_OPEN = 0.02                               # expression opens this long after the player's onset: the gated
                                               # note is at level in 10 ms, his takes 25-30
TONGUE_GAP = 0.065                             # key up to next key down, for the next note to be tongued
SHORT_MIN = 0.045                              # a short note may be sent this short to leave that gap
GATE_MIN = 0.10                                # shortest run-up worth gating: the hole of the two-stage start
                                               # is over 120 ms after the key goes down
# Tried and dropped: raising the dynamics value of tongued sixteenths. At one value they come out 5 dB under the
# held notes (the anechoic player has them 1.4 dB over), but a rise worth 6.5 dB on held notes lifted them 2 dB,
# pinned most of them at 127 and cost 2 dB of p-to-ff range; part of that gap is the hall building up on held notes.


TAPER = 0.25             # a held note the player lets die away this long after he stops driving it is a taper
TAPER_TO = (28, 35, 42)  # dynamics values a taper may fall to before the key comes up, lowest first
VIB_HELD = 0.2           # notes driven this long or longer play a vibrato recording; shorter ones are short samples
REC_MILD, REC_FULL = 62, 110   # vibrato values inside the mild and inside the full recording
# The vibrato control is a selector with fixed bands, the same inside each band to 0.1 dB and 0.1 cent
# (vibrato/mapa_*.json: 20 values, 4 pitches, 2 dynamics values): 0-8 a soft set of its own, 10-47 no vibrato,
# 50-85 mild, 90-127 full; 48-49 and 86-89 are edges. Crossing a border inside a note starts the other
# recording from its own beginning while the first fades: a hole of 3-10 dB for about half a second.
REC_NONE = 25                  # a value inside the recording without vibrato
# The recording without vibrato has three dynamics layers of its own that step at 48/50 and 84/86 (9 dB on
# A5): a value holds inside one of them.
NONE_ZONES = ((28, 42), (56, 84), (91, 126))
# The dynamics control fades between two recorded layers. One sounds alone from 42 to 84 (the same recording,
# louder as the value rises: 0.4-0.6 dB a step up to 56, 0.1 dB a step above), the other from 91 to 126 (0.1 dB
# a step). Each sample of each layer and vibrato recording has a level of its own (see table_measure).
ZONES = ((42, 84), (91, 126))
ZONE_SPLIT = 88          # marks whose value in TUNED is at or over this play on the loud layer
# the anechoic player's own level steps between marks on held notes (dB about p; his part has no mp or mf)
STEP = (("pp", -6.5), ("p", 0.0), ("mp", 1.5), ("mf", 3.0), ("f", 5.8), ("ff", 8.0))
# Peak of a short note (sent 90 ms, velocity 110) against the dynamics value, in dB about its peak at the value
# of p: (value, dB). One law for G#4, A5, C6 and D6 and for both vibrato recordings, within 1 dB from 30 up
# (short-measure on the folders cortas/ and cortas_bajo/). From 29 to 30 the peak steps 4 dB and at 1 it is
# 25 dB down: the law stops at 31, one value over that step.
SHORT_LAW = ((31, -6.7), (32, -6.0), (33, -5.3), (34, -4.4), (35, -4.1), (42, -3.0), (49, -1.4), (57, 0.0),
             (70, 1.8), (84, 3.2), (98, 4.9), (112, 5.9), (127, 6.8))
PREF_COST, SLUR_COST = 2.0, 1.0   # dB a recording must gain to be taken against the vibrato rule / inside a slur
TABLE_DYN = tuple(range(28, 127, 7))
TABLE_LEN, TABLE_EVERY, TABLE_PART = 1.2, 1.6, 120
SLUR_DYN = (42, 56, 70, 84, 98, 119)
SLUR_LEAD, SLUR_LEN, SLUR_EVERY, SLUR_PART = 0.8, 1.6, 3.0, 64
HOLE_FREE = 5.0          # dB a note slurred into may sit under its level on the way in before it counts against


def table_gen(take_json, out, track, recs=(REC_MILD, REC_FULL)):
    """Items for the level table of the notes a take holds, each fitting the 50 bars of the lab track (add it as a
    temporary take, render it, remove it), with the controllers set before the key goes down and still after:
      tongued  every pitch the take holds 0.2 s or more, for TABLE_LEN at velocity 110, on each vibrato recording
               of recs and each dynamics value of TABLE_DYN;
      slurred  every pair of pitches the take slurs into a note of 0.2 s or more: the first for SLUR_LEAD, the
               second slurred into for SLUR_LEN, on each recording and each value of SLUR_DYN.

    A ramp of the dynamics controller inside one long note finds the same layers but does not give this table:
    it mixes the sample's own time shape into the level and cannot tell a sample that ends from a value at
    which the note is silent."""
    take = sorted(json.load(open(take_json))["notes"], key=lambda n: n["beat"])
    pitches = sorted({n["pitch"] for n in take if n["len"] >= 0.2})
    pairs = sorted({(x["pitch"], y["pitch"]) for x, y in zip(take, take[1:])
                    if y["len"] >= 0.2 and x["pitch"] != y["pitch"] and x["beat"] + x["len"] > y["beat"]})
    rows = [(v, None, p, d) for v in recs for p in pitches for d in TABLE_DYN]
    srows = [(v, x, y, d) for v in recs for x, y in pairs for d in SLUR_DYN]
    jobs = [(rows[i:i + TABLE_PART], TABLE_EVERY) for i in range(0, len(rows), TABLE_PART)]
    jobs += [(srows[i:i + SLUR_PART], SLUR_EVERY) for i in range(0, len(srows), SLUR_PART)]
    os.makedirs(out, exist_ok=True)
    sched = []
    for n, (part, every) in enumerate(jobs, 1):
        notes, ccs = [], [{"beat": 0.0, "cc": EXPR_CC, "value": 127}, {"beat": 0.0, "cc": VIB_CC, "value": part[0][0]},
                          {"beat": 0.0, "cc": DYN_CC, "value": part[0][3]}]
        for j, (v, lead, p, d) in enumerate(part):
            t = 1.0 + j * every
            hold = TABLE_LEN if lead is None else SLUR_LEAD + SLUR_LEN
            for cc, val in ((VIB_CC, v), (DYN_CC, d)):
                ccs += [{"beat": round(t - 0.3, 3), "cc": cc, "value": val},
                        {"beat": round(t + hold + 0.02, 3), "cc": cc, "value": val}]
            if lead is None:
                notes.append({"pitch": p, "beat": t, "len": TABLE_LEN, "vel": 110})
            else:
                notes.append({"pitch": lead, "beat": t, "len": SLUR_LEAD + 0.06, "vel": 110})
                notes.append({"pitch": p, "beat": round(t + SLUR_LEAD, 3), "len": SLUR_LEN, "vel": 64})
            sched.append({"part": n, "from": lead, "pitch": p, "vib": v, "dyn": d,
                          "t": t if lead is None else round(t + SLUR_LEAD, 3)})
        bars = int((1.0 + len(part) * every) // 4) + 2
        json.dump({"bar": 1, "bars": bars, "name": "tabla", "cc_shape": "linear", "notes": notes,
                   "cc": sorted(ccs, key=lambda c: c["beat"])}, open(os.path.join(out, f"tabla_{n}.json"), "w"))
        json.dump({"type": "render_audio", "from_bar": 1, "to_bar": bars, "tail_ms": 1500,
                   "dir": out.replace(os.sep, "/"), "name": f"tabla_{n}", "stems": [track]},
                  open(os.path.join(out, f"tabla_{n}_render.json"), "w"))
    json.dump({"track": track, "notes": sched}, open(os.path.join(out, "tabla.json"), "w"))
    print(f"{len(rows)} tongued notes on {len(pitches)} pitches and {len(srows)} slurs on {len(pairs)} pairs "
          f"in {len(jobs)} items: {out}")


def overtones_db(x, sr, a, b, midi):
    """How bright a note is between two times: the power of its harmonics 2 to 8 about the first, dB (each
    harmonic within 5 % of its place)."""
    seg = x[int(a * sr):int(b * sr)]
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 1 << 16)) ** 2
    f = np.fft.rfftfreq(1 << 16, 1 / sr)
    f0 = 440.0 * 2 ** ((midi - 69) / 12)
    part = lambda h: float(spec[(f > 0.95 * h * f0) & (f < 1.05 * h * f0)].sum())
    return float(10 * np.log10(sum(part(h) for h in range(2, 9)) / part(1) + 1e-12))


def vib_width(ty, f0, midi, a, b):
    """Vibrato of a held note between two times, read as anechoic_measure reads the players': half the 5-95 %
    range of the pitch about its own 0.3 s mean (cents), and the rate (Hz) when the wobble is periodic."""
    yhop = float(np.median(np.diff(ty)))
    f = f0[(ty >= a) & (ty <= b)]
    f = f[np.isfinite(f)]
    if len(f) < int(0.4 / yhop):
        return None, None
    c = 100 * (at.hz_to_midi(f) - midi)
    c = c[np.abs(c - np.median(c)) < 150]
    w = max(8, int(0.3 / yhop))
    d = c - np.convolve(np.pad(c, w // 2, mode="edge"), np.ones(w) / w, mode="same")[w // 2:w // 2 + len(c)]
    core = d[int(0.1 / yhop):-int(0.05 / yhop)]
    sp = np.abs(np.fft.rfft((core - core.mean()) * np.hanning(len(core)), 4096))
    fr = np.fft.rfftfreq(4096, yhop)
    band, wide = (fr >= 3.5) & (fr <= 9), (fr > 1) & (fr < 20)
    rate = float(fr[band][np.argmax(sp[band])]) if sp[band].max() > 4 * np.median(sp[wide]) and \
        sp[band].max() >= sp[wide].max() * 0.99 else None
    return float((np.percentile(core, 95) - np.percentile(core, 5)) / 2), rate


def table_measure(out, *more):
    """Reads the renders of table_gen (one folder, or several: one per call of table_gen) and writes
    dyn_table.json in the first.
    Tongued: the level a held note sits at (mean power from 0.4 to 1.05 s after the key) per pitch, vibrato
    recording and dynamics value, how bright it is there (overtones_db), how wide its vibrato is (vib_width,
    0.15 to 1.15 s), and the samples that end inside the note ('dead': 12 dB or more down at 1.05 s
    against 0.4 s).
    Slurred: per pair of pitches, recording and value, the level the second note settles at (1.0 to 1.5 s after
    its key) and the hole on its way in (how far under that level it gets between 0.15 and 0.6 s)."""
    level, bright, width, dead, slur, notes_all = {}, {}, {}, [], {}, []
    for folder in (out,) + more:
        sch = json.load(open(os.path.join(folder, "tabla.json")))
        notes_all += sch["notes"]
        env, raw, pitch = {}, {}, {}
        for n in sch["notes"]:
            if n["part"] not in env:
                x, sr = at.load(os.path.join(folder, f"tabla_{n['part']}_{sch['track']}.wav"))
                env[n["part"]] = at.rms_db(x, sr, hop_s=0.01, win_s=0.25) + at.rms_db(x, sr, hop_s=0.01, win_s=0.1)
                raw[n["part"]] = (x.mean(axis=1) if x.ndim > 1 else x, sr)
            te, e, tf, ef = env[n["part"]]
            mean = lambda a, b: float(10 * np.log10(np.mean(10 ** (e[(te >= n["t"] + a) & (te <= n["t"] + b)] / 10))))
            if n.get("from") is not None:
                settled = mean(1.0, 1.5)
                hole = max(0.0, settled - float(ef[(tf >= n["t"] + 0.15) & (tf <= n["t"] + 0.6)].min()))
                slur.setdefault(f"{n['from']}>{n['pitch']}", {}).setdefault(str(n["vib"]), {})[n["dyn"]] = (
                    round(settled, 2), round(hole, 1))
                continue
            if n["part"] not in pitch:
                pitch[n["part"]] = at.yin(*raw[n["part"]], fmin=400.0, fmax=2200.0)[:2]
            level.setdefault(str(n["pitch"]), {}).setdefault(str(n["vib"]), {})[n["dyn"]] = round(mean(0.4, 1.05), 2)
            bright.setdefault(str(n["pitch"]), {}).setdefault(str(n["vib"]), {})[n["dyn"]] = round(
                overtones_db(*raw[n["part"]], n["t"] + 0.4, n["t"] + 1.05, n["pitch"]), 1)
            wd = vib_width(*pitch[n["part"]], n["pitch"], n["t"] + 0.15, n["t"] + 1.15)[0]
            width.setdefault(str(n["pitch"]), {}).setdefault(str(n["vib"]), {})[n["dyn"]] = None if wd is None else round(wd, 1)
            if np.interp(n["t"] + 1.05, te, e) < np.interp(n["t"] + 0.4, te, e) - 12.0:
                dead.append([n["pitch"], n["vib"], n["dyn"]])
    sch = {"notes": notes_all}
    dyn = sorted({n["dyn"] for n in sch["notes"] if n.get("from") is None})
    table = {"dyn": dyn, "level": {p: {v: [row[d] for d in dyn] for v, row in d_.items()} for p, d_ in level.items()},
             "bright": {p: {v: [row[d] for d in dyn] for v, row in d_.items()} for p, d_ in bright.items()},
             "width": {p: {v: [row[d] for d in dyn] for v, row in d_.items()} for p, d_ in width.items()},
             "dead": dead,
             "slur": {pair: {v: {"dyn": sorted(row), "level": [row[d][0] for d in sorted(row)],
                                 "hole": [row[d][1] for d in sorted(row)]} for v, row in d_.items()}
                      for pair, d_ in slur.items()},
             "note": "tongued: note of 1.2 s, velocity 110, controllers still; dB FS, mean power 0.4-1.05 s. "
                     "bright: harmonics 2-8 about the first, dB; width: vibrato, +-cents. "
                     "slur: level 1.0-1.5 s after the key of the note slurred into, and dB under it at 0.15-0.6 s"}
    json.dump(table, open(os.path.join(out, "dyn_table.json"), "w"))
    for v in sorted({n["vib"] for n in sch["notes"]}):
        print(f"vibrato {v}: tongued level (dB FS) by dynamics value")
        print("  pitch " + " ".join(f"{d:5d}" for d in dyn))
        for p in sorted(level, key=int):
            print(f"   {p:>4} " + " ".join(f"{x:5.1f}" for x in table["level"][p][str(v)]))
    print("samples that end inside the note (pitch, vibrato, dynamics):", dead or "none")
    for pair in sorted(table["slur"]):
        for v, row in sorted(table["slur"][pair].items()):
            print(f"slur {pair} vibrato {v:>3}: " + "  ".join(f"{d} {lv:.1f} (hole {h:.0f})"
                                                           for d, lv, h in zip(row["dyn"], row["level"], row["hole"])))


def load_table(path):
    t = json.load(open(path))
    return {"dyn": t["dyn"], "lv": {(int(p), int(v)): row for p, d in t["level"].items() for v, row in d.items()},
            "br": {(int(p), int(v)): row for p, d in t.get("bright", {}).items() for v, row in d.items()},
            "wd": {(int(p), int(v)): row for p, d in t.get("width", {}).items() for v, row in d.items()},
            "dead": {tuple(x) for x in t["dead"]},
            "slur": {(int(pair.split(">")[0]), int(pair.split(">")[1]), int(v)): row
                     for pair, d in t.get("slur", {}).items() for v, row in d.items()}}


def _usable(table, p, r, zone):
    return (p, r) in table["lv"] and not any((p, r, d) in table["dead"] for d in table["dyn"] if zone[0] <= d <= zone[1])


def _solve(dyn, level, zone, want):
    """The dynamics value inside one layer at which a row of the table sits nearest to a level, and that level."""
    vals = np.arange(zone[0], zone[1] + 1)
    lv = np.interp(vals, dyn, level)
    i = int(np.argmin(np.abs(lv - want)))
    return float(vals[i]), float(lv[i])


def _taper_floor(table, p, r, d_from, tol=1.5):
    """The lowest value of TAPER_TO this pitch on this recording reaches from d_from getting softer all the way
    (under 42 some samples get louder again), or None when it has no such fall of 4 dB or more."""
    for floor in TAPER_TO:
        vals = np.arange(floor, int(round(d_from)) + 1)[::-1]
        if len(vals) < 2 or any((p, r, d) in table["dead"] for d in table["dyn"] if floor <= d <= d_from):
            continue
        lv = np.interp(vals, table["dyn"], table["lv"][(p, r)])
        if np.all(lv - np.minimum.accumulate(lv) <= tol) and lv[0] - lv[-1] >= 4.0:
            return floor
    return None


def _want_db(b):
    """The player's level step (dB about p) at a dynamics value on the marks' scale (TUNED)."""
    return float(np.interp(b, [TUNED[m] for m, _ in STEP], [s for _, s in STEP]))


def _mark_of(step):
    """_want_db backwards: the value on the marks' scale (TUNED) at which a level step (dB about p) sits."""
    return float(np.interp(step, [s for _, s in STEP], [TUNED[m] for m, _ in STEP]))


def _short_db(value):
    """Peak of a short note at a dynamics value, dB about its peak at the value of p (SHORT_LAW)."""
    return float(np.interp(value, [d for d, _ in SHORT_LAW], [s for _, s in SHORT_LAW]))


def _short_cc(db):
    """_short_db backwards (the law ends at 31 and 127: -6.7 and +6.8 dB)."""
    return float(np.interp(db, [s for _, s in SHORT_LAW], [d for d, _ in SHORT_LAW]))


SHORT_DYN = (1, 14, 28, 35, 42, 49, 56, 70, 84, 98, 112, 127)
SHORT_PITCH = (68, 76, 81, 84, 86)


def short_gen(out, track, dyns=SHORT_DYN, pitches=SHORT_PITCH):
    """Level of short notes against the dynamics controller: runs of six sixteenths (215 ms apart, sent 90 ms)
    for every pitch and value at velocity 110 on the full-vibrato recording; with the default lists also the
    last pitch but one on the mild recording and at the value of p over soft velocities. item.json goes in as a
    temporary take of the lab track and render.json is sent."""
    os.makedirs(out, exist_ok=True)
    runs = [(p, 110, d, REC_FULL) for p in pitches for d in dyns]
    if dyns == SHORT_DYN and pitches == SHORT_PITCH:
        runs += [(pitches[-2], 110, d, REC_MILD) for d in dyns] + [(pitches[-2], v, TUNED["p"], REC_FULL) for v in (20, 30, 40, 48, 56, 64)]
    notes, ccs, sched, t = [], [{"beat": 0.0, "cc": EXPR_CC, "value": 127}], [], 1.0
    for p, v, d, vib in runs:
        ccs += [{"beat": round(t - 0.3, 3), "cc": DYN_CC, "value": d}, {"beat": round(t - 0.3, 3), "cc": VIB_CC, "value": vib}]
        notes += [{"pitch": p, "beat": round(t + 0.215 * k, 4), "len": 0.09, "vel": v} for k in range(6)]
        sched.append({"pitch": p, "vel": v, "dyn": d, "vib": vib, "t": round(t, 3)})
        t += 1.75
    bars = int((t + 2) // 4) + 1
    json.dump({"bar": 1, "bars": bars, "name": "cortas", "cc_shape": "square", "notes": notes, "cc": ccs},
              open(os.path.join(out, "item.json"), "w"))
    json.dump({"ioi": 0.215, "n": 6, "track": track, "runs": sched}, open(os.path.join(out, "schedule.json"), "w"))
    json.dump({"type": "render_audio", "from_bar": 1, "to_bar": bars, "tail_ms": 1500, "dir": out.replace(os.sep, "/"),
               "name": "cortas", "stems": [track]}, open(os.path.join(out, "render.json"), "w"))
    print(f"{len(sched)} runs, {bars} bars: {out}")


def short_measure(*outs):
    """Reads the renders of short_gen (one folder or several) and prints, per pitch and recording, the median
    peak of notes 2-6 of each run about that pitch's peak at the value of p, and the median over pitches: the
    law SHORT_LAW is copied from. Writes short_table.json in each folder."""
    rows = []
    for out in outs:
        s = json.load(open(os.path.join(out, "schedule.json")))
        x, sr = at.load(os.path.join(out, f"cortas_{s.get('track', 'SSO FL')}.wav"))
        te, e = at.rms_db(x, sr, hop_s=0.0025, win_s=0.02)
        res = []
        for r in s["runs"]:
            pk = [float(e[(te >= r["t"] + s["ioi"] * k) & (te < r["t"] + s["ioi"] * (k + 1))].max()) for k in range(1, s["n"])]
            res.append({**r, "peak": float(np.median(pk)), "lo": min(pk), "hi": max(pk)})
        json.dump(res, open(os.path.join(out, "short_table.json"), "w"))
        rows += res
    ref = {}
    for p, v in sorted({(r["pitch"], r["vib"]) for r in rows if r["vel"] == 110}):
        row = sorted([r for r in rows if (r["pitch"], r["vib"], r["vel"]) == (p, v, 110)], key=lambda r: r["dyn"])
        near = [r for r in row if 49 <= r["dyn"] <= 70]
        if len(near) >= 2:
            ref[(p, v)] = float(np.interp(TUNED["p"], [r["dyn"] for r in near], [r["peak"] for r in near]))
    if not ref:
        sys.exit("no run with values on both sides of the value of p: nothing to refer the law to")
    law = {}
    for r in rows:
        if r["vel"] != 110:
            continue
        if (r["pitch"], r["vib"]) in ref:
            law.setdefault(r["dyn"], []).append(r["peak"] - ref[(r["pitch"], r["vib"])])
    print("short notes: dynamics value -> peak about the value of p, median over pitches (spread, runs)")
    for d in sorted(law):
        print(f"  {d:4d}: {np.median(law[d]):+6.1f} dB ({max(law[d]) - min(law[d]):.1f}, {len(law[d])})")
    soft = sorted([r for r in rows if r["vel"] != 110], key=lambda r: r["vel"])
    if soft:
        print("by velocity at the value of p (dB FS): " + "  ".join(f"{r['vel']}: {r['peak']:.1f}" for r in soft))


def player_tail(te, env, t0, driven, t_max):
    """Seconds the player goes on sounding after he stops driving a note: until he is 25 dB under the note's own
    level (50 ms window). 0 when he does not get that far down before t_max (the next note): then he is holding
    the note, not letting it die."""
    body = env[(te >= t0 + 0.1) & (te <= t0 + max(0.15, driven - 0.05))]
    sel = (te >= t0 + driven) & (te <= t_max)
    if len(body) < 2 or not sel.any():
        return 0.0
    below = np.where(env[sel] < float(np.median(body)) - 25.0)[0]
    return float(te[sel][below[0]] - (t0 + driven)) if len(below) else 0.0


WIDTH_COST = 0.3         # dB a recording loses per cent its vibrato is wider or narrower than the player's
SHORT_GAIN = ((REC_NONE, -2.9), (REC_MILD, -2.0), (REC_FULL, 0.0))   # peak of a short note by vibrato band, dB
                                                                      # about the full one (same samples, scaled)


def _short_rec(v):
    """Vibrato band and dynamics value of a tongued short note that SHORT_LAW places at value v. A short note has
    no vibrato: there the control is a gain (SHORT_GAIN), so the note takes the lowest band that still reaches
    its peak with the dynamics value raised by what that band takes off."""
    for rec, gain in SHORT_GAIN:
        if _short_db(v) - gain <= SHORT_LAW[-1][1] + 0.05:
            return rec, _short_cc(_short_db(v) - gain)
    return REC_FULL, float(v)


def plan_phrase(ev, base, table, te, env, bright=0.0, width=0.0):
    """Per held note of the take 'fraseo': the vibrato recording and the dynamics value it plays at, from the
    level table, so that the line holds together.

    The level wanted keeps the patch's own balance between pitches (a real flute is uneven too: the player's E5
    is 11 dB under his A5 at one mark, the patch's 10) and takes out what a player does not have: a pitch
    changing level with the vibrato recording (up to 10 dB either way) and marks that do not step (on some
    pitches the loud layer is recorded softer than the soft one). It is the mean level of the pitch's two
    recordings at the value of p, plus the player's step for the mark (STEP), set as high as the ff notes reach.
    The layer follows the mark (f and ff on the loud one). The recording follows the vibrato rule (full where
    the mark is f or ff, or where the player holds a note 0.6 s or more with vibrato; mild elsewhere) unless the
    other one lands PREF_COST closer to the level wanted, or the rule's sample ends inside the note. A note
    slurred into is placed from the slur rows of its own pair of pitches: there neither velocity nor overlap
    changes how it comes in, the recording does (on some pairs one of them sits 10-20 dB under its level for
    half a second), so every dB of that hole over HOLE_FREE counts against a recording. A note
    inside a hairpin gets a second value for its end, on the same layer and recording. A note the player lets
    die away (player_tail) is a taper when this pitch gets softer all the way down to a value of TAPER_TO on the
    recording.

    width (dB per cent, WIDTH_COST): the recording follows the player's own vibrato instead of the vibrato rule.
    The recording without vibrato is a third choice (on its own layers, NONE_ZONES; not on a taper, where its
    layers would step under the falling value), and every cent between the width of a recording's vibrato on
    that pitch and layer (table) and the width of the player's on that note counts 'width' dB against it; a
    level more than 2 dB off counts double from there, so the vibrato never costs a note its place in the
    dynamics. Up to the take 'fraseo 3' the rule and the slur holes put 58 of 64 held notes on the full
    recording (17-22 cents wide on the soft layer, 20-36 on the loud one); the player has vibrato on 27 of 63,
    from 7 to 27 cents. Neither the change of recording inside a slur nor the next note's recording counts
    here: a note slurred into comes in the same whatever the note before it played on (vibrato/cambio).
    Returns the lines of a report; nothing is left out of it."""
    grid, lv = table["dyn"], table["lv"]
    recs = (REC_NONE, REC_MILD, REC_FULL) if width else (REC_MILD, REC_FULL)
    pitches = sorted({p for p, _ in lv})
    own = {p: float(np.mean([np.interp(TUNED["p"], grid, lv[(p, r)]) for r in (REC_MILD, REC_FULL) if (p, r) in lv]))
           for p in pitches}
    tops = [max(float(np.interp(ZONES[1][1], grid, lv[(p, r)])) for r in (REC_MILD, REC_FULL)
                if _usable(table, p, r, ZONES[1])) - own[p] for p in pitches]
    off = float(np.median(tops)) - dict(STEP)["ff"]
    rep = [f"p sits {off:+.1f} dB from the mean level of each pitch's two recordings at the value of p"]
    off_note, missing, tapers, refused, used = [], [], [], [], {r: 0 for r in recs}
    against, slurred, no_row, holes, by_tone = 0, 0, [], [], 0
    for k, e in enumerate(ev):
        e["plan"], e["taper_ok"], e["tail"] = None, False, 0.0
        if e["driven"] < VIB_HELD:
            continue
        p, t0 = e["midi"], e["t_real"]
        if p not in own:
            missing.append(f"{t0:.2f} s pitch {p} {e['dyn']}")
            continue
        b0 = base(e, t0)
        loud = b0 >= ZONE_SPLIT
        zone = ZONES[1] if loud else ZONES[0]
        want = own[p] + off + _want_db(b0)
        pref = REC_FULL if loud or (e["vib"] and e["driven"] >= 0.6) else REC_MILD
        prev = ev[k - 1].get("plan") if k and e["into"] else None
        nxt = ev[k + 1]["t_real"] - 0.05 if k + 1 < len(ev) else float(te[-1])
        e["tail"] = 0.0 if e["over"] else player_tail(te, env, t0, e["driven"], nxt)
        cands = []
        for r in recs:
            none = r == REC_NONE
            if none and e["tail"] >= TAPER:
                continue
            for z in (zone,) if not none else (NONE_ZONES[2],) if loud else NONE_ZONES[:2]:
                if not _usable(table, p, r, z):
                    continue
                row = table["slur"].get((ev[k - 1]["midi"], p, r)) if k and e["into"] else None
                dyn_, lev_ = (row["dyn"], row["level"]) if row else (grid, lv[(p, r)])
                if none:   # only the values of the row inside this layer: the level steps at its borders
                    keep = [i for i, d in enumerate(dyn_) if z[0] <= d <= z[1]]
                    if not keep:
                        continue
                    dyn_, lev_ = [dyn_[i] for i in keep], [lev_[i] for i in keep]
                d, got = _solve(dyn_, lev_, z, want)
                hole = float(np.interp(d, row["dyn"], row["hole"])) if row else 0.0
                miss, wd = abs(got - want), None
                if width:
                    wd = float(np.interp(d, grid, [w or 0.0 for w in table["wd"][(p, r)]]))
                    cost = miss + max(0.0, miss - 2.0) + width * abs(wd - e["vib_w"]) + max(0.0, hole - HOLE_FREE)
                else:
                    cost = (miss + (0.0 if r == pref else PREF_COST) + (SLUR_COST if prev and prev["rec"] != r else 0.0)
                            + max(0.0, hole - HOLE_FREE))
                cands.append({"rec": r, "d0": d, "d1": d, "got": got, "want": want, "cost": cost, "zone": z,
                              "hole": round(hole, 1), "row": (dyn_, lev_), "slur": bool(row),
                              "br": round(float(np.interp(d, grid, table["br"][(p, r)])), 1) if (p, r) in table["br"] else None,
                              "wd": None if wd is None else round(wd, 1), "his": round(e["vib_w"], 1) if width else None})
        if not cands:
            missing.append(f"{t0:.2f} s pitch {p} {e['dyn']}")
            continue
        if width:
            pref = min(cands, key=lambda c: abs(c["wd"] - e["vib_w"]))["rec"]
        if bright and zone == ZONES[1] and all(c["br"] is not None for c in cands):
            # a loud note: instead of the vibrato rule, every dB a recording is duller than the other one
            # counts 'bright' dB against it (the loud layer of the full recording is the duller one on some
            # pitches, 9 dB on E6, so loud notes came out duller than soft ones)
            top = max(c["br"] for c in cands)
            for c in cands:
                c["tone"] = bright * (top - c["br"])
                c["cost"] += c["tone"] - (0.0 if width or c["rec"] == pref else PREF_COST)
            if not width:
                pref = max(cands, key=lambda c: c["br"])["rec"]
            by_tone += 1
        cands.sort(key=lambda c: c["cost"])
        plan = cands[0]
        if e["tail"] >= TAPER:
            # a recording that can fade is taken up to 3 dB of cost over the best one; its tone does not count
            # there (a note that dies away on the duller recording, before one that is cut off on the brighter)
            ok = [dict(c, floor=f) for c in cands for f in [_taper_floor(table, p, c["rec"], c["d0"])]
                  if f and c["cost"] - c.get("tone", 0.0) <= cands[0]["cost"] - cands[0].get("tone", 0.0) + 3.0]
            if ok:
                plan, e["taper_ok"] = ok[0], True
                tapers.append(f"{t0:.2f} s pitch {p}: {e['tail']:.2f} s")
            else:
                refused.append(f"{t0:.2f} s pitch {p}: {e['tail']:.2f} s")
        e["plan"], e["_c"], e["_pref"] = plan, cands, pref
    # a note that slurs into the next one takes that one's recording when it lands within 2 dB of its level
    # there: the recording then does not change at the join
    for k in range(len(ev) - 2, -1, -1):
        a, b = ev[k]["plan"], ev[k + 1]["plan"]
        if not width and a and b and ev[k + 1]["into"] and a["rec"] != b["rec"]:
            alt = [c for c in ev[k]["_c"] if c["rec"] == b["rec"] and abs(c["got"] - c["want"]) <= 2.0
                   and c["hole"] <= max(HOLE_FREE, a["hole"])]
            if alt:
                ev[k]["plan"] = alt[0]
    for k, e in enumerate(ev):
        plan = e["plan"]
        if not plan:
            continue
        p, t0 = e["midi"], e["t_real"]
        if e["changing"]:
            plan["d1"] = _solve(*plan["row"], plan["zone"], own[p] + off + _want_db(base(e, t0 + e["driven"])))[0]
        if k and e["into"]:
            slurred += plan["slur"]
            if not plan["slur"]:
                no_row.append(f"{t0:.2f} s {ev[k - 1]['midi']}>{p}")
            elif plan["hole"] > HOLE_FREE:
                holes.append(f"{t0:.2f} s {ev[k - 1]['midi']}>{p} {e['dyn']}: {plan['hole']:.0f} dB on its way in")
        used[plan["rec"]] += 1
        against += plan["rec"] != e["_pref"]
        if abs(plan["got"] - plan["want"]) > 2.0:
            off_note.append(f"{t0:.2f} s pitch {p} {e['dyn']}: wanted {plan['want']:.1f}, lands at {plan['got']:.1f} dB FS")
        e["plan"] = {key: v for key, v in plan.items() if key != "row"}
        del e["_c"], e["_pref"]
    held = sum(used.values())
    if width:
        got = [(abs(e["plan"]["wd"] - e["vib_w"]), e) for e in ev if e["plan"]]
        worst = max(got, key=lambda g: g[0])
        rep.append(f"{held} held notes placed: {used[REC_NONE]} without vibrato, {used[REC_MILD]} on the mild recording, "
                   f"{used[REC_FULL]} on the full one ({against} not on the one nearest to the player's width)")
        rep.append(f"vibrato width against the player's on the same note: median {float(np.median([g[0] for g in got])):.1f} cents apart, "
                   f"largest {worst[0]:.1f} at {worst[1]['t_real']:.2f} s (his {worst[1]['vib_w']:.1f}, the recording's {worst[1]['plan']['wd']:.1f})")
    else:
        rep.append(f"{held} held notes placed: {used[REC_MILD]} on the mild recording, {used[REC_FULL]} on the full one "
                   f"({against} against the vibrato rule" + (f", or against the brighter recording on the {by_tone} loud ones)" if bright else ")"))
    rep.append(f"more than 2 dB from the level wanted: {len(off_note)}" + "".join("\n    " + s for s in off_note))
    rep.append(f"held notes with no usable sample in the table: {len(missing)}" + "".join("\n    " + s for s in missing))
    rep.append(f"slurred into: {slurred} placed from the slur rows; hole of over {HOLE_FREE:.0f} dB left on {len(holes)}"
               + "".join("\n    " + s for s in holes))
    rep.append(f"slurred into with no slur row (placed as if tongued): {len(no_row)}" + "".join("\n    " + s for s in no_row))
    rep.append(f"tapers: {len(tapers)}" + "".join("\n    " + s for s in tapers))
    rep.append(f"tapers left out (this pitch does not fall evenly with the dynamics value): {len(refused)}"
               + "".join("\n    " + s for s in refused))
    return rep


def _thin(points, tol=0.6):
    """Sorted (time, value) breakpoints of a line: times made strictly increasing, points on a straight line
    between their neighbours dropped."""
    pts = []
    for t, v in sorted(points, key=lambda q: q[0]):
        t = max(0.0, t)
        if pts and t <= pts[-1][0] + 0.004:
            t = pts[-1][0] + 0.005
        pts.append((t, float(np.clip(v, 1, 127))))
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        (ta, va), (tb, vb), (tc, vc) = out[-1], pts[i], pts[i + 1]
        if abs(va + (vc - va) * (tb - ta) / (tc - ta) - vb) > tol:
            out.append(pts[i])
    if len(pts) > 1:
        out.append(pts[-1])
    return out


def phrased_cc(ev, ons, lens, base, short_val=None, bands=False):
    """Dynamics and vibrato of the take 'fraseo' as lines (the item is sent with linear controller shapes), with
    no step while a note sounds.

    Dynamics: one value through the whole note (two, joined by a line, inside a hairpin); the value changes in
    the gap before the next note, or across the join under a slur. A held note takes the value plan_phrase found
    for its pitch, a short note the value of its mark. A taper keeps the key down as long as the player sounds
    and lets the value fall to its floor (TAPER_TO) from the moment he stops driving the note. An fp is played as the
    player plays his: at p, with no loud start and no drop.

    Vibrato: the control is not a depth knob. It selects one of three recordings by bands (none 10-47, mild
    50-85, full 90-127; nothing changes inside a band), each with its own level, and crossing a border inside a
    note starts the other recording from its beginning: a hole of 3-10 dB. So each held note keeps one recording
    from start to end and the change falls just before the next note that needs another one.
    bands: the take follows the player's vibrato (plan_phrase with width). A tongued short note then takes the
    band _short_rec gives it (it has no vibrato; the band is a gain there), so the lane is low wherever nothing
    vibrates, and a change of band falls in the last 20 ms before the key: a change right after the note before
    is let go alters its release (a trace of the new recording 10-25 dB under the note, or a faster fade)."""
    dyn, vib, vib_now = [], [], None
    for k, e in enumerate(ev):
        on, t0 = ons[k], e["t_real"]
        end = on + lens[k]
        nxt = ons[k + 1] if k + 1 < len(ev) else None
        if nxt is not None and e["over"]:
            end = nxt - 0.05                       # hand over before the slurred join
        first = t0 + 0.03 if e["into"] else on - 0.005
        end = max(end, first + 0.01)
        plan, srec = e.get("plan"), None
        if plan and e.get("taper"):
            dyn += [(first, plan["d0"]), (max(first + 0.01, t0 + e["driven"]), plan["d0"]), (end, plan["floor"])]
        elif plan:
            dyn += [(first, plan["d0"]), (end, plan["d1"])]
        elif short_val and e["driven"] < VIB_HELD and not e["into"] and not e["over"]:
            # a tongued short note is a short sample with its own level law (SHORT_LAW): one value through it
            v = short_val(e, t0)
            if bands:
                srec, v = _short_rec(v)
            dyn += [(first, v), (end, v)]
        else:
            dyn += [(first, base(e, t0)), (end, base(e, min(end, t0 + e["driven"])))]
        if e["driven"] >= VIB_HELD or srec is not None:
            # the recording is in place before the key goes down, also under a slur
            v = srec if srec is not None else plan["rec"] if plan else                 REC_FULL if base(e, t0) >= ZONE_SPLIT and lens[k] >= 0.6 else REC_MILD
            if vib_now is not None and v != vib_now:
                vib.append((on - (0.02 if bands else 0.04), vib_now))
            vib += [(on - 0.005, v), (end, v)]
            vib_now = v
    dyn, vib = _thin(dyn), _thin(vib)
    ccs = [{"beat": 0.0, "cc": EXPR_CC, "value": 127}, {"beat": 0.0, "cc": DYN_CC, "value": int(round(dyn[0][1]))},
           {"beat": 0.0, "cc": VIB_CC, "value": int(round(vib[0][1]))}]
    ccs += [{"beat": round(t, 4), "cc": DYN_CC, "value": int(round(v))} for t, v in dyn if t > 0.004]
    ccs += [{"beat": round(t, 4), "cc": VIB_CC, "value": int(round(v))} for t, v in vib if t > 0.004]
    ccs.sort(key=lambda c: c["beat"])
    return ccs


# what a player plays where it is not what the edition has: (stem, score position in quarters) -> MIDI pitch
AS_PLAYED = {("fl1_6", 0.0): 81}   # bar 1: the flautist plays A5 (fundamental at 892 Hz); the edition has A6
REP_VEL = {"fraseo": 110}          # velocity of a short note next to the same pitch, by take (127 elsewhere)


def passage(stem, patch, track, ref_wav, out, table=None, bright=0.0, width=0.0):
    """The part one anechoic player plays, as MIDI at the player's own onset times, in three versions:
    'escrito' = what the page says (lengths 0.9 / 0.5 / overlap, velocity 80, one dynamics value per mark);
    'medido'  = lengths, lead times, velocities and dynamics set from the player and from the patch tests;
    'puerta'  = 'medido' with the tongued long notes started behind closed expression (see GATE; rejected by
                ear: it sounds gated);
    'fraseo'  = the notes of 'medido' with dynamics and vibrato as lines that never step under a sounding note
                (phrased_cc); with a level table of the patch (table_measure) each held note also gets the
                vibrato recording and the dynamics value that put it at its place in the line (plan_phrase)."""
    sys.path.insert(0, HERE)
    import anechoic_measure as am
    import mxl
    os.makedirs(out, exist_ok=True)
    score = mxl.parse(am.SCORE)
    part, ev, q_to_t = am.timed_events(stem, score)
    for e in ev:
        e["midi"] = AS_PLAYED.get((stem, round(e["on"], 3)), e["midi"])
    meas = {round(n["q"], 3): n for n in json.load(open(am.OUT, encoding="utf-8"))["notes"] if n["track"] == stem}
    spans = am.changing_spans(part)
    for k, e in enumerate(ev):
        m = meas.get(round(e["on"], 3))
        e["wr"] = max(0.05, q_to_t(e["on"] + e["dur"]) - q_to_t(e["on"]))
        e["t_real"] = m["t_on"] if m else e["t"]
        e["driven"] = m["driven_s"] if m else 0.85 * e["wr"]
        if m and m["vib_ext"] is not None:
            e["vib"] = m["vib_rate"] is not None and m["vib_ext"] >= 8
        else:
            e["vib"] = e["wr"] >= 0.6
        # width of his vibrato on this note (+-cents); 0 where the pitch does not wobble at a rate, or the note
        # is too short to tell (under 0.4 s)
        e["vib_w"] = (float(m["vib_ext"]) if m["vib_ext"] is not None and m["vib_rate"] is not None else 0.0) if m else None
        e["changing"] = any(a <= e["on"] < b for a, b in spans)
        prev = ev[k - 1] if k else None
        e["into"] = bool(prev and e["slur"] and not e["slur_start"] and prev["on"] + prev["dur"] >= e["on"] - 0.05
                         and prev["midi"] != e["midi"])
    for k, e in enumerate(ev):
        nxt = ev[k + 1] if k + 1 < len(ev) else None
        e["over"] = bool(nxt and nxt["into"])
    # dynamics value of each note for the tuned version: marks, and a straight line through the hairpins
    steady = [(e["t_real"], TUNED.get(e["dyn"], 60)) for e in ev if not e["changing"]]
    ts, vs = [a for a, _ in steady], [b for _, b in steady]
    # 'fraseo': the player's fp notes sit at his p level with no loud start (measured), so fp reads as p there.
    # A hairpin is a straight line in time of the player's level step in dB, from the mark in force at its
    # first note to the mark of the first note after it. (Up to the take 'fraseo 2' the line ran in mark values
    # from the steady note before the hairpin: in bars 30-31, pp to ff, 9 of the 14.5 dB were spent before the
    # first note of the hairpin and the rest of it rose 5 dB.)
    marks_f = dict(TUNED, fp=TUNED["p"])
    for a, b in spans:
        g = [e for e in ev if a <= e["on"] < b]
        if not g:
            continue
        after = next((e for e in ev if e["on"] >= b), None)
        s0 = _want_db(marks_f.get(g[0]["dyn"], 60))
        s1 = _want_db(marks_f.get(after["dyn"], 60)) if after else s0
        t1 = after["t_real"] if after and after["on"] <= b + 0.01 else q_to_t(b)
        for e in g:
            e["hairpin"] = (g[0]["t_real"], s0, max(t1, g[0]["t_real"] + 0.05), s1,
                            float(marks_f.get(g[0]["dyn"], 60)), float(marks_f.get(after["dyn"], 60)) if after else None)

    def base(e, t):
        if not e["changing"]:
            return float(marks_f.get(e["dyn"], 60))
        t0, s0, t1, s1 = e["hairpin"][:4]
        return _mark_of(s0 + (s1 - s0) * float(np.clip((t - t0) / (t1 - t0), 0.0, 1.0)))

    def short_val(e, t):
        """Dynamics value of a tongued short note: the value of its mark, and inside a hairpin its place on a
        straight line in time, in dB of short-note peak, between the values of the two marks. Short notes do
        not take the held notes' steps: at one value a short note peaks where a held note sits, and the
        player's short notes peak 6 dB or more over his held ones; from the marks' values they come 5 dB over
        at pp and level at p."""
        if not e["changing"]:
            return float(marks_f.get(e["dyn"], 60))
        t0, _, t1, _, m0, m1 = e["hairpin"]
        a, b = _short_db(m0), _short_db(m0 if m1 is None else m1)
        return _short_cc(a + (b - a) * float(np.clip((t - t0) / (t1 - t0), 0.0, 1.0)))

    report = ["no level table given: 'fraseo' plays every held note at the value of its mark, with no tapers"]
    for e in ev:
        e["plan"], e["taper_ok"], e["tail"] = None, False, 0.0
    read_here = []
    for e in ev:
        if e["vib_w"] is None:
            # a note with no row in the measurements: its vibrato is read here, from the same audio, the same way
            e["vib_w"] = 0.0
            if table and float(width) > 0 and e["driven"] >= 0.4:
                xs, srs = at.load(ref_wav, t0=max(0.0, e["t_real"] - 0.1), t1=e["t_real"] + e["driven"] + 0.1)
                ty, f0 = at.yin(xs, srs, fmin=400.0, fmax=2200.0)[:2]
                lead = min(0.1, e["t_real"])
                w, rate = vib_width(ty, f0, e["midi"], lead + 0.04, lead + e["driven"] - 0.02)
                e["vib_w"] = float(w) if w is not None and rate is not None else 0.0
                read_here.append(f"{e['t_real']:.2f} s pitch {e['midi']}: " + ("too short a pitch track" if w is None else
                                 f"{w:.1f} cents, " + (f"{rate:.1f} Hz" if rate else "no rate: counted as none")))
    if table:
        xr, srr = at.load(ref_wav)
        report = plan_phrase(ev, base, load_table(table), *at.rms_db(xr, srr, hop_s=0.005, win_s=0.05), bright=float(bright),
                             width=float(width))
        if float(width) > 0:
            report.append(f"held notes with no measurement row, vibrato read from the audio here: {len(read_here)}"
                          + "".join("\n    " + r for r in read_here))
    takes = {}
    for name in ("escrito", "medido", "puerta", "fraseo"):
        notes, ccs = [], [{"beat": 0.0, "cc": EXPR_CC, "value": 127},
                          {"beat": 0.0, "cc": VIB_CC, "value": 64 if name == "escrito" else VIB_MILD}]
        vib_now = VIB_MILD
        ons = []
        for k, e in enumerate(ev):
            if name == "escrito":
                ons.append(e["t_real"])
            else:
                if name == "fraseo":
                    d1 = base(e, e["t_real"])
                else:
                    d1 = TUNED.get(e["dyn"], 60) if not e["changing"] else float(np.interp(e["t_real"], ts, vs))
                e["d1"] = int(round(d1))
                lead = 0.025 if e["into"] else 0.015
                e["gate"] = 0.0
                if name == "puerta" and not e["into"] and e["driven"] >= 0.2:
                    # A held note of this patch is a 30-50 ms short sample, a hole around 100 ms and the sustain
                    # from about 130 ms. Gated start: the key goes down GATE early with expression at 0, and
                    # expression opens when the player's note starts, so only the sustain is heard, at once.
                    # A long note before it keeps its length and a short one may be cut to SHORT_MIN; after another
                    # pitch the key must go down TONGUE_GAP after that note ends, or the patch slurs into the
                    # gated note (measured: 6-13 dB under its level for 400 ms). Under GATE_MIN of run-up the
                    # sustain is not there yet and the note keeps the patch's own start.
                    prev = ev[k - 1] if k else None
                    if prev is None:
                        room = GATE
                    elif prev["midi"] != e["midi"]:
                        end = prev["t_real"] + prev["driven"] - 0.03 if prev["driven"] >= 0.2 else ons[k - 1] + SHORT_MIN
                        room = e["t_real"] - end - TONGUE_GAP
                    else:
                        room = e["t_real"] - prev["t_real"] - (prev["driven"] + 0.02 if prev["driven"] >= 0.2 else 0.085)
                    if room >= GATE_MIN - 1e-6:
                        e["gate"] = min(GATE, room + GATE_OPEN)
                        lead = e["gate"] - GATE_OPEN
                ons.append(e["t_real"] - lead)
        Ls = []
        for k, e in enumerate(ev):
            on = ons[k]
            nxt_on = ons[k + 1] if k + 1 < len(ev) else None
            if name == "escrito":
                vel, d1 = 80, NAIVE.get(e["dyn"], 60)
                L = (nxt_on - on + 0.06) if e["over"] else e["wr"] * (0.5 if e["stacc"] else 0.8 if e["rep"] else 0.9)
            else:
                # a short note whose neighbour is the same pitch: 'medido' sends it at 127, where the patch plays
                # one sample that starts within 4 ms and peaks within 1 dB. That sample is the fundamental alone
                # (no overtones) and rings on: 12 dB down only 105 ms after it starts, 23 dB down when the next
                # sixteenth comes (heard as not clean). Under 127 the patch rotates samples that have overtones
                # and are 12 dB down after 50 ms (27-30 dB before the next note), at the price of peaks up to
                # 5 dB and starts up to 17 ms apart: REP_VEL names the takes that use those.
                # On changing pitches 127 loses notes (some come out 15 dB down), so those are always 110.
                near = [o for o in (ev[k - 1] if k else None, ev[k + 1] if k + 1 < len(ev) else None)
                        if o and o["midi"] == e["midi"] and abs(o["t_real"] - e["t_real"]) < 0.3]
                rep_vel = REP_VEL.get(name, 127)
                vel, d1 = (45 if e["into"] else rep_vel if near and e["driven"] < 0.2 else 110), e["d1"]
                if name == "fraseo" and e["into"]:
                    # under a slur the velocity sets how marked the join is (dip 5 dB at 64 or less, 10-14 dB at
                    # 100 or more; the player's is 8): it follows the dynamics value. For tongued notes the
                    # patch does the same thing from 100 to 126, so a curve there would be decoration.
                    vel = int(round(56 + 40 * np.clip((d1 - TUNED["pp"]) / (TUNED["ff"] - TUNED["pp"]), 0, 1)))
                if e["over"]:
                    L = nxt_on - on + 0.06
                elif e["driven"] < 0.2:
                    L = 0.09
                else:
                    L = max(0.08, e["t_real"] + e["driven"] - on - 0.03)
                e["taper"] = bool(name == "fraseo" and e["taper_ok"])
                if e["taper"]:
                    L = e["t_real"] + e["driven"] + e["tail"] - on - 0.03
            if nxt_on is not None and not e["over"]:
                L = min(L, nxt_on - on - 0.012)      # a detached note must end before the next one starts
            if nxt_on is not None and ev[k + 1]["midi"] == e["midi"]:
                L = min(L, nxt_on - on - 0.02)       # same pitch again: never overlap
            if name != "escrito" and nxt_on is not None and not e["over"] and ev[k + 1]["midi"] != e["midi"]:
                # a tongued note after another pitch: the patch tongues it only if the key goes down TONGUE_GAP
                # after this note ends; closer than that it plays its slur
                cut = nxt_on - on - TONGUE_GAP
                if cut < L:
                    L = max(SHORT_MIN if e["driven"] < 0.2 else 0.08, cut)
                    e["cut"] = True
            L = max(0.03, L)
            Ls.append(L)
            notes.append({"pitch": e["midi"], "beat": round(on, 4), "len": round(L, 4), "vel": vel})
            if name == "fraseo":
                continue
            ccs.append({"beat": round(max(0.0, on - 0.03), 4), "cc": DYN_CC, "value": d1})
            if name != "escrito":
                if e["gate"]:
                    ccs.append({"beat": round(max(0.0, on - 0.005), 4), "cc": EXPR_CC, "value": 0})
                    ccs.append({"beat": round(e["t_real"] + GATE_OPEN, 4), "cc": EXPR_CC, "value": 127})
                if e["dyn"] == "fp":
                    ccs.append({"beat": round(e["t_real"] + 0.235, 4), "cc": DYN_CC, "value": TUNED["p"]})
                # every note starts on the mild-vibrato samples (one level law for short and long notes; the
                # samples without vibrato are 7 dB louder at p and their layers do not line up); a long note the
                # player plays with vibrato opens up a quarter of a second in, as he does
                want = VIB_MILD
                if want != vib_now:
                    ccs.append({"beat": round(max(0.0, on - 0.03), 4), "cc": VIB_CC, "value": want})
                    vib_now = want
                if e["vib"] and L > 0.45:
                    ccs.append({"beat": round(e["t_real"] + 0.25, 4), "cc": VIB_CC, "value": VIB_FULL})
                    vib_now = VIB_FULL
        if name == "fraseo":
            ccs = phrased_cc(ev, ons, Ls, base, short_val, bands=bool(table) and float(width) > 0)
        ccs.sort(key=lambda c: c["beat"])
        bars = int((ev[-1]["t_real"] + 6) // 4) + 2
        takes[name] = {"bar": 1, "bars": bars, "name": name, "cc_shape": "linear" if name == "fraseo" else "square",
                       "notes": notes, "cc": ccs}
        json.dump(takes[name], open(os.path.join(out, f"{name}.json"), "w"))
    import soundfile as sf
    info = sf.info(ref_wav)
    build = {"type": "build_beat", "tempo": 60, "timesig": [4, 4], "tracks": [
        {"name": "REF " + track, "items": [{"file": ref_wav.replace(os.sep, "/"), "bar": 1, "offset": 0,
                                            "length": round(info.duration, 3), "loop": False, "name": "REF"}]},
        {"name": track, "fx": [{"patch": patch}], "midi": [takes["escrito"]]}]}
    json.dump(build, open(os.path.join(out, "build.json"), "w"))
    json.dump({"bars": takes["escrito"]["bars"], "track": track}, open(os.path.join(out, "passage.json"), "w"))
    print(f"{len(ev)} notes, {takes['escrito']['bars']} bars; {sum(1 for e in ev if e['into'])} slurred into, "
          f"{sum(1 for e in ev if e['changing'])} inside a hairpin")
    print("fraseo:\n  " + "\n  ".join(report))
    json.dump([{"t": e["t_real"], "pitch": e["midi"], "dyn": e["dyn"], "taper": e["taper"], "tail": round(e["tail"], 3),
                **{k: v for k, v in e["plan"].items() if k != "zone"}} for e in ev if e["plan"]],
              open(os.path.join(out, "fraseo_plan.json"), "w"))


if __name__ == "__main__":
    if len(sys.argv) >= 6 and sys.argv[1] == "gen2":
        gen2(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5])
        sys.exit(0)
    if len(sys.argv) >= 4 and sys.argv[1] == "measure2":
        measure2(sys.argv[2], sys.argv[3])
        sys.exit(0)
    if len(sys.argv) >= 6 and sys.argv[1] == "speed":
        gen3(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5])
        sys.exit(0)
    if len(sys.argv) >= 4 and sys.argv[1] == "speed-measure":
        measure3(sys.argv[2], sys.argv[3], *(sys.argv[4:5]))
        sys.exit(0)
    if len(sys.argv) >= 7 and sys.argv[1] == "passage":
        passage(*sys.argv[2:10])
        sys.exit(0)
    if len(sys.argv) >= 5 and sys.argv[1] == "dyn-table":
        table_gen(sys.argv[2], sys.argv[3], sys.argv[4], *[tuple(int(v) for v in a.split(",")) for a in sys.argv[5:6]])
        sys.exit(0)
    if len(sys.argv) >= 3 and sys.argv[1] == "dyn-table-measure":
        table_measure(*sys.argv[2:])
        sys.exit(0)
    if len(sys.argv) >= 4 and sys.argv[1] == "short-gen":
        lists = [tuple(int(v) for v in a.split(",")) for a in sys.argv[4:6]]
        short_gen(sys.argv[2], sys.argv[3], *lists)
        sys.exit(0)
    if len(sys.argv) >= 3 and sys.argv[1] == "short-measure":
        short_measure(*sys.argv[2:])
        sys.exit(0)
    if len(sys.argv) >= 6 and sys.argv[1] == "gen":
        gen(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5])
    elif len(sys.argv) >= 4 and sys.argv[1] == "measure":
        measure(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
