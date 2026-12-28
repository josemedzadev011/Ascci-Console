"""Detalle de un proyecto: "dónde quedamos" (commits, cambios y archivos recientes)."""

import os
import time
from dataclasses import dataclass, field
from pathlib import Path

from blk.projects import Project, ago, git

SKIP_DIRS = {".git", "__pycache__", "node_modules", "venv", ".venv", "env", ".idea", ".vscode", "site-packages"}
MAX_FILES = 40000


@dataclass
class Details:
    remotes: list[tuple[str, str]] = field(default_factory=list)  # (nombre, url)
    upstream: str = ""
    commits: list[tuple[str, str, str, str]] = field(default_factory=list)  # hash, cuándo, autor, mensaje
    changes: list[tuple[str, str]] = field(default_factory=list)  # código, archivo
    recent: list[tuple[float, str]] = field(default_factory=list)  # mtime, archivo
    file_count: int = 0
    truncated: bool = False


def short_url(url: str) -> str:
    url = url.removesuffix(".git")
    for prefix in ("https://", "http://", "git@"):
        url = url.removeprefix(prefix)
    return url.replace(":", "/", 1) if "github.com:" in url else url


def recent_files(path: Path, limit: int) -> tuple[list[tuple[float, str]], int, bool]:
    found: list[tuple[float, str]] = []
    count = 0
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for name in files:
            if name.startswith((".", "~$")) or name.endswith((".pyc", ".tmp")):
                continue
            full = os.path.join(root, name)
            try:
                mtime = os.stat(full).st_mtime
            except OSError:
                continue
            found.append((mtime, os.path.relpath(full, path)))
            count += 1
            if count >= MAX_FILES:
                found.sort(reverse=True)
                return found[:limit], count, True
    found.sort(reverse=True)
    return found[:limit], count, False


def load_details(p: Project) -> Details:
    d = Details()
    if not p.exists:
        return d
    d.recent, d.file_count, d.truncated = recent_files(p.path, 8)
    if not p.is_git:
        return d

    seen = set()
    for line in (git(p.path, "remote", "-v") or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] not in seen:
            seen.add(parts[0])
            d.remotes.append((parts[0], short_url(parts[1])))
    d.upstream = (git(p.path, "rev-parse", "--abbrev-ref", "@{u}") or "").strip()

    log = git(p.path, "log", "-8", "--format=%h%x1f%ct%x1f%an%x1f%s", "--", ".") or ""
    for line in log.splitlines():
        if line.count("\x1f") == 3:
            h, ts, author, subject = line.split("\x1f", 3)
            d.commits.append((h, ago(float(ts)) if ts.isdigit() else "", author, subject))

    # Las rutas de git vienen desde la raíz del repo; se recortan a la carpeta del proyecto.
    prefix = (git(p.path, "rev-parse", "--show-prefix") or "").strip()
    for line in (git(p.path, "status", "--porcelain", "--", ".") or "").splitlines():
        code, name = line[:2].strip() or "?", line[3:].strip('"')
        d.changes.append((code, name.removeprefix(prefix)))
    return d


def when(ts: float) -> str:
    s = time.time() - ts
    if s < 3600:
        return f"hace {max(1, int(s // 60))} min"
    if s < 86400:
        return f"hace {int(s // 3600)} h"
    if s < 86400 * 45:
        return f"hace {int(s // 86400)} d"
    return time.strftime("%d %b %Y", time.localtime(ts))
