import json, sys, wave
from pathlib import Path
import numpy as np

ROOT = Path(r'A:\PROYECTOS\OPENCODE\Reaper Manager\pieces\el-jardin-del-viento')

def db(x):
    return 20 * np.log10(max(float(x), 1e-12))

def decode24(data, channels):
    if not data:
        return np.empty((0, channels), dtype=np.float64)
    a = np.frombuffer(data, dtype=np.uint8).reshape(-1, channels, 3).astype(np.int32)
    v = a[:, :, 0] | (a[:, :, 1] << 8) | (a[:, :, 2] << 16)
    return ((v ^ 0x800000) - 0x800000).astype(np.float64) / 8388608.0

def measure(path):
    with wave.open(str(path), 'rb') as w:
        ch, sr, width = w.getnchannels(), w.getframerate(), w.getsampwidth()
        if width != 3:
            raise ValueError(f'{path}: se esperaba PCM de 24 bits')
        frames = []
        while True:
            raw = w.readframes(sr * 20)
            if not raw:
                break
            frames.append(decode24(raw, ch))
    x = np.concatenate(frames)
    mono = x.mean(axis=1)
    peak_index = np.unravel_index(np.argmax(np.abs(x)), x.shape)
    peak = float(np.max(np.abs(x)))
    peak_time = round(float(peak_index[0] / sr), 4)
    peak_channel = int(peak_index[1])
    rms = float(np.sqrt(np.mean(x * x)))
    corr = float(np.corrcoef(x[:, 0], x[:, 1])[0, 1]) if ch == 2 else None
    half = []
    step = sr // 2
    for i in range(0, len(mono), step):
        y = mono[i:i+step]
        if len(y):
            half.append({'t': round(i/sr, 2), 'rms': round(db(np.sqrt(np.mean(y*y))), 2), 'peak': round(db(np.max(np.abs(y))), 2)})
    spectrum = np.abs(np.fft.rfft(mono * np.hanning(len(mono))))
    freqs = np.fft.rfftfreq(len(mono), 1/sr)
    total = float(np.sum(spectrum)) or 1
    bands = {}
    for name, lo, hi in [('sub', 0, 60), ('low', 60, 160), ('lowmid', 160, 500), ('mid', 500, 2000), ('high', 2000, 8000), ('air', 8000, 24000)]:
        bands[name] = round(float(np.sum(spectrum[(freqs >= lo) & (freqs < hi)]) / total), 4)
    return {
        'file': path.name, 'seconds': round(len(x)/sr, 3), 'sampleRate': sr, 'channels': ch,
        'rmsDb': round(db(rms), 2), 'peakDb': round(db(peak), 2), 'peakTime': peak_time, 'peakChannel': peak_channel,
        'clippedSamples': int(np.count_nonzero(np.abs(x) >= 0.999)),
        'stereoCorrelation': round(corr, 3) if corr is not None else None,
        'quietestHalfSecond': min(half, key=lambda r: r['rms']),
        'loudestHalfSecond': max(half, key=lambda r: r['rms']),
        'spectralShare': bands,
        'perHalfSecond': half,
    }

paths = [Path(x) for x in sys.argv[1:]] or sorted((ROOT / 'renders').glob('*.wav'))
report = [measure(p) for p in paths]
(ROOT / 'out' / 'audio-analysis.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
for r in report:
    brief = {k: v for k, v in r.items() if k != 'perHalfSecond'}
    print(json.dumps(brief, ensure_ascii=False))
