@echo off
cd /d "%~dp0"
py -3 -m venv .venv && .venv\Scripts\pip install -r requirements.txt pyinstaller
.venv\Scripts\pyinstaller --noconfirm --windowed --name MikuDesktop --add-data "assets;assets" main.py
echo Готово: dist\MikuDesktop\MikuDesktop.exe
