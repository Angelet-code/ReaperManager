"""Pick the useful part of PDMX (254k user-uploaded MusicXML files) for the score library.

PDMX is mostly lead sheets, piano pieces and arrangements. This keeps ensemble scores of concert-repertoire
composers, checks each one after parsing it (real orchestral forces, dynamics present, enough music) and drops
repeated uploads of the same movement, including movements the OpenScore corpus already has.

  python -I scripts/score-library/pdmx_select.py candidates   # count what the index offers
  python -I scripts/score-library/pdmx_select.py extract      # pull those files out of mxl.tar.gz
  python -I scripts/score-library/pdmx_select.py screen       # parse, check, de-duplicate -> selected.json

Reads reference-scores/raw/pdmx/{PDMX.csv,mxl.tar.gz}; writes mxl/ (the extracted candidates), selected.json
(what build_catalog.py indexes as corpus 'pdmx') and rejected.json (why each of the others was left out).
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
import tarfile
import unicodedata
import zipfile
from collections import Counter
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PDMX = os.path.join(ROOT, "reference-scores", "raw", "pdmx")
ORCH = os.path.join(ROOT, "reference-scores", "raw", "openscore-orchestra", "repo", "data")

# surname pattern -> (canonical name, era)
COMPOSERS = [
    (r"j\.? ?s\.? ?bach|johann sebastian|\bbach\b", "Bach", "baroque"),
    (r"h[aä]e?ndel", "Handel", "baroque"), (r"vivaldi", "Vivaldi", "baroque"),
    (r"telemann", "Telemann", "baroque"), (r"corelli", "Corelli", "baroque"),
    (r"purcell", "Purcell", "baroque"), (r"rameau", "Rameau", "baroque"),
    (r"pachelbel", "Pachelbel", "baroque"), (r"albinoni", "Albinoni", "baroque"),
    (r"\blully\b", "Lully", "baroque"), (r"charpentier", "Charpentier", "baroque"),
    (r"haydn", "Haydn", "classical"), (r"mozart", "Mozart", "classical"),
    (r"beethoven", "Beethoven", "classical"), (r"schubert", "Schubert", "classical"),
    (r"\bgluck\b", "Gluck", "classical"), (r"boccherini", "Boccherini", "classical"),
    (r"salieri", "Salieri", "classical"), (r"cherubini", "Cherubini", "classical"),
    (r"\bweber\b", "Weber", "classical"), (r"rossini", "Rossini", "classical"),
    (r"paganini", "Paganini", "classical"), (r"hummel", "Hummel", "classical"),
    (r"mendelssohn", "Mendelssohn", "romantic"), (r"schumann", "Schumann", "romantic"),
    (r"berlioz", "Berlioz", "romantic"), (r"\bliszt\b", "Liszt", "romantic"),
    (r"wagner", "Wagner", "romantic"), (r"\bverdi\b", "Verdi", "romantic"),
    (r"brahms", "Brahms", "romantic"), (r"bruckner", "Bruckner", "romantic"),
    (r"\bbizet\b", "Bizet", "romantic"), (r"saint[- ]?sa[eë]ns", "Saint-Saens", "romantic"),
    (r"c[eé]sar franck|\bfranck\b", "Franck", "romantic"),
    (r"t?s?chaikovs?k|tchaikows|tschaikows|chaykovsk", "Tchaikovsky", "romantic"),
    (r"dvo[rř][aá]k", "Dvorak", "romantic"), (r"smetana", "Smetana", "romantic"),
    (r"\bgrieg\b", "Grieg", "romantic"), (r"rimsk", "Rimsky-Korsakov", "romantic"),
    (r"m[ou]+ss?orgsk", "Mussorgsky", "romantic"), (r"borodin", "Borodin", "romantic"),
    (r"glinka", "Glinka", "romantic"), (r"offenbach", "Offenbach", "romantic"),
    (r"gounod", "Gounod", "romantic"), (r"delibes", "Delibes", "romantic"),
    (r"massenet", "Massenet", "romantic"), (r"\blalo\b", "Lalo", "romantic"),
    (r"chabrier", "Chabrier", "romantic"), (r"supp[eé]", "Suppe", "romantic"),
    (r"richard strauss|r\. ?strauss", "R. Strauss", "late"),
    (r"strauss", "J. Strauss", "romantic"), (r"\bbruch\b", "Bruch", "romantic"),
    (r"chopin", "Chopin", "romantic"), (r"sarasate", "Sarasate", "romantic"),
    (r"glazunov|glazounov", "Glazunov", "romantic"), (r"balakirev", "Balakirev", "romantic"),
    (r"faur[eé]", "Faure", "romantic"), (r"\belgar\b", "Elgar", "late"),
    (r"mahler", "Mahler", "late"), (r"debussy", "Debussy", "late"), (r"\bravel\b", "Ravel", "late"),
    (r"sibelius", "Sibelius", "late"), (r"puccini", "Puccini", "late"), (r"\bdukas\b", "Dukas", "late"),
    (r"\bsatie\b", "Satie", "late"), (r"respighi", "Respighi", "late"),
    (r"rachmaninof|rachmaninov|rakhmaninov", "Rachmaninoff", "late"), (r"s[ck]riabin", "Scriabin", "late"),
    (r"\bholst\b", "Holst", "late"), (r"stravinsk", "Stravinsky", "late"),
    (r"prokofiev|prokofieff", "Prokofiev", "late"), (r"s[hc]+ostakovi", "Shostakovich", "late"),
    (r"bart[oó]k", "Bartok", "late"), (r"jan[aá][cč]ek", "Janacek", "late"),
    (r"\bnielsen\b", "Nielsen", "late"), (r"de falla|\bfalla\b", "Falla", "late"),
    (r"alb[eé]niz", "Albeniz", "late"), (r"granados", "Granados", "late"), (r"turina", "Turina", "late"),
    (r"vaughan", "Vaughan Williams", "late"), (r"humperdinck", "Humperdinck", "late"),
    (r"khachaturian|khatchaturian", "Khachaturian", "late"), (r"kod[aá]ly", "Kodaly", "late"),
    (r"mascagni", "Mascagni", "late"), (r"leoncavallo", "Leoncavallo", "late"),
    (r"gershwin", "Gershwin", "late"), (r"copland", "Copland", "late"), (r"\bbarber\b", "Barber", "late"),
    (r"\borff\b", "Orff", "late"), (r"enescu|enesco", "Enescu", "late"),
]
COMPOSERS = [(re.compile(p), n, e) for p, n, e in COMPOSERS]
# words that mark an upload as something other than the composer's own score
NOT_ORIGINAL = re.compile(
    r"\barr\b|arr\.|arrang|arreglo|adapt|\beasy\b|simplif|\bband\b|blasorchester|wind ensemble|harmonie|\bsax|"
    r"recorder|blockfl|choir of|flute choir|clarinet choir|guitar|ukulele|accordion|medley|remix|\bcover\b|"
    r"mashup|parody|\bjazz|8[- ]?bit|theme and variations on|fantasy on|reduction|piano (solo|duet|4 hands)|"
    r"for (2|two|4|four|8|eight) (pianos|hands)|marimba|handbell|steel|kazoo|otamatone|meme|version for")
STRINGS = {"vn1", "vn2", "va", "vc", "cb"}
WINDS = {"picc", "fl", "ob", "eh", "cl", "bcl", "bn", "cbn", "hn", "tpt", "tbn", "tba"}


def fold(s: str) -> str:
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


def composer_of(row):
    name = fold(row["composer_name"])
    if name and name != "na":
        for rx, canon, era in COMPOSERS:
            if rx.search(name):
                return canon, era
        if "classical" not in row["genres"]:
            return None
    # the composer field is empty or names the transcriber: look for the surname in the title
    title = fold(row["title"] + " " + row["subtitle"])
    for rx, canon, era in COMPOSERS:
        if len(canon) >= 5 and rx.search(title):
            return canon, era
    return None


def candidates():
    csv.field_size_limit(10 ** 9)
    out = []
    with open(os.path.join(PDMX, "PDMX.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["subset:no_license_conflict"] != "True" or r["subset:all_valid"] != "True":
                continue
            if int(r["n_tracks"] or 0) < 5 or int(float(r["song_length.bars"] or 0)) < 16:
                continue
            c = composer_of(r)
            if not c:
                continue
            text = fold(" ".join((r["title"], r["subtitle"], r["composer_name"], r["tags"])))
            if NOT_ORIGINAL.search(text):
                continue
            out.append({"mxl": r["mxl"].lstrip("./"), "title": r["title"], "subtitle": r["subtitle"],
                        "composer_field": r["composer_name"], "composer": c[0], "era": c[1],
                        "n_tracks": int(r["n_tracks"]), "bars": int(float(r["song_length.bars"])),
                        "n_notes": int(float(r["n_notes"] or 0)), "rating": float(r["rating"] or 0),
                        "n_ratings": int(r["n_ratings"] or 0), "views": int(r["n_views"] or 0),
                        "license": r["license"]})
    return out


def extract(cands):
    want = {c["mxl"] for c in cands if not os.path.exists(os.path.join(PDMX, c["mxl"]))}
    print(f"{len(cands)} candidates, {len(want)} still to extract", flush=True)
    if not want:
        return
    done = 0
    with tarfile.open(os.path.join(PDMX, "mxl.tar.gz"), "r|gz") as tar:
        for m in tar:
            name = m.name.lstrip("./")
            if not m.isfile() or name not in want or m.size > 60_000_000:
                continue
            if not re.fullmatch(r"mxl/[0-9a-zA-Z]+/[0-9a-zA-Z]+/[0-9A-Za-z]+\.mxl", name):
                continue
            dst = os.path.join(PDMX, *name.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            src = tar.extractfile(m)
            with open(dst, "wb") as f:
                f.write(src.read())
            done += 1
            want.discard(name)
            if done % 500 == 0:
                print(f"  {done} extracted", flush=True)
            if not want:
                break
    print(f"extracted {done}; {len(want)} not found in the archive")


def top_line(score, n=40):
    """First notes of the highest sounding line, as intervals: the same movement gives the same string whoever
    engraved it and in whatever key."""
    best = {}
    for p in score.parts:
        for x in p.notes:
            if x.midi is None or x.grace:
                continue
            if x.onset not in best or x.midi > best[x.onset]:
                best[x.onset] = x.midi
    seq = []
    for on in sorted(best):
        if not seq or best[on] != seq[-1]:
            seq.append(best[on])
        if len(seq) > n:
            break
    return ",".join(str(b - a) for a, b in zip(seq, seq[1:]))


def screen_one(c):
    import mxl
    path = c["path"]
    try:
        with zipfile.ZipFile(path) as z:
            if sum(i.file_size for i in z.infolist()) > 150_000_000:
                return dict(c, reject="archive too large")
        s = mxl.parse(path)
    except Exception as e:   # unreadable upload
        return dict(c, reject=f"parse: {type(e).__name__}")
    codes = mxl.instrument_codes(s)
    parts = [p for p in s.parts if any(n.midi is not None for n in p.notes)]
    if len(parts) < 5:
        return dict(c, reject="fewer than 5 sounding parts")
    cs = [codes[p.index] for p in parts]
    known = [x for x in cs if x in mxl.FAMILY]
    notes = sum(1 for p in parts for n in p.notes if n.midi is not None and not n.grace)
    with_dyn = sum(1 for p in parts for n in p.notes if n.midi is not None and not n.grace and n.dyn)
    marks = sum(len(p.dynamics) for p in parts)
    levels = {m for p in parts for _, m in p.dynamics if m in mxl.DYN_LEVEL}
    kbd_notes = sum(1 for p in parts for n in p.notes if n.midi is not None and codes[p.index] == "kbd")
    info = dict(c, parts=len(parts), codes=sorted(set(known)), unknown=[p.name for p in parts
                                                                        if codes[p.index] not in mxl.FAMILY][:6],
                bars_parsed=len(s.measures), notes=notes, dyn_share=round(with_dyn / max(1, notes), 3),
                dyn_marks=marks, dyn_levels=len(levels), fingerprint=top_line(s))
    kinds = set(known)
    if len(known) < 0.85 * len(cs):
        return dict(info, reject="instruments not recognised")
    if not (len(kinds & STRINGS) >= 3 and (len(kinds & STRINGS) >= 4 or len(kinds & WINDS) >= 2)):
        return dict(info, reject="not an orchestral or string-orchestra score")
    if kbd_notes > 0.35 * notes:
        return dict(info, reject="keyboard carries the music")
    if len(s.measures) < 16 or notes < 400:
        return dict(info, reject="too short")
    if info["dyn_share"] < 0.6 or marks < len(parts) or len(levels) < 2:
        return dict(info, reject="dynamics missing")
    return info


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", fold(s)).strip("-")


def screen(cands, jobs):
    import mxl
    todo = []
    for c in cands:
        p = os.path.join(PDMX, *c["mxl"].split("/"))
        if os.path.exists(p):
            todo.append(dict(c, path=p))
    print(f"screening {len(todo)} files", flush=True)
    # top lines of the OpenScore orchestral corpus, to drop movements we already have in a better edition
    have = set()
    for d, _, fs in os.walk(ORCH):
        for f in fs:
            if f.endswith(".mxl") and not f.endswith("_melody.mxl"):
                try:
                    have.add(top_line(mxl.parse(os.path.join(d, f)))[:60])
                except Exception:
                    pass
    out = []
    with Pool(jobs) as pool:
        for n, r in enumerate(pool.imap_unordered(screen_one, todo, chunksize=4), 1):
            out.append(r)
            if n % 250 == 0:
                print(f"  {n}/{len(todo)}", flush=True)
    good = [r for r in out if "reject" not in r]
    bad = [r for r in out if "reject" in r]
    # one upload per movement: best rated, then the fuller score
    good.sort(key=lambda r: (-(r["rating"] * min(r["n_ratings"], 20)), -r["parts"], -r["notes"], r["mxl"]))
    seen, keep = set(), []
    for r in good:
        key = (r["composer"], r["fingerprint"][:60])
        if r["fingerprint"][:60] in have:
            bad.append(dict(r, reject="already in OpenScore"))
            continue
        if key in seen:
            bad.append(dict(r, reject="duplicate upload"))
            continue
        seen.add(key)
        keep.append(r)
    ids = Counter()
    sel = []
    for r in sorted(keep, key=lambda r: (r["composer"], r["title"])):
        base = f"pdmx-{slug(r['composer'])}-{slug(r['title'])[:44]}".strip("-")
        ids[base] += 1
        sel.append({"id": base if ids[base] == 1 else f"{base}-{ids[base]}", "path": r["mxl"],
                    "composer": r["composer"], "era": r["era"], "work": r["title"],
                    "movement": r["subtitle"] if r["subtitle"] not in ("", "NA") else "all",
                    "rating": r["rating"], "n_ratings": r["n_ratings"], "parts": r["parts"],
                    "dyn_share": r["dyn_share"], "license": r["license"],
                    "note": "user upload (PDMX): engraving accuracy not verified"})
    json.dump(sel, open(os.path.join(PDMX, "selected.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump([{k: r.get(k) for k in ("mxl", "title", "composer", "reject", "parts", "codes", "unknown",
                                      "dyn_share", "notes")} for r in bad],
              open(os.path.join(PDMX, "rejected.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"kept {len(sel)}; rejected {len(bad)}")
    for reason, k in Counter(r["reject"] for r in bad).most_common():
        print(f"  {k:5} {reason}")
    print("by era:", dict(Counter(r["era"] for r in sel)))
    print("by composer:", ", ".join(f"{c} {k}" for c, k in Counter(r["composer"] for r in sel).most_common()))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1] if len(sys.argv) > 1 else "candidates"
    cands = candidates()
    if cmd == "candidates":
        print(f"{len(cands)} candidates")
        print("by era:", dict(Counter(c["era"] for c in cands)))
        print("by composer:", ", ".join(f"{c} {k}" for c, k in Counter(c["composer"] for c in cands).most_common()))
        print("tracks:", sorted(Counter(min(c["n_tracks"], 30) for c in cands).items()))
    elif cmd == "extract":
        extract(cands)
    elif cmd == "screen":
        screen(cands, max(1, (os.cpu_count() or 4) - 2))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
