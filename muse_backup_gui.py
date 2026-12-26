#!/usr/bin/env python3
"""Desktop window for the Muse memory backup tool. No Muse needed.

Double-click it (or run `python muse_backup_gui.py`) on Windows,
macOS or Linux. Buttons:

  Back up a folder    - zip up a local memory folder
  Back up from GitHub - download your backup repo and repackage it
  Back up from a zip  - repackage a downloaded export/backup zip
  Verify a backup     - check hashes and the secret scan
  Restore a backup    - write a backup zip into a folder

Private GitHub repos: set GITHUB_TOKEN in the environment before
starting; the token is never typed into this window or saved.
Android: use backup.html in the browser instead (no install).
"""
from __future__ import annotations

import contextlib
import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import muse_backup as core  # noqa: E402


def run_core(func, **kwargs) -> dict:
    """Call a muse_backup command and return its JSON payload."""
    buf = io.StringIO()
    args = SimpleNamespace(home=None, output=None, from_zip=None,
                           branch="main", dry_run=False, zip=None,
                           repo=None)
    for key, value in kwargs.items():
        setattr(args, key, value)
    with contextlib.redirect_stdout(buf):
        code = func(args)
    try:
        payload = json.loads(buf.getvalue())
    except json.JSONDecodeError:
        payload = {"ok": code == 0, "output": buf.getvalue()}
    payload.setdefault("ok", code == 0)
    return payload


def main() -> int:
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
    except ImportError:
        print("tkinter is not available in this Python install.\n"
              "Use backup.html in a browser, or the command line:\n"
              "  python muse_backup.py --help")
        return 1

    root = tk.Tk()
    root.title("Muse Memory Backup")
    root.minsize(460, 380)
    frame = ttk.Frame(root, padding=16)
    frame.pack(fill="both", expand=True)

    ttk.Label(frame, text="Muse Memory Backup",
              font=("TkDefaultFont", 16, "bold")).pack(anchor="w")
    ttk.Label(frame, text="Back up and restore Muse memory on this "
                          "device. No Muse needed.",
              wraplength=420).pack(anchor="w", pady=(2, 12))

    status = tk.StringVar(value="Choose an action.")
    ttk.Label(frame, textvariable=status, wraplength=420).pack(
        anchor="w", pady=(12, 0))

    def show(payload: dict, success: str) -> None:
        if payload.get("ok"):
            status.set(success)
            messagebox.showinfo("Done", success)
        else:
            detail = payload.get("error") or json.dumps(
                payload, indent=2, ensure_ascii=False)
            status.set("Failed: " + str(detail))
            messagebox.showerror("Failed", str(detail))

    def save_zip() -> str | None:
        return filedialog.asksaveasfilename(
            title="Save backup zip", defaultextension=".zip",
            filetypes=[("Zip files", "*.zip")],
            initialfile="muse-memory-backup.zip") or None

    def open_zip() -> str | None:
        return filedialog.askopenfilename(
            title="Choose a zip", filetypes=[("Zip files", "*.zip")]) or None

    def backup_folder() -> None:
        folder = filedialog.askdirectory(title="Choose the memory folder")
        if not folder:
            return
        out = save_zip()
        if not out:
            return
        payload = run_core(core.cmd_export, home=folder, output=out)
        show(payload, f"Backup saved to {out} "
                      f"({payload.get('files', '?')} files).")

    def backup_zip() -> None:
        src = open_zip()
        if not src:
            return
        out = save_zip()
        if not out:
            return
        payload = run_core(core.cmd_export, from_zip=src, output=out)
        show(payload, f"Backup saved to {out} "
                      f"({payload.get('files', '?')} files).")

    repo_var = tk.StringVar()

    def backup_github() -> None:
        repo = repo_var.get().strip()
        if not repo:
            messagebox.showwarning(
                "GitHub repo", "Type your backup repo as owner/name first.")
            return
        out = save_zip()
        if not out:
            return
        status.set("Downloading from GitHub...")
        root.update_idletasks()
        payload = run_core(core.cmd_github, repo=repo, output=out)
        show(payload, f"Backup saved to {out} "
                      f"({payload.get('files', '?')} files).")

    def verify() -> None:
        src = open_zip()
        if not src:
            return
        payload = run_core(core.cmd_verify, zip=src)
        if payload.get("ok"):
            show(payload, f"Backup is healthy "
                          f"({payload.get('files', '?')} files).")
        else:
            show({"ok": False,
                  "error": "\n".join(payload.get("problems", []))
                  or payload.get("error", "unknown problem")}, "")

    def restore() -> None:
        src = open_zip()
        if not src:
            return
        folder = filedialog.askdirectory(
            title="Restore into which folder?")
        if not folder:
            return
        if not messagebox.askyesno(
                "Restore backup",
                f"Write the backup into {folder}?\n"
                "Current files are backed up first."):
            return
        payload = run_core(core.cmd_import, home=folder, zip=src)
        show(payload, f"Restored {payload.get('written', '?')} files "
                      f"into {folder}.")

    for label, command in [
            ("Back up a folder", backup_folder),
            ("Back up from a zip (downloaded export)", backup_zip),
            ("Verify a backup", verify),
            ("Restore a backup into a folder", restore)]:
        ttk.Button(frame, text=label, command=command).pack(
            fill="x", pady=3)

    ttk.Separator(frame).pack(fill="x", pady=10)
    ttk.Label(frame, text="Back up from GitHub (owner/name):").pack(anchor="w")
    ttk.Entry(frame, textvariable=repo_var).pack(fill="x", pady=3)
    ttk.Button(frame, text="Download and back up",
               command=backup_github).pack(fill="x", pady=3)
    ttk.Label(frame, text="Private repo? Set GITHUB_TOKEN in the "
                          "environment before starting. The token is "
                          "never saved by this app.",
              wraplength=420).pack(anchor="w", pady=(6, 0))

    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
