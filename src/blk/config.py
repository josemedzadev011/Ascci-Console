"""Carga de configuración (~/.config/blk/config.toml o %APPDATA%\\blk\\config.toml)."""

import os
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_CONFIG = """\
# ─── BLK · Blackstone Medical Services ─────────────────────────────────
company = "Blackstone Medical Services"

# Editor para abrir proyectos: "code", "cursor", "nvim", "zed"...
editor = "code"

# Intro animada al ejecutar `blk`.
animation = true

# Carpeta base de los proyectos en cada sistema. Las rutas relativas de cada
# proyecto se resuelven desde aquí. En Omarchy no hay OneDrive: ahí los
# proyectos llegan clonados desde GitHub con `blk sync`.
[base]
macos   = "~/Library/CloudStorage/OneDrive-BlackstoneMedicalServices-SharepointBackupProject-ProductionControl/Jose"
windows = "~/Blackstone Medical Services/SharepointBackupProject - Production Control/Jose"  # ← revisa esta ruta en Windows
linux   = "~/blackstone"

# ─── Proyectos ─────────────────────────────────────────────────────────
#  name   nombre que se muestra
#  path   carpeta (relativa a la base, o absoluta empezando con ~)
#  repo   URL de GitHub: con ella `blk sync` lo clona en una máquina nueva

[[project]]
name = "HR Console"
path = "ETL/DWH Blackstone v2 - Definitive/blackstone_app"
# Vive dentro del repo de ETL y se publica en el remoto `hrconsole`.

[[project]]
name = "ETL"
path = "ETL"
repo = "https://github.com/josemedzadev011/ETL-BMS.git"

[[project]]
name = "Change"
path = "change"

[[project]]
name = "Project Pipeline"
path = "Project Pipeline"

[[project]]
name = "AR"
path = "AR"

[[project]]
name = "Data"
path = "Data"

[[project]]
name = "ATD"
path = "ATD"

[[project]]
name = "Pruebas Standar"
path = "Pruebas Standar"
"""


@dataclass
class ProjectEntry:
    name: str
    path: Path
    repo: str | None = None


@dataclass
class Config:
    path: Path
    company: str = "Blackstone Medical Services"
    editor: str = "code"
    animation: bool = True
    base: Path | None = None
    projects: list[ProjectEntry] = field(default_factory=list)


def config_path() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "blk" / "config.toml"


def system_key() -> str:
    if sys.platform == "darwin":
        return "macos"
    return "windows" if os.name == "nt" else "linux"


def expand(p: str) -> Path:
    return Path(os.path.expandvars(p)).expanduser()


def load_config() -> Config:
    path = config_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(DEFAULT_CONFIG, encoding="utf-8")

    data = tomllib.loads(path.read_text(encoding="utf-8"))
    if "project" not in data and ("roots" in data or "planet" in data):
        # Config de una versión anterior: se guarda como respaldo y se reemplaza.
        path.replace(path.with_name("config.old.toml"))
        return load_config()

    raw_base = data.get("base", {}).get(system_key())
    base = expand(raw_base) if raw_base else None

    def resolve(p: str) -> Path:
        full = expand(p)
        return full if full.is_absolute() or base is None else base / full

    return Config(
        path=path,
        company=data.get("company", "Blackstone Medical Services"),
        editor=data.get("editor", "code"),
        animation=data.get("animation", True),
        base=base,
        projects=[
            ProjectEntry(
                name=p.get("name") or expand(p["path"]).name,
                path=resolve(p["path"]),
                repo=p.get("repo"),
            )
            for p in data.get("project", [])
        ],
    )
