#!/usr/bin/env python3
"""ONLY SCHOOL — профіль викладача: рівень субтитрів і еталон кольору.

Рівень субтитрів НЕ вгадуємо щоразу. Він визначається один раз на
знімальну точку викладача і зберігається в refs/profiles/<ім'я>.json.
Причина: плашка на одному й тому самому y в одному кадрі лягає під
обличчям, а в іншому — на підборіддя. Надійного детектора облич без
зовнішньої моделі тут немає, тому рівень обирає людина — один раз.

  python3 profile.py sheet ВІДЕО.MOV sofiia      # контрольний аркуш зі смугами
  python3 profile.py set sofiia 1290             # записати обраний рівень

Контрольний аркуш малює кандидатні смуги з кроком 60 px на 6 кадрах
із різних місць відео. Обираємо найнижчу смугу, яка в УСІХ кадрах
не торкається обличчя і не заходить у нижню сліпу зону (y > 1555).
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

REFS = Path(__file__).resolve().parent.parent / "refs" / "profiles"
PLATE_H = 64
BLIND_BOTTOM = 1555


def sheet(video, name, lo=1000, hi=1480, step=60):
    dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
        capture_output=True, text=True).stdout)
    tiles = []
    for k in range(6):
        t = dur * (k + 0.5) / 6
        out = f"/tmp/_prof_{k}.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", video,
                        "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
                        "-frames:v", "1", out], check=True)
        im = cv2.imread(out)
        for y in range(lo, hi + 1, step):
            col = (60, 220, 255) if y + PLATE_H <= BLIND_BOTTOM else (60, 60, 255)
            cv2.rectangle(im, (300, y), (780, y + PLATE_H), col, 3)
            cv2.putText(im, str(y), (790, y + 46), cv2.FONT_HERSHEY_SIMPLEX, 1.1, col, 3)
        tiles.append(cv2.resize(im, (360, 640)))
    grid = np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])])
    p = f"/tmp/profile_{name}.jpg"
    cv2.imwrite(p, grid, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print(f"{p}\nОберіть найнижчу смугу, вільну від обличчя в усіх шести кадрах,")
    print(f"і запишіть: python3 profile.py set {name} <y>")
    return p


def set_level(name, y):
    y = int(y)
    if y + PLATE_H > BLIND_BOTTOM:
        raise SystemExit(f"y={y} заходить у нижню сліпу зону (плашка закінчиться на {y + PLATE_H}, межа {BLIND_BOTTOM})")
    REFS.mkdir(parents=True, exist_ok=True)
    f = REFS / f"{name}.json"
    d = json.load(open(f)) if f.exists() else {}
    d["subtitle_top"] = y
    json.dump(d, open(f, "w"), ensure_ascii=False, indent=2)
    print(f"{f}: рівень субтитрів {y}")


def get_level(name, default=1096):
    f = REFS / f"{name}.json"
    if not f.exists():
        print(f"УВАГА: профілю {name} немає — рівень субтитрів не перевірений. "
              f"Запустіть profile.py sheet і оберіть рівень.")
        return default
    return json.load(open(f)).get("subtitle_top", default)


if __name__ == "__main__":
    if sys.argv[1] == "sheet":
        sheet(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "set":
        set_level(sys.argv[2], sys.argv[3])
    else:
        print(get_level(sys.argv[2]))
