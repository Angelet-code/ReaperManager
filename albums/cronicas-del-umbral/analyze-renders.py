from pathlib import Path
import wave
import numpy as np

for path in sorted(Path(__file__).parent.joinpath("renders").glob("*.wav")):
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        channels = w.getnchannels()
        width = w.getsampwidth()
        raw = w.readframes(w.getnframes())
    dtype = {2: np.int16, 3: None, 4: np.int32}.get(width)
    if width == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        x = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        x = np.where(x & 0x800000, x - 0x1000000, x).astype(np.float64) / 8388608
    elif dtype:
        x = np.frombuffer(raw, dtype=dtype).astype(np.float64) / (2 ** (width * 8 - 1))
    else:
        continue
    x = x.reshape(-1, channels)
    peak = 20 * np.log10(max(np.max(np.abs(x)), 1e-12))
    rms = 20 * np.log10(max(np.sqrt(np.mean(x ** 2)), 1e-12))
    corr = np.corrcoef(x[:, 0], x[:, 1])[0, 1] if channels == 2 else 1
    active = np.max(np.abs(x), axis=1) > 10 ** (-50 / 20)
    print(f"{path.name}: peak {peak:.2f} dBFS · RMS {rms:.2f} dBFS · correlación {corr:.3f} · activo {100*np.mean(active):.1f}%")
