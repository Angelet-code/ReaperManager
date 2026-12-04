import json
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
harmony = json.loads((ROOT / "01-armonia.json").read_text(encoding="utf-8"))
bar_seconds = []
for movement in harmony["movements"]:
    qn = 3 if movement["meter"] in ("3/4", "6/8") else 4
    bpm = movement["tempo"].get("equivalentQuarterBpm", movement["tempo"]["bpm"])
    bar_seconds.extend([qn * 60.0 / bpm] * movement["localBars"])
bar_start = np.concatenate(([0.0], np.cumsum(bar_seconds)))


def db(x):
    return 20 * np.log10(max(float(x), 1e-12))


def decode24(data, channels):
    if not data:
        return np.empty((0, channels), dtype=np.float64)
    a = np.frombuffer(data, dtype=np.uint8).reshape(-1, channels, 3).astype(np.int32)
    values = a[:, :, 0] | (a[:, :, 1] << 8) | (a[:, :, 2] << 16)
    values = (values ^ 0x800000) - 0x800000
    return values.astype(np.float64) / 8388608.0


def measure(path):
    with wave.open(str(path), "rb") as w:
        channels, sr, width = w.getnchannels(), w.getframerate(), w.getsampwidth()
        if width != 3:
            raise ValueError(f"Expected 24-bit PCM: {path}, width={width}")
        count = 0
        sum_sq = np.zeros(channels)
        sum_lr = np.zeros(channels)
        sum_prod = 0.0
        peak = 0.0
        clipped = 0
        second_rms = []
        second_peak = []
        while True:
            data = w.readframes(sr * 10)
            if not data:
                break
            x = decode24(data, channels)
            count += len(x)
            sum_sq += np.sum(x * x, axis=0)
            sum_lr += np.sum(x, axis=0)
            if channels >= 2:
                sum_prod += float(np.sum(x[:, 0] * x[:, 1]))
            peak = max(peak, float(np.max(np.abs(x))))
            clipped += int(np.count_nonzero(np.abs(x) >= 0.999))
            mono = x.mean(axis=1)
            for offset in range(0, len(mono), sr):
                sec = mono[offset:offset + sr]
                if not len(sec):
                    continue
                second_rms.append(db(np.sqrt(np.mean(sec * sec))))
                second_peak.append(db(np.max(np.abs(sec))))
        duration = count / sr
        means = sum_lr / count
        corr = None
        if channels >= 2:
            cov = sum_prod / count - means[0] * means[1]
            var0 = sum_sq[0] / count - means[0] ** 2
            var1 = sum_sq[1] / count - means[1] ** 2
            corr = cov / np.sqrt(max(var0 * var1, 1e-24))
        return {
            "file": str(path),
            "sampleRate": sr,
            "channels": channels,
            "bitDepth": 24,
            "durationSeconds": duration,
            "rmsDb": db(np.sqrt(np.sum(sum_sq) / (count * channels))),
            "peakDb": db(peak),
            "clippedSamples": clipped,
            "stereoCorrelation": corr,
            "perSecondRmsDb": second_rms,
            "perSecondPeakDb": second_peak,
        }


def interval_metrics(metrics, start, end):
    rows = []
    for sec in range(int(np.floor(start)), int(np.ceil(end))):
        a, b = max(start, sec), min(end, sec + 1)
        if b <= a or sec >= len(metrics["perSecondRmsDb"]):
            continue
        rows.append({"second": sec, "rmsDb": metrics["perSecondRmsDb"][sec], "peakDb": metrics["perSecondPeakDb"][sec]})
    return {
        "startSeconds": start,
        "endSeconds": end,
        "approximateSecondMetrics": rows,
        "note": "Resolución de un segundo; no prueba por sí sola una cola o un corte breve.",
    }


master_path = ROOT / "renders" / "El Atlas de la Ultima Luz - album.wav"
master = measure(master_path)
checks = {
    "I_48_last_half_beat": interval_metrics(master, bar_start[47] + 2.5, bar_start[48]),
    "II_72_last_eighth": interval_metrics(master, bar_start[127] + 3.5 * 60 / 132, bar_start[128]),
    "III_48_pulses_2_3": interval_metrics(master, bar_start[199] + 1, bar_start[200]),
    "final_natural_tail": interval_metrics(master, 898.54545454545, master["durationSeconds"]),
}
for key in list(checks):
    checks[key].pop("approximateSecondMetrics")
# Intervalos principales sin imprimir centenares de valores por segundo.
for name, start, end in [
    ("I_48_last_half_beat", bar_start[47] + 2.5, bar_start[48]),
    ("II_72_last_eighth", bar_start[127] + 3.5 * 60 / 132, bar_start[128]),
    ("III_48_pulses_2_3", bar_start[199] + 1, bar_start[200]),
]:
    a = int(np.floor(start)); b = min(len(master["perSecondRmsDb"]), int(np.ceil(end)))
    checks[name]["perSecondRmsDb"] = master["perSecondRmsDb"][a:b]

movements = []
for movement in harmony["movements"]:
    path = ROOT / "renders" / "movimientos" / f"{movement['id']} - {movement['title']}.wav"
    m = measure(path)
    m["id"] = movement["id"]
    m["title"] = movement["title"]
    m["expectedWrittenSeconds"] = movement["durationSeconds"]
    movements.append(m)

qa = ROOT / "qa"
qa.mkdir(exist_ok=True)
# Las series por segundo se separan para que el resumen sea legible.
master_summary = {k: v for k, v in master.items() if not k.startswith("perSecond")}
movement_summaries = [{k: v for k, v in m.items() if not k.startswith("perSecond")} for m in movements]
(qa / "master-metrics.json").write_text(json.dumps({
    "measurementOnly": True,
    "master": master_summary,
    "movements": movement_summaries,
    "structuralIntervals": checks,
    "limitations": [
        "RMS y sample peak; no son LUFS ni true peak.",
        "Las ventanas de un segundo no certifican cortes breves ni calidad musical.",
        "No hay escucha humana implícita en estas métricas.",
    ],
}, indent=2), encoding="utf-8")
(qa / "master-per-second.json").write_text(json.dumps({
    "perSecondRmsDb": master["perSecondRmsDb"],
    "perSecondPeakDb": master["perSecondPeakDb"],
}), encoding="utf-8")
print(json.dumps({"master": master_summary, "movements": movement_summaries, "structuralIntervals": checks}, indent=2))
