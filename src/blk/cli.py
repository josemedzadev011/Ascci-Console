"""Punto de entrada del comando `blk`."""

import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor

from rich.console import Console
from rich.text import Text

from blk import __version__, actions, splash, ui
from blk.config import load_config
from blk.projects import from_config, refresh
from blk.theme import ACCENT, gradient_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="blk", description="BLK — el workspace de Blackstone Medical Services.")
    parser.add_argument("--no-anim", action="store_true", help="saltar la intro animada")
    parser.add_argument("--version", action="version", version=f"blk {__version__}")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("ls", help="listar proyectos y su estado (modo texto)")
    sub.add_parser("sync", help="clonar los proyectos con repo que falten en esta máquina")
    sub.add_parser("config", help="mostrar y abrir el archivo de configuración")
    open_ = sub.add_parser("open", help="abrir un proyecto en el editor")
    open_.add_argument("name", help="número o nombre (parcial) del proyecto")
    return parser


def pick(projects, choice: str):
    if choice.isdigit() and 1 <= int(choice) <= len(projects):
        return projects[int(choice) - 1]
    matches = [p for p in projects if choice.lower() in p.name.lower()]
    return matches[0] if len(matches) == 1 else None


def main(argv: list[str] | None = None) -> int:
    if os.name == "nt":
        for stream in (sys.stdout, sys.stderr):
            try:
                stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
            except Exception:
                pass

    args = build_parser().parse_args(argv)
    console = Console(highlight=False)
    cfg = load_config()
    projects = from_config(cfg)

    if args.cmd == "config":
        console.print(f"  Config: [bold]{cfg.path}[/]")
        actions.open_in_editor(cfg.path, cfg.editor)
        return 0

    if args.cmd == "sync":
        pending = [p for p in projects if p.repo and not p.path.exists()]
        if not pending:
            console.print("  [green]✔[/] Todos los proyectos con repo ya están en esta máquina.")
            return 0
        failed = 0
        for p in pending:
            console.print(f"\n  [bold {ACCENT}]↓[/] Clonando [bold]{p.name}[/] en {p.path}")
            failed += actions.clone(p.repo, p.path) != 0
        return 1 if failed else 0

    if not projects:
        console.print(f"  No hay proyectos en {cfg.path}. Agrega bloques [[project]].")
        return 1

    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    if args.cmd in ("ls", "open") or not interactive:
        with console.status("Escaneando proyectos…", spinner="dots", spinner_style=ACCENT):
            refresh(projects)
        if args.cmd == "open":
            project = pick(projects, args.name)
            if project is None:
                console.print(f"  [red]No encontré un único proyecto para '{args.name}'[/]")
                return 1
            if not actions.open_in_editor(project.path, cfg.editor):
                console.print(f"  [red]✖[/] No encontré el editor [bold]{cfg.editor}[/]. Cámbialo con `blk config`.")
                return 1
            return 0
        console.print(ui.dashboard(projects, cfg.company))
        return 0

    # `blk` a secas: intro + panel. El escaneo corre mientras se ve la intro.
    from blk.app import run

    animate = cfg.animation and not args.no_anim and not os.environ.get("BLK_NO_ANIM")
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(refresh, projects)
            splash.play(console, cfg.company, animate=animate)
            future.result()
        run(cfg, projects, console)
    except KeyboardInterrupt:
        pass
    console.print(Text.assemble("  ", gradient_text("◆ BLK", bold=True), ("  hasta luego", "grey50")))
    return 0
