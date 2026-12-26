#!/bin/sh
# Muse memory backup launcher for macOS, Linux and Android (Termux).
# Usage: ./run.sh export | ./run.sh import backup.zip | ./run.sh verify backup.zip
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then
    exec python3 muse_backup.py "$@"
elif command -v python >/dev/null 2>&1; then
    exec python muse_backup.py "$@"
else
    echo "Python 3 not found." >&2
    echo "macOS:  xcode-select --install   (or: brew install python)" >&2
    echo "Debian/Ubuntu:  sudo apt install python3" >&2
    echo "Android/Termux: pkg install python" >&2
    exit 1
fi
