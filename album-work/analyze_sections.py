import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parent
manifest = json.loads((ROOT / "render-jobs" / "manifest.json").read_text(encoding="utf-8"))
harmony = json.loads((ROOT / "01-armonia.json").read_text(encoding="utf-8"))
midi = json.loads((ROOT / "out" / "midi.json").read_text(encoding="utf-8"))

movements = harmony["movements"]
bar_qn = []
bar_seconds = []
bar_movement = []
for movement in movements:
    meter = movement["meter"]
    qn = 3 if meter in ("3/4", "6/8") else 4
    bpm = movement["tempo"].get("equivalentQuarterBpm", movement["tempo"]["bpm"])
    for _ in range(movement["localBars"]):
        bar_qn.append(qn)
        bar_seconds.append(qn * 60.0 / bpm)
        bar_movement.append(movement["number"])
start_qn = np.concatenate(([0.0], np.cumsum(bar_qn)))


def db(value):
    return 20 * np.log10(max(float(value), 1e-12))


def scale_audio(x):
    if np.issubdtype(x.dtype, np.integer):
        return x.astype(np.float64) / float(2 ** (x.dtype.itemsize * 8 - 1))
    return x.astype(np.float64)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0


def active_tracks(start, end):
    count = 0
    names = []
    for track, items in midi.items():
        found = False
        for item in items:
            item_start = start_qn[item["bar"] - 1]
            for note in item["notes"]:
                pitch = note["pitch"]
                if pitch < 24 or (track == "GTR L" and pitch <= 36) or (track in ("CYM 1", "TIMP") and pitch < 40):
                    continue
                ns = item_start + note["beat"]
                ne = ns + note["len"]
                if ns < end - 1e-5 and ne > start + 1e-5:
                    found = True
                    break
            if found:
                break
        if found:
            count += 1
            names.append(track)
    return count, names


results = []
for job in (x for x in manifest if x["kind"] == "section"):
    section = next(x for x in harmony["sections"] if x["id"] == job["id"])
    path = ROOT / "renders" / "secciones" / f"{job['name']}.wav"
    if not path.exists():
        raise FileNotFoundError(path)
    sr, raw = wavfile.read(path)
    x = scale_audio(raw)
    mono = x.mean(axis=1) if x.ndim > 1 else x
    from_bar, to_bar = job["from"], job["to"]
    expected = sum(bar_seconds[from_bar - 1:to_bar - 1])
    active = mono[:round(expected * sr)]
    active_stereo = x[:round(expected * sr)]
    tail = mono[round(expected * sr):]
    qn0 = start_qn[from_bar - 1]
    qn1 = start_qn[to_bar - 1]
    half = []
    for idx, bar in enumerate(range(from_bar, to_bar)):
        for half_idx in range(2):
            qs = start_qn[bar - 1] + half_idx * bar_qn[bar - 1] / 2
            qe = qs + bar_qn[bar - 1] / 2
            a = (sum(bar_seconds[from_bar - 1:bar - 1]) + half_idx * bar_seconds[bar - 1] / 2)
            b = a + bar_seconds[bar - 1] / 2
            seg = mono[round(a * sr):round(b * sr)]
            count, names = active_tracks(qs, qe)
            half.append({
                "bar": bar,
                "half": half_idx + 1,
                "rmsDb": db(rms(seg)),
                "peakDb": db(np.max(np.abs(seg)) if len(seg) else 0),
                "activeTracks": count,
                "activeTrackNames": names,
            })
    bands = {}
    for name, lo, hi in [("sub80", None, 80), ("low80_250", 80, 250), ("mid250_2000", 250, 2000), ("high2000", 2000, None)]:
        if lo is None:
            sos = butter(4, hi, "lowpass", fs=sr, output="sos")
        elif hi is None:
            sos = butter(4, lo, "highpass", fs=sr, output="sos")
        else:
            sos = butter(4, [lo, hi], "bandpass", fs=sr, output="sos")
        bands[name] = db(rms(sosfilt(sos, active)))
    corr = None
    side_mid_db = None
    if active_stereo.ndim > 1 and active_stereo.shape[1] >= 2 and len(active_stereo):
        left, right = active_stereo[:, 0], active_stereo[:, 1]
        corr = float(np.corrcoef(left, right)[0, 1]) if np.std(left) and np.std(right) else 1.0
        side_mid_db = db(rms((left - right) / 2) / max(rms((left + right) / 2), 1e-12))
    results.append({
        "id": job["id"],
        "movement": section["movement"],
        "name": section["name"],
        "file": str(path),
        "sampleRate": sr,
        "channels": 1 if x.ndim == 1 else x.shape[1],
        "durationSeconds": len(mono) / sr,
        "writtenDurationSeconds": expected,
        "tailSeconds": len(tail) / sr,
        "rmsDb": db(rms(active)),
        "peakDb": db(np.max(np.abs(active)) if len(active) else 0),
        "tailRmsDb": db(rms(tail)),
        "stereoCorrelation": corr,
        "sideMidDb": side_mid_db,
        "bandsDb": bands,
        "halfBars": half,
        "potentialDropouts": [h for h in half if h["activeTracks"] >= 2 and h["rmsDb"] < -65],
        "clippedSamples": int(np.count_nonzero(np.abs(x) >= 0.999)),
    })

for i, row in enumerate(results):
    row["rmsStepFromPreviousDb"] = None if i == 0 else row["rmsDb"] - results[i - 1]["rmsDb"]

summary = {
    "measurementOnly": True,
    "sections": len(results),
    "clippingSections": [r["id"] for r in results if r["clippedSamples"]],
    "potentialDropouts": [{"id": r["id"], "events": r["potentialDropouts"]} for r in results if r["potentialDropouts"]],
    "largestRmsSteps": sorted([
        {"id": r["id"], "stepDb": r["rmsStepFromPreviousDb"]}
        for r in results if r["rmsStepFromPreviousDb"] is not None
    ], key=lambda x: abs(x["stepDb"]), reverse=True)[:12],
    "peakRangeDb": [min(r["peakDb"] for r in results), max(r["peakDb"] for r in results)],
    "rmsRangeDb": [min(r["rmsDb"] for r in results), max(r["rmsDb"] for r in results)],
    "negativeCorrelations": [{"id": r["id"], "correlation": r["stereoCorrelation"]} for r in results if r["stereoCorrelation"] is not None and r["stereoCorrelation"] < 0],
}
out = ROOT / "qa"
out.mkdir(exist_ok=True)
(out / "section-metrics.json").write_text(json.dumps({"summary": summary, "sections": results}, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
print("\nSECTION LEVELS")
for r in results:
    print(f"{r['id']:22s} RMS {r['rmsDb']:6.1f} dB  peak {r['peakDb']:6.1f} dB  step {r['rmsStepFromPreviousDb'] if r['rmsStepFromPreviousDb'] is not None else 0:6.1f} dB")
