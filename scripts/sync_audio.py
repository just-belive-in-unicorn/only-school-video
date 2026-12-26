#!/usr/bin/env python3
"""ONLY SCHOOL — синхронізація окремого чистого звуку з відео.

Якщо викладачка пише на петличку або диктофон окремо, звук камери не
використовуємо: він гірший. Зсув між доріжками шукаємо кроскореляцією
обвідних на 8 кГц моно через FFT.

  python3 sync_audio.py VIDEO.MOV CLEAN.wav [out.mp4]

Друкує знайдений зсув і залишковий зсув після вирівнювання (має бути ≈ 0 мс).
"""
import subprocess
import sys

import numpy as np

from cut import audio

ANALYSE_SR = 8000


def envelope_8k(x, sr):
    """Обвідна сигналу на 8 кГц — корелювати треба енергію, не хвилю."""
    step = max(sr // ANALYSE_SR, 1)
    e = np.abs(x[: len(x) // step * step].reshape(-1, step)).max(axis=1)
    return (e - e.mean()) / (e.std() + 1e-9)


def offset(a, b):
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    c = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)
    c = np.concatenate([c[-(len(b) - 1):], c[:len(a)]])
    lag = int(np.argmax(c)) - (len(b) - 1)
    return lag / ANALYSE_SR, float(c.max() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def main(video, clean, out=None):
    sr_v, v = audio(video)
    sr_c, c = audio(clean)
    ev, ec = envelope_8k(v, sr_v), envelope_8k(c, sr_c)
    lag, score = offset(ev, ec)
    print(f"зсув {lag * 1000:+.0f} мс, впевненість {score:.2f}")
    if score < 0.25:
        print("УВАГА: кореляція низька — доріжки можуть бути з різних дублів")
    if out:
        itsoffset = f"{lag:.3f}"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video,
                        "-itsoffset", itsoffset, "-i", clean,
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", out], check=True)
        sr2, a2 = audio(out)
        lag2, _ = offset(envelope_8k(a2, sr2), ec)
        print(f"залишковий зсув {lag2 * 1000:+.0f} мс → {out}")
    return lag


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
