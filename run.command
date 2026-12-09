#!/usr/bin/env bash
# macOS: двойной клик в Finder (или ./run.command в терминале)
cd "$(dirname "$0")"
PY=$(command -v python3 || true)
if [ -z "$PY" ]; then echo "Нужен Python 3.10+: https://www.python.org/downloads/ или 'brew install python'"; read -n1 -p "Нажми любую клавишу…"; exit 1; fi
[ -d .venv ] || { "$PY" -m venv .venv && .venv/bin/pip install -U pip && .venv/bin/pip install -r requirements.txt; }
exec .venv/bin/python main.py
