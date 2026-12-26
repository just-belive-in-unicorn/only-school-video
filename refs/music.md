# Фонова музика

Список треків — `refs/music.json`, звідти його читають скрипти. Нижче те саме для людини.

## Рівні

| | значення |
|---|---|
| музика під голосом | **−26 LUFS** |
| вхід | 0.3 с наростання |
| затухання в кінці | **1.2 с** |
| ролик загалом | −14…−12 LUFS, лімітер 0.95 |
| пік | не вище −0.3 dBFS |

Якщо після додавання музики доводиться піднімати голос — музика завелика, а не голос малий.

## Коли музика потрібна

- **Суто розмовне відео** — так, тримає темп.
- **Діалог, скетч, опитування** — тихіше або без музики: два голоси вже дають динаміку.
- **Хук перші 1–2 с** — музика входить одразу.
- Ролик коротший за 12 с — без музики.
- Відео, де важливий звук із кадру (маркер по дошці, реакція) — без музики.

## Настрій за форматом

| формат | настрій |
|---|---|
| скетч | весела |
| пояснення | стильна |
| розбір тесту | глибока |
| опитування | енергійна |
| лайфхак | енергійна |
| заклик, підсумки | мотивуюча |

## Треки

### Енергійна
Лайфхаки, швидкі розбори, високий темп мовлення.

| трек | виконавець | тривалість |
|---|---|---|
| Touch | Adam Swim | 3:48 |
| 50//50 | Vantage | 4:07 |
| Everyday People | Prok & Fitch | 2:46 |
| Gotta Go Home (Club Mix) | Boney M. | 4:26 |
| Soulful Strut | Shogo Hamada & The J.S. Inspirations | 3:16 |
| Sun My Sweet Sun | Red Axes | 5:32 |

### Глибока
Серйозна тема, розбір помилки, «чому це важливо».

| трек | виконавець | тривалість |
|---|---|---|
| Extraordinary Moment | Chilløut, Soul Frequency, D'Michel leb | — |
| biting bullets | ridgeclub | 2:30 |
| hummingbird | hiræth, énouement | — |
| Liora | Jason Fervento | 2:— |
| Apocalypse (Slowed + Reverb) | cloud9ine | 6:35 |
| silent nights | ByErik | 1:50 |

### Стильна
Іміджеві ролики, бекстейдж, спокійна подача.

| трек | виконавець | тривалість |
|---|---|---|
| Static Alliances | promptgenix | 3:06 |
| I dropped the bottle | Beaks | 2:42 |
| Soul Food | Ruck P | 3:35 |
| A sprinkle of happiness | asa palette cafe | 2:— |
| Japanese Flute Beat | Prod By BK | 2:11 |
| 夢の続き -Instrumental- | EVISBEATS | 4:35 |

### Класична
Складна тема, де потрібен академічний тон.

| трек | виконавець | тривалість |
|---|---|---|
| Nocturne Op. 9 No. 2 | Frédéric Chopin, Pio Palumbo | — |
| Act II: Marzipan | George Balanchine's The Nutcracker | — |
| Living in the Dark | Myuu | 2:31 |
| Twin Peaks Theme (Instrumental) | Angelo Badalamenti | — |
| Creepy Simple Horror Background Ambience | Zé Maré | 3:11 |
| The Blue Danube Waltz | Royal Symphony Orchestra | 7:28 |

### Мотивуюча
Про вступ, бали, результат, фінальні заклики.

| трек | виконавець | тривалість |
|---|---|---|
| The Winner Takes It All (Arr. C. Davis for Orchestra) | Philharmonia Orchestra | — |
| Ungewiss (Live) | Florian Christl, The Modern String Quintet | — |
| Divenire | Ludovico Einaudi | 6:43 |
| Ethereal (Live Strings Version) | Txmy, Freya Ridings | 2:48 |
| Cornfield Chase | Hans Zimmer | 2:07 |
| No Time for Caution | Hans Zimmer | 4:07 |

### Весела
Скетчі, меми, легкі формати.

| трек | виконавець | тривалість |
|---|---|---|
| Just Chillin' | Downtown Owl | 2:31 |
| Rasputin (Instrumental) | Boney M. | 4:41 |
| Monkeys Spinning Monkeys | Kevin MacLeod | 2:06 |
| Sneaky Sneaky | Gold-Tiger | 1:49 |
| hungry cat | Carpe, sakuracloud | — |
| fish song | Tenorio S. | 1:04 |

## Рівень — відносний, не абсолютний

Музика ставиться **на 22 dB тихіше за голос викладачки**, а не на фіксовані −26 LUFS. Абсолютна цифра працює лише там, де голос записаний гучно: на тихому записі (−28 LUFS) музика на −26 виходить **гучнішою за викладачку**. Стеля −26 LUFS лишається як запобіжник для гучних записів.

**Рівень міряється по всьому треку, із гейтом** — не по перших секундах. Трек із тихим вступом чи наростанням інакше отримує стільки ж dB угору, скільки мав отримати вниз: на перевірці це дало +17.4 dB, музика пішла врівень із голосом. Для одноразових звукових ефектів навпаки — там міряється атака, бо ефект чути за нею, а не за середнім по файлу.

Перевірка `verify.py` міряє окрему доріжку `music_only.wav` проти голосу й падає, якщо відрив менший за 20 dB.

## Музика підставляється сама

Нічого вказувати в замовленні не треба. Клод бере **формат** ролика, за ним визначає **настрій**, бере з нього трек і мікшує на на 22 dB тихіше за голос:

```bash
python3 scripts/sound.py voice.wav timeline.json final.wav --music auto
```

Щоб це працювало, трек має лежати файлом у `assets/music/<настрій>/`. Скрипт шукає за **назвою треку** в імені файла, тож суфікси від сервісу не заважають.

```bash
python3 scripts/music.py list            # що вже є
python3 scripts/music.py pick пояснення  # який трек візьметься
```

Файлів під настрій немає — Клод робить ролик **без музики** і прямо каже про це в звіті, а не мовчить.

**Треки з бібліотеки Instagram файлами не стають.** Вони накладаються всередині застосунку й у наш експорт не потрапляють. Щоб музика була в самому файлі й однаково звучала в TikTok і YouTube, потрібні ліцензовані файли — Epidemic Sound, Artlist, Uppbeat. Список вище тоді лишається як орієнтир настрою: під кожен рядок добираємо ліцензований аналог.
