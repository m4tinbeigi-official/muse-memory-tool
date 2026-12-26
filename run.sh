#!/bin/sh
# Muse memory backup launcher for macOS, Linux and Android (Termux).
# No arguments: opens the backup window (desktop) or shows help.
# With arguments: ./run.sh export | ./run.sh import backup.zip | ./run.sh verify backup.zip
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then
    PY=python3
elif command -v python >/dev/null 2>&1; then
    PY=python
else
    echo "Python 3 not found." >&2
    echo "macOS:  xcode-select --install   (or: brew install python)" >&2
    echo "Debian/Ubuntu:  sudo apt install python3" >&2
    echo "Android/Termux: pkg install python" >&2
    echo "No Python? Open backup.html in your browser instead." >&2
    exit 1
fi
if [ $# -eq 0 ]; then
    exec "$PY" muse_backup_gui.py
fi
exec "$PY" muse_backup.py "$@"
