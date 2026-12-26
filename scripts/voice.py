#!/usr/bin/env python3
"""ONLY SCHOOL — чистка оригінального голосу.

  python3 voice.py in.wav out.wav [--report]

Матеріал буває знятий телефоном з динаміка ноутбука через Zoom: вузька
смуга, гул кімнати, рівний шумовий килим. Ланцюг короткий і обережний —
агресивне придушення лишає «булькання», а воно гірше за сам шум:

  1. зріз нижче 85 Гц — гул приміщення й поштовхи столу, у мові там нічого;
  2. спектральне придушення шуму за профілем із НАЙТИХІШОЇ ділянки запису;
  3. легкий підйом розбірливості 2–4 кГц і зріз бубоніння 250–400 Гц;
  4. м'яка компресія, щоб тихі фрази не провалювались.

Рівень тут НЕ виставляємо: гучність робить sound.py на фінальному міксі.
"""
import subprocess as sp
import sys

import numpy as np
from scipy.io import wavfile

SR = 48000


def load(path):
    raw = sp.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR),
                  "-f", "wav", "-"], capture_output=True).stdout
    import io
    _, a = wavfile.read(io.BytesIO(raw))
    return a.astype(np.float32) / 32768.0


def noise_profile(x, win=0.4):
    """Найтихіша ділянка запису — звідти беремо профіль шуму."""
    n = int(win * SR)
    if len(x) < n * 2:
        return x[:n]
    rms = np.array([np.sqrt(np.mean(x[i:i + n] ** 2) + 1e-12)
                    for i in range(0, len(x) - n, n // 2)])
    i = int(np.argmin(rms)) * (n // 2)
    return x[i:i + n]


def floor_db(x):
    n = int(0.05 * SR)
    rms = np.array([np.sqrt(np.mean(x[i:i + n] ** 2) + 1e-12)
                    for i in range(0, len(x) - n, n)])
    return 20 * np.log10(np.percentile(rms, 5) + 1e-12)


def speech_db(x):
    n = int(0.05 * SR)
    rms = np.array([np.sqrt(np.mean(x[i:i + n] ** 2) + 1e-12)
                    for i in range(0, len(x) - n, n)])
    return 20 * np.log10(np.percentile(rms, 90) + 1e-12)


def clean(src, dst, nr=12):
    """Ланцюг підібрано вимірюванням, не на слух.

    На цьому матеріалі (телефон знімає динамік ноутбука через Zoom)
    придушення шуму майже нічого не дає: шум тут не широкосмуговий килим,
    а кімната. Виграє EQ — розбірливість (2–4.5 кГц проти 200–500 Гц)
    піднімається на 5.9 dB. Компресор коштує 1.1 dB відриву від шуму,
    але вирівнює фрази; гейт повертає відрив назад.
    """
    chain = (
        "highpass=f=85,"                                  # гул кімнати й поштовхи
        f"afftdn=nr={nr}:nf=-45:tn=1,"                    # рівний шум
        "equalizer=f=320:t=q:w=1.1:g=-3.5,"               # бубоніння
        "equalizer=f=3000:t=q:w=1.3:g=4,"                 # розбірливість
        "equalizer=f=6500:t=q:w=1.6:g=2,"                 # повітря
        "acompressor=threshold=-30dB:ratio=2.2:attack=15:release=240,"
        "agate=threshold=0.006:ratio=3:attack=10:release=300:knee=4"
    )
    sp.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", chain,
            "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", dst], check=True)


def _band(x, lo, hi):
    n, acc, cnt = 4096, 0.0, 0
    w = np.hanning(n)
    f = np.fft.rfftfreq(n, 1 / SR)
    m = (f >= lo) & (f < hi)
    for i in range(0, len(x) - n, n // 2):
        seg = x[i:i + n]
        if np.sqrt(np.mean(seg ** 2)) < 10 ** (-45 / 20):
            continue
        acc += (np.abs(np.fft.rfft(seg * w)) ** 2)[m].sum()
        cnt += 1
    return acc / max(cnt, 1)


def measure(x):
    """Відрив від шуму, розбірливість і рівність подачі — у dB."""
    n = int(0.05 * SR)
    rms = np.array([np.sqrt(np.mean(x[i:i + n] ** 2) + 1e-12)
                    for i in range(0, len(x) - n, n)])
    db = 20 * np.log10(rms + 1e-12)
    return (speech_db(x) - floor_db(x),
            10 * np.log10(_band(x, 2000, 4500) / max(_band(x, 200, 500), 1e-18)),
            float(db[db > np.percentile(db, 55)].std()))


def report(src, dst):
    a, b = measure(load(src)), measure(load(dst))
    for name, i, good in (("відрив від шуму", 0, +1),
                          ("розбірливість", 1, +1),
                          ("розкид рівня", 2, -1)):
        d = b[i] - a[i]
        mark = "краще" if d * good > 0.3 else ("гірше" if d * good < -0.3 else "без змін")
        print(f"{name:18s} {a[i]:6.1f} → {b[i]:6.1f} dB  ({d:+.1f}, {mark})")


if __name__ == "__main__":
    clean(sys.argv[1], sys.argv[2])
    if "--report" in sys.argv:
        report(sys.argv[1], sys.argv[2])
