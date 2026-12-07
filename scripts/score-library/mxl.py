"""Minimal MusicXML reader for orchestration analysis (no third-party dependencies).

Reads .mxl / .musicxml and returns sounding pitches on one common timeline (quarter notes from the start,
as written, repeats not unfolded). Run the callers with `python -I`: the scores are downloaded data.

What it keeps per note: part, onset, duration (ties merged), sounding MIDI pitch (transposition applied),
measure index, voice, staff, slur/articulation flags and the dynamic in force in that part.
What it ignores: cue notes, lyrics, layout, repeats, ornaments beyond trill/tremolo flags.
"""
from __future__ import annotations

import re
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from fractions import Fraction

STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
DYN_LEVEL = {
    "pppp": 0, "ppp": 0, "pp": 1, "p": 2, "mp": 3, "mf": 4, "f": 5, "ff": 6, "fff": 7, "ffff": 7,
    # accents with a level meaning: sf/fz families read as forte, fp as piano right after the accent
    "sf": 5, "sfz": 5, "fz": 5, "sffz": 6, "rf": 5, "rfz": 5, "sfp": 2, "fp": 2, "sfpp": 1, "pf": 4,
}
# sf / sfz / fz / rf are accents on one note: they must not change the dynamic in force
ACCENT_ONLY = {"sf", "sfz", "fz", "sffz", "rf", "rfz"}
MAX_XML_BYTES = 600_000_000


@dataclass
class Note:
    part: int
    onset: Fraction
    dur: Fraction
    midi: int | None          # sounding pitch; None for unpitched percussion
    measure: int              # 0-based index into Score.measures
    voice: str = "1"
    staff: int = 1
    grace: bool = False
    slur_start: bool = False
    slur_stop: bool = False
    in_slur: bool = False
    artic: tuple = ()
    trem: int = 0             # tremolo strokes (single-note tremolo)
    trill: bool = False
    pizz: bool = False
    dyn: str | None = None    # dynamic in force in this part at the onset
    accent_dyn: str | None = None  # sf/fz... written exactly on this onset


@dataclass
class Part:
    index: int
    pid: str
    name: str
    abbrev: str
    sound: str                # MusicXML instrument-sound id if present
    midi_program: int | None
    staves: int = 1
    notes: list = field(default_factory=list)
    dynamics: list = field(default_factory=list)   # (time, mark)
    wedges: list = field(default_factory=list)     # (start, end, 'crescendo'|'diminuendo')
    words: list = field(default_factory=list)      # (time, text)
    transposes: list = field(default_factory=list)  # (time, semitones)


@dataclass
class Measure:
    index: int
    number: str
    start: Fraction
    length: Fraction
    time_sig: tuple | None = None
    key_fifths: int | None = None
    double_bar: bool = False


@dataclass
class Score:
    path: str
    title: str
    composer: str
    parts: list
    measures: list
    tempos: list       # (time, bpm in quarters)
    rehearsals: list   # (time, text)
    tempo_words: list  # (time, text) - words attached to the top part that look like tempo/character

    @property
    def total(self) -> Fraction:
        if not self.measures:
            return Fraction(0)
        m = self.measures[-1]
        return m.start + m.length

    def measure_at(self, t) -> int:
        lo, hi = 0, len(self.measures) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.measures[mid].start <= t:
                lo = mid
            else:
                hi = mid - 1
        return lo


def _root(path: str) -> ET.Element:
    if path.lower().endswith(".mxl"):
        with zipfile.ZipFile(path) as z:
            name = None
            try:
                c = ET.fromstring(z.read("META-INF/container.xml"))
                for el in c.iter():
                    if el.tag.endswith("rootfile"):
                        name = el.get("full-path")
                        break
            except KeyError:
                pass
            if name is None:
                name = next(n for n in z.namelist()
                            if n.lower().endswith((".xml", ".musicxml")) and not n.startswith("META-INF"))
            if z.getinfo(name).file_size > MAX_XML_BYTES:
                raise ValueError(f"{path}: XML too large")
            return ET.fromstring(z.read(name))
    return ET.parse(path).getroot()


def _text(el, tag, default=""):
    c = el.find(tag)
    return (c.text or "").strip() if c is not None and c.text else default


def _int(el, tag, default=0):
    try:
        return int(float(_text(el, tag, str(default))))
    except ValueError:
        return default


_PIZZ = re.compile(r"\bpizz", re.I)
_ARCO = re.compile(r"\barco\b|\bcol(l')? ?arco\b|\bbogen\b", re.I)


def parse(path: str) -> Score:
    root = _root(path)
    title = _text(root, "work/work-title") or _text(root, "movement-title")
    composer = ""
    for cr in root.findall("identification/creator"):
        if cr.get("type") == "composer":
            composer = (cr.text or "").strip()

    parts: list[Part] = []
    by_id = {}
    for i, sp in enumerate(root.findall("part-list/score-part")):
        sound = _text(sp, "score-instrument/instrument-sound")
        prog = sp.find("midi-instrument/midi-program")
        p = Part(i, sp.get("id"), re.sub(r"\s+", " ", _text(sp, "part-name")),
                 re.sub(r"\s+", " ", _text(sp, "part-abbreviation")), sound,
                 int(prog.text) if prog is not None and prog.text else None)
        parts.append(p)
        by_id[p.pid] = p

    # pass 1: per part, events with offsets relative to the measure start
    raw = {}            # part index -> list per measure of dict(notes, dirs, extent, attrs)
    n_meas = 0
    meas_meta = {}      # measure idx -> dict(number, time_sig, key, double_bar)
    for pel in root.findall("part"):
        part = by_id.get(pel.get("id"))
        if part is None:
            continue
        div = 1
        transpose = 0
        per_measure = []
        for mi, mel in enumerate(pel.findall("measure")):
            meta = meas_meta.setdefault(mi, {"number": mel.get("number", str(mi + 1)), "time_sig": None,
                                             "key": None, "double_bar": False})
            cur = Fraction(0)
            last_onset = Fraction(0)
            extent = Fraction(0)
            notes, dirs = [], []
            for el in mel:
                tag = el.tag
                if tag == "attributes":
                    d = el.find("divisions")
                    if d is not None and d.text:
                        div = int(float(d.text))
                    t = el.find("time")
                    if t is not None and t.find("beats") is not None:
                        try:
                            meta["time_sig"] = (sum(int(x) for x in _text(t, "beats").split("+")),
                                                int(_text(t, "beat-type")))
                        except ValueError:
                            pass
                    k = el.find("key/fifths")
                    if k is not None and k.text and meta["key"] is None and transpose == 0:
                        meta["key"] = int(k.text)
                    st = el.find("staves")
                    if st is not None and st.text:
                        part.staves = int(st.text)
                    tr = el.find("transpose")
                    if tr is not None:
                        transpose = _int(tr, "chromatic") + 12 * _int(tr, "octave-change")
                        dirs.append((cur, "transpose", transpose))
                elif tag == "note":
                    if el.find("cue") is not None:
                        # cue notes still take time in their voice
                        if el.find("chord") is None and el.find("grace") is None:
                            cur += Fraction(_int(el, "duration"), div)
                            extent = max(extent, cur)
                        continue
                    grace = el.find("grace") is not None
                    dur = Fraction(0) if grace else Fraction(_int(el, "duration"), div)
                    chord = el.find("chord") is not None
                    onset = last_onset if chord else cur
                    if not chord:
                        last_onset = cur
                        cur += dur
                        extent = max(extent, cur)
                    if el.find("rest") is not None:
                        continue
                    pitch = el.find("pitch")
                    midi = None
                    if pitch is not None:
                        midi = (12 * (_int(pitch, "octave") + 1) + STEP.get(_text(pitch, "step"), 0)
                                + int(round(float(_text(pitch, "alter", "0") or 0))) + transpose)
                    tie_start = any(t.get("type") == "start" for t in el.findall("tie"))
                    tie_stop = any(t.get("type") == "stop" for t in el.findall("tie"))
                    nt = el.find("notations")
                    slur_start = slur_stop = trill = False
                    trem = 0
                    artic = []
                    if nt is not None:
                        for s in nt.findall("slur"):
                            if s.get("type") == "start":
                                slur_start = True
                            elif s.get("type") == "stop":
                                slur_stop = True
                        for t in nt.findall("tied"):
                            if t.get("type") == "start":
                                tie_start = True
                            elif t.get("type") == "stop":
                                tie_stop = True
                        for a in nt.findall("articulations/*"):
                            artic.append(a.tag)
                        for a in nt.findall("technical/*"):
                            if a.tag in ("harmonic", "stopped", "snap-pizzicato", "up-bow", "down-bow",
                                         "open-string"):
                                artic.append(a.tag)
                        if nt.find("fermata") is not None:
                            artic.append("fermata")
                        orn = nt.find("ornaments")
                        if orn is not None:
                            if orn.find("trill-mark") is not None or orn.find("wavy-line") is not None:
                                trill = True
                            tm = orn.find("tremolo")
                            if tm is not None and tm.get("type", "single") == "single":
                                try:
                                    trem = int(tm.text or 0)
                                except ValueError:
                                    trem = 0
                    notes.append({"onset": onset, "dur": dur, "midi": midi, "voice": _text(el, "voice", "1"),
                                  "staff": _int(el, "staff", 1), "grace": grace, "tie_start": tie_start,
                                  "tie_stop": tie_stop, "slur_start": slur_start, "slur_stop": slur_stop,
                                  "artic": tuple(artic), "trem": trem, "trill": trill})
                elif tag == "backup":
                    cur -= Fraction(_int(el, "duration"), div)
                    if cur < 0:
                        cur = Fraction(0)
                elif tag == "forward":
                    cur += Fraction(_int(el, "duration"), div)
                    extent = max(extent, cur)
                elif tag == "direction":
                    off = el.find("offset")
                    t = cur + (Fraction(int(float(off.text)), div) if off is not None and off.text else 0)
                    if t < 0:
                        t = Fraction(0)
                    for dt in el.findall("direction-type"):
                        for c in dt:
                            if c.tag == "dynamics":
                                for d in c:
                                    mark = d.tag if d.tag != "other-dynamics" else (d.text or "").strip()
                                    if mark:
                                        dirs.append((t, "dyn", mark))
                            elif c.tag == "wedge":
                                dirs.append((t, "wedge", (c.get("type"), c.get("number", "1"))))
                            elif c.tag == "words" and c.text and c.text.strip():
                                dirs.append((t, "words", c.text.strip()))
                            elif c.tag == "rehearsal" and c.text:
                                dirs.append((t, "rehearsal", c.text.strip()))
                            elif c.tag == "metronome":
                                pm = _text(c, "per-minute")
                                bu = _text(c, "beat-unit")
                                dots = len(c.findall("beat-unit-dot"))
                                m = re.search(r"[\d.]+", pm)
                                if m:
                                    unit = {"whole": 4, "half": 2, "quarter": 1, "eighth": 0.5,
                                            "16th": 0.25}.get(bu, 1)
                                    unit *= {0: 1, 1: 1.5, 2: 1.75}.get(dots, 1)
                                    dirs.append((t, "tempo", float(m.group()) * unit))
                    snd = el.find("sound")
                    if snd is not None and snd.get("tempo"):
                        try:
                            dirs.append((t, "tempo_sound", float(snd.get("tempo"))))
                        except ValueError:
                            pass
                elif tag == "barline":
                    bs = _text(el, "bar-style")
                    if bs in ("light-light", "light-heavy") and el.get("location", "right") == "right":
                        meta["double_bar"] = True
            per_measure.append({"notes": notes, "dirs": dirs, "extent": extent})
        raw[part.index] = per_measure
        n_meas = max(n_meas, len(per_measure))

    # measure timeline: the longest extent any part reaches
    measures = []
    start = Fraction(0)
    ts = None
    for mi in range(n_meas):
        length = max((raw[p][mi]["extent"] for p in raw if mi < len(raw[p])), default=Fraction(0))
        meta = meas_meta.get(mi, {})
        if meta.get("time_sig"):
            ts = meta["time_sig"]
        if length == 0 and ts:
            length = Fraction(4 * ts[0], ts[1])
        measures.append(Measure(mi, meta.get("number", str(mi + 1)), start, length, ts, meta.get("key"),
                                meta.get("double_bar", False)))
        start += length

    tempos, rehearsals, tempo_words = [], [], []
    # pass 2: absolute times, ties, dynamics in force, pizz state
    for part in parts:
        per_measure = raw.get(part.index, [])
        open_ties = {}
        open_wedges = {}
        pizz = False
        slur_depth = 0
        dyn = None
        pending_accent = {}
        for mi, m in enumerate(per_measure):
            base = measures[mi].start
            events = [(t, 0, kind, val) for (t, kind, val) in m["dirs"]]
            events += [(n["onset"], 1, "note", n) for n in m["notes"]]
            events.sort(key=lambda e: (e[0], e[1]))
            for t, _, kind, val in events:
                at = base + t
                if kind == "dyn":
                    part.dynamics.append((at, val))
                    if val in ACCENT_ONLY:
                        pending_accent[at] = val
                    elif val in DYN_LEVEL:
                        dyn = val
                elif kind == "wedge":
                    wtype, num = val
                    if wtype in ("crescendo", "diminuendo"):
                        open_wedges[num] = (at, wtype)
                    elif wtype == "stop" and num in open_wedges:
                        s, wt = open_wedges.pop(num)
                        part.wedges.append((s, at, wt))
                elif kind == "words":
                    part.words.append((at, val))
                    if _PIZZ.search(val):
                        pizz = True
                    elif _ARCO.search(val):
                        pizz = False
                elif kind == "rehearsal":
                    rehearsals.append((at, val))
                elif kind == "tempo":
                    tempos.append((at, val, "metronome"))
                elif kind == "tempo_sound":
                    tempos.append((at, val, "sound"))
                elif kind == "transpose":
                    part.transposes.append((at, val))
                elif kind == "note":
                    n = val
                    key = (n["midi"], n["staff"])
                    if n["tie_stop"] and key in open_ties and not n["grace"]:
                        prev = open_ties[key]
                        prev.dur = at + n["dur"] - prev.onset
                        if not n["tie_start"]:
                            del open_ties[key]
                        continue
                    if n["slur_start"]:
                        slur_depth += 1
                    note = Note(part.index, at, n["dur"], n["midi"], mi, n["voice"], n["staff"], n["grace"],
                                n["slur_start"], n["slur_stop"], slur_depth > 0, n["artic"], n["trem"],
                                n["trill"], pizz, dyn, pending_accent.get(at))
                    if n["slur_stop"] and slur_depth > 0:
                        slur_depth -= 1
                    part.notes.append(note)
                    if n["tie_start"] and not n["grace"]:
                        open_ties[key] = note

    # one tempo list, metronome marks win over <sound> at the same time
    seen = {}
    for t, bpm, src in sorted(tempos, key=lambda x: (x[0], x[2] != "metronome")):
        seen.setdefault(t, bpm)
    tempo_list = sorted(seen.items())
    rehearsals = sorted(set(rehearsals))
    if parts:
        tw = re.compile(r"allegro|andante|adagio|presto|largo|lento|vivace|moderato|allegretto|grave|tempo|"
                        r"maestoso|scherzo|men(o|uetto)|pi[uù] |poco |sostenuto|langsam|schnell|bewegt|"
                        r"lebhaft|ruhig|feierlich|rit|accel|string", re.I)
        for t, w in parts[0].words:
            if tw.search(w):
                tempo_words.append((t, w))
    return Score(path, title, composer, parts, measures, tempo_list, rehearsals, tempo_words)


# ---------------------------------------------------------------------------------------------------------
# Instrument identification

FAMILY = {
    "picc": "ww", "fl": "ww", "ob": "ww", "eh": "ww", "cl": "ww", "bcl": "ww", "bn": "ww", "cbn": "ww",
    "hn": "br", "tpt": "br", "tbn": "br", "tba": "br",
    "timp": "perc", "perc": "perc", "harp": "harp", "kbd": "kbd",
    "vn1": "str", "vn2": "str", "vn": "str", "va": "str", "vc": "str", "cb": "str",
    "sop": "voc", "alt": "voc", "ten": "voc", "bass": "voc", "voc": "voc",
}
SCORE_ORDER = ["picc", "fl", "ob", "eh", "cl", "bcl", "bn", "cbn", "hn", "tpt", "tbn", "tba", "timp", "perc",
               "harp", "kbd", "sop", "alt", "ten", "bass", "voc", "vn1", "vn2", "vn", "va", "vc", "cb"]

_SOUND = [
    ("wind.flutes.flute.piccolo", "picc"), ("wind.flutes.piccolo", "picc"), ("wind.flutes", "fl"),
    ("wind.reed.english-horn", "eh"), ("wind.reed.oboe", "ob"),
    ("wind.reed.clarinet.bass", "bcl"), ("wind.reed.clarinet", "cl"),
    ("wind.reed.contrabassoon", "cbn"), ("wind.reed.bassoon", "bn"),
    ("brass.french-horn", "hn"), ("brass.natural-horn", "hn"), ("brass.trumpet", "tpt"),
    ("brass.cornet", "tpt"), ("brass.trombone", "tbn"), ("brass.tuba", "tba"),
    ("drum.timpani", "timp"), ("pluck.harp", "harp"),
    ("strings.violin", "vn"), ("strings.viola", "va"), ("strings.cello", "vc"), ("strings.contrabass", "cb"),
    ("voice.soprano", "sop"), ("voice.alto", "alt"), ("voice.tenor", "ten"), ("voice.bass", "bass"),
    ("voice.baritone", "bass"), ("voice.mezzo", "alt"), ("voice", "voc"),
    ("keyboard", "kbd"), ("drum", "perc"), ("metal", "perc"), ("pitched-percussion", "perc"),
]
_NAME = [
    # order matters: specific names before the generic ones they contain
    (r"triang|cymbal|piatti|becken|gran cassa|bass drum|snare|tambur|\bdrum|glock|campan|tam-?tam|trommel",
     "perc"),
    (r"harpsichord|cembalo|clavecin|clavicemb|organ|orgel|orgue|piano|continuo|klavier|klavir|celesta", "kbd"),
    (r"piccol|ottavino|kleine fl", "picc"),
    (r"fl[aoöu]|flute|flaut|travers", "fl"),
    (r"english horn|engl|corno ingl|cor anglais", "eh"),
    (r"ob[oe]|hautb|hobo", "ob"),
    (r"bass ?clar|bassklar|clarinetto basso|clarone", "bcl"),
    (r"clar|klar", "cl"),
    (r"contraf|kontraf|contrab(as)?soon|double bassoon|contrebasson", "cbn"),
    (r"fag|bassoon|basson", "bn"),
    (r"trombon|posaun|\btbn|\btrb", "tbn"),
    (r"corn[oi]\b|horn|\bcors?\b|hörner|\bhn\b", "hn"),
    (r"tromb[ae]\b|trump|trompet|clarin[oi]\b|cornet|\btpt", "tpt"),
    (r"tuba", "tba"),
    (r"timp|pauk|kettle|timbal", "timp"),
    (r"arpa|harp|harf", "harp"),
    (r"violoncell|cello|\bvc\b|\bvlc|\bvcl|violonc", "vc"),
    (r"contrab|kontrab|double ?bass|contreb|\bcb\b|\bkb\b|\bd\.?b\b|bassi\b|violone", "cb"),
    (r"viola|bratsch|bratsj|\bviole\b|\bvla?\b|\bva\b|altviol", "va"),
    (r"violin|viol\.|geige|\bvln?\b|\bvn\b|violons?\b|fiolin|skrzypce", "vn"),
    (r"sopran", "sop"), (r"\balt[oi]?\b|contralt|mezzo", "alt"), (r"tenor", "ten"),
    (r"\bbass\b|\bbasso\b|bariton", "bass"),
]


# General MIDI programs (1-based), the last resort for parts with no usable name or sound id
_GM = {41: "vn", 42: "va", 43: "vc", 44: "cb", 47: "harp", 48: "timp", 57: "tpt", 58: "tbn", 59: "tba", 60: "tpt",
       61: "hn", 69: "ob", 70: "eh", 71: "bn", 72: "cl", 73: "picc", 74: "fl",
       1: "kbd", 2: "kbd", 3: "kbd", 7: "kbd", 9: "kbd", 20: "kbd", 21: "kbd"}


def _fold(s: str) -> str:
    """Lower case without accents, so 'Flûte' and 'Hörner' match the plain patterns."""
    return "".join(ch for ch in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(ch))


def instrument_codes(score: Score) -> list[str]:
    """One canonical code per part ('vn1', 'fl', 'hn'...) or '?'."""
    codes = []
    for p in score.parts:
        code = None
        name = _fold(f"{p.name} {p.abbrev}")
        for rx, c in _NAME:
            if re.search(rx, name):
                code = c
                break
        if code is None:
            for prefix, c in _SOUND:
                if p.sound.startswith(prefix):
                    code = c
                    break
        if code is None:
            code = _GM.get(p.midi_program)
        codes.append(code or "?")
    # French scores call the violas 'Altos': a lone alto among strings, with no other voices, is a viola
    if "alt" in codes and "vn" in codes and "va" not in codes and not {"sop", "ten"} & set(codes):
        codes = ["va" if c == "alt" else c for c in codes]
    # split violins into vn1 / vn2 by name, else by score order
    vns = [i for i, c in enumerate(codes) if c == "vn"]
    for k, i in enumerate(vns):
        name = _fold(f"{score.parts[i].name} {score.parts[i].abbrev}")
        if re.search(r"\b(ii|2|second|zweite|secondo)\b|2\.|ii\.", name):
            codes[i] = "vn2"
        elif re.search(r"\b(i|1|first|erste|primo)\b|1\.|i\.", name):
            codes[i] = "vn1"
        elif len(vns) >= 2:
            codes[i] = "vn1" if k == 0 else "vn2"
        else:
            codes[i] = "vn1"
    return codes


NOTE_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


def pname(midi: int) -> str:
    return f"{NOTE_NAMES[midi % 12]}{midi // 12 - 1}"
