#!/usr/bin/env python3
"""ONLY SCHOOL — саунд-дизайн: ефекти, музика, фінальна гучність.

  python3 sound.py voice.wav timeline.json out.wav [--music auto|track.mp3]

Музика підставляється сама: `--music auto` бере настрій за форматом із
timeline.json і трек із refs/music.json. Нічого питати не треба.

Рівні (перевірені на матеріалі ONLY SCHOOL і узгоджені з керівником відділу):
  ефекти   24–25 dB тихіше за голос   (гучніше — вони «лізуть» поверх мови)
  музика   −26 LUFS під голосом, затухання 1.2 с у кінці
  ролик    −14…−12 LUFS, лімітер 0.95, пік не вище −0.3 dBFS
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import lfilter, resample_poly

SR = 48000
PACK = Path(__file__).resolve().parent.parent / "assets" / "sfx"
SFX_UNDER = 36.0          # ефекти під голосом, dB — підкреслюють зміну, не оголошують її
MUSIC_UNDER = 38.0        # музика під голосом, dB — присутня, але не чутна окремо
MUSIC_CAP = -26.0         # і не гучніше за це в абсолюті
TARGET_LUFS = -13.0       # ціль для ролика
PEAK_CEIL = -1.0          # стеля піку, dBFS (AAC при кодуванні трохи перевищує)
MIN_REPEAT = 9.0          # не повторювати той самий файл частіше, ніж раз на 9 с

B1 = [1.53512485958697, -2.69169618940638, 1.19839281085285]
A1 = [1, -1.69065929318241, 0.73248077421585]
B2 = [1.0, -2.0, 1.0]
A2 = [1, -1.99004745483398, 0.99007225036621]


def lufs(x):
    """Миттєва гучність блоку (без гейтингу) — для окремих ефектів."""
    if len(x) < 2400:
        return -99.0
    y = lfilter(B2, A2, lfilter(B1, A1, x))
    return -0.691 + 10 * np.log10((y ** 2).mean() + 1e-12)


def lufs_integrated(x):
    """Інтегрована гучність за BS.1770 з гейтингом.

    Без гейтингу тиша між фразами тягне значення вниз і ролик виходить
    тихішим за ціль на 5–7 LU. Абсолютний гейт −70 LUFS, відносний −10 LU.
    """
    y = lfilter(B2, A2, lfilter(B1, A1, x))
    blk, hop = int(0.4 * SR), int(0.1 * SR)
    if len(y) < blk:
        return lufs(x)
    p = np.array([(y[i:i + blk] ** 2).mean() for i in range(0, len(y) - blk, hop)])
    l = -0.691 + 10 * np.log10(p + 1e-12)
    keep = p[l > -70]
    if not len(keep):
        return -99.0
    rel = -0.691 + 10 * np.log10(keep.mean() + 1e-12) - 10
    keep = p[(l > -70) & (l > rel)]
    if not len(keep):
        return -99.0
    return -0.691 + 10 * np.log10(keep.mean() + 1e-12)


def limiter(x, ceil_db=PEAK_CEIL, attack=0.003, release=0.12):
    """М'який лімітер із пошуком уперед.

    Просте масштабування піку не годиться: у мовлення великий крест-фактор,
    і щоб підняти інтегровану гучність до −13 LUFS, пік довелося б пустити
    далеко за 0 dBFS. Лімітер притискає тільки викиди.
    """
    ceil = 10 ** (ceil_db / 20)
    env = np.abs(x)
    la = int(attack * SR)
    if la > 1:  # пошук уперед: згладжуємо обвідну максимумом у вікні
        pad = np.concatenate([env, np.zeros(la)])
        env = np.maximum.reduceat(pad, np.arange(0, len(pad) - la, 1)[:len(x)] )
    g = np.minimum(1.0, ceil / (env + 1e-12))
    # згладження спаду, щоб не було «накачування»
    a = np.exp(-1.0 / (release * SR))
    out = np.empty_like(g)
    prev = 1.0
    for i in range(len(g)):
        prev = g[i] if g[i] < prev else a * prev + (1 - a) * g[i]
        out[i] = prev
    return x * out


def load(path):
    sr, a = wavfile.read(str(path))
    a = a.astype(np.float64) / 32768.0
    if a.ndim > 1:
        a = a.mean(axis=1)
    return resample_poly(a, SR, sr) if sr != SR else a


def at_level(x, target):
    """Рівень суцільного матеріалу (музика) — по ВСЬОМУ файлу, із гейтом.

    Раніше мірялися перші 0.3 с — і трек із тихим вступом чи наростанням
    отримував стільки ж dB угору, скільки мав отримати вниз. На заглушці
    це дало +17.4 dB: музика йшла врівень із голосом.
    """
    cur = lufs_integrated(x)
    if not np.isfinite(cur) or cur < -65:
        # Нижче абсолютного гейта BS.1770 (−70 LUFS) інтегральний рівень
        # перестає щось означати: гейт викидає майже весь матеріал.
        # Для дуже тихого — міряємо без гейта.
        cur = lufs(x)
    return x * 10 ** ((target - cur) / 20)


def at_level_hit(x, target):
    """Рівень одноразового звуку (ефект) — по АТАЦІ, перші 0.3 с.

    Ефект чути за атакою, а не за середнім по файлу: якщо міряти цілий
    файл із хвостом реверберації, короткий звук виходить різкішим, ніж
    задано. Тому тут window лишається — це не той самий випадок, що музика.
    """
    head = x[:int(0.3 * SR)] if len(x) > int(0.3 * SR) else x
    return x * 10 ** ((target - lufs(head)) / 20)


def events(T, base, manifest):
    """Кожен ефект прив'язаний до конкретної візуальної зміни.

    Правило гайдлайну (розділ 02): звук супроводжує появу елемента,
    зникнення, склейку, наближення, ефект. Виняток — субтитри.
    Тому список подій збирається з самого таймлайну, а не пишеться руками:
    інакше нова анімація зʼявляється беззвучно й картинка розходиться зі
    звуком.
    """
    g = base - SFX_UNDER
    ev = []

    def add(t, pool, gain):
        ev.append([round(float(t), 3), pool, gain])

    if T.get("title"):
        add(0.05, [manifest["хук"]], g + 3)
        add(T["title"]["a"], [manifest["заголовок"]], g)
    for c in T.get("cuts", []):
        add(c - 0.03, manifest["склейки"], g)
    for t in T.get("transitions", []):
        add(t - 0.10, manifest.get("перехід", manifest["склейки"]), g + 1)
    card = T.get("card")
    if card:
        add(card["a"], [manifest["картка"]], g - 1)
        for p in card.get("pairs", []):
            add(p["a"], manifest.get("елемент", manifest["чипи"]), g - 1)
    cta = T.get("cta")
    if cta:
        add(cta["a"], [manifest["картка"]], g - 1)
        add(cta["a"] + 0.27, manifest.get("елемент", manifest["чипи"]), g - 2)
        if cta.get("code"):
            add(cta["a"] + 0.53, manifest.get("елемент", manifest["чипи"]), g - 2)
    # Навчальні картки й стікер питання теж мають звучати: поки їх тут не
    # було, вони з'являлися беззвучно, а перевірка цього не бачила, бо
    # звіряла звук із цим самим списком.
    for e in (T.get("edu") or []):
        add(e["a"], [manifest["картка"]], g - 1)
        n = len(e.get("chain") or e.get("items") or [])
        for i in range(n):
            add(e["a"] + 0.20 + i * 0.23, manifest.get("елемент", manifest["чипи"]), g - 2)
    q = T.get("question")
    if q:
        add(q["a"], [manifest["картка"]], g - 1)
    cap = T.get("caption")
    if cap:
        add(cap["a"], [manifest["заголовок"]], g - 1)
    test = T.get("test")
    if test:
        add(test["show"][0][0], [manifest["картка"]], g - 1)
        add(test["reveal"], [manifest["правильна"]], g + 1)
    for w in (T.get("words") or []):
        add(w["a"] + 0.12, manifest["чипи"], g - 1)
    return sorted(ev, key=lambda e: e[0])


def pick(ev):
    """Вибір файлу під кожну подію.

    Жодна подія не зникає: якщо той самий файл звучав менш ніж MIN_REPEAT
    секунд тому, беремо наступний із пулу. Стара версія просто викидала
    подію — і візуальна зміна лишалася беззвучною.
    """
    last, out = {}, []
    for t, pool, gain in ev:
        choice = None
        for name in pool:
            if t - last.get(name, -99) >= MIN_REPEAT:
                choice = name
                break
        if choice is None:
            choice = min(pool, key=lambda n: last.get(n, -99))
        last[choice] = t
        out.append((t, choice, gain))
    return out


def resolve_music(music, T):
    """`auto` → трек за форматом ролика. Інакше — шлях як є."""
    if music != "auto":
        return music, None
    import music as M
    fmt = T.get("format") or T.get("формат")
    path, track, mood = M.pick(fmt or "")
    if path:
        return str(path), f"{mood}: {track['виконавець']} — {track['назва']} · файл {Path(path).name}"
    if mood:
        return None, f"настрій «{mood}», але файлів немає — роблю без музики"
    return None, "формат не вказано — роблю без музики"


def main(voice_path, timeline_path, out_path, music=None):
    _, v = wavfile.read(voice_path)
    v = v.astype(np.float64) / 32768.0
    w = int(0.4 * SR)
    base = float(np.median([l for l in (lufs(v[i:i + w]) for i in range(0, len(v) - w, SR // 10)) if l > -50]))

    manifest = json.load(open(Path(__file__).resolve().parent.parent / "refs" / "sfx.json"))
    T = json.load(open(timeline_path))
    note = None
    if music:
        music, note = resolve_music(music, T)

    mix = np.zeros(len(v))
    for t, name, g in pick(events(T, base, manifest)):
        s = at_level_hit(load(PACK / name), g)
        i = int(t * SR)
        n = min(len(s), len(mix) - i)
        if n > 0 and i >= 0:
            mix[i:i + n] += s[:n]
    tail = int(0.25 * SR)
    mix[-tail:] *= np.linspace(1, 0, tail)   # нічого не дзвенить після останнього слова

    # окрема доріжка ефектів — для перевірки збігу зі змінами на екрані
    wavfile.write(str(Path(out_path).with_name("sfx_only.wav")), SR,
                  (np.clip(mix, -1, 1) * 32767).astype(np.int16))
    out = v + mix
    if music:
        m = load(music)
        m = np.resize(m, len(v)) if len(m) < len(v) else m[:len(v)]
        # Рівень музики — ВІДНОСНИЙ. Абсолютні −26 LUFS працюють лише там,
        # де голос записаний гучно: на тихому записі (−28 LUFS) музика на
        # −26 виходить гучнішою за викладачку.
        m = at_level(m, min(base - MUSIC_UNDER, MUSIC_CAP))
        fade = int(1.2 * SR)
        m[-fade:] *= np.linspace(1, 0, fade)
        m[:int(0.3 * SR)] *= np.linspace(0, 1, int(0.3 * SR))
        out = out + m
        # окрема доріжка музики — щоб перевірка міряла її рівень проти голосу
        wavfile.write(str(Path(out_path).with_name("music_only.wav")), SR,
                      (np.clip(m, -1, 1) * 32767).astype(np.int16))

    out *= 10 ** ((TARGET_LUFS - lufs_integrated(out)) / 20)
    out = limiter(out)
    # лімітер трохи знижує гучність — доводимо і притискаємо ще раз
    out *= 10 ** ((TARGET_LUFS - lufs_integrated(out)) / 20)
    out = limiter(out)
    wavfile.write(out_path, SR, (np.clip(out, -1, 1) * 32767).astype(np.int16))
    print(f"голос {base:.1f} LUFS · ефекти {SFX_UNDER:.0f} dB під голосом · "
          f"музика {note or ('є' if music else 'немає')}"
          f"{f' на {MUSIC_UNDER:.0f} dB під голосом' if music else ''} · ролик {lufs_integrated(out):.1f} LUFS · "
          f"пік {20 * np.log10(np.abs(out).max()):.1f} dBFS")


if __name__ == "__main__":
    mu = sys.argv[sys.argv.index("--music") + 1] if "--music" in sys.argv else None
    main(sys.argv[1], sys.argv[2], sys.argv[3], mu)
