"""Panel interactivo a pantalla completa.

La lista muestra lo esencial de cada proyecto; el detalle ("dónde quedamos")
solo se abre para el proyecto seleccionado cuando se pide con Enter.
"""

import threading
import time
from pathlib import Path

from rich import box
from rich.console import Console, Group
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from blk import actions, ui
from blk.config import Config
from blk.details import Details, load_details, when
from blk.keys import KeyReader
from blk.projects import Project, ago, read_status, refresh
from blk.system import system_name, user_host
from blk.theme import ACCENT, ACCENT_2, gradient_text

SELECTED = "on #1d2030"
KEYS = [
    ("↑↓", "mover"), ("⏎", "detalle"), ("e", "editor"), ("o", "carpeta"), ("t", "terminal"),
    ("p", "pull"), ("s", "status"), ("l", "log"), ("r", "refrescar"), ("q", "salir"),
]
CHANGE_STYLES = {"M": "yellow", "A": "green", "D": "red", "R": "cyan", "??": "grey50"}


def short_path(path: Path, width: int) -> str:
    s, home = str(path), str(Path.home())
    if s.startswith(home):
        s = "~" + s[len(home):]
    return s if len(s) <= width else "…" + s[-(width - 1):]


def section(title: str) -> Text:
    return Text(f"\n{title}", style=f"bold {ACCENT_2}")


class Dashboard:
    def __init__(self, cfg: Config, projects: list[Project], console: Console):
        self.cfg, self.projects, self.console = cfg, projects, console
        self.sel = 0
        self.open = False
        self.details: dict[str, Details] = {}
        self.loading: set[str] = set()
        self.msg, self.msg_until = "", 0.0
        self.running = True
        self.dirty = True

    # ─── bucle ─────────────────────────────────────────────────────────

    def run(self) -> None:
        size = self.console.size
        with KeyReader() as keys, Live(console=self.console, screen=True, auto_refresh=False) as live:
            self.keys, self.live = keys, live
            while self.running:
                if self.console.size != size:
                    size, self.dirty = self.console.size, True
                if self.msg and time.time() > self.msg_until:
                    self.msg, self.dirty = "", True
                if self.dirty:
                    self.dirty = False
                    live.update(self.render(), refresh=True)
                key = keys.key(0.15)
                if key:
                    self.handle(key)
                    self.dirty = True

    def say(self, msg: str) -> None:
        self.msg, self.msg_until = msg, time.time() + 4

    @property
    def current(self) -> Project:
        return self.projects[self.sel]

    def ensure_details(self, p: Project) -> None:
        if p.name in self.details or p.name in self.loading or not p.loaded:
            return
        self.loading.add(p.name)

        def work() -> None:
            self.details[p.name] = load_details(p)
            self.loading.discard(p.name)
            self.dirty = True

        threading.Thread(target=work, daemon=True).start()

    def reload(self, only: Project | None = None) -> None:
        targets = [only] if only else self.projects
        for p in targets:
            self.details.pop(p.name, None)

        def work() -> None:
            refresh(targets)
            self.dirty = True

        threading.Thread(target=work, daemon=True).start()

    # ─── teclado ───────────────────────────────────────────────────────

    def handle(self, key: str) -> None:
        n, p = len(self.projects), self.current
        if key in ("up", "k"):
            self.sel = max(0, self.sel - 1)
        elif key in ("down", "j"):
            self.sel = min(n - 1, self.sel + 1)
        elif key.isdigit() and 1 <= int(key) <= n:
            self.sel = int(key) - 1
        elif key == "enter":
            self.open = not self.open
        elif key == "right":
            self.open = True
        elif key in ("left", "esc"):
            self.open = False
        elif key == "q":
            self.running = False
        elif key == "r":
            self.reload()
            self.say("Actualizando todos los proyectos…")
        elif not p.exists:
            if key == "p" and p.repo:
                self.external(p, "Clonando desde GitHub", lambda: actions.clone(p.repo, p.path))
            else:
                self.say(f"{p.name} no existe en esta máquina" + (" · p para clonarlo" if p.repo else ""))
        elif key == "e":
            ok = actions.open_in_editor(p.path, self.cfg.editor)
            self.say(f"✔ Abriendo {p.name} en {self.cfg.editor}" if ok
                     else f"✖ No encontré el editor '{self.cfg.editor}' · cámbialo con blk config")
        elif key == "o":
            actions.open_folder(p.path)
            self.say(f"✔ Carpeta de {p.name} abierta")
        elif key == "t":
            self.external(p, "Terminal · escribe exit para volver a BLK", lambda: actions.open_shell(p.path), wait=False)
        elif key in ("p", "s", "l"):
            if not p.is_git:
                self.say(f"{p.name} todavía no tiene git")
                return
            title, args = {
                "p": ("git pull", ["pull", "--ff-only"]),
                "s": ("git status", ["status", "--", "."]),
                "l": ("git log", ["--no-pager", "log", "--oneline", "--graph", "--decorate", "-25", "--", "."]),
            }[key]
            self.external(p, title, lambda: actions.run_git(p.path, *args))

    def external(self, p: Project, title: str, fn, wait: bool = True) -> None:
        """Sale del panel, ejecuta algo en la terminal normal y vuelve."""
        self.live.stop()
        with self.keys.suspend():
            self.console.print()
            self.console.print(Rule(Text.assemble((f" {p.name} ", f"bold {ACCENT_2}"), (f"· {title} ", "grey50")),
                                    style="grey30", align="left"))
            self.console.print()
            fn()
            if wait:
                try:
                    input("\n  Enter para volver a BLK… ")
                except EOFError:
                    pass
        self.live.start(refresh=True)
        self.reload(p)

    # ─── render ────────────────────────────────────────────────────────

    def render(self) -> Layout:
        layout = Layout()
        layout.split_column(
            Layout(self.header(), size=3),
            Layout(name="body"),
            Layout(self.footer(), size=2),
        )
        if self.open:
            self.ensure_details(self.current)
            layout["body"].split_row(
                Layout(self.project_list(compact=True), ratio=2, minimum_size=36),
                Layout(self.detail_panel(), ratio=3),
            )
        else:
            layout["body"].update(self.project_list(compact=False))
        return layout

    def header(self) -> Group:
        grid = Table.grid(expand=True, padding=(0, 1))
        grid.add_column()
        grid.add_column(justify="right")
        grid.add_row(
            Text.assemble(gradient_text("◆ BLK"), ("  ", ""), (self.cfg.company, "bold")),
            Text(f"{user_host()}  ·  {system_name()}", style="grey50"),
        )
        return Group(Text(), grid, Rule(style="grey23"))

    def project_list(self, compact: bool) -> Group:
        table = Table(box=box.SIMPLE_HEAD, expand=True, show_edge=False, pad_edge=False,
                      header_style=f"bold {ACCENT_2}", border_style="grey30")
        table.add_column("", width=1, no_wrap=True)
        table.add_column("#", style="grey50", justify="right", no_wrap=True)
        table.add_column("Proyecto", style="bold", no_wrap=True, ratio=3)
        table.add_column("Estado", no_wrap=True, ratio=2, min_width=13)
        if not compact:
            table.add_column("Rama", style=ACCENT_2, no_wrap=True, ratio=1)
            table.add_column("GitHub", no_wrap=True, ratio=2)
            table.add_column("Último commit", style="grey62", no_wrap=True, ratio=2)

        for i, p in enumerate(self.projects):
            chosen = i == self.sel
            pointer = Text("▌", style=ACCENT) if chosen else Text(" ")
            status = ui.state(p) if p.loaded else Text("…", style="grey50")
            row = [pointer, str(i + 1), p.name, status]
            if not compact:
                row += [p.branch, ui.sync(p), ago(p.last_commit) if p.is_git else ""]
            table.add_row(*row, style=SELECTED if chosen else None)

        if compact:
            return Group(Text(), table)

        loaded = [p for p in self.projects if p.loaded]
        # Proyectos que comparten repo (HR Console vive dentro de ETL) se cuentan una vez.
        repos: dict[str, tuple[int, int]] = {}
        for p in loaded:
            if p.is_git:
                changes, ahead = repos.get(p.root, (0, 0))
                repos[p.root] = (max(changes, p.changes), max(ahead, p.ahead))
        pending = sum(c for c, _ in repos.values())
        unpushed = sum(a for _, a in repos.values())
        no_git = sum(1 for p in loaded if p.exists and not p.is_git)
        summary = Text.assemble(
            (f"  {len(self.projects)} proyectos", "bold"), ("   ·   ", "grey35"),
            (f"{pending} cambios sin commit", "yellow" if pending else "grey50"), ("   ·   ", "grey35"),
            (f"{unpushed} commits sin subir", "cyan" if unpushed else "grey50"), ("   ·   ", "grey35"),
            (f"{no_git} sin git", "grey62"),
        )
        hint = Text.assemble(("\n  ⏎ ", f"bold {ACCENT}"), ("para ver el detalle del proyecto seleccionado", "grey50"))
        return Group(Text(), table, Text(), summary, hint)

    def detail_panel(self) -> Panel:
        p = self.current
        d = self.details.get(p.name)
        width = max(20, self.console.width * 3 // 5 - 6)
        body: list = [
            Text.assemble((p.name, f"bold {ACCENT_2}"), ("   ", ""), ui.state(p) if p.loaded else ""),
            Text(short_path(p.path, width), style="grey50"),
        ]

        if not p.loaded or d is None:
            body.append(Text("\nCargando…", style="grey50"))
        elif not p.exists:
            body.append(section("NO ESTÁ EN ESTA MÁQUINA"))
            body.append(Text("Presiona p para clonarlo desde GitHub." if p.repo
                             else "Agrega su repo en blk config para poder clonarlo aquí.", style="grey62"))
        else:
            for name, url in d.remotes:
                body.append(Text.assemble((f"{name:<10}", "grey50"), (url, "grey70")))
            body += self.where_we_were(p, d)

        return Panel(Group(*body), title="Detalle", title_align="left", border_style="grey35",
                     box=box.ROUNDED, padding=(0, 1))

    def where_we_were(self, p: Project, d: Details) -> list:
        out: list = [section("DÓNDE QUEDAMOS")]
        if p.is_git:
            branch = Text.assemble(("Rama           ", "grey50"), (p.branch, ACCENT_2))
            if d.upstream:
                branch.append(f" → {d.upstream}", style="grey50")
            out.append(branch)
            if p.upstream:
                out.append(Text.assemble(
                    ("GitHub         ", "grey50"),
                    (f"↑{p.ahead} por subir", "cyan" if p.ahead else "grey50"), ("  ·  ", "grey35"),
                    (f"↓{p.behind} por bajar", "magenta" if p.behind else "grey50"),
                ))
            if d.commits:
                h, rel, author, subject = d.commits[0]
                out.append(Text.assemble(("Último commit  ", "grey50"), (f"{rel} · {author}", "grey70")))
                out.append(Text(f"               “{subject}”", style="italic", overflow="ellipsis", no_wrap=True))
        else:
            out.append(Text.assemble(("Sin git", "grey62"), ("  ·  listo para versionar y subir a GitHub", "grey50")))
            more = "+" if d.truncated else ""
            out.append(Text.assemble(("Archivos       ", "grey50"), (f"{d.file_count}{more}", "grey70")))

        if d.recent:
            out.append(Text("\nArchivos tocados recientemente", style="grey50"))
            for mtime, name in d.recent[:6]:
                out.append(Text.assemble((f"  {when(mtime):<12}", "grey62"), (name, "")))

        if p.is_git:
            out.append(section(f"CAMBIOS SIN COMMIT ({len(d.changes)})"))
            if not d.changes:
                out.append(Text("Nada pendiente ✔", style="green"))
            for code, name in d.changes[:8]:
                out.append(Text.assemble((f"{code:>2} ", CHANGE_STYLES.get(code[:1] if code != "??" else code, "grey62")),
                                         (name, "")))
            if len(d.changes) > 8:
                out.append(Text(f"   … y {len(d.changes) - 8} más  (s para ver todo)", style="grey50"))

            out.append(section("COMMITS RECIENTES"))
            for h, rel, author, subject in d.commits[:6]:
                out.append(Text.assemble((f"{h} ", "yellow"), (f"{rel:<16}", "grey50"), (subject, "")))
        for line in out:
            if isinstance(line, Text):
                line.no_wrap, line.overflow = True, "ellipsis"
        return out

    def footer(self) -> Group:
        hints = Text(" ")
        for key, label in KEYS:
            hints.append(key, style=f"bold {ACCENT_2}")
            hints.append(f" {label}   ", style="grey50")
        msg = Text(f" {self.msg}", style="green" if self.msg.startswith("✔") else "grey70")
        hints.no_wrap, hints.overflow = True, "ellipsis"
        return Group(msg, hints)


def run(cfg: Config, projects: list[Project], console: Console) -> None:
    Dashboard(cfg, projects, console).run()
