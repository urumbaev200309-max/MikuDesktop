#!/usr/bin/env bash
# Сборка MikuDesktop.app (запускать на Mac; для Intel и Apple Silicon собирай на соответствующем Mac)
set -e; cd "$(dirname "$0")"
python3 -m venv .buildenv
.buildenv/bin/pip install -U pip -r requirements.txt pyinstaller
.buildenv/bin/pyinstaller --noconfirm --windowed --name MikuDesktop --osx-bundle-identifier com.miku.desktop \
  --add-data "assets:assets" --collect-submodules pynput \
  --hidden-import pynput.keyboard._darwin --hidden-import pynput.mouse._darwin --hidden-import pynput._util.darwin main.py
/usr/libexec/PlistBuddy -c "Add :LSUIElement bool true" dist/MikuDesktop.app/Contents/Info.plist 2>/dev/null || true
codesign --force --deep -s - dist/MikuDesktop.app   # ad-hoc подпись: разрешения macOS привязываются к приложению
echo "Готово: dist/MikuDesktop.app"
