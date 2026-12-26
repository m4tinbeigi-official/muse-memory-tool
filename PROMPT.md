# Ready-to-paste prompts for other people's Muse

## One-time setup: back up forever without opening Muse

Send this to your Muse once:

"Set up an automatic nightly backup of your memory and rules to a
private GitHub repo named muse-memory-backup under my account:
MEMORY.md, USER.md, IDENTITY.md, SOUL.md, AGENTS.md, TOOLS.md,
memory/, goal notes and custom skill/connector docs. Secret-scan
everything and never push passwords, tokens, API keys or chat
transcripts. Verify the repo is private, run the first backup now,
and schedule it nightly. After that I will download backups myself
with backup.html from
https://github.com/m4tinbeigi-official/muse-memory-tool
without opening Muse."

## Export

Give `muse_backup.py` to your Muse and send this:

"This is a memory backup tool. Run it to export your memory and rules,
using the Python launcher for your operating system
(`py` on Windows, `python3` on macOS/Linux, `python` on
Android/Termux):

    muse_backup.py export

Then hand me the output zip and tell me how many files are inside and
whether the secret scan was clean."

## Import

Give `muse_backup.py` and the backup zip to the destination Muse and
send this:

"This zip is my previous Muse's memory backup. First verify it with

    muse_backup.py verify <zip>

then restore it with

    muse_backup.py import <zip>

using the Python launcher for your operating system (`py` on Windows,
`python3` on macOS/Linux, `python` on Android/Termux). Back up the
current files before overwriting, and tell me what was imported."
