"""Checks, without anyone listening, the note times anechoic_measure.timed_events() gives the score notes of an
anechoic player, and the MIDI takes patch_lab.py passage builds from them. Every check compares what was
generated with a source: the score, the annotation, the player's own recording.

  python -I -X utf8 scripts/score-library/anechoic_check.py fl1_6             # one track (stems of TRACKS)
  python -I -X utf8 scripts/score-library/anechoic_check.py --all             # every track
  python -I -X utf8 scripts/score-library/anechoic_check.py fl1_6 --audio     # + what the player's track does
  python -I -X utf8 scripts/score-library/anechoic_check.py fl1_6 --take OUT_DIR/medido.json [--take ...]
  options: --known FILE   accepted exceptions (default: anechoic_known.json next to this script)
           --json FILE    write every finding as JSON
           --verbose      list the accepted exceptions and the notes one check could not judge

Exit status: 1 when a check fails on a note that is not an accepted exception, else 0.

Checks on the timed events (source: score + annotation):
  unmatched   the note has no annotation row, so its time is read off the score-time -> audio-time line
              (interpolated): it is not a measured time. Outside the annotated stretch that line is flat and
              every such note gets the same time ('extrapolated').
  order       times must rise strictly from one note of the part to the next.
  ioi         the time from one note to the next against the written distance at the local tempo (the median
              seconds-per-quarter of the matched neighbours). A note a sixteenth early or late shows here.
  duration    the matched annotation row against the written length of the score note, both by the row's own
              written length and by how long it lasts (aligned onset to offset) at the local tempo: a sixteenth
              sitting on the row of a held note, or a held note on the row of a sixteenth, is a wrong match
              even if its time rises.
  row         one annotation row taken by two notes of the same part.
  measured    (when anechoic_measure's output file exists) a note on a row that the file does not hold (the
              measurement found no start at its time, or the file is older than the matching), or that the
              file measured somewhere else (written with another matching): a take built from it uses the
              annotation time or a stale one.
With --audio (source: the player's own track, pitch by YIN, level by RMS):
  silent      nothing sounds at the time the note was given.
  pitch       another note sounds there (the question is which note of the part sounds, not how well in tune:
              a frame counts for the note when it is nearer to it than to the notes around it).
  octave      the written pitch class sounds, but in another octave, and the spectrum agrees with the pitch
              tracker (partials that only the other octave has).
  late        the pitch of the note was already sounding before its time, after a note of another pitch.
  held        same pitch as the note before and no dip in level at its time: the player does not start a new
              note there (a tie, or a wrong time).
Checks on a take (source: the timed events; a take is seconds at 60 BPM):
  take-count, take-pitch   same number of notes and the same pitches, in order, as the score part.
  take-order               note-ons rise strictly.
  take-time                each note-on within --early/--late seconds of the time of its score note (the
                           measured start of the note when the output file of anechoic_measure has one, as
                           patch_lab.py passage does; default 0.26 s early for leads and gates, 0.02 s late).
  take-overlap             a note does not run into the next note-on of the same pitch; no length <= 0.
  take-tempo               build.json next to the take is at 60 BPM (beats are read as seconds).

The annotation's score positions are wrong in places and one annotation file holds both players of a pair, so
a matched row is not proof that the time is right: 'ioi', 'duration' and the audio checks are what tell.
The audio checks cannot tell which of several repeated notes of one pitch is which: there 'ioi' and
'duration' are the evidence. Double stops and very low notes are often unreadable for the pitch tracker and
are counted as 'unread', not as failures.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "emulation"))
import anechoic_measure as am  # noqa: E402
import mxl  # noqa: E402

KNOWN = os.path.join(HERE, "anechoic_known.json")
IOI_ABS, IOI_REL = 0.15, 0.35        # s, share of the expected time: a sixteenth of this excerpt lasts ~0.21 s;
                                     # players stretch the last note of a run by up to ~0.12 s
TEMPO_WINDOW_Q = 6.0                 # local tempo: matched pairs within this many quarters
DUR_LONG = (1.8, 0.15)               # row lasts more than 1.8 x the written time + 0.15 s: it is a longer note
DUR_SHORT = (1.5, 0.3)               # a note of 1.5 quarters or more on a row under 0.3 of its written time
DUR_Q = 2.5                          # and the row's written length differs by this factor too
POST_S = 0.25                        # the pitch is read up to this long after the given time: annotated onsets
                                     # sit up to ~0.12 s before the sound of a tongued note
GATE_DB = 15.0                       # pitch frames more than this under the level of the note are not read
SOUNDING_DB = 12.0                   # above the noise floor of the track (as measure_track)
PITCH_TOL = 0.6                      # semitones
NEAR_TOL = 1.3                       # semitones: a frame this near and nearer than to the neighbouring notes
OCTAVE_OWN_DB = 14.0                 # an octave's own partials may sit this far under the shared ones
OCTAVE_PERIODS = 10                  # periods of an octave the stretch must hold to give a verdict on it
OCTAVE_TOP_DB = 26.0                 # ... and this far under the strongest partial of the stretch
LOW_MIDI = 43                        # under G2 the 20 ms level curve ripples with the wave: no 'held' verdict
DIP_DB = 3.0                         # a repeated pitch must dip at least this much to be a new note
EARLY_S, LATE_S = 0.26, 0.02
STALE_EARLY, STALE_LATE = 0.1, 0.3   # seconds a measured start may sit before / after the time of its note         # take note-on against the time of its score note


class Finding(dict):
    def key(self):
        return (self["stem"], self["check"], round(self["q"], 3), self["midi"])


def note_name(e):
    return mxl.pname(e["midi"]) + (f"(chord of {e['chord']})" if e.get("chord", 1) > 1 else "")


def finding(stem, check, e, text, **extra):
    return Finding(stem=stem, check=check, bar=e["bar"], q=e["on"], midi=e["midi"], t=round(e["t"], 3),
                   src=e["src"], text=text, **extra)


# ---------------------------------------------------------------------------------------------------------
# score + annotation

def local_spq(ev):
    """Seconds per quarter around every consecutive pair, from the other matched pairs nearby."""
    pairs = []
    for k in range(len(ev) - 1):
        a, b = ev[k], ev[k + 1]
        if a["row"] is not None and b["row"] is not None and b["on"] > a["on"]:
            pairs.append((0.5 * (a["on"] + b["on"]), (b["t"] - a["t"]) / (b["on"] - a["on"]), k))
    allr = [r for _, r, _ in pairs if r > 0]
    glob = float(np.median(allr)) if allr else None
    out = []
    for k in range(len(ev) - 1):
        mid = 0.5 * (ev[k]["on"] + ev[k + 1]["on"])
        near = [r for q, r, j in pairs if j != k and abs(q - mid) <= TEMPO_WINDOW_Q and r > 0]
        out.append(float(np.median(near)) if len(near) >= 4 else glob)
    return out


def check_events(stem, ev, ann):
    out = []
    for e in ev:
        if e["row"] is None:
            where = ("outside the annotated stretch: every such note gets the same time" if e["extrap"]
                     else "interpolated between the annotation rows around it")
            out.append(finding(stem, "unmatched", e, f"no annotation row; time {e['t']:.3f} s is {where}",
                               extrap=bool(e["extrap"])))
    for a, b in zip(ev, ev[1:]):
        if b["t"] <= a["t"]:
            out.append(finding(stem, "order", b, f"time {b['t']:.3f} s is not after the note before it "
                               f"(bar {a['bar']} q {a['on']:g} {note_name(a)} at {a['t']:.3f} s)"))
    spq = local_spq(ev)
    for k, (a, b) in enumerate(zip(ev, ev[1:])):
        if spq[k] is None or b["t"] <= a["t"]:
            continue
        want = (b["on"] - a["on"]) * spq[k]
        got = b["t"] - a["t"]
        if abs(got - want) > max(IOI_ABS, IOI_REL * want):
            out.append(finding(stem, "ioi", b, f"{got:.3f} s after the note before it (bar {a['bar']} q {a['on']:g} "
                               f"{note_name(a)}); the score has {b['on'] - a['on']:g} quarters between them = "
                               f"{want:.3f} s at the local tempo ({got - want:+.3f} s)", dev=round(got - want, 3)))
    seen = {}
    index = {id(e): k for k, e in enumerate(ev)}
    for e in ev:
        if e["row"] is None:
            continue
        r = ann[e["row"]]
        if e["row"] in seen:
            o = seen[e["row"]]
            out.append(finding(stem, "row", e, f"annotation row {e['row']} is also the row of bar {o['bar']} "
                               f"q {o['on']:g}"))
        seen[e["row"]] = e
        k = index[id(e)]
        tempo = spq[min(k, len(spq) - 1)] if spq else None
        if tempo:
            # the annotation's written lengths and its offsets are each wrong in places: both must say so
            want, got = e["dur"] * tempo, r["t1"] - r["t0"]
            longer = got > DUR_LONG[0] * want + DUR_LONG[1] and r["qdur"] >= DUR_Q * e["dur"]
            shorter = (e["dur"] >= DUR_SHORT[0] and not e["stacc"] and got < DUR_SHORT[1] * want
                       and r["qdur"] <= e["dur"] / DUR_Q)
            if longer or shorter:
                out.append(finding(stem, "duration", e, f"written {e['dur']:g} quarters = {want:.2f} s, but its row "
                                   f"{e['row']} is a note of {r['qdur']:g} quarters that lasts {got:.2f} s"))
    return out


# ---------------------------------------------------------------------------------------------------------
# the player's own track

class Track:
    def __init__(self, stem):
        import audio_tools as at
        fmin, fmax = am.TRACKS[stem][2]
        path = os.path.join(am.AN, "aalto", "beethoven", f"beethoven_{stem}.mp3")
        self.x, self.sr = at.load(path)
        self.te, self.env = at.rms_db(self.x, self.sr, hop_s=0.005, win_s=0.02)
        xl, srl = at.load(path, sr_out=16000)
        self.ty, f0, _ = at.yin(xl, srl, fmin=fmin, fmax=fmax, win_s=max(0.025, 2.2 / fmin))
        self.midi = np.where(np.isfinite(f0), at.hz_to_midi(np.where(np.isfinite(f0), f0, 440.0)), np.nan)
        self.lev = np.interp(self.ty, self.te, self.env)       # level at the pitch frames
        self.floor = max(float(np.percentile(self.env, 5)), -110.0)
        self.tuning = 0.0                                      # semitones the player sits above A=440

    def tune(self, ev):
        """How far the player sits from equal temperament at A=440, from the notes themselves (the flute of
        this recording is 40-50 cents sharp in places: without this a sharp G# reads as a flat A)."""
        d = []
        for k, e in enumerate(ev):
            nxt = ev[k + 1]["t"] if k + 1 < len(ev) else e["t"] + 0.3
            a, b = np.searchsorted(self.ty, [e["t"] + 0.06, max(e["t"] + 0.1, min(e["t"] + 0.3, nxt - 0.03))])
            f, lv = self.midi[a:b], self.lev[a:b]
            ok = np.isfinite(f) & (lv >= self.floor + SOUNDING_DB)
            if ok.sum() >= 4:
                x = (f[ok] - e["midi"] + 6) % 12 - 6
                x = x[np.abs(x) < 1.0]
                if len(x) >= 4:
                    d.append(float(np.median(x)))
        self.tuning = float(np.median(d)) if len(d) >= 8 else 0.0
        return self.tuning

    def level(self, t0, t1):
        a, b = np.searchsorted(self.te, [t0, t1])
        return float(np.percentile(self.env[a:max(b, a + 1)], 90))

    def low(self, t0, t1):
        a, b = np.searchsorted(self.te, [t0, t1])
        return float(self.env[a:max(b, a + 1)].min())

    def pitch(self, t0, t1, midis, others=()):
        """What the pitch frames of a stretch say about a note, octaves forgiven (the tracker confuses them):
        (frames, share at the written pitch and octave, share that is this note, share that is this note
        strictly, median pitch). A frame 'is this note' when it is within PITCH_TOL of it, or within NEAR_TOL
        and nearer to it than to the notes the part plays around it ('others'): fast low notes are played
        well out of tune, and the question here is which note of the part sounds, not how well in tune."""
        a, b = np.searchsorted(self.ty, [t0, t1])
        f, lv = self.midi[a:b], self.lev[a:b]
        if len(f):
            f = f[np.isfinite(f) & (lv >= np.max(lv) - GATE_DB)] - self.tuning
        if len(f) < 3:
            return len(f), None, None, None, None
        want = np.array(midis, dtype=float)[None, :]
        d = np.min(np.abs(f[:, None] - want), axis=1)
        d8 = np.min(np.abs((f[:, None] - want + 6) % 12 - 6), axis=1)
        if len(others):
            do = np.min(np.abs((f[:, None] - np.array(others, dtype=float)[None, :] + 6) % 12 - 6), axis=1)
        else:
            do = np.full(len(f), np.inf)
        this = (d8 < PITCH_TOL) | ((d8 < NEAR_TOL) & (d8 < do))
        strict = (d8 < PITCH_TOL) & (d8 < do)
        return len(f), float(np.mean(d < PITCH_TOL)), float(np.mean(this)), float(np.mean(strict)), float(np.median(f))

    def octave(self, t0, t1, midi):
        """Octaves between what sounds and the written pitch (0 = as written), from the spectrum: the lowest
        octave whose own partials (odd ones: the octave above does not have them) carry energy comparable to
        the ones it shares with the octave above. An overblown flute note keeps a trace of the octave below
        (about -20 dB), hence the margin. None when the stretch is too short or too soft to say."""
        a, b = int(t0 * self.sr), int(t1 * self.sr)
        seg = self.x[a:b].astype("float64")
        if len(seg) < int(0.06 * self.sr) or self.level(t0, t1) < self.floor + 25:
            return None
        pw = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
        fr = np.fft.rfftfreq(len(seg), 1 / self.sr)
        top = float(pw[(fr >= 30) & (fr <= 8000)].max())
        f_exp = 440.0 * 2 ** ((midi + self.tuning - 69) / 12)

        def peak(f):
            if not 30 <= f <= 8000:
                return 0.0
            w = max(0.03, 1.5 * (self.sr / len(seg)) / f)
            sel = (fr >= f * (1 - w)) & (fr <= f * (1 + w))
            return float(pw[sel].max()) if sel.any() else 0.0

        secs = len(seg) / self.sr
        if f_exp * secs < OCTAVE_PERIODS:
            return None
        for k in (-2, -1, 0, 1, 2):
            f = f_exp * 2.0 ** k
            if not 30 <= f <= 5000 or f * secs < OCTAVE_PERIODS:     # too few periods to tell it from the next
                continue
            own = peak(f) + peak(3 * f) + peak(5 * f)
            shared = peak(2 * f) + peak(4 * f) + peak(6 * f)
            if own >= top * 10 ** (-OCTAVE_TOP_DB / 10) and own >= shared * 10 ** (-OCTAVE_OWN_DB / 10):
                return k
        return None


def check_audio(stem, ev, tr, verbose_out=None):
    out = []
    n_ok = n_unread = 0
    for k, e in enumerate(ev):
        if e.get("extrap"):      # no time at all (outside the annotation): nothing to listen for
            continue
        t = e["t"]
        nx = ev[k + 1] if k + 1 < len(ev) else None
        nxt = nx["t"] if nx else None
        prev = ev[k - 1] if k else None
        midis = e.get("midis") or [e["midi"]]
        classes = {m % 12 for m in midis}
        around = [m for o in (prev, nx) if o for m in (o.get("midis") or [o["midi"]]) if m % 12 not in classes]
        p0 = t + 0.035
        p1 = t + POST_S
        if nxt is not None and nxt > t:
            p1 = min(p1, nxt - 0.015)
        p1 = max(p1, p0 + 0.045)
        ref = tr.level(p0, p1)
        if ref < tr.floor + SOUNDING_DB:
            out.append(finding(stem, "silent", e, f"nothing sounds at {t:.3f} s (level {ref:.0f} dB, floor "
                               f"{tr.floor:.0f} dB)"))
            continue
        n, exact, this, _, heard = tr.pitch(p0, p1, midis, around)
        if exact is None:
            n_unread += 1
            if verbose_out is not None:
                verbose_out.append(finding(stem, "unread", e, f"pitch not readable at {t:.3f} s"))
            continue
        if this < 0.5:
            out.append(finding(stem, "pitch", e, f"at {t:.3f} s the track plays {mxl.pname(int(round(heard)))} "
                               f"({100 * this:.0f} % of the frames are this note)", heard=round(heard, 2)))
            continue
        if exact < 0.2 and len(midis) == 1:
            # the tracker reads another octave: a finding only when the spectrum says the same octave (a chord
            # is left out: which of its notes this player plays is not known)
            shift = tr.octave(t + 0.06, max(t + 0.14, min(t + 0.35, (nxt or t + 1) - 0.02)), e["midi"])
            if shift and abs(heard - (e["midi"] + 12 * shift)) < 1.0:
                out.append(finding(stem, "octave", e, f"at {t:.3f} s the track plays {mxl.pname(e['midi'] + 12 * shift)}"
                                   f": {abs(shift)} octave{'s' if abs(shift) > 1 else ''} "
                                   f"{'above' if shift > 0 else 'below'} the score", shift=shift))
                continue
        if prev is not None and prev["t"] < t:
            pm = prev.get("midis") or [prev["midi"]]
            same = prev["midi"] == e["midi"]
            if not ({m % 12 for m in pm} & classes):
                q0, q1 = max(prev["t"] + 0.035, t - 0.14), t - 0.045
                if q1 - q0 >= 0.05 and tr.level(q0, q1) >= tr.floor + SOUNDING_DB:
                    strict = tr.pitch(q0, q1, midis, pm)[3]
                    if strict is not None and strict >= 0.6:
                        out.append(finding(stem, "late", e, f"its pitch already sounds {t - q1:.3f}-{t - q0:.3f} s "
                                           f"before its time {t:.3f} s, after a {note_name(prev)}"))
                        continue
            elif same and e["midi"] >= LOW_MIDI and prev["on"] + prev["dur"] >= e["on"] - 0.05:
                dip = ref - tr.low(t - 0.09, t + 0.05)
                if dip < DIP_DB:
                    out.append(finding(stem, "held", e, f"same pitch as the note before and no new start at "
                                       f"{t:.3f} s (level dips {dip:.1f} dB): tied by the player, or a wrong time",
                                       dip=round(dip, 1)))
                    continue
        n_ok += 1
    return out, n_ok, n_unread


# ---------------------------------------------------------------------------------------------------------
# a take built from the timed events

def measured_onsets(stem):
    """Onset of every measured note of a track in anechoic_measure's output file, by score position: the time
    patch_lab.py passage gives a note when there is one."""
    if not os.path.exists(am.OUT):
        return {}
    notes = json.load(open(am.OUT, encoding="utf-8"))["notes"]
    return {round(n["q"], 3): n["t_on"] for n in notes if n["track"] == stem and n.get("t_on") is not None}


def check_measured(stem, ev, meas):
    """The measured-notes file against today's times: a note measured somewhere else, or not measured at all,
    means the file was written with another matching (anechoic_measure looks for the start of a note between
    0.08 s before and 0.24 s after its time)."""
    out = []
    for e in ev:
        t_on = meas.get(round(e["on"], 3))
        if t_on is None:
            if e["row"] is not None:
                out.append(finding(stem, "measured", e, f"on an annotation row but not in {os.path.basename(am.OUT)}: "
                                   "no start was found at its time, or the file is older than the matching (a take "
                                   "uses the annotation time instead)"))
        elif not -STALE_EARLY <= t_on - e["t"] <= STALE_LATE:
            out.append(finding(stem, "measured", e, f"{os.path.basename(am.OUT)} has its start at {t_on:.3f} s, "
                               f"{t_on - e['t']:+.3f} s from today's time {e['t']:.3f} s: measured on another note",
                               dev=round(t_on - e["t"], 3)))
    return out


def check_take(stem, ev, path, early=EARLY_S, late=LATE_S, meas=None):
    out = []
    meas = meas or {}
    take = json.load(open(path, encoding="utf-8"))
    notes = take["notes"] if isinstance(take, dict) else take
    label = os.path.basename(path)

    def f(check, e, text, **extra):
        return finding(stem, check, e, f"{label}: {text}", take=label, **extra)

    build = os.path.join(os.path.dirname(os.path.abspath(path)), "build.json")
    if os.path.exists(build):
        tempo = json.load(open(build, encoding="utf-8")).get("tempo")
        if tempo != 60:
            out.append(f("take-tempo", ev[0], f"build.json is at {tempo} BPM: the beats of a take are seconds only "
                         "at 60"))
    if len(notes) != len(ev):
        out.append(f("take-count", ev[0], f"{len(notes)} notes, the score part has {len(ev)}"))
    for k, (n, e) in enumerate(zip(notes, ev)):
        if n["pitch"] != e["midi"]:
            out.append(f("take-pitch", e, f"note {k} is {mxl.pname(n['pitch'])}, the score has {note_name(e)}"))
        ref = meas.get(round(e["on"], 3))
        src = "measured start" if ref is not None else e["src"]
        ref = e["t"] if ref is None else ref
        d = n["beat"] - ref
        if d < -early or d > late:
            out.append(f("take-time", e, f"note-on {n['beat']:.3f} s is {d:+.3f} s from the time of its score note "
                         f"({ref:.3f} s, {src})", dev=round(d, 3)))
        if n["len"] <= 0:
            out.append(f("take-overlap", e, f"length {n['len']} s"))
        if k and n["beat"] <= notes[k - 1]["beat"]:
            out.append(f("take-order", e, f"note-on {n['beat']:.3f} s is not after the note-on before it "
                         f"({notes[k - 1]['beat']:.3f} s)"))
        for j in range(k + 1, min(k + 4, len(notes))):
            m = notes[j]
            if m["pitch"] == n["pitch"] and m["beat"] > n["beat"] and n["beat"] + n["len"] > m["beat"] - 0.004:
                out.append(f("take-overlap", e, f"runs {n['beat'] + n['len'] - m['beat']:+.3f} s into the next "
                             f"note-on of the same pitch (at {m['beat']:.3f} s)"))
                break
    return out


# ---------------------------------------------------------------------------------------------------------

def load_known(path):
    if not os.path.exists(path):
        return {}
    data = json.load(open(path, encoding="utf-8"))
    known = {}
    for stem, rows in data.items():
        if stem.startswith("_"):
            continue
        for r in rows:
            known[(stem, r["check"], round(r["q"], 3), r["midi"])] = r
    return known


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    args = list(argv)
    opt = {"--known": KNOWN, "--json": None, "--early": EARLY_S, "--late": LATE_S}
    takes = []
    flags = set()
    stems = []
    while args:
        a = args.pop(0)
        if a == "--take":
            takes.append(args.pop(0))
        elif a in opt:
            v = args.pop(0)
            opt[a] = float(v) if a in ("--early", "--late") else v
        elif a.startswith("--"):
            flags.add(a)
        else:
            stems.append(a)
    if "--all" in flags:
        stems = list(am.TRACKS)
    bad = [s for s in stems if s not in am.TRACKS]
    if not stems or bad or flags - {"--all", "--audio", "--verbose"}:
        print(__doc__)
        return 2
    if takes and len(stems) != 1:
        print("--take needs exactly one stem: the part the take plays")
        return 2
    known = load_known(opt["--known"])
    score = mxl.parse(am.SCORE)
    everything, summary = [], []
    used_known = set()
    for stem in stems:
        part, ev, q_to_t = am.timed_events(stem, score, report=False)
        ann = am.read_ann(am.TRACKS[stem][1])
        found = check_events(stem, ev, ann)
        info = []
        heard = ""
        if "--audio" in flags:
            tr = Track(stem)
            tr.tune(ev)
            a_found, n_ok, n_unread = check_audio(stem, ev, tr, info)
            found += a_found
            heard = (f" | audio: {n_ok} heard at their time, {n_unread} unread, player {100 * tr.tuning:+.0f} cents "
                     "from A=440")
        meas = measured_onsets(stem)
        if meas:
            found += check_measured(stem, ev, meas)
        for path in takes:
            found += check_take(stem, ev, path, opt["--early"], opt["--late"], meas)
        n_row = sum(1 for e in ev if e["row"] is not None)
        n_ord = sum(1 for e in ev if e["src"] == "order")
        n_un = len(ev) - n_row
        n_ex = sum(1 for e in ev if e["extrap"])
        fails = [x for x in found if x.key() not in known]
        accepted = [x for x in found if x.key() in known]
        used_known |= {x.key() for x in accepted}
        print(f"\n{stem} {am.TRACKS[stem][0]}: {len(ev)} score notes | on a row {n_row} ({n_row - n_ord} by position, "
              f"{n_ord} by order) | no row {n_un} (time interpolated; {n_ex} outside the annotation){heard}")
        order = ["unmatched", "order", "ioi", "duration", "row", "measured", "silent", "pitch", "octave", "late", "held",
                 "take-tempo",
                 "take-count", "take-pitch", "take-order", "take-time", "take-overlap"]
        counts = {}
        for x in sorted(fails, key=lambda x: (x["q"], order.index(x["check"]))):
            counts[x["check"]] = counts.get(x["check"], 0) + 1
            print(f"  FAIL {x['check']:<10} bar {x['bar']:>2} q {x['q']:8.3f} {mxl.pname(x['midi']):<4} {x['text']}")
        if "--verbose" in flags:
            for x in sorted(accepted, key=lambda x: x["q"]):
                print(f"  known {x['check']:<9} bar {x['bar']:>2} q {x['q']:8.3f} {mxl.pname(x['midi']):<4} "
                      f"{known[x.key()].get('why', '')}")
            for x in sorted(info, key=lambda x: x["q"]):
                print(f"  info {x['check']:<10} bar {x['bar']:>2} q {x['q']:8.3f} {mxl.pname(x['midi']):<4} {x['text']}")
        n_notes = len({(x["q"], x["midi"]) for x in fails})
        print(f"  -> {len(fails)} failing" + (" (" + ", ".join(f"{k} {v}" for k, v in counts.items()) + f") on {n_notes} "
              f"of {len(ev)} notes" if fails else "") + f", {len(accepted)} accepted exceptions")
        summary.append((stem, len(ev), n_row, n_un, n_ex, counts, len(fails), len(accepted), n_notes))
        everything += [dict(x, accepted=x.key() in known) for x in found] + [dict(x, info=True) for x in info]
    stale = [k for k in known if k[0] in stems and k not in used_known
             and (k[1].startswith("take") is bool(takes) or not k[1].startswith("take"))
             and (k[1] not in ("silent", "pitch", "octave", "late", "held") or "--audio" in flags)]
    if stale:
        print("\naccepted exceptions that no longer occur (remove them from the list):")
        for k in stale:
            print(f"  {k[0]} {k[1]} q {k[2]:g} {mxl.pname(k[3])}")
    if len(stems) > 1:
        cols = ["unmatched", "order", "ioi", "duration", "row", "measured", "silent", "pitch", "octave", "late", "held"]
        print("\n" + f"{'track':<10}{'notes':>6}{'on row':>7}{'no row':>7}{'outside':>8}  "
              + "".join(f"{c:>10}" for c in cols) + f"{'FAIL':>6}{'known':>6}{'notes failing':>15}")
        for stem, n, n_row, n_un, n_ex, counts, n_fail, n_acc, n_notes in summary:
            print(f"{stem:<10}{n:>6}{n_row:>7}{n_un:>7}{n_ex:>8}  "
                  + "".join(f"{counts.get(c, 0):>10}" for c in cols) + f"{n_fail:>6}{n_acc:>6}{n_notes:>15}")
    if opt["--json"]:
        json.dump(everything, open(opt["--json"], "w", encoding="utf-8"), indent=1)
    total = sum(s[6] for s in summary)
    print(f"\n{'FAILED' if total else 'OK'}: {total} failing findings on {sum(s[8] for s in summary)} of "
          f"{sum(s[1] for s in summary)} notes, in {sum(1 for s in summary if s[6])} of {len(summary)} tracks")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
