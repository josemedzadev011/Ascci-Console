"""Colores y utilidades de degradado compartidas por toda la app."""

from rich.text import Text

RGB = tuple[int, int, int]

# Cian eléctrico -> violeta -> magenta
GRADIENT: list[RGB] = [(0, 229, 255), (124, 77, 255), (255, 60, 172)]
WHITE: RGB = (255, 255, 255)
NIGHT: RGB = (24, 24, 40)

ACCENT = "#7C4DFF"
ACCENT_2 = "#00E5FF"


def mix(a: RGB, b: RGB, amount: float) -> RGB:
    amount = max(0.0, min(1.0, amount))
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))  # type: ignore[return-value]


def along(t: float, stops: list[RGB] = GRADIENT) -> RGB:
    """Color en la posición t (0..1) del degradado."""
    t = max(0.0, min(1.0, t))
    seg = t * (len(stops) - 1)
    i = min(int(seg), len(stops) - 2)
    return mix(stops[i], stops[i + 1], seg - i)


def hex_(rgb: RGB) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def gradient_text(s: str, bold: bool = True) -> Text:
    text = Text()
    n = max(len(s) - 1, 1)
    for i, ch in enumerate(s):
        text.append(ch, style=f"{'bold ' if bold else ''}{hex_(along(i / n))}")
    return text
