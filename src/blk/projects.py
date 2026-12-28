"""Los proyectos y la lectura de su estado git."""

import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from blk.config import Config

HAS_GIT = shutil.which("git") is not None


@dataclass
class Project:
    name: str
    path: Path
    repo: str | None = None
    loaded: bool = False
    exists: bool = False
    is_git: bool = False
    branch: str = ""
    changes: int = 0
    ahead: int = 0
    behind: int = 0
    upstream: bool = False
    last_commit: float | None = None
    root: str = ""  # raíz del repo: varios proyectos pueden compartirla


def from_config(cfg: Config) -> list[Project]:
    return [Project(e.name, e.path, e.repo) for e in cfg.projects]


def git(path: Path, *args: str) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(path), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=8,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out.stdout if out.returncode == 0 else None


def read_status(p: Project) -> Project:
    exists = p.path.is_dir()
    # rev-parse también reconoce carpetas que viven dentro de otro repo (HR Console en ETL).
    is_git = exists and HAS_GIT and (git(p.path, "rev-parse", "--is-inside-work-tree") or "").strip() == "true"
    branch, changes, ahead, behind, upstream, last, root = "", 0, 0, 0, False, None, ""

    if is_git:
        root = (git(p.path, "rev-parse", "--show-toplevel") or "").strip()
        # Solo los cambios de esta carpeta, aunque el repo sea más grande.
        status = git(p.path, "status", "--porcelain=v2", "--branch", "--", ".")
        for line in (status or "").splitlines():
            if line.startswith("# branch.head "):
                branch = line.split(" ", 2)[2]
            elif line.startswith("# branch.upstream "):
                upstream = True
            elif line.startswith("# branch.ab "):
                a, b = line.split()[2:4]
                ahead, behind = int(a), abs(int(b))
            elif line and not line.startswith("#"):
                changes += 1
        ts = git(p.path, "log", "-1", "--format=%ct", "--", ".")
        if ts and ts.strip().isdigit():
            last = float(ts.strip())

    p.exists, p.is_git, p.branch, p.changes = exists, is_git, branch, changes
    p.ahead, p.behind, p.upstream, p.last_commit = ahead, behind, upstream, last
    p.root = root
    p.loaded = True
    return p


def refresh(projects: list[Project]) -> list[Project]:
    with ThreadPoolExecutor(max_workers=8) as pool:
        return list(pool.map(read_status, projects))


def ago(ts: float | None) -> str:
    if ts is None:
        return "—"
    s = time.time() - ts
    for limit, size, unit in (
        (60, 1, "s"),
        (3600, 60, "min"),
        (86400, 3600, "h"),
        (86400 * 45, 86400, "d"),
        (86400 * 365, 86400 * 30, "meses"),
    ):
        if s < limit:
            return "ahora" if unit == "s" else f"hace {int(s // size)} {unit}"
    years = int(s // (86400 * 365))
    return f"hace {years} año{'s' if years > 1 else ''}"
