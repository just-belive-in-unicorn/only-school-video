#!/usr/bin/env python3
"""ONLY SCHOOL — розшифровка вихідників із потаймінгом слів.

  python3 transcribe.py SRC_DIR [words.json]

Пише {"ім'я_файлу": [[початок, кінець, слово], ...]}.

Важливо про whisper, і це перевірено на матеріалі:
  · початок ПЕРШОГО слова кліпу він майже завжди ставить у 0.0 — це неправда;
  · кінець слова він ставить раніше, ніж звук реально затухає.
Тому потайминг годиться для СЛІВ (субтитри, підписи), але межі склейок
беремо з cut.py phrases — з енергії сигналу.
"""
import json
import sys
from pathlib import Path

MODEL = "large-v3"
EXT = {".mov", ".mp4", ".m4v", ".wav", ".mp3", ".m4a"}


def decode(path):
    """Звук декодуємо самі через ffmpeg: faster-whisper читає контейнери
    через PyAV, і при розбіжності версій падає на .MOV і .mp4."""
    import io
    import subprocess as sp

    import numpy as np
    from scipy.io import wavfile as wf

    raw = sp.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a",
                  "-ac", "1", "-ar", "16000", "-f", "wav", "-"],
                 capture_output=True).stdout
    _, a = wf.read(io.BytesIO(raw))
    return a.astype(np.float32) / 32768.0


def run(src, out="words.json", lang="uk"):
    from faster_whisper import WhisperModel
    m = WhisperModel(MODEL, device="cpu", compute_type="int8")
    res = {}
    files = sorted(p for p in Path(src).iterdir() if p.suffix.lower() in EXT)
    for p in files:
        segs, _ = m.transcribe(decode(p), language=lang, word_timestamps=True,
                               condition_on_previous_text=False, vad_filter=False)
        res[p.name] = [[round(w.start, 2), round(w.end, 2), w.word] for s in segs for w in s.words]
        print(f"{p.name}: {len(res[p.name])} слів")
    json.dump(res, open(out, "w"), ensure_ascii=False)
    print("→", out)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "words.json")
