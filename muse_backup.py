#!/usr/bin/env python3
"""Export / import a Muse agent's memory and rules. No dependencies.

Give this file to any Muse agent and ask it to run:

    python3 muse_backup.py export            # -> muse-memory-export-<date>.zip
    python3 muse_backup.py import <zip>      # restore into this Muse
    python3 muse_backup.py import <zip> --dry-run
    python3 muse_backup.py verify <zip>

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
import argparse
import hashlib
import json
import re
import shutil
import sys
import zipfile
from datetime import date, datetime
from pathlib import Path

HOME = Path.home()
ROOT_FILES = ["MEMORY.md", "USER.md", "IDENTITY.md", "SOUL.md",
              "AGENTS.md", "TOOLS.md", "PROACTIVE_PREFERENCES.md"]
ALLOWED_PREFIXES = (
    tuple(ROOT_FILES) + ("memory/", "dreams/alignment/",
                         "workspace/custom-skills/",
                         "workspace/custom-connectors/",
                         "workspace/goals/", "config/")
)
SKIP_NAMES = {"README.md", "MANIFEST.sha256", "EXPORT.json"}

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


def collect() -> list[Path]:
    selected: list[Path] = []
    for name in ROOT_FILES:
        p = HOME / name
        if p.is_file():
            selected.append(p)
    if (HOME / "memory").is_dir():
        selected += sorted((HOME / "memory").rglob("*.md"))
    alignment = HOME / "dreams/alignment/derived/ALIGNMENT_SYNTHESIS.md"
    if alignment.is_file():
        selected.append(alignment)
    for base, pats in [
        (HOME / "workspace/custom-skills", ["**/SKILL.md", "**/skill.yaml"]),
        (HOME / "workspace/custom-connectors",
         ["**/CONNECTOR.md", "**/connector.yaml", "**/bin/*.py", "**/state.json"]),
        (HOME / "workspace/goals", ["*/GOAL.md"]),
    ]:
        if base.is_dir():
            for pat in pats:
                selected += sorted(base.glob(pat))
    skills_cfg = HOME / "config/skills.yaml"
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


def cmd_export(args) -> int:
    today = date.today().isoformat()
    out = Path(args.output or f"muse-memory-export-{today}.zip")
    entries = []  # (arcname, bytes)
    for p in collect():
        entries.append((str(p.relative_to(HOME)), p.read_bytes()))
    hits = secret_scan(
        (name, data.decode("utf-8", "ignore")) for name, data in entries)
    if hits:
        print(json.dumps({"ok": False, "secret_scan_hits": hits},
                         ensure_ascii=False))
        return 1
    readme = (
        f"# Muse memory export — {today}\n\n"
        "Memory, rules, people/group notes, goal notes and custom\n"
        "skill/connector docs exported by muse_backup.py.\n"
        "No passwords, tokens, API keys or chat transcripts inside.\n\n"
        "Restore: give this zip and muse_backup.py to a Muse agent and ask:\n"
        "    python3 muse_backup.py import <this-zip>\n")
    entries.append(("README.md", readme.encode()))
    manifest = [f"# Manifest — {today}", ""]
    for name, data in sorted(entries):
        manifest.append(f"{hashlib.sha256(data).hexdigest()}  {len(data)}  {name}")
    entries.append(("MANIFEST.sha256", ("\n".join(manifest) + "\n").encode()))
    entries.append(("EXPORT.json", json.dumps(
        {"tool": "muse_backup.py", "date": today,
         "files": len(entries) + 1}, indent=2).encode()))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(entries):
            z.writestr(name, data)
    print(json.dumps({"ok": True, "output": str(out),
                      "files": len(entries),
                      "bytes": out.stat().st_size}, ensure_ascii=False))
    return 0


def read_zip(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as z:
        return {info.filename: z.read(info.filename)
                for info in z.infolist() if not info.is_dir()}


def check_package(files: dict[str, bytes]) -> list[str]:
    problems = []
    manifest = files.get("MANIFEST.sha256", b"").decode("utf-8", "ignore")
    listed = {}
    for line in manifest.splitlines():
        m = re.match(r"^([0-9a-f]{64})\s+(\d+)\s+(.+)$", line)
        if m:
            listed[m.group(3)] = (m.group(1), int(m.group(2)))
    for name, (sha, size) in listed.items():
        data = files.get(name)
        if data is None:
            problems.append(f"missing: {name}")
        elif hashlib.sha256(data).hexdigest() != sha or len(data) != size:
            problems.append(f"hash mismatch: {name}")
    for name in files:
        if name in SKIP_NAMES:
            continue
        if ".." in Path(name).parts or name.startswith("/"):
            problems.append(f"unsafe path: {name}")
        elif not name.startswith(ALLOWED_PREFIXES):
            problems.append(f"path not allowed: {name}")
    hits = secret_scan(
        (name, data.decode("utf-8", "ignore"))
        for name, data in files.items() if name not in SKIP_NAMES)
    for h in hits:
        problems.append(f"secret pattern {h['pattern']} in {h['file']}")
    return problems


def cmd_verify(args) -> int:
    files = read_zip(Path(args.zip))
    problems = check_package(files)
    print(json.dumps({"ok": not problems, "files": len(files),
                      "problems": problems}, ensure_ascii=False))
    return 0 if not problems else 1


def cmd_import(args) -> int:
    files = read_zip(Path(args.zip))
    problems = check_package(files)
    if problems:
        print(json.dumps({"ok": False, "problems": problems},
                         ensure_ascii=False))
        return 1
    targets = {name: data for name, data in files.items()
               if name not in SKIP_NAMES}
    if args.dry_run:
        print(json.dumps({"ok": True, "dry_run": True,
                          "would_write": sorted(targets)},
                         ensure_ascii=False))
        return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = HOME / "workspace" / "backup" / f"pre-import-{stamp}"
    backed_up = 0
    for name in targets:
        current = HOME / name
        if current.is_file():
            saved = backup_dir / name
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(current, saved)
            backed_up += 1
    for name, data in targets.items():
        dest = HOME / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    print(json.dumps({"ok": True, "written": len(targets),
                      "previous_files_backed_up": backed_up,
                      "backup_dir": str(backup_dir) if backed_up else None},
                     ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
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
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
