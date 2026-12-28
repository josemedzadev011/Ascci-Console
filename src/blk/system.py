"""Datos de la máquina: sistema operativo, usuario y equipo."""

import getpass
import os
import platform
import socket
import sys
from pathlib import Path


def system_name() -> str:
    if sys.platform == "darwin":
        return "macOS"
    if os.name == "nt":
        return "Windows"
    if (Path.home() / ".local/share/omarchy").exists():
        return "Omarchy"
    return platform.system() or "Linux"


def user_host() -> str:
    try:
        user = getpass.getuser()
    except Exception:
        user = "dev"
    return f"{user}@{socket.gethostname().split('.')[0]}"


def tagline() -> str:
    return f"workspace  ·  {user_host()}  ·  {system_name()}"
