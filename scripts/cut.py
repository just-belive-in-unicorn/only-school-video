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


ONSET_UNDER = 55.0   # поріг для початку фрази: атака тиха
TAIL_UNDER = 38.0    # поріг для кінця: хвіст затухає повільно
PAUSE_UNDER = 45.0   # поріг для пошуку пауз


def silence_threshold(db, margin=None, under=None):
    """Поріг тиші.

    Самої шумової підлоги замало: якщо в записі є цифрова тиша, підлога
    падає до -120 dB, і підлога + 8 dB лишається настільки низькою, що
    будь-яке шипіння рахується мовленням, а межі сегментів розповзаються
    на сусідні фрази. Тому поріг не може бути нижчим за 45 dB під рівнем
    мовлення.
    """
    m = FLOOR_MARGIN if margin is None else margin
    speech = float(np.percentile(db, 75))
    # Один поріг не годиться на обидва краї: з порогом для атаки хвіст
    # фрази «тягнеться» ще пів секунди після останнього слова, а з порогом
    # для хвоста зрізаються м'які атаки. Відкалібровано на матеріалі школи.
    return max(noise_floor(db) + m, speech - (ONSET_UNDER if under is None else under))


def expand_to_silence(db, i0, i1, th):
    """Розсунути межі фрази до справжньої тиші.

    Головна причина обрізаних слів: поріг рахується від рівня МОВЛЕННЯ,
    а м'яка атака («е‑систент», «ж», «с») починається значно нижче за нього.
    Детектор повідомляє початок фрази пізніше, ніж вона реально почалась,
    і різ падає всередину атаки. Тому від знайденої межі йдемо назовні,
    поки рівень не впаде до справжньої тиші — порога, який дав нам
    silence_threshold, а не до порога виходу з гістерезису.
    """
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
    th_sil = silence_threshold(db)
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
                a, b = expand_to_silence(db, start, i, th_sil)
                out.append((a * WIN, b * WIN))
                on = False
            i = j - 1
        i += 1
    if on:
        a, b = expand_to_silence(db, start, n - 1, th_sil)
        out.append((a * WIN, b * WIN))
    return [(round(s, 2), round(e, 2)) for s, e in out if e - s > 0.20]


def bounds(path, index, min_gap=0.22):
    """Готові межі сегмента для ffmpeg: фраза № index із запасом."""
    ph = phrases(path, min_gap)
    s, e = ph[index]
    return round(max(s - LEAD, 0.0), 3), round(e + TAIL, 3)


def noise_floor(db):
    return float(np.percentile(db, 5))


ONSET_UNDER = 55.0   # поріг для початку фрази: атака тиха
TAIL_UNDER = 38.0    # поріг для кінця: хвіст затухає повільно
PAUSE_UNDER = 45.0   # поріг для пошуку пауз


def silence_threshold(db, margin=None, under=None):
    """Поріг тиші.

    Самої шумової підлоги замало: якщо в записі є цифрова тиша, підлога
    падає до -120 dB, і підлога + 8 dB лишається настільки низькою, що
    будь-яке шипіння рахується мовленням, а межі сегментів розповзаються
    на сусідні фрази. Тому поріг не може бути нижчим за 45 dB під рівнем
    мовлення.
    """
    m = FLOOR_MARGIN if margin is None else margin
    speech = float(np.percentile(db, 75))
    # Один поріг не годиться на обидва краї: з порогом для атаки хвіст
    # фрази «тягнеться» ще пів секунди після останнього слова, а з порогом
    # для хвоста зрізаються м'які атаки. Відкалібровано на матеріалі школи.
    return max(noise_floor(db) + m, speech - (ONSET_UNDER if under is None else under))



def snap(path, x, y, lead=LEAD, tail=TAIL):
    """Підтягнути задані межі до справжнього мовлення.

    Межі в плані ставляться вручну або з потаймінгу whisper, а він бреше
    про краї слів в обидва боки. Робимо дві різні речі:

      · якщо на краю тиша — зрізаємо її, лишаючи рівно запас lead/tail;
      · якщо край упав усередину звуку — розсуваємо назовні до тиші.

    Назовні розсуваємося ТІЛЬКИ в другому випадку, інакше межа повзе на
    сусідню фразу і тягне за собою вдихи та слова-паразити.
    """
    sr, a = audio(path)
    db = envelope(a, sr)
    th_on = silence_threshold(db, under=ONSET_UNDER)
    th_off = silence_threshold(db, under=TAIL_UNDER)
    th = th_on
    i0, i1 = int(x / WIN), min(int(y / WIN), len(db) - 1)

    if db[i0] > th:                       # початок усередині звуку
        i = i0
        lim = int(MAX_EXPAND / WIN)
        while i > 0 and i0 - i < lim and db[i - 1] > th:
            i -= 1
        a0 = max(i * WIN - lead, 0.0)
    else:                                 # на початку тиша — зрізаємо
        i = i0
        while i < i1 and db[i] < th:
            i += 1
        a0 = max(i * WIN - lead, x)

    if db[i1] > th_off:                   # кінець усередині звуку
        j = i1
        lim = int(MAX_EXPAND / WIN)
        while j < len(db) - 1 and j - i1 < lim and db[j] > th_off:
            j += 1
        b0 = j * WIN + tail
    else:
        j = i1
        while j > i and db[j] < th_off:
            j -= 1
        b0 = min(j * WIN + tail, y)

    # Чутливий поріг знаходить кімнатний тон за 0.2 с до слова, і на стику
    # двох сегментів ці запаси складаються в чутну паузу. Тому обмежуємо
    # тишу на краях: 0.14 с перед першим звуком і 0.16 с після останнього,
    # міряючи середнім порогом.
    th_mid = silence_threshold(db, under=PAUSE_UNDER)
    k = int(a0 / WIN)
    while k < i1 and db[k] < th_mid:
        k += 1
    a0 = max(a0, k * WIN - 0.14)
    k = min(int(b0 / WIN), len(db) - 1)
    while k > i0 and db[k] < th_mid:
        k -= 1
    b0 = min(b0, k * WIN + 0.16)
    return round(a0, 3), round(b0, 3)


def split_pauses(path, x, y, min_len=PAUSE, keep=KEEP):
    """Поділити сегмент на шматки, прибравши внутрішні паузи.

    Повертає [(in, out)] — межі, які лишаються. Пауза довша за min_len
    замінюється на keep секунд тиші: шматок до неї закінчується через
    keep/2 після останнього звуку, наступний починається за keep/2 до
    першого. Жодна межа не падає всередину слова, бо всі вони — в тиші.
    """
    sr, a = audio(path)
    db = envelope(a, sr)
    th = silence_threshold(db, under=PAUSE_UNDER)
    i0, i1 = int(x / WIN), min(int(y / WIN), len(db) - 1)
    out, start, i = [], i0, i0
    half = keep / 2
    # тишу на самих краях вікна не чіпаємо — це робота snap(); інакше
    # м'яка атака першого слова вважається паузою і зрізається
    first = i0
    while first < i1 and db[first] < th:
        first += 1
    last = i1
    while last > first and db[last] < th:
        last -= 1
    i = first
    while i < last:
        if db[i] < th:
            j = i
            while j < last and db[j] < th:
                j += 1
            if (j - i) * WIN > min_len:
                out.append((round(start * WIN, 3), round(i * WIN + half, 3)))
                start = j
                start = int(max(j * WIN - half, 0) / WIN)
            i = j
        else:
            i += 1
    out.append((round(start * WIN, 3), round(y, 3)))
    if out:
        out[0] = (round(x, 3), out[0][1])
    return [(a_, b_) for a_, b_ in out if b_ - a_ > 0.25]


def pauses(path, min_len=PAUSE):
    """Справжні паузи: тиша на рівні шумової підлоги.

    Поріг рахуємо від шумової підлоги, а не від мовлення — інакше детектор
    ловить затухання слів і змовкаючі приголосні («або», «партиципал»)
    і їх «вирізання» ламає слова.
    """
    sr, a = audio(path)
    db = envelope(a, sr)
    th = silence_threshold(db, margin=6, under=PAUSE_UNDER)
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


def refine(plan, cut_audio, src_name, words=None, min_cut=0.12):
    """Додати в план паузи, які стало видно вже на змонтованому звуку.

    Пороги рахуються від самого матеріалу, а нарізка матеріал міняє: прибрали
    довгі паузи — медіана мовлення й шумова підлога поїхали, і детектор бачить
    те, чого не бачив на цілому файлі. Тому прибирання пауз повторюємо, доки
    детектор не скаже «немає».
    """
    found = pauses(cut_audio)
    if not found:
        return plan, []
    # межі сегментів у часі ЗМОНТОВАНОГО ролика
    cum, marks = 0.0, []
    for r in plan:
        marks.append((cum, cum + (float(r[3]) - float(r[2])), float(r[2])))
        cum += float(r[3]) - float(r[2])
    # Детектор пауз має нижчу планку (-45 dB від мовлення), ніж перевірка
    # меж (-55). Якщо гнати ітерацію до його мовчання, він починає різати
    # м'які атаки й хвости слів — те саме «занадто обрізано». Тому кожну
    # знайдену паузу звіряємо зі СТРОГИМ порогом тиші на вихідному звуці.
    # Міряємо в ТОМУ САМОМУ звуці, де паузу знайдено (змонтованому), а не
    # у вихіднику: пороги рахуються від матеріалу, і на різних файлах вони
    # різні — перевірка мірила б не те, що знайшла.
    sr, a0 = audio(cut_audio)
    db = envelope(a0, sr)
    th = silence_threshold(db)

    def silent_run(t0, t1):
        """Найдовший суцільний відрізок тиші всередині [t0, t1]."""
        i0, i1 = int(t0 / WIN), min(int(t1 / WIN) + 1, len(db))
        best = (0, 0)
        s = None
        for i in range(i0, i1):
            if db[i] <= th:
                if s is None:
                    s = i
            else:
                if s is not None and i - s > best[1] - best[0]:
                    best = (s, i)
                s = None
        if s is not None and i1 - s > best[1] - best[0]:
            best = (s, i1)
        return best[0] * WIN, best[1] * WIN

    def truly_silent(t0, t1):
        i0, i1 = int(t0 / WIN), max(int(t1 / WIN), int(t0 / WIN) + 1)
        seg = db[i0:min(i1, len(db))]
        return len(seg) > 0 and float(seg.max()) <= th

    cuts = []
    for a, d in found:
        b = a + d
        for c0, c1, x in marks:
            if c0 <= a < c1:
                if truly_silent(a, min(b, c1)):
                    x0, x1 = x + (a - c0), x + (min(b, c1) - c0)
                    # Ріжемо рівно по СУЦІЛЬНІЙ тиші всередині паузи, із
                    # запасом на хвіст попереднього слова і на атаку
                    # наступного. Розмітку whisper тут не питаємо: вона
                    # ставить початок слова зарано, і через це блокувала
                    # різи в справжніх проміжках. Що звучить — вирішує звук.
                    r0, r1 = silent_run(a, min(b, c1))
                    if r1 - r0 < min_cut + LEAD + TAIL:
                        break
                    x0 = x + (r0 + TAIL - c0)
                    x1 = x + (r1 - LEAD - c0)
                    # Беремо ПЕРЕТИН двох свідчень: суцільної тиші за енергією
                    # і проміжку між словами за розміткою. Де вони згодні —
                    # різати безпечно; де ні — не ріжемо взагалі. Коштує це
                    # кількох десятих секунди пауз, зате жодного обрізаного
                    # слова, а саме на обрізані слова скарга болючіша.
                    if words:
                        for w0, w1, _ in words:
                            if w0 < x1 and w1 > x0:
                                if w0 <= x0:
                                    x0 = max(x0, w1)
                                else:
                                    x1 = min(x1, w0)
                    if x1 - x0 >= min_cut:
                        cuts.append((x0, x1))
                break
    out = []
    for r in plan:
        x, y = float(r[2]), float(r[3])
        pieces = [(x, y)]
        for ca, cb in cuts:
            nxt = []
            for px, py in pieces:
                if ca > px and cb < py:
                    nxt += [(px, ca), (cb, py)]
                else:
                    nxt.append((px, py))
            pieces = nxt
        for px, py in pieces:
            if py - px > 0.25:
                out.append([len(out), src_name, round(px, 3), round(py, 3)])
    return out, cuts


def check_plan(plan_path, words_path, audio_path=None):
    """Перевірка плану нарізки перед рендером.

    Вирішує ЗВУК, а не розмітка whisper. Whisper інколи розтягує слово на
    дві-три секунди, накриваючи ним справжню паузу: на цьому матеріалі він
    дав «української» 2.6 с і забракував три чисті межі поспіль. Тому його
    підозра підтверджується лише тоді, коли в цій точці рівень вищий за
    поріг тиші. Без audio_path перевірка лишається старою, суто за словами.
    """
    plan = json.load(open(plan_path))
    words = json.load(open(words_path))
    db = th = None
    if audio_path:
        sr, a = audio(audio_path)
        db = envelope(a, sr)
        th = silence_threshold(db)
    bad = []
    for row in plan:
        n, f, x, y = row[0], row[1], row[2], row[3]
        ws = words.get(f, [])
        for label, t in (("початок", x), ("кінець", y)):
            hit = inside_word(t, ws)
            if not hit:
                continue
            if db is not None:
                i = min(int(t / WIN), len(db) - 1)
                if db[i] <= th:        # у цій точці справжня тиша
                    continue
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
    elif mode == "snap":
        a, b = snap(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]))
        print(f"{a} {b}")
    elif mode == "plan":
        bad = check_plan(sys.argv[2], sys.argv[3],
                         sys.argv[4] if len(sys.argv) > 4 else None)
        print("\n".join(bad) if bad else "усі межі чисті")
        sys.exit(1 if bad else 0)
