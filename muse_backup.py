#!/usr/bin/env python3
"""Export / import a Muse agent's memory and rules. No dependencies.

Works on Windows, macOS, Linux and Android (Termux) with Python 3.9+.
Use the launcher that exists on your system:

    Windows:        py muse_backup.py export
    macOS / Linux:  python3 muse_backup.py export
    Android/Termux: python muse_backup.py export

Commands:
    export [-o <zip>]        -> muse-memory-export-<date>.zip
    import <zip> [--dry-run] -> restore into this Muse
    verify <zip>             -> check hashes, paths and secret scan

Options:
    --home <dir>   Muse home directory (default: $MUSE_HOME or your
                   OS home directory). Put it before the command:
                   py muse_backup.py --home C:\\path\\to\\home export

A zip exported on one operating system imports correctly on every
other one: entry names are always stored with forward slashes, and
old zips made on Windows (backslash names) are normalised on import.

Export collects: MEMORY.md, USER.md, IDENTITY.md, SOUL.md, AGENTS.md,
TOOLS.md, PROACTIVE_PREFERENCES.md, memory/**/*.md, the alignment
synthesis, custom skill/connector docs and helpers, goal notes and
config/skills.yaml. It secret-scans everything and aborts on any hit.
Passwords, tokens, API keys, Secure Vault contents, connected-account
tokens, chat transcripts and media files are never included.

Import verifies the manifest hashes and secret scan, backs up any
current files it would overwrite, and only writes inside the allowed
memory paths. For a complete official export use Muse Settings >
Data Controls > Download your agent data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile
from datetime import date, datetime
from pathlib import Path, PurePosixPath

__version__ = "2.0.0"

ROOT_FILES = ["MEMORY.md", "USER.md", "IDENTITY.md", "SOUL.md",
              "AGENTS.md", "TOOLS.md", "PROACTIVE_PREFERENCES.md"]
ALLOWED_PREFIXES = (
    tuple(ROOT_FILES) + ("memory/", "dreams/alignment/",
                         "workspace/custom-skills/",
                         "workspace/custom-connectors/",
                         "workspace/goals/", "config/")
)
SKIP_NAMES = {"README.md", "MANIFEST.sha256", "EXPORT.json"}

# Names Windows refuses as a file or folder name, on any extension.
WINDOWS_RESERVED = (
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)
WINDOWS_ILLEGAL_CHARS = set('<>:"|?*')

SECRET_PATTERNS = {
    "telegram_bot_token": re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{30,}\b"),
    "openai_style_key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "github_token": re.compile(
        r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b"
        r"|\bgithub_pat_[A-Za-z0-9_]{30,}\b"),
    "aws_access_key": re.compile(r"\bAKIA[A-Z0-9]{16}\b"),
    "private_key_block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "vless_link": re.compile("vless" + r"://[^\s)]+"),
    "bearer_token": re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._-]{25,}"),
    "password_assignment": re.compile(
        r"(?i)\b(password|passwd|api[_-]?key|secret|token)\s*[:=]\s*[^\s`'\"]{8,}"),
}


def fix_console_encoding() -> None:
    """Non-ASCII file names must not crash a legacy Windows console."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def resolve_home(value: str | None) -> Path:
    raw = value or os.environ.get("MUSE_HOME")
    if raw:
        return Path(raw).expanduser()
    return Path.home()


def normalize_arcname(name: str) -> str | None:
    """Return a safe POSIX zip entry name, or None if it is unsafe or
    cannot exist on every supported OS (Windows rules are strictest).

    Accepts old Windows-made entries with backslashes so those zips
    still import everywhere.
    """
    if not name or "\x00" in name:
        return None
    name = name.replace("\\", "/")
    if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
        return None
    parts = []
    for part in name.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            return None
        if part != part.rstrip(" ."):
            return None  # Windows silently strips trailing dots/spaces
        if any(c in WINDOWS_ILLEGAL_CHARS or ord(c) < 32 for c in part):
            return None
        if part.split(".")[0].upper() in WINDOWS_RESERVED:
            return None
        parts.append(part)
    if not parts:
        return None
    return "/".join(parts)


def case_collisions(names) -> list[str]:
    """Names that clash on case-insensitive filesystems (Windows/macOS)."""
    seen: dict[str, str] = {}
    clashes = []
    for name in names:
        key = name.casefold()
        if key in seen and seen[key] != name:
            clashes.append(f"{seen[key]} vs {name}")
        else:
            seen[key] = name
    return clashes


def collect(home: Path) -> list[Path]:
    selected: list[Path] = []
    for name in ROOT_FILES:
        p = home / name
        if p.is_file():
            selected.append(p)
    if (home / "memory").is_dir():
        selected += sorted((home / "memory").rglob("*.md"))
    alignment = home / "dreams/alignment/derived/ALIGNMENT_SYNTHESIS.md"
    if alignment.is_file():
        selected.append(alignment)
    for base, pats in [
        (home / "workspace/custom-skills", ["**/SKILL.md", "**/skill.yaml"]),
        (home / "workspace/custom-connectors",
         ["**/CONNECTOR.md", "**/connector.yaml", "**/bin/*.py", "**/state.json"]),
        (home / "workspace/goals", ["*/GOAL.md"]),
    ]:
        if base.is_dir():
            for pat in pats:
                selected += sorted(base.glob(pat))
    skills_cfg = home / "config/skills.yaml"
    if skills_cfg.is_file():
        selected.append(skills_cfg)
    seen: set[Path] = set()
    files: list[Path] = []
    for p in selected:
        if p not in seen and p.is_file() and not p.is_symlink():
            seen.add(p)
            files.append(p)
    return files


def secret_scan(named_texts) -> list[dict]:
    hits = []
    for name, text in named_texts:
        for pattern, rx in SECRET_PATTERNS.items():
            n = len(rx.findall(text))
            if n:
                hits.append({"file": name, "pattern": pattern, "count": n})
    return hits


def emit(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False))


def cmd_export(args) -> int:
    home = resolve_home(args.home)
    today = date.today().isoformat()
    out = Path(args.output or f"muse-memory-export-{today}.zip").expanduser()
    entries = []  # (arcname, bytes)
    unreadable = []
    for p in collect(home):
        # as_posix(): on Windows str() would store backslashes in the
        # zip, which no other OS could import back into folders.
        arcname = p.relative_to(home).as_posix()
        try:
            entries.append((arcname, p.read_bytes()))
        except OSError as exc:
            unreadable.append({"file": arcname, "error": str(exc)})
    if unreadable:
        emit({"ok": False, "unreadable_files": unreadable})
        return 1
    bad_names = [n for n, _ in entries if normalize_arcname(n) != n]
    if bad_names:
        emit({"ok": False,
              "error": "file names that cannot exist on Windows; "
                       "rename them and export again",
              "files": bad_names})
        return 1
    clashes = case_collisions([n for n, _ in entries])
    if clashes:
        emit({"ok": False,
              "error": "file names clash on Windows/macOS "
                       "(differ only by letter case)",
              "files": clashes})
        return 1
    hits = secret_scan(
        (name, data.decode("utf-8", "ignore")) for name, data in entries)
    if hits:
        emit({"ok": False, "secret_scan_hits": hits})
        return 1
    readme = (
        f"# Muse memory export — {today}\n\n"
        "Memory, rules, people/group notes, goal notes and custom\n"
        "skill/connector docs exported by muse_backup.py.\n"
        "No passwords, tokens, API keys or chat transcripts inside.\n\n"
        "Restore on any OS (Windows / macOS / Linux / Android-Termux):\n"
        "give this zip and muse_backup.py to a Muse agent and ask it to run\n"
        "    py muse_backup.py import <this-zip>        (Windows)\n"
        "    python3 muse_backup.py import <this-zip>   (macOS / Linux)\n"
        "    python muse_backup.py import <this-zip>    (Android / Termux)\n")
    entries.append(("README.md", readme.encode("utf-8")))
    manifest = [f"# Manifest — {today}", ""]
    for name, data in sorted(entries):
        manifest.append(f"{hashlib.sha256(data).hexdigest()}  {len(data)}  {name}")
    entries.append(("MANIFEST.sha256", ("\n".join(manifest) + "\n").encode("utf-8")))
    entries.append(("EXPORT.json", json.dumps(
        {"tool": "muse_backup.py", "version": __version__, "date": today,
         "platform": sys.platform, "python": sys.version.split()[0],
         "files": len(entries) + 1}, indent=2).encode("utf-8")))
    try:
        if out.parent != Path(""):
            out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name(out.name + ".tmp")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in sorted(entries):
                info = zipfile.ZipInfo(name)
                info.create_system = 3  # Unix perms; Windows ignores them
                info.external_attr = 0o644 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, data)
        os.replace(tmp, out)
    except OSError as exc:
        emit({"ok": False, "error": f"cannot write {out}: {exc}",
              "hint": "on Android/Termux run termux-setup-storage and "
                      "export to ~/storage/downloads/, or pass -o <path>"})
        return 1
    emit({"ok": True, "output": str(out),
          "files": len(entries), "bytes": out.stat().st_size})
    return 0


def read_zip(path: Path) -> tuple[dict[str, bytes], list[str]]:
    """Read a zip, normalising entry names to POSIX form."""
    files: dict[str, bytes] = {}
    problems: list[str] = []
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                problems.append(f"symlink entry not allowed: {info.filename}")
                continue
            name = normalize_arcname(info.filename)
            if name is None:
                problems.append(f"unsafe path: {info.filename}")
                continue
            if name in files:
                problems.append(f"duplicate entry: {name}")
                continue
            files[name] = z.read(info.filename)
    return files, problems


def check_package(files: dict[str, bytes]) -> list[str]:
    problems = []
    manifest = files.get("MANIFEST.sha256", b"").decode("utf-8", "ignore")
    listed = {}
    for line in manifest.splitlines():
        m = re.match(r"^([0-9a-f]{64})\s+(\d+)\s+(.+)$", line)
        if m:
            name = normalize_arcname(m.group(3).strip())
            if name is not None:
                listed[name] = (m.group(1), int(m.group(2)))
    for name, (sha, size) in listed.items():
        data = files.get(name)
        if data is None:
            problems.append(f"missing: {name}")
        elif hashlib.sha256(data).hexdigest() != sha or len(data) != size:
            problems.append(f"hash mismatch: {name}")
    for name in files:
        if name in SKIP_NAMES:
            continue
        if name not in listed:
            problems.append(f"not in manifest: {name}")
        if not name.startswith(ALLOWED_PREFIXES):
            problems.append(f"path not allowed: {name}")
    for clash in case_collisions(files):
        problems.append(f"names clash on Windows/macOS: {clash}")
    hits = secret_scan(
        (name, data.decode("utf-8", "ignore"))
        for name, data in files.items() if name not in SKIP_NAMES)
    for h in hits:
        problems.append(f"secret pattern {h['pattern']} in {h['file']}")
    return problems


def load_package(zip_arg: str):
    path = Path(zip_arg).expanduser()
    try:
        files, problems = read_zip(path)
    except FileNotFoundError:
        emit({"ok": False, "error": f"zip not found: {path}"})
        return None
    except (zipfile.BadZipFile, OSError) as exc:
        emit({"ok": False, "error": f"cannot read zip {path}: {exc}"})
        return None
    problems += check_package(files)
    return files, problems


def cmd_verify(args) -> int:
    loaded = load_package(args.zip)
    if loaded is None:
        return 1
    files, problems = loaded
    emit({"ok": not problems, "files": len(files), "problems": problems})
    return 0 if not problems else 1


def write_atomic(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".tmp-muse-backup")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, dest)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def copy_backup(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    try:
        shutil.copystat(src, dest)
    except OSError:
        pass  # Android shared storage often rejects metadata copies


def cmd_import(args) -> int:
    home = resolve_home(args.home)
    loaded = load_package(args.zip)
    if loaded is None:
        return 1
    files, problems = loaded
    if problems:
        emit({"ok": False, "problems": problems})
        return 1
    targets = {name: data for name, data in files.items()
               if name not in SKIP_NAMES}
    if args.dry_run:
        emit({"ok": True, "dry_run": True, "would_write": sorted(targets)})
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = home / "workspace" / "backup" / f"pre-import-{stamp}"
    backed_up = 0
    failures = []
    for name in targets:
        current = home.joinpath(*PurePosixPath(name).parts)
        if current.is_file():
            try:
                copy_backup(current, backup_dir.joinpath(
                    *PurePosixPath(name).parts))
                backed_up += 1
            except OSError as exc:
                failures.append({"file": name, "error": str(exc)})
    if failures:
        emit({"ok": False,
              "error": "could not back up current files; nothing imported",
              "failures": failures})
        return 1
    written = 0
    for name, data in targets.items():
        dest = home.joinpath(*PurePosixPath(name).parts)
        if os.name == "nt" and len(str(dest)) > 240:
            failures.append({"file": name,
                             "error": "path too long for Windows"})
            continue
        try:
            write_atomic(dest, data)
            written += 1
        except OSError as exc:
            failures.append({"file": name, "error": str(exc)})
    emit({"ok": not failures, "written": written, "failures": failures,
          "previous_files_backed_up": backed_up,
          "backup_dir": str(backup_dir) if backed_up else None})
    return 0 if not failures else 1


def main(argv=None) -> int:
    fix_console_encoding()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version",
                        version=f"muse_backup.py {__version__}")
    parser.add_argument("--home",
                        help="Muse home directory (default: $MUSE_HOME "
                             "or your OS home directory)")
    sub = parser.add_subparsers(dest="command", required=True)
    p_export = sub.add_parser("export", help="export memory to a zip")
    p_export.add_argument("-o", "--output", help="output zip path")
    p_export.set_defaults(func=cmd_export)
    p_import = sub.add_parser("import", help="import a memory zip")
    p_import.add_argument("zip")
    p_import.add_argument("--dry-run", action="store_true")
    p_import.set_defaults(func=cmd_import)
    p_verify = sub.add_parser("verify", help="verify a memory zip")
    p_verify.add_argument("zip")
    p_verify.set_defaults(func=cmd_verify)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        return 1


if __name__ == "__main__":
    sys.exit(main())
