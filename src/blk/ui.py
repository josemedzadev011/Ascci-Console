"""Estado de los proyectos en texto: usado por `blk ls` y por el panel."""

from rich import box
from rich.console import Group
from rich.table import Table
from rich.text import Text

from blk.projects import HAS_GIT, Project, ago
from blk.theme import ACCENT, ACCENT_2


def state(p: Project) -> Text:
    if not p.exists:
        return Text("↓ falta clonar" if p.repo else "○ no está aquí", style="red" if p.repo else "grey50")
    if not p.is_git:
        return Text("○ sin git", style="grey50")
    if p.changes:
        return Text(f"● {p.changes} cambio{'s' if p.changes > 1 else ''}", style="yellow")
    return Text("✔ limpio", style="green")


def sync(p: Project) -> Text:
    if not p.is_git:
        return Text("")
    if not p.upstream:
        return Text("sin remoto", style="grey50")
    if not (p.ahead or p.behind):
        return Text("al día", style="green")
    out = Text()
    if p.ahead:
        out.append(f"↑{p.ahead} ", style="cyan")
    if p.behind:
        out.append(f"↓{p.behind}", style="magenta")
    return out


def dashboard(projects: list[Project], company: str) -> Group:
    table = Table(
        title=f"◆ {company}",
        title_style=f"bold {ACCENT_2}",
        box=box.SIMPLE_HEAD,
        border_style=ACCENT,
        header_style=f"bold {ACCENT_2}",
        pad_edge=False,
    )
    table.add_column("#", style="grey50", justify="right", no_wrap=True)
    table.add_column("Proyecto", style="bold", no_wrap=True, max_width=22)
    table.add_column("Rama", style=ACCENT_2, no_wrap=True, max_width=14)
    table.add_column("Estado", no_wrap=True)
    table.add_column("Sync", no_wrap=True)
    table.add_column("Commit", style="grey62", no_wrap=True)

    for i, p in enumerate(projects, 1):
        table.add_row(str(i), p.name, p.branch, state(p), sync(p), ago(p.last_commit))

    notes = Text()
    if not HAS_GIT:
        notes.append("  ⚠ git no está instalado: el estado de los repos no está disponible", style="red")
    return Group(table, notes)
