"""Intro: el logo BLK se arma, lo recorre un destello y aparece el nombre de la empresa.

Línea de tiempo (segundos):
  0.0 - 0.9  el logo se "decodifica" en diagonal
  0.9 - 1.5  un destello de luz lo recorre
  1.0 - 1.8  se abre la línea y se escribe el nombre de la empresa
  1.8 - 2.1  aparece la línea de workspace
"""

import math
import random
import time

from rich.align import Align
from rich.console import Console, Group
from rich.live import Live
from rich.text import Text

from blk.system import tagline
from blk.theme import WHITE, along, hex_, mix

LOGO = [
    "██████╗ ██╗     ██╗  ██╗",
    "██╔══██╗██║     ██║ ██╔╝",
    "██████╔╝██║     █████╔╝ ",
    "██╔══██╗██║     ██╔═██╗ ",
    "██████╔╝███████╗██║  ██╗",
    "╚═════╝ ╚══════╝╚═╝  ╚═╝",
]
GLYPHS = "░▒▓█■◆#*+=:"
NIGHT = (24, 24, 40)

DECODE, SHINE_START, SHINE = 0.9, 0.9, 0.6
TYPE_START, TYPE = 1.0, 0.8
TAG_START, TAG = 1.8, 0.3
TOTAL = 2.15
FPS = 30

LOGO_W, LOGO_H = len(LOGO[0]), len(LOGO)


class Splash:
    def __init__(self, company: str, width: int):
        self.rng = random.Random()
        spaced = "   ".join(" ".join(word) for word in company.upper().split())
        self.subtitle = spaced if len(spaced) <= width - 4 else company.upper()
        self.tag = tagline()
        diag = LOGO_W + LOGO_H * 2
        self.lock = {
            (x, y): 0.1 + 0.75 * (x + y * 2) / diag + self.rng.uniform(-0.08, 0.08)
            for y, row in enumerate(LOGO)
            for x, ch in enumerate(row)
            if ch != " "
        }

    def logo_row(self, y: int, t: float) -> Text:
        line = Text()
        p = t / DECODE
        for x, ch in enumerate(LOGO[y]):
            if ch == " ":
                line.append(" ")
                continue
            base = along(x / (LOGO_W - 1) * 0.85 + y * 0.03)
            lock = self.lock[(x, y)]
            if p < lock:
                if p < lock - 0.3:
                    line.append(" ")
                else:
                    line.append(self.rng.choice(GLYPHS), style=hex_(mix(NIGHT, base, 0.3 + (p - lock + 0.3))))
                continue
            color = base
            if p - lock < 0.08:  # destello al fijarse
                color = mix(WHITE, base, (p - lock) / 0.08)
            if SHINE_START <= t <= SHINE_START + SHINE:
                band = (t - SHINE_START) / SHINE * (LOGO_W + LOGO_H * 2 + 16) - 8
                color = mix(color, WHITE, math.exp(-(((x + y * 2) - band) / 2.6) ** 2) * 0.85)
            line.append(ch, style=f"bold {hex_(color)}")
        return line

    def frame(self, t: float) -> Group:
        width = len(self.subtitle)

        grow = min(1.0, max(0.0, (t - TYPE_START) / (TYPE * 0.6)))
        n = round(width * grow)
        start = (width - n) // 2
        rule = Text(" " * start)
        for i in range(n):
            rule.append("─", style=hex_(mix(NIGHT, along((start + i) / width), 0.7)))
        rule.append(" " * (width - start - n))

        typed = min(1.0, max(0.0, (t - TYPE_START) / TYPE))
        shown = round(width * typed)
        sub = Text()
        for i, ch in enumerate(self.subtitle[:shown]):
            sub.append(ch, style=f"bold {hex_(mix(along(i / max(width - 1, 1)), WHITE, 0.35))}")
        if 0 < typed < 1:
            sub.append("▌", style="bold white")
            shown += 1
        sub.append(" " * (width - shown))

        glow = min(1.0, max(0.0, (t - TAG_START) / TAG))
        tag = Text(self.tag if glow > 0 else " " * len(self.tag), style=hex_(mix(NIGHT, (140, 140, 165), glow)))

        rows = [Align.center(self.logo_row(y, t)) for y in range(LOGO_H)]
        return Group(Text(), *rows, Text(), Align.center(rule), Align.center(sub), Align.center(tag), Text())


def play(console: Console, company: str, animate: bool = True) -> None:
    splash = Splash(company, console.width)
    if not animate or not console.is_terminal:
        return
    console.show_cursor(False)
    try:
        with Live(console=console, auto_refresh=False, transient=True) as live:
            start = time.perf_counter()
            while (t := time.perf_counter() - start) < TOTAL:
                live.update(splash.frame(t), refresh=True)
                time.sleep(max(0.0, 1 / FPS - (time.perf_counter() - start - t)))
            live.update(splash.frame(TOTAL), refresh=True)
            time.sleep(0.35)
    except KeyboardInterrupt:
        pass  # Ctrl+C se salta la intro
    finally:
        console.show_cursor(True)
