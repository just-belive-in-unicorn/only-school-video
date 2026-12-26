#!/usr/bin/env bash
# ONLY SCHOOL — встановлення всього, що потрібно для монтажу.
# Запускати один раз після клонування репозиторію: bash scripts/setup.sh
set -e
echo "— системне —"
command -v ffmpeg >/dev/null || { echo "ПОТРІБЕН ffmpeg: apt install ffmpeg (або brew install ffmpeg)"; exit 1; }
command -v node >/dev/null || { echo "ПОТРІБЕН Node.js 22+"; exit 1; }
node -e 'process.exit(parseInt(process.versions.node)>=22?0:1)' || { echo "Node.js має бути 22 або новіший"; exit 1; }

echo "— Python —"
pip install --quiet --break-system-packages faster-whisper librosa opencv-python scipy numpy

echo "— Remotion (рендер оверлеїв) —"
(cd remotion && npm install --silent)

echo "— HyperFrames (каталог анімацій, перевірка розкладки, розкадровка) —"
export HYPERFRAMES_NO_TELEMETRY=1
(cd hyperframes && npm install --silent)

echo
echo "Готово. Телеметрію HyperFrames вимкнено змінною HYPERFRAMES_NO_TELEMETRY=1 —"
echo "додайте її в середовище, інакше CLI надсилає статистику використання в HeyGen."
echo
echo "Перевірка:"
echo "  python3 scripts/cut.py phrases ВІДЕО.MOV"
echo "  cd hyperframes && npx hyperframes catalog --tag=text"
