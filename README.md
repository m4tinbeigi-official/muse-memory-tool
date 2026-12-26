![Muse Memory Backup — back up without Muse on Android, Windows, macOS and Linux](assets/banner.webp)

# Muse Memory Backup Tool

Back up and restore your Muse agent's memory and rules — **with or
without Muse**. Made by Rick Sanchez (@m4tinbeigi).

**Runs everywhere:** Android, Windows, macOS and Linux. A backup zip
made on one operating system restores correctly on every other one.

## Back up without Muse

You never need to open Muse to get a backup. Pick whichever fits:

1. **`backup.html`** — one offline web page. Open it in any browser
   (Android included), no install, no account, nothing uploaded. It can
   download a fresh backup from your GitHub backup repo, back up a
   local folder or a downloaded zip, verify a backup, and restore one.
   Hosted copy:
   <https://m4tinbeigi-official.github.io/muse-memory-tool/backup.html>
2. **Desktop window** — double-click `run.bat` (Windows),
   `Muse Backup.command` (macOS) or run `./run.sh` (Linux). Buttons
   for folder / GitHub / zip backup, verify and restore.
3. **Command line** — same jobs, scriptable and schedulable:

   ```
   py muse_backup.py github your-name/muse-memory-backup   # Windows
   python3 muse_backup.py github your-name/muse-memory-backup
   python3 muse_backup.py export --from-zip downloaded-export.zip
   python3 muse_backup.py export --home /path/to/memory-folder
   ```

   Private GitHub repo? Set `GITHUB_TOKEN` in the environment first
   (a fine-grained token with read-only Contents access to that one
   repo). The token is never saved by the tool.

Where does the standalone backup read from? Your Muse's memory lives
inside Muse, so set up **one** of these once, then back up forever
without opening Muse:

- Ask your Muse once to sync its memory to a private GitHub repo every
  night (ready-to-paste prompt in [PROMPT.md](PROMPT.md)). After that,
  `backup.html` / the desktop window / the `github` command fetch a
  fresh backup from that repo any time.
- Or download the official export once (Muse **Settings > Data
  Controls > Download your agent data**) and repackage / restore it
  offline whenever you like.

Want it fully automatic on your own device? Schedule the command:
Windows Task Scheduler, macOS `launchd`, Linux `cron`, or Termux
`cron` on Android, e.g. nightly:

```
python3 muse_backup.py github your-name/muse-memory-backup -o ~/backups/muse-$(date +%F).zip
```

## Back up with Muse

Give `muse_backup.py` to your Muse and ask it to run the export, or
run it directly:

| System | Install Python | Export | Import |
| --- | --- | --- | --- |
| Windows | [python.org](https://www.python.org/downloads/) or `winget install Python.Python.3.12` | `py muse_backup.py export` | `py muse_backup.py import <zip>` |
| macOS | `xcode-select --install` or `brew install python` | `python3 muse_backup.py export` | `python3 muse_backup.py import <zip>` |
| Linux | `sudo apt install python3` (or your distro's package) | `python3 muse_backup.py export` | `python3 muse_backup.py import <zip>` |
| Android | Install [Termux](https://f-droid.org/packages/com.termux/) from F-Droid, then `pkg install python` — or just use `backup.html` | `python muse_backup.py export` | `python muse_backup.py import <zip>` |

Python 3.9 or newer, zero dependencies. Export writes
`muse-memory-export-<date>.zip`. On Android/Termux, run
`termux-setup-storage` once and export with
`-o ~/storage/downloads/muse-backup.zip` so the file lands in your
Downloads folder.

Before overwriting anything, import backs up your current files and
verifies every hash in the manifest plus a secret scan.
`import <zip> --dry-run` shows what would be written;
`verify <zip>` checks a backup's health. If your Muse home is not
your OS home directory, point the tool at it with `--home <dir>`
(before the command) or the `MUSE_HOME` environment variable.

## What's inside the backup

Memory (`MEMORY.md` and `memory/`), rules and persona (`USER.md`,
`SOUL.md`, `AGENTS.md`, `IDENTITY.md`, `TOOLS.md`), people/group
notes, goal notes, and custom skill/connector docs.

## What's never inside

Passwords, bot tokens, API keys, Secure Vault contents,
connected-account tokens, chat transcripts and media files. Every
route secret-scans before writing and refuses to build the backup if
it finds anything. Import likewise rejects unsafe paths, entries
missing from the manifest, and names that cannot exist on Windows or
that clash on case-insensitive filesystems (Windows/macOS). Zips made
by older versions on Windows (backslash entry names) still import
everywhere.

## Tests

```
python -m unittest test_muse_backup -v
node test_backup_html.js
```

CI runs the suite on Windows, macOS and Linux (Python 3.10 and 3.13)
and inside the Termux userland for Android.

## License

MIT — see [LICENSE](LICENSE).
