"""Acciones sobre un proyecto: editor, carpeta, terminal y git."""

import os
import shutil
import subprocess
import sys
from pathlib import Path


def open_in_editor(path: Path, editor: str) -> bool:
    exe = shutil.which(editor)
    if exe:
        subprocess.Popen([exe, str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    if sys.platform == "darwin":
        app = {"code": "Visual Studio Code", "cursor": "Cursor", "zed": "Zed"}.get(editor)
        if app and subprocess.run(["open", "-a", app, str(path)], capture_output=True).returncode == 0:
            return True
    return False


def open_folder(path: Path) -> None:
    if os.name == "nt":
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def open_shell(path: Path) -> None:
    if os.name == "nt":
        shell = shutil.which("pwsh") or shutil.which("powershell") or os.environ.get("COMSPEC", "cmd.exe")
    else:
        shell = os.environ.get("SHELL", "/bin/sh")
    subprocess.run([shell], cwd=path)


def run_git(path: Path, *args: str) -> int:
    return subprocess.run(["git", "-C", str(path), *args]).returncode


def clone(repo: str, path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.run(["git", "clone", repo, str(path)]).returncode
