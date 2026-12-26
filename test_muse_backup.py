"""Cross-platform tests for muse_backup.py. Run on any OS:

    Windows:        py -m unittest test_muse_backup -v
    macOS / Linux:  python3 -m unittest test_muse_backup -v
    Android/Termux: python -m unittest test_muse_backup -v
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "muse_backup.py"
sys.path.insert(0, str(HERE))
import muse_backup  # noqa: E402


def run_tool(*args, env_extra=None):
    env = dict(os.environ)
    env.pop("MUSE_HOME", None)
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, text=True, encoding="utf-8", env=env)
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, payload, proc.stderr


def make_home(root: Path) -> Path:
    home = root / "home"
    (home / "memory" / "people").mkdir(parents=True)
    (home / "MEMORY.md").write_text("# memory\nhello world\n", encoding="utf-8")
    (home / "USER.md").write_text("user\n", encoding="utf-8")
    (home / "memory" / "people" / "caf\u00e9-\u65e5\u672c.md").write_text(
        "unicode note \u00e9\u65e5\u672c\n", encoding="utf-8")
    (home / "workspace" / "goals" / "g1").mkdir(parents=True)
    (home / "workspace" / "goals" / "g1" / "GOAL.md").write_text(
        "goal\n", encoding="utf-8")
    return home


def make_zip(path: Path, entries: dict, manifest_names=None):
    """Build a package zip by hand, optionally with Windows-style names."""
    manifest = ["# Manifest", ""]
    for name, data in sorted(entries.items()):
        shown = (manifest_names or {}).get(name, name)
        manifest.append(
            f"{hashlib.sha256(data).hexdigest()}  {len(data)}  {shown}")
    with zipfile.ZipFile(path, "w") as z:
        for name, data in entries.items():
            z.writestr(name, data)
        z.writestr("MANIFEST.sha256",
                   ("\n".join(manifest) + "\n").encode("utf-8"))


class NormalizeTests(unittest.TestCase):
    def test_windows_backslashes_become_posix(self):
        self.assertEqual(
            muse_backup.normalize_arcname(r"memory\people\a.md"),
            "memory/people/a.md")

    def test_unsafe_names_rejected(self):
        for bad in ["../evil.md", "memory/../../evil.md", "/etc/passwd",
                    r"C:\Windows\evil.md", "memory/CON.md", "memory/a.md ",
                    "memory/a:b.md", "", "memory//../x"]:
            self.assertIsNone(muse_backup.normalize_arcname(bad), bad)

    def test_case_collision_detected(self):
        self.assertTrue(muse_backup.case_collisions(
            ["memory/A.md", "memory/a.md"]))
        self.assertFalse(muse_backup.case_collisions(
            ["memory/a.md", "memory/b.md"]))


class RoundtripTests(unittest.TestCase):
    def test_export_verify_import_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            home = make_home(root)
            out = root / "nested" / "dir" / "backup.zip"
            code, payload, err = run_tool(
                "--home", str(home), "export", "-o", str(out))
            self.assertEqual(code, 0, err)
            self.assertTrue(payload["ok"])
            with zipfile.ZipFile(out) as z:
                names = z.namelist()
            self.assertTrue(all("\\" not in n for n in names), names)
            self.assertIn("memory/people/caf\u00e9-\u65e5\u672c.md", names)

            code, payload, err = run_tool("verify", str(out))
            self.assertEqual(code, 0, err)
            self.assertTrue(payload["ok"])

            home2 = root / "home2"
            home2.mkdir()
            (home2 / "MEMORY.md").write_text("old\n", encoding="utf-8")
            code, payload, err = run_tool(
                "--home", str(home2), "import", str(out))
            self.assertEqual(code, 0, err)
            self.assertTrue(payload["ok"])
            self.assertEqual(
                (home2 / "memory" / "people" / "caf\u00e9-\u65e5\u672c.md").read_text(
                    encoding="utf-8"),
                "unicode note \u00e9\u65e5\u672c\n")
            backups = list((home2 / "workspace" / "backup").rglob("MEMORY.md"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(encoding="utf-8"), "old\n")

    def test_old_windows_zip_imports_everywhere(self):
        """A zip made by v1 on Windows has backslash entry names."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            entries = {
                r"MEMORY.md": b"mem\n",
                r"memory\people\a.md": b"person\n",
            }
            zpath = root / "win.zip"
            make_zip(zpath, entries)
            code, payload, err = run_tool("verify", str(zpath))
            self.assertEqual(code, 0, (payload, err))
            home = root / "home"
            home.mkdir()
            code, payload, err = run_tool(
                "--home", str(home), "import", str(zpath))
            self.assertEqual(code, 0, (payload, err))
            self.assertTrue((home / "memory" / "people" / "a.md").is_file())
            self.assertFalse(any("\\" in p.name for p in home.rglob("*")))

    def test_unsafe_and_unlisted_entries_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            zpath = root / "bad.zip"
            make_zip(zpath, {"memory/../../evil.md": b"x"})
            code, payload, _ = run_tool("verify", str(zpath))
            self.assertEqual(code, 1)
            self.assertFalse(payload["ok"])

            zpath2 = root / "extra.zip"
            make_zip(zpath2, {"MEMORY.md": b"m\n"})
            with zipfile.ZipFile(zpath2, "a") as z:
                z.writestr("memory/sneaky.md", b"s\n")
            code, payload, _ = run_tool("verify", str(zpath2))
            self.assertEqual(code, 1)
            self.assertTrue(any("not in manifest" in p
                                for p in payload["problems"]))

    def test_secret_scan_aborts_export(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            home = make_home(root)
            (home / "MEMORY.md").write_text(
                "key sk-1234567890abcdefghijklmnopqrstuv\n",
                encoding="utf-8")
            code, payload, _ = run_tool(
                "--home", str(home), "export", "-o", str(root / "b.zip"))
            self.assertEqual(code, 1)
            self.assertIn("secret_scan_hits", payload)
            self.assertFalse((root / "b.zip").exists())

    def test_unicode_output_survives_legacy_console_encoding(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            home = make_home(root)
            out = root / "b.zip"
            code, _, err = run_tool("--home", str(home), "export",
                                    "-o", str(out))
            self.assertEqual(code, 0, err)
            code, payload, err = run_tool(
                "--home", str(root / "h2"), "import", str(out), "--dry-run",
                env_extra={"PYTHONIOENCODING": "cp1252"})
            self.assertEqual(code, 0, err)
            self.assertIn("memory/people/caf\u00e9-\u65e5\u672c.md", payload["would_write"])

    def test_export_from_github_style_zipball(self):
        """Standalone: repackage a downloaded zip, no Muse involved."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "repo-main.zip"
            with zipfile.ZipFile(src, "w") as z:
                z.writestr("owner-repo-abc123/MEMORY.md", "mem\n")
                z.writestr("owner-repo-abc123/memory/people/a.md", "p\n")
                z.writestr("owner-repo-abc123/README.md", "repo readme\n")
                z.writestr("owner-repo-abc123/chat-transcript.json", "{}\n")
                z.writestr("owner-repo-abc123/.github/workflows/x.yml", "x\n")
            out = root / "backup.zip"
            code, payload, err = run_tool(
                "export", "--from-zip", str(src), "-o", str(out))
            self.assertEqual(code, 0, (payload, err))
            with zipfile.ZipFile(out) as z:
                names = z.namelist()
            self.assertIn("MEMORY.md", names)
            self.assertIn("memory/people/a.md", names)
            self.assertNotIn("chat-transcript.json", names)
            code, payload, err = run_tool("verify", str(out))
            self.assertEqual(code, 0, (payload, err))

    def test_export_from_zip_without_memory_fails_cleanly(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "empty.zip"
            with zipfile.ZipFile(src, "w") as z:
                z.writestr("hello.txt", "hi\n")
            code, payload, _ = run_tool(
                "export", "--from-zip", str(src), "-o", str(root / "b.zip"))
            self.assertEqual(code, 1)
            self.assertFalse(payload["ok"])

    def test_missing_zip_is_clean_error(self):
        code, payload, _ = run_tool("verify", "no-such-file.zip")
        self.assertEqual(code, 1)
        self.assertFalse(payload["ok"])


if __name__ == "__main__":
    unittest.main()
