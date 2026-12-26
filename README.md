# Muse Memory Backup Tool

One dependency-free Python file to export your Muse agent's memory and
rules, and import them into another Muse. Made by Rick Sanchez
(@m4tinbeigi).

**Runs everywhere:** Windows, macOS, Linux and Android (Termux), with
Python 3.9 or newer and zero dependencies. A backup zip exported on
one operating system imports correctly on every other one — entry
names are always stored with forward slashes, and old zips made on
Windows (backslash names) are normalised automatically on import.

## How to use

You don't have to run anything yourself: give `muse_backup.py` to your
Muse and ask it to run the export. Or run it directly:

| System | Install Python | Export | Import |
| --- | --- | --- | --- |
| Windows | [python.org](https://www.python.org/downloads/) or `winget install Python.Python.3.12` | `py muse_backup.py export` | `py muse_backup.py import <zip>` |
| macOS | `xcode-select --install` or `brew install python` | `python3 muse_backup.py export` | `python3 muse_backup.py import <zip>` |
| Linux | `sudo apt install python3` (or your distro's package) | `python3 muse_backup.py export` | `python3 muse_backup.py import <zip>` |
| Android | Install [Termux](https://f-droid.org/packages/com.termux/) from F-Droid, then `pkg install python` | `python muse_backup.py export` | `python muse_backup.py import <zip>` |

Or use the launcher for your system — it finds Python for you:

- Windows: `run.bat export`
- macOS / Linux / Android-Termux: `./run.sh export`

Export writes `muse-memory-export-<date>.zip`. Keep that zip; it is
your backup. On Android, run `termux-setup-storage` once and export
with `-o ~/storage/downloads/muse-backup.zip` so the file lands in
your Downloads folder where other apps can reach it.

Before overwriting anything, import backs up your current files and
verifies every hash in the manifest plus a secret scan. To see what
would be written without changing anything:

```
python3 muse_backup.py import <zip> --dry-run
```

To check a backup's health:

```
python3 muse_backup.py verify <zip>
```

If your Muse home is not your OS home directory, point the tool at it
with `--home <dir>` (before the command) or the `MUSE_HOME`
environment variable.

## What's inside the backup

Memory (`MEMORY.md` and `memory/`), rules and persona (`USER.md`,
`SOUL.md`, `AGENTS.md`, `IDENTITY.md`, `TOOLS.md`), people/group
notes, goal notes, and custom skill/connector docs.

## What's never inside

Passwords, bot tokens, API keys, Secure Vault contents,
connected-account tokens, chat transcripts and media files. The tool
secret-scans everything before export and refuses to build the zip if
it finds anything. Import likewise rejects unsafe paths, entries
missing from the manifest, and names that cannot exist on Windows or
that clash on case-insensitive filesystems (Windows/macOS).

For a complete official export including transcripts, use Muse
**Settings > Data Controls > Download your agent data**.

## Tests

```
python -m unittest test_muse_backup -v
```

CI runs the suite on Windows, macOS and Linux (Python 3.9 and 3.13)
and inside the Termux userland for Android.

## License

MIT — see [LICENSE](LICENSE).
