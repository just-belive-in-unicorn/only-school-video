#!/usr/bin/env python3
"""ONLY SCHOOL — автоматичний вибір фонової музики.

Клод не питає про музику: настрій визначається форматом ролика, трек
береться з `refs/music.json`, рівні — з того ж файла правил. Питання
лишається тільки тоді, коли під потрібний настрій немає жодного файла.

  python3 music.py pick пояснення        # який трек узяти
  python3 music.py list                  # що вже є на диску
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "refs" / "music.json"
MUSIC_DIR = ROOT / "assets" / "music"
EXT = {".mp3", ".wav", ".m4a", ".flac", ".ogg"}


def catalog():
    return json.load(open(CATALOG))


def moods_for(fmt):
    """Настрої під формат, у порядку переваги."""
    v = catalog()["настрій_за_форматом"].get((fmt or "").strip().lower())
    if v is None:
        return []
    return [v] if isinstance(v, str) else list(v)


def resolve(track, mood):
    """Шлях до файла треку, якщо він є на диску.

    Шукаємо спершу за явним полем «файл», далі за назвою у папці настрою,
    далі в корені assets/music. Порівняння нежорстке: імена файлів із
    сервісів часто мають свої суфікси.
    """
    if track.get("файл"):
        p = MUSIC_DIR / track["файл"]
        return p if p.exists() else None
    key = track["назва"].lower()
    for folder in (MUSIC_DIR / mood, MUSIC_DIR):
        if not folder.is_dir():
            continue
        for f in folder.iterdir():
            if f.suffix.lower() in EXT and key in f.stem.lower():
                return f
    return None


def pick(fmt, used=()):
    """Трек під формат. Беремо перший настрій, під який є файли.

    Повертає (шлях, трек, настрій) або (None, None, перший настрій).
    """
    moods = moods_for(fmt)
    if not moods:
        return None, None, None
    for mood in moods:
        tracks = catalog()["настрої"][mood]["треки"]
        found = [(resolve(t, mood), t) for t in tracks]
        found = [(p, t) for p, t in found if p]
        if not found:
            continue
        fresh = [(p, t) for p, t in found if str(p) not in used]
        p, t = (fresh or found)[0]
        return p, t, mood
    return None, None, moods[0]


def have():
    out = {}
    c = catalog()
    for mood, data in c["настрої"].items():
        out[mood] = [t["назва"] for t in data["треки"] if resolve(t, mood)]
    return out


if __name__ == "__main__":
    if sys.argv[1] == "pick":
        p, t, mood = pick(sys.argv[2])
        if not mood:
            raise SystemExit(f"формат «{sys.argv[2]}» не описаний у music.json")
        if p:
            print(f"{mood}: {t['виконавець']} — {t['назва']}\n{p}")
        else:
            raise SystemExit(
                f"настрій «{mood}», але жодного файла немає.\n"
                f"Поклади трек у {MUSIC_DIR / mood}/ — підійде будь-який із "
                f"{len(catalog()['настрої'][mood]['треки'])} у списку."
            )
    elif sys.argv[1] == "list":
        for mood, names in have().items():
            print(f"{mood}: {', '.join(names) if names else '— немає файлів'}")
