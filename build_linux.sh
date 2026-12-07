#!/usr/bin/env bash
set -e; cd "$(dirname "$0")"
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pyinstaller
.venv/bin/pyinstaller --noconfirm --windowed --name MikuDesktop --add-data "assets:assets" main.py
echo "Готово: dist/MikuDesktop/MikuDesktop"
