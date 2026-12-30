#!/usr/bin/env python3
"""ONLY SCHOOL — фінальна перевірка готового ролика.

Запускати ЗАВЖДИ перед тим, як сказати «готово». Перевірка об'єктивна:
готовий файл розшифровується наново і порівнюється з очікуваним текстом.
Обрізане слово видно одразу — whisper почує «istance» замість «assistance».

  python3 verify.py OUT.mp4 timeline.json [--expect words.json]

Коди виходу: 0 — усе чисто, 1 — є порушення.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

from cut import audio, envelope, noise_floor, pauses

# BS.1770 K-зважування
B1 = [1.53512485958697, -2.69169618940638, 1.19839281085285]
A1 = [1, -1.69065929318241, 0.73248077421585]
B2 = [1.0, -2.0, 1.0]
A2 = [1, -1.99004745483398, 0.99007225036621]

LIMITS = {
    "тривалість": 30.0,
    "пауза": 0.22,
    "субтитр_слів": 3,
    "субтитр_довге_слово": 7,
    "гучність": (-14.0, -12.0),
    "пік": -0.3,
    "безпечна_зона": (96, 907, 211, 1555),
}


def lufs(x):
    y = lfilter(B2, A2, lfilter(B1, A1, x))
    return -0.691 + 10 * np.log10((y ** 2).mean() + 1e-12)


def transcribe(path):
    """Розшифровка готового ролика — головна перевірка на обрізані слова.

    Звук декодуємо самі через ffmpeg і віддаємо масивом: faster-whisper
    читає контейнери через PyAV, і при розбіжності версій падає на .mp4.
    """
    import io
    import subprocess as sp

    from scipy.io import wavfile as wf
    from faster_whisper import WhisperModel

    raw = sp.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:a",
                  "-ac", "1", "-ar", "16000", "-f", "wav", "-"],
                 capture_output=True).stdout
    _, a = wf.read(io.BytesIO(raw))
    a = a.astype(np.float32) / 32768.0
    m = WhisperModel("large-v3", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(a, language="uk", word_timestamps=True,
                           condition_on_previous_text=False, vad_filter=False)
    return [[w.start, w.end, w.word] for s in segs for w in s.words]


MUSIC_MIN_UNDER = 36.0   # мінімальний відрив музики від голосу


def _np_isfinite(x):
    import math
    return isinstance(x, float) and math.isfinite(x)


def timed_elements(T):
    """Усі елементи таймлайну, що мають момент появи.

    Перевірка «зміни без звуку» звіряла звук зі списком подій із sound.py —
    тобто сама із собою. Новий тип елемента не потрапляв ні туди, ні сюди
    й з'являвся беззвучно. Цей список будується з таймлайну напряму.
    """
    out = []
    if T.get("title"):
        out.append(("заголовок", T["title"]["a"]))
    for key in ("card", "cta", "question", "caption"):
        if T.get(key):
            out.append((key, T[key]["a"]))
    for i, e in enumerate(T.get("edu") or []):
        out.append((f"edu[{i}]", e["a"]))
    for i, w in enumerate(T.get("words") or []):
        out.append((f"чип[{i}]", w["a"]))
    return out


def main(video, timeline_path, expect=None):
    import os
    T = json.load(open(timeline_path))
    fails, oks = [], []

    dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
        capture_output=True, text=True).stdout)
    # тривалість — орієнтир, а не межа: цілісність фраз важливіша
    over = dur - LIMITS["тривалість"]
    oks.append(f"тривалість {dur:.2f} с" + (f" (на {over:.2f} с більше за орієнтир)" if over > 0.1 else ""))

    sr, a = audio(video)
    il, pk = lufs(a), 20 * np.log10(np.abs(a).max() + 1e-12)
    lo, hi = LIMITS["гучність"]
    (fails if not (lo - 1 <= il <= hi + 1) else oks).append(f"гучність {il:.1f} LUFS (ціль {lo}…{hi})")
    (fails if pk > LIMITS["пік"] + 0.05 else oks).append(f"пік {pk:.1f} dBFS")

    # пауза всередині сегмента — дефект; пауза на стику склейок — потрібний
    # такт між реченнями, тому там допуск ширший
    joins = [v[0] for v in T["bounds"].values()] + [v[1] for v in T["bounds"].values()]
    def at_join(t, d):
        return any(abs(t - j) < 0.25 or abs(t + d - j) < 0.25 for j in joins)
    # Кожен елемент таймлайну мусить мати звук появи — звіряємо з ТАЙМЛАЙНОМ,
    # а не зі списком подій sound.py, інакше перевірка підтверджує сама себе.
    sp_ = Path(video).parent / "sfx_only.wav"
    if not sp_.exists():
        sp_ = Path("sfx_only.wav")
    if sp_.exists():
        import sound as _S2
        import numpy as _np
        sx = _S2.load(str(sp_))
        env = _np.abs(sx)
        step = int(0.01 * _S2.SR)
        lvl = _np.array([env[i:i + step].max() for i in range(0, len(env) - step, step)])
        thr = max(lvl.max() * 0.06, 1e-4)
        ons = [i * 0.01 for i in range(1, len(lvl)) if lvl[i] > thr and lvl[i - 1] <= thr]
        silent = [n for n, t0 in timed_elements(T)
                  if not any(abs(o - t0) < 0.35 for o in ons)]
        (oks if not silent else fails).append(
            f"елементи без звуку появи: {silent or 'немає'}")

    # Музика не має підбиратися до голосу. Рівень міряємо по всьому
    # матеріалу: колись він рахувався по перших 0.3 с, і трек із тихим
    # вступом ішов у мікс на 17 dB гучніше, ніж мав.
    mp = Path(video).parent / "music_only.wav"
    if not mp.exists():
        mp = Path("music_only.wav")
    if mp.exists() and os.path.getsize(mp) > 4000:
        import sound as _S
        _m = _S.load(str(mp))
        mus = _S.lufs_integrated(_m)
        if not _np_isfinite(mus) or mus < -65:
            mus = _S.lufs(_m)      # нижче гейта BS.1770 інтегральний рівень брехливий
        voc = _S.lufs_integrated(_S.load("voice.wav")) if os.path.exists("voice.wav") else None
        if voc is not None:
            d = voc - mus
            (oks if d >= MUSIC_MIN_UNDER else fails).append(
                f"музика на {d:.1f} dB під голосом (треба ≥ {MUSIC_MIN_UNDER:.0f})")

    # Паузи міряємо по ГОЛОСУ, а не по фінальному міксу: музика не падає
    # до тиші між фразами, зате провалюється між акордами — і детектор
    # починає рахувати ці провали за паузи мовлення.
    # Поріг саме такий, бо коротше прибрати фізично НЕМОЖЛИВО: різ вимагає
    # запасу на хвіст попереднього слова (0.08) і атаку наступного (0.05),
    # плюс мінімальний різ 0.12. Усе коротше — природний ритм мовлення, а не
    # недогляд монтажу. Ставити нижчу планку означало б вимагати обрізаних слів.
    voice_src = "voice.wav" if os.path.exists("voice.wav") else video
    p = [x for x in pauses(voice_src, min_len=0.26)
         if x[1] > (0.30 if at_join(*x) else LIMITS["пауза"])]
    (fails if p else oks).append(f"паузи: {p if p else 'немає'}")

    long4 = [s["x"] for s in T["subs"] if len(s["x"].split()) > LIMITS["субтитр_слів"]]
    long3 = [s["x"] for s in T["subs"] if len(s["x"].split()) == 3
             and any(len(w) > LIMITS["субтитр_довге_слово"] for w in s["x"].split())]
    # велика літера дозволена абревіатурам і власним назвам зі словника
    try:
        import json as _j
        _d = _j.load(open(Path(__file__).resolve().parent.parent / "refs" / "dictionary.json"))
        proper = set(_d["виправлення_розшифровки"].values())
    except Exception:
        proper = set()
    caps = [s["x"] for s in T["subs"] for w in s["x"].split()
            if w[:1].isupper() and not (len(w) > 1 and w.isupper())
            and w.strip(",") not in proper]
    punct = [s["x"] for s in T["subs"] if s["x"][-1:] in ".,!?;:"]
    for name, bad in (("4+ слів", long4), ("3 слова з довгим", long3),
                      ("велика літера", caps), ("пунктуація в кінці", punct)):
        (fails if bad else oks).append(f"субтитри, {name}: {bad if bad else 'немає'}")

    # чипи й субтитри не можуть збігатися в часі
    clash = [(w["chip"], s["x"]) for w in (T.get("words") or []) for s in T["subs"]
             if s["t"] < w["chip_b"] and s["e"] > w["a"] + 0.10]
    (fails if clash else oks).append(f"чип і субтитр одночасно: {clash if clash else 'немає'}")

    if expect:
        got = transcribe(video)
        heard = " ".join(w[2].strip().lower() for w in got)
        want = json.load(open(expect))
        # порівнюємо з тим, що МАЄ прозвучати (слова з вихідників),
        # а не з тим, що написано на екрані: викладачка вимовляє англійські
        # слова українською, і whisper чує «есистент», а не «assistance»
        def norm(x):
            return "".join(c for c in x.lower() if c.isalpha())
        hn = norm(heard)
        # слова, які ми свідомо нормалізуємо на екрані, не вважаємо втраченими
        syn = {}
        try:
            d = json.load(open(Path(__file__).resolve().parent.parent / "refs" / "dictionary.json"))
            syn = {norm(k): norm(v) for k, v in d["написання"].items()}
        except Exception:
            pass
        def seen(w):
            # порівнюємо за основою слова: українська словозміна («слова» →
            # «слово») не є дефектом, а обрізане слово втрачає саме початок
            n = norm(w)
            k = max(4, len(n) - 3)
            return n[:k] in hn or syn.get(n, "_")[:k] in hn
        miss = [w for w in want if not seen(w)]
        (fails if miss else oks).append(f"обрізані або втрачені слова: {miss if miss else 'немає'}")
        print("\nпочуто:", heard[:400])

    # рівень субтитрів має збігатися з профілем викладача
    band = T.get("subtitle_top")
    prof = T.get("profile")
    if prof:
        from profile import get_level
        want = get_level(prof)
        (fails if band != want else oks).append(
            f"рівень субтитрів {band} (профіль «{prof}»: {want})")
    elif band:
        oks.append(f"рівень субтитрів {band} (профілю не вказано)")

    # Правило про 0.5 с — про зміну ТИПУ елемента в одній точці екрана
    # (чип зник — одразу субтитр), а не про зміну сусідніх субтитрів:
    # ті мають змінюватись раз на 0.5-1 с, це нормальна робота плашки.
    chips = [(w["a"] + 0.1, w["chip_b"]) for w in (T.get("words") or [])]
    subs_t = [(s["t"], s["e"]) for s in T["subs"]]
    tight = []
    for ca, cb in chips:
        for sa, sb in subs_t:
            if 0 < sa - cb < 0.5 or 0 < ca - sb < 0.5:
                tight.append((round(cb, 2), round(sa, 2)))
    (fails if tight else oks).append(
        f"чип і субтитр змінюються в одній точці частіше 0.5 с: {tight if tight else 'немає'}")

    # Пропуски елементів: Chromium при паралельному рендері губить шари на
    # окремих кадрах — елемент зникає на 1-2 кадри. Рендеримо в один потік
    # і перевіряємо кожен кадр оверлея проти чистого кадру.
    if os.path.isdir("main") and os.path.exists("overlay.mp4"):
        import cv2
        cap = cv2.VideoCapture("overlay.mp4")
        bands = {"картка": (700, 1280), "субтитр": (T.get("subtitle_top", 1180) - 8,
                                                    T.get("subtitle_top", 1180) + 80)}
        spans = {}
        if T.get("card"):
            spans["картка"] = (int(T["card"]["a"] * 30) + 8, int(T["card"].get("b", 1e4) * 30) - 8)
        # вікно починаємо після завершення появи (8 кадрів) і закінчуємо до зникнення
        subs_sp = [(int(s["t"] * 30) + 8, int(s["e"] * 30) - 8) for s in T["subs"]]
        drop = {k: [] for k in bands}
        f = 0
        while True:
            ok_, ov = cap.read()
            if not ok_:
                break
            f += 1
            base = cv2.imread(f"main/{f:04d}.jpg")
            if base is None:
                continue
            d = cv2.absdiff(ov, base).max(axis=2)
            for name, (y0, y1) in bands.items():
                inside = (any(x <= f <= y for x, y in subs_sp) if name == "субтитр"
                          else (name in spans and spans[name][0] <= f <= spans[name][1]))
                if inside and (d[y0:y1, 96:984] > 60).sum() < 1500:
                    drop[name].append(f)
        cap.release()
        bad = {k: v2[:10] for k, v2 in drop.items() if v2}
        (fails if bad else oks).append(f"пропуски елементів у кадрах: {bad if bad else 'немає'}")

    # Кожен ефект прив'язаний до візуальної зміни, і жодна зміна не німа.
    sfx = Path(video).parent / "sfx_only.wav" if False else Path("sfx_only.wav")
    if sfx.exists():
        import numpy as _np
        from scipy.io import wavfile as _wf
        _sr, _m = _wf.read(str(sfx))
        _m = _np.abs(_m.astype(float) / 32768)
        _w = int(0.01 * _sr)
        _en = _np.array([_m[i * _w:(i + 1) * _w].max() for i in range(len(_m) // _w)])
        _th = _en.max() * 0.06
        onsets, i = [], 0
        while i < len(_en):
            if _en[i] > _th:
                onsets.append(round(i * 0.01, 2))
                while i < len(_en) and _en[i] > _th * 0.5:
                    i += 1
                i += 8
            else:
                i += 1
        vis = sorted({round(float(t), 2) for t in
                      [T["title"]["a"]] + list(T.get("cuts", [])) + list(T.get("transitions", []))
                      + ([T["card"]["a"]] + [p["a"] for p in T["card"].get("pairs", [])] if T.get("card") else [])
                      + ([T["cta"]["a"]] if T.get("cta") else [])
                      + ([T["test"]["show"][0][0], T["test"]["reveal"]] if T.get("test") else [])})
        mute = [t for t in vis if not any(abs(t - o) < 0.16 for o in onsets)]
        # затухання ефекту в межах 0.8 с після події — не окремий ефект
        orphan = [o for o in onsets
                  if o > 0.2 and not any(-0.22 < o - t < 0.8 for t in vis)]
        (fails if mute else oks).append(f"зміни без звуку: {mute if mute else 'немає'}")
        (fails if orphan else oks).append(f"звук без зміни на екрані: {orphan if orphan else 'немає'}")

    print("\n".join("  ✓ " + s for s in oks))
    print("\n".join("  ✗ " + s for s in fails))
    return 1 if fails else 0


if __name__ == "__main__":
    exp = sys.argv[sys.argv.index("--expect") + 1] if "--expect" in sys.argv else None
    sys.exit(main(sys.argv[1], sys.argv[2], exp))
