#!/usr/bin/env python3
"""ONLY SCHOOL — межі склейок, паузи, вдихи.

Головний принцип: **жодна межа не падає всередину слова**, і жодна фраза
не звучить обрізаною. Whisper ставить кінець слова раніше, ніж звук реально
затухає, тому межі беремо з енергії сигналу, а не з розшифровки.

Використання:
  python3 cut.py phrases FILE.MOV                 # фрази у файлі
  python3 cut.py plan plan.json words.json        # перевірити план нарізки
  python3 cut.py pauses voice.wav                 # паузи в зібраному голосі

Пороги (адаптовані з talking-head-edit-style, перевірені на матеріалі ONLY SCHOOL):
  LEAD  0.05 с   запас до першого звуку фрази
  TAIL  0.08 с   запас після останнього звуку фрази
  PAUSE 0.18 с   довші паузи всередині фрази ріжемо
  KEEP  0.10 с   стільки тиші лишаємо на місці вирізаної паузи
"""
import io
import json
import subprocess
import sys

import numpy as np
from scipy.io import wavfile

LEAD, TAIL, PAUSE, KEEP = 0.05, 0.08, 0.18, 0.10
FLOOR_MARGIN = 8.0   # наскільки вище шумової підлоги ще вважаємо звуком
MAX_EXPAND = 0.45    # далі за це не розповзаємось, с
WIN = 0.010  # вікно аналізу, с


def audio(path, ss=None, dur=None):
    """Моно 48 кГц float із будь-якого контейнера."""
    cmd = ["ffmpeg", "-v", "error"]
    if ss is not None:
        cmd += ["-ss", str(ss)]
    if dur is not None:
        cmd += ["-t", str(dur)]
    cmd += ["-i", path, "-map", "0:a", "-ac", "1", "-ar", "48000", "-f", "wav", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    sr, a = wavfile.read(io.BytesIO(raw))
    return sr, a.astype(np.float64) / 32768.0


def envelope(a, sr):
    w = int(WIN * sr)
    n = len(a) // w
    rms = np.sqrt(np.array([(a[i * w:(i + 1) * w] ** 2).mean() for i in range(n)]) + 1e-12)
    return 20 * np.log10(rms + 1e-12)


def noise_floor(db):
    return float(np.percentile(db, 5))


def expand_to_silence(db, i0, i1, floor):
    """Розсунути межі фрази до справжньої тиші.

    Головна причина обрізаних слів: поріг рахується від рівня МОВЛЕННЯ,
    а м'яка атака («е‑систент», «ж», «с») починається значно нижче за нього.
    Детектор повідомляє початок фрази пізніше, ніж вона реально почалась,
    і різ падає всередину атаки. Тому від знайденої межі йдемо назовні,
    поки рівень не впаде до шумової підлоги.
    """
    th = floor + FLOOR_MARGIN
    lim = int(MAX_EXPAND / WIN)
    a = i0
    while a > 0 and i0 - a < lim and db[a - 1] > th:
        a -= 1
    b = i1
    while b < len(db) - 1 and b - i1 < lim and db[b] > th:
        b += 1
    return a, b


def phrases(path, min_gap=0.22):
    """Межі фраз із гістерезисом. Повертає [(початок, кінець)] у секундах.

    Два пороги: вхід у мовлення на -18 dB від медіани мовлення, вихід на -30.
    Це не дає розірвати фразу на приголосних і не прилипає до шуму.
    """
    sr, a = audio(path)
    db = envelope(a, sr)
    speech = np.percentile(db, 75)
    floor = noise_floor(db)
    hi, lo = speech - 18, speech - 30
    gap = int(min_gap / WIN)
    out, on, start = [], False, 0
    i = 0
    n = len(db)
    while i < n:
        if not on and db[i] > hi:
            on, start = True, i
        elif on and db[i] < lo:
            j = i
            while j < n and db[j] < lo:
                j += 1
            if j - i > gap or j >= n:
                a, b = expand_to_silence(db, start, i, floor)
                out.append((a * WIN, b * WIN))
                on = False
            i = j - 1
        i += 1
    if on:
        a, b = expand_to_silence(db, start, n - 1, floor)
        out.append((a * WIN, b * WIN))
    return [(round(s, 2), round(e, 2)) for s, e in out if e - s > 0.20]


def bounds(path, index, min_gap=0.22):
    """Готові межі сегмента для ffmpeg: фраза № index із запасом."""
    ph = phrases(path, min_gap)
    s, e = ph[index]
    return round(max(s - LEAD, 0.0), 3), round(e + TAIL, 3)


def noise_floor(db):
    return float(np.percentile(db, 5))



def pauses(path, min_len=PAUSE):
    """Справжні паузи: тиша на рівні шумової підлоги.

    Поріг рахуємо від шумової підлоги, а не від мовлення — інакше детектор
    ловить затухання слів і змовкаючі приголосні («або», «партиципал»)
    і їх «вирізання» ламає слова.
    """
    sr, a = audio(path)
    db = envelope(a, sr)
    th = noise_floor(db) + 6
    out, i, n = [], 0, len(db)
    while i < n:
        if db[i] < th:
            j = i
            while j < n and db[j] < th:
                j += 1
            if (j - i) * WIN > min_len and j < n - 4:
                out.append((round(i * WIN, 2), round((j - i) * WIN, 2)))
            i = j
        else:
            i += 1
    return out


def inside_word(t, words, tol=0.06):
    """Чи падає момент t всередину слова. Перше слово кліпу ігноруємо:
    whisper ставить його початок у 0.0 і це завжди неправда."""
    for w in words:
        if w[0] > 0.05 and w[0] + tol < t < w[1] - tol:
            return w
    return None


def check_plan(plan_path, words_path):
    """Перевірка плану нарізки перед рендером."""
    plan = json.load(open(plan_path))
    words = json.load(open(words_path))
    bad = []
    for row in plan:
        n, f, x, y = row[0], row[1], row[2], row[3]
        ws = words.get(f, [])
        for label, t in (("початок", x), ("кінець", y)):
            hit = inside_word(t, ws)
            if hit:
                bad.append(f"сегмент {n}: {label} {t} всередині слова «{hit[2].strip()}» ({hit[0]}–{hit[1]})")
    return bad


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "phrases":
        for i, (s, e) in enumerate(phrases(sys.argv[2])):
            print(f"{i:2d}  {s:7.2f} – {e:7.2f}   ({e - s:.2f} с)   → ffmpeg: {max(s - LEAD, 0):.3f} … {e + TAIL:.3f}")
    elif mode == "pauses":
        p = pauses(sys.argv[2])
        print("паузи:", p if p else "немає")
    elif mode == "plan":
        bad = check_plan(sys.argv[2], sys.argv[3])
        print("\n".join(bad) if bad else "усі межі чисті")
        sys.exit(1 if bad else 0)
