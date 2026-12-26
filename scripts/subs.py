#!/usr/bin/env python3
"""ONLY SCHOOL — складання субтитрів із розшифровки.

Правила зібрані тут в одному місці, щоб не відтворювати їх щоразу наново:

  · 2–3 слова на плашку, строго один рядок;
  · якщо в групі слово довше за 7 символів — максимум 2 слова;
  · малими літерами; капсом лише абревіатури (від двох літер);
  · без крапок, ком і знаків питання в кінці рядка;
  · прийменники й сполучники не лишаються в хвості групи;
  · службове слово ніколи не стоїть окремою плашкою;
  · останній субтитр сегмента не закінчується службовим словом;
  · написання — з refs/dictionary.json;
  · субтитр не перетинає межу сегмента і не має від'ємної тривалості.

  python3 subs.py words.json plan.json [out.json]

plan.json — список [номер, файл, in, out, швидкість] у часі вихідника.
"""
import json
import sys
from pathlib import Path

DICT = Path(__file__).resolve().parent.parent / "refs" / "dictionary.json"
LONG = 7
GAP = 0.24      # пауза, що розриває фразу
MIN_DUR = 0.20  # коротші плашки не показуємо
PAD = 0.06      # скільки тримати плашку після останнього слова

STOP = {
    "в", "у", "на", "з", "зі", "із", "від", "до", "і", "й", "а", "та", "що",
    "це", "не", "по", "за", "про", "але", "ж", "як", "або", "після", "перед",
    "через", "між", "то", "бо", "щоб", "ще", "вже",
}


def load_fixes():
    try:
        d = json.load(open(DICT))["виправлення_розшифровки"]
        return {k.lower(): v for k, v in d.items() if not k.startswith("_")}
    except Exception:
        return {}


def lower_first(w):
    """Капс лишаємо тільки абревіатурам — від двох літер.
    Односимвольні «А», «І», «У» — це слова, а не абревіатури."""
    if len(w) > 1 and w.isupper():
        return w
    return w[0].lower() + w[1:] if w[:1].isupper() else w


def clean(token, fixes, next_token=""):
    """Кома між переліченими числівниками лишається: «2, 3, 4» читається,
    «2 3 4» — ні. Значення зі словника остаточні й регістру не змінюють."""
    t = token.strip()
    keep_comma = t.endswith(",") and t[:-1].isdigit() and next_token.strip(" ,").isdigit()
    t = t.strip(",.?!;:–—-")
    if not t:
        return ""
    if t.lower() in fixes:
        return fixes[t.lower()] + ("," if keep_comma else "")
    return lower_first(t) + ("," if keep_comma else "")


def group(words):
    """2–3 слова, з урахуванням довгих слів і без сиріт."""
    long_in = lambda g: any(len(z[2]) > LONG for z in g)
    out, cur = [], []
    for w in words:
        trial = cur + [w]
        cap = 2 if long_in(trial) or len(" ".join(z[2] for z in trial)) > 15 else 3
        if len(trial) > cap:
            out.append(cur)
            cur = [w]
        else:
            cur = trial
    if cur:
        if len(cur) == 1 and out and len(out[-1]) < 3 and not long_in(out[-1] + cur):
            out[-1] += cur
        else:
            out.append(cur)
    return out


def tidy(groups):
    """Службові слова: не в хвості групи й ніколи окремою плашкою.
    Працює ТІЛЬКИ в межах одного сегмента — інакше слово переїжджає
    в інший кадр і дублюється."""
    g = [list(x) for x in groups]
    # службове слово з хвоста — у наступну групу
    for i in range(len(g) - 1):
        if len(g[i]) > 1 and g[i][-1][2].lower() in STOP:
            cand = [g[i][-1]] + g[i + 1]
            cap = 2 if any(len(z[2]) > LONG for z in cand) else 3
            if len(cand) <= cap:
                g[i + 1] = cand
                g[i] = g[i][:-1]
    # одиночне службове слово приєднуємо до сусіда
    out = []
    for grp in g:
        if not grp:
            continue
        if len(grp) == 1 and grp[0][2].lower() in STOP and out:
            out[-1] = out[-1] + grp
        else:
            out.append(grp)
    # останній субтитр сегмента не закінчується службовим словом
    if out and len(out[-1]) > 1 and out[-1][-1][2].lower() in STOP:
        out[-1] = out[-1][:-1]
    return [x for x in out if x]


def build(words_path, plan_path, out_path=None):
    W = json.load(open(words_path))
    plan = json.load(open(plan_path))
    fixes = load_fixes()
    subs, bounds, cum = [], {}, 0.0

    for row in plan:
        n, f, x, y, sp = row[0], row[1], float(row[2]), float(row[3]), float(row[4])
        dur = (y - x) / sp
        bounds[str(n)] = [round(cum, 3), round(cum + dur, 3)]

        inside = [w for w in W[f] if w[1] > x + 0.02 and w[0] < y - 0.02]
        raw = [[max(w[0], x), min(w[1], y),
                clean(w[2], fixes, inside[i + 1][2] if i + 1 < len(inside) else "")]
               for i, w in enumerate(inside)]
        raw = [w for w in raw if w[2]]

        if raw:
            phrases, cur = [], [raw[0]]
            for a, b in zip(raw, raw[1:]):
                if b[0] - a[1] > GAP:
                    phrases.append(cur)
                    cur = [b]
                else:
                    cur.append(b)
            phrases.append(cur)

            groups = []
            for p in phrases:
                groups += group(p)
            for grp in tidy(groups):
                t0 = cum + (grp[0][0] - x) / sp
                t1 = cum + (grp[-1][1] - x) / sp + PAD
                t0 = max(t0, cum)                       # не раніше початку сегмента
                t1 = min(t1, cum + dur)                 # не пізніше кінця сегмента
                if t1 - t0 >= MIN_DUR:
                    subs.append({"t": round(t0, 2), "e": round(t1, 2),
                                 "x": " ".join(z[2] for z in grp)})
        cum += dur

    # жодних накладань і від'ємних тривалостей
    subs.sort(key=lambda s: s["t"])
    for a, b in zip(subs, subs[1:]):
        a["e"] = min(a["e"], b["t"] - 0.01)
    subs = [s for s in subs if s["e"] - s["t"] >= MIN_DUR]

    res = {"bounds": bounds, "subs": subs, "total": round(cum, 3)}
    if out_path:
        json.dump(res, open(out_path, "w"), ensure_ascii=False, indent=0)
    return res


def check(res):
    """Те, що має бути порожнім перед рендером."""
    s = res["subs"]
    return {
        "4+ слів": [x["x"] for x in s if len(x["x"].split()) > 3],
        "3 з довгим словом": [x["x"] for x in s if len(x["x"].split()) == 3
                              and any(len(w) > LONG for w in x["x"].split())],
        "службове окремо": [x["x"] for x in s if len(x["x"].split()) == 1
                            and x["x"].lower() in STOP],
        # велика літера дозволена абревіатурам і власним назвам зі словника
        "велика літера": [x["x"] for x in s for w in x["x"].split()
                          if w[:1].isupper() and not (len(w) > 1 and w.isupper())
                          and w.strip(",") not in set(load_fixes().values())],
        "пунктуація в кінці": [x["x"] for x in s if x["x"][-1:] in ".!?;:"
                               or (x["x"][-1:] == "," and not x["x"].split()[-1][:-1].isdigit())],
        "подвійні пробіли": [x["x"] for x in s if "  " in x["x"]],
        "від'ємна тривалість": [x["x"] for x in s if x["e"] <= x["t"]],
        "повтор слова підряд": [x["x"] for x in s
                                if any(a == b for a, b in zip(x["x"].split(), x["x"].split()[1:]))],
    }


if __name__ == "__main__":
    r = build(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    for s in r["subs"]:
        print(f'  {s["t"]:5.2f}–{s["e"]:5.2f}   {s["x"]}')
    print(f'\nвсього {r["total"]:.2f} с, {len(r["subs"])} субтитрів\n')
    for k, v in check(r).items():
        print(f'  {"✓" if not v else "✗"} {k}: {v if v else "немає"}')
