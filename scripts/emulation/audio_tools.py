"""Shared audio measurement helpers for the reference-emulation study (numpy/scipy/soundfile only).

Frames are 5 ms (hop) unless stated. Levels are dB FS RMS of the mono sum.
"""
import numpy as np
import soundfile as sf
from scipy import signal

HOP_S = 0.005


def load(path, t0=None, t1=None, sr_out=None, mono=True):
    info = sf.info(path)
    sr = info.samplerate
    start = int((t0 or 0) * sr)
    stop = int(t1 * sr) if t1 else None
    x, sr = sf.read(path, start=start, stop=stop, always_2d=True, dtype='float32')
    if mono:
        x = x.mean(axis=1)
    if sr_out and sr_out != sr:
        g = np.gcd(sr, sr_out)
        x = signal.resample_poly(x, sr_out // g, sr // g, axis=0).astype('float32')
        sr = sr_out
    return x, sr


def rms_db(x, sr, hop_s=HOP_S, win_s=0.03):
    hop = int(sr * hop_s); win = int(sr * win_s)
    n = max(1, (len(x) - win) // hop + 1)
    idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
    fr = x[idx]
    e = np.sqrt((fr.astype('float64') ** 2).mean(axis=1) + 1e-12)
    t = (np.arange(n) * hop + win / 2) / sr
    return t, 20 * np.log10(e)


def band_db(x, sr, lo, hi, hop_s=HOP_S, win_s=0.03):
    sos = signal.butter(4, [lo, min(hi, sr / 2 - 100)], btype='band', fs=sr, output='sos')
    return rms_db(signal.sosfilt(sos, x), sr, hop_s, win_s)


def yin(x, sr, fmin=150.0, fmax=2200.0, hop_s=HOP_S, win_s=0.025, thresh=0.15):
    """Vectorised YIN. Returns t, f0 (Hz, nan when unvoiced), aperiodicity (0 = perfectly periodic)."""
    hop = int(sr * hop_s); W = int(sr * win_s)
    tau_max = int(sr / fmin) + 2; tau_min = max(2, int(sr / fmax))
    N = W + tau_max
    n = max(1, (len(x) - N) // hop + 1)
    t = (np.arange(n) * hop + W / 2) / sr
    f0 = np.full(n, np.nan); ap = np.ones(n)
    B = 512
    nfft = 1 << int(np.ceil(np.log2(N + W)))
    for b0 in range(0, n, B):
        bi = np.arange(b0, min(n, b0 + B))
        idx = np.arange(N)[None, :] + hop * bi[:, None]
        fr = x[idx].astype('float64')
        fr = fr - fr.mean(axis=1, keepdims=True)
        # difference function d(tau) = r0 + r_tau(energy) - 2 * acf
        a = fr[:, :W]
        Fa = np.fft.rfft(a, nfft); Ff = np.fft.rfft(fr, nfft)
        acf = np.fft.irfft(np.conj(Fa) * Ff, nfft)[:, :tau_max]
        cs = np.concatenate([np.zeros((len(bi), 1)), np.cumsum(fr ** 2, axis=1)], axis=1)
        e0 = cs[:, W] - cs[:, 0]
        taus = np.arange(tau_max)
        et = cs[:, taus + W] - cs[:, taus]
        d = e0[:, None] + et - 2 * acf
        d[:, 0] = 0
        cm = np.cumsum(d[:, 1:], axis=1) / np.arange(1, tau_max)[None, :]
        dn = np.ones_like(d); dn[:, 1:] = d[:, 1:] / np.maximum(cm, 1e-12)
        for k, row in enumerate(dn):
            r = row[tau_min:tau_max - 1]
            below = np.where(r < thresh)[0]
            if len(below):
                i = below[0]
                while i + 1 < len(r) and r[i + 1] < r[i]:
                    i += 1
            else:
                i = int(np.argmin(r))
            tau = i + tau_min
            # parabolic interpolation
            if 1 <= tau < tau_max - 1:
                y0, y1, y2 = row[tau - 1], row[tau], row[tau + 1]
                den = (y0 - 2 * y1 + y2)
                frac = 0.5 * (y0 - y2) / den if abs(den) > 1e-12 else 0.0
            else:
                frac = 0.0
            ap[bi[k]] = row[tau]
            if row[tau] < 0.35:
                f0[bi[k]] = sr / (tau + frac)
    return t, f0, ap


def hz_to_midi(f):
    return 69 + 12 * np.log2(np.asarray(f) / 440.0)


def midi_to_hz(m):
    return 440.0 * 2 ** ((np.asarray(m) - 69) / 12)


def spectrogram_png(x, sr, path, fmin=50, fmax=8000, px_per_s=40, height=400, t_marks=None, title=None):
    """Log-frequency magnitude spectrogram as a greyscale PNG (time left->right), 1 s ticks every 5 s."""
    from PIL import Image, ImageDraw
    hop = int(sr / px_per_s); nfft = 4096
    f, t, Z = signal.stft(x, sr, nperseg=nfft, noverlap=nfft - hop, boundary=None)
    S = 20 * np.log10(np.abs(Z) + 1e-9)
    logf = np.geomspace(fmin, fmax, height)
    rows = np.interp(logf, f, np.arange(len(f)))
    S2 = np.array([np.interp(rows, np.arange(len(f)), S[:, j]) for j in range(S.shape[1])]).T
    top = np.percentile(S2, 99.5)
    img = np.clip((S2 - (top - 70)) / 70, 0, 1)
    img = (255 * (1 - img[::-1])).astype('uint8')
    im = Image.fromarray(img).convert('RGB')
    dr = ImageDraw.Draw(im)
    for s in range(0, int(len(x) / sr) + 1, 5):
        X = int(s * sr / hop)
        dr.line([(X, 0), (X, 8)], fill=(255, 0, 0))
        dr.text((X + 2, 0), str(s), fill=(255, 0, 0))
    for hz in (100, 200, 400, 800, 1600, 3200, 6400):
        if fmin < hz < fmax:
            Y = height - 1 - int(np.interp(np.log(hz), np.log(logf), np.arange(height)))
            dr.text((0, Y), str(hz), fill=(0, 0, 255))
    if t_marks:
        for tm in t_marks:
            X = int(tm * sr / hop); dr.line([(X, 0), (X, height)], fill=(0, 160, 0))
    if title:
        dr.text((40, height - 12), title, fill=(200, 0, 0))
    im.save(path)
    return path
