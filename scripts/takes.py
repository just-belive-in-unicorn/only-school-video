#!/usr/bin/env python3
"""ONLY SCHOOL — пошук дублів.

Викладачка часто перезаписує фразу просто в кадрі. Якщо не шукати дублі,
в монтаж потрапляють обидва варіанти. Беремо **останній повний дубль**.

Два способи, які доповнюють один одного:
  1. по словах розшифровки — швидко, ловить явні повтори;
  2. по MFCC — ловить випадки, коли whisper склеїв дублі або перекрутив слова.

Використання:
  python3 takes.py words.json FILE.MOV
"""
import json
import sys

import numpy as np

from cut import audio, phrases

try:
    import librosa
except ImportError:
    librosa = None


def norm(s):
    return "".join(c for c in s.lower() if c.isalpha() or c == " ").strip()


def by_words(words, win=6):
    """Повтори за розшифровкою: однакові послідовності з 3+ слів."""
    seq = [norm(w[2]) for w in words]
    dup = []
    for n in range(win, 2, -1):
        for i in range(len(seq) - 2 * n + 1):
            a = seq[i:i + n]
            for j in range(i + n, min(i + n * 3, len(seq) - n + 1)):
                if seq[j:j + n] == a and all(x for x in a):
                    dup.append({
                        "текст": " ".join(a),
                        "дубль_1": [words[i][0], words[i + n - 1][1]],
                        "дубль_2": [words[j][0], words[j + n - 1][1]],
                    })
        if dup:
            break
    return dup


def by_mfcc(path, thr=0.60):
    """Повтори за звучанням: схожі фрази в матриці подібності MFCC."""
    if librosa is None:
        return [{"увага": "librosa не встановлено — pip install librosa --break-system-packages"}]
    sr, a = audio(path)
    ph = phrases(path)
    feats = []
    for s, e in ph:
        seg = a[int(s * sr):int(e * sr)]
        if len(seg) < sr // 10:
            feats.append(None)
            continue
        m = librosa.feature.mfcc(y=seg.astype(np.float32), sr=sr, n_mfcc=13)
        m = (m - m.mean(axis=1, keepdims=True)) / (m.std(axis=1, keepdims=True) + 1e-9)
        feats.append(m)
    out = []
    for i in range(len(ph)):
        for j in range(i + 1, min(i + 4, len(ph))):
            if feats[i] is None or feats[j] is None:
                continue
            a_, b_ = feats[i], feats[j]
            k = min(a_.shape[1], b_.shape[1])
            if k < 8:
                continue
            # косинусна подібність по вирівняних кадрах
            x = a_[:, :k].ravel()
            y = b_[:, :k].ravel()
            sim = float(np.dot(x, y) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-9))
            if sim > thr:
                out.append({"фраза_1": ph[i], "фраза_2": ph[j], "схожість": round(sim, 2)})
    return out


if __name__ == "__main__":
    words_path, media = sys.argv[1], sys.argv[2]
    W = json.load(open(words_path))
    key = next((k for k in W if k in media or media.endswith(k)), None)
    print("— повтори за словами —")
    for d in by_words(W.get(key, [])):
        print(f"  «{d['текст']}»  {d['дубль_1']}  →  брати {d['дубль_2']}")
    print("— схожі фрази за MFCC —")
    for d in by_mfcc(media):
        print(" ", d)
    print("\nПравило: беремо ОСТАННІЙ повний дубль, попередні вирізаємо цілком.")
