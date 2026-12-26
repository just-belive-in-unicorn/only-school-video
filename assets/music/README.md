# Музика

Файли сюди не комітяться (див. `.gitignore`) — вони ліцензовані.

Поклади трек у папку свого настрою:

```
assets/music/весела/Downtown Owl - Just Chillin.mp3
assets/music/глибока/ridgeclub - biting bullets.mp3
```

Скрипт шукає за **назвою треку** в імені файла, тому суфікси від сервісу («…(Epidemic).mp3») не заважають. Якщо назва у файлі інша — допиши поле `файл` у `refs/music.json`.

Перевірити, що є:

```bash
python3 scripts/music.py list
python3 scripts/music.py pick пояснення
```

Далі нічого робити не треба: `sound.py --music auto` сам визначить настрій за форматом ролика, візьме трек і змікшує його на −26 LUFS під голосом.
