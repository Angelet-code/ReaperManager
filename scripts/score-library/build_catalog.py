"""Build the score catalogue: one feature file per score, one row per movement, one row per passage.

  python -I scripts/score-library/build_catalog.py            # every corpus under reference-scores/raw
  python -I scripts/score-library/build_catalog.py --only orchestra
  python -I scripts/score-library/build_catalog.py --jobs 6

Output (reference-scores/catalog/, git-ignored, rebuilt from the raw corpora):
  features/<id>.json   everything analyze.py measures for that score
  movements.jsonl      one line per score: id, corpus, composer, work, forces, size
  passages.jsonl       one line per passage: where, who plays, dynamic, main line, doublers, bass, tags
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import time
import unicodedata
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.path.join(ROOT, "reference-scores", "raw")
CAT = os.path.join(ROOT, "reference-scores", "catalog")


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def composer_from_dir(d: str) -> str:
    parts = d.replace("_", " ").split(",")
    return (parts[1].strip() + " " + parts[0].strip()).strip() if len(parts) > 1 else parts[0].strip()


def jobs_orchestra():
    base = os.path.join(RAW, "openscore-orchestra", "repo", "data")
    out = []
    for f in sorted(glob.glob(os.path.join(base, "*", "*", "*", "*.mxl"))):
        if f.endswith("_melody.mxl"):
            continue
        rel = os.path.relpath(f, base).replace("\\", "/").split("/")
        comp, work, mov = rel[0], rel[1], rel[2]
        out.append({"id": "orch-" + slug(os.path.basename(f)[:-4]), "corpus": "openscore-orchestra",
                    "path": f, "annotation_base": f[:-4], "composer": composer_from_dir(comp),
                    "work": work.replace("_", " "), "movement": mov})
    return out


def jobs_quartets():
    base = os.path.join(RAW, "openscore-string-quartets", "repo", "scores")
    out = []
    for f in sorted(glob.glob(os.path.join(base, "*", "*", "*.mxl"))):
        rel = os.path.relpath(f, base).replace("\\", "/").split("/")
        comp, work = rel[0], rel[1]
        out.append({"id": "sq-" + slug(comp.split(",")[0]) + "-" + slug(work)[:48], "corpus": "openscore-string-quartets",
                    "path": f, "annotation_base": None, "composer": composer_from_dir(comp),
                    "work": work.replace("_", " "), "movement": "all"})
    return out


def jobs_extra():
    """Hand-picked scores listed in reference-scores/raw/extra/index.json (id, path, composer, work)."""
    idx = os.path.join(RAW, "extra", "index.json")
    if not os.path.exists(idx):
        return []
    out = []
    for e in json.load(open(idx, encoding="utf-8")):
        p = os.path.join(RAW, "extra", e["path"])
        if os.path.exists(p):
            out.append({"id": e["id"], "corpus": e.get("corpus", "extra"), "path": p, "annotation_base": None,
                        "composer": e.get("composer", ""), "work": e.get("work", ""),
                        "movement": e.get("movement", "all"), "note": e.get("note", "")})
    return out


def jobs_pdmx():
    """The screened part of PDMX: reference-scores/raw/pdmx/selected.json, written by pdmx_select.py."""
    idx = os.path.join(RAW, "pdmx", "selected.json")
    if not os.path.exists(idx):
        return []
    out = []
    for e in json.load(open(idx, encoding="utf-8")):
        p = os.path.join(RAW, "pdmx", *e["path"].split("/"))
        if os.path.exists(p):
            out.append({"id": e["id"], "corpus": "pdmx", "path": p, "annotation_base": None,
                        "composer": e["composer"], "work": e["work"], "movement": e.get("movement", "all"),
                        "era": e.get("era", ""), "note": e.get("note", "")})
    return out


def run(job):
    import analyze  # imported in the worker
    t = time.time()
    try:
        r = analyze.analyze(job["path"], job["annotation_base"])
    except Exception as e:  # keep going; the failure is reported in the summary
        return job, None, repr(e), time.time() - t
    return job, r, None, time.time() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["orchestra", "quartets", "extra", "pdmx"])
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 4) - 2))
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    jobs = []
    if args.only in (None, "orchestra"):
        jobs += jobs_orchestra()
    if args.only in (None, "quartets"):
        jobs += jobs_quartets()
    if args.only in (None, "extra"):
        jobs += jobs_extra()
    if args.only in (None, "pdmx"):
        jobs += jobs_pdmx()
    ids = set()
    for j in jobs:   # ids must be unique
        base, k = j["id"], 2
        while j["id"] in ids:
            j["id"] = f"{base}-{k}"
            k += 1
        ids.add(j["id"])
    if args.limit:
        jobs = jobs[:args.limit]
    os.makedirs(os.path.join(CAT, "features"), exist_ok=True)

    # keep rows of corpora we are not rebuilding
    keep_m, keep_p = [], []
    rebuilt = {j["corpus"] for j in jobs}
    for name, keep in (("movements.jsonl", keep_m), ("passages.jsonl", keep_p)):
        p = os.path.join(CAT, name)
        if os.path.exists(p):
            for line in open(p, encoding="utf-8"):
                r = json.loads(line)
                if r.get("corpus") not in rebuilt:
                    keep.append(r)

    movements, passages, failed = list(keep_m), list(keep_p), []
    t0 = time.time()
    with Pool(args.jobs) as pool:
        for n, (job, r, err, dt) in enumerate(pool.imap_unordered(run, jobs), 1):
            if err or r is None or r.get("empty"):
                failed.append((job["id"], err or "empty"))
                print(f"[{n}/{len(jobs)}] FAIL {job['id']}: {err}", flush=True)
                continue
            ps = r.pop("passages", [])
            r["id"] = job["id"]
            with open(os.path.join(CAT, "features", job["id"] + ".json"), "w", encoding="utf-8") as f:
                json.dump(r, f, ensure_ascii=False)
            forces = {}
            for p_ in r["parts"]:
                forces[p_["code"]] = forces.get(p_["code"], 0) + 1
            movements.append({
                "id": job["id"], "corpus": job["corpus"], "composer": job["composer"], "work": job["work"],
                "movement": job["movement"], "path": os.path.relpath(job["path"], ROOT).replace("\\", "/"),
                "bars": r["bars"], "quarters": r["quarters"], "notes": r["notes"], "time_sigs": r["time_sigs"],
                "key_fifths": r["key_fifths"], "forces": forces, "parts": len(r["parts"]),
                "tempo_words": [w for _, w in r["tempo_words"]][:8], "annotated": "melody" in r,
                "passages": len(ps), "note": job.get("note", ""),
            })
            if job.get("era"):
                movements[-1]["era"] = job["era"]
            for p_ in ps:
                if p_.get("silent"):
                    continue
                p_["id"] = f"{job['id']}#{p_.pop('i')}"
                p_["score"] = job["id"]
                p_["corpus"] = job["corpus"]
                p_["composer"] = job["composer"]
                passages.append(p_)
            if n % 20 == 0 or n == len(jobs):
                print(f"[{n}/{len(jobs)}] {time.time() - t0:.0f}s", flush=True)
    movements.sort(key=lambda r: r["id"])
    passages.sort(key=lambda r: (r["score"], r["bar0"]))
    with open(os.path.join(CAT, "movements.jsonl"), "w", encoding="utf-8") as f:
        for r in movements:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(CAT, "passages.jsonl"), "w", encoding="utf-8") as f:
        for r in passages:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"done: {len(movements)} scores, {len(passages)} passages, {len(failed)} failed, "
          f"{time.time() - t0:.0f}s")
    for i, e in failed:
        print("  failed:", i, e)


if __name__ == "__main__":
    main()
