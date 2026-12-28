"""Lectura de teclas sin Enter, igual en macOS, Linux (Omarchy) y Windows."""

import os
import sys
import time
from contextlib import contextmanager

WINDOWS = os.name == "nt"
if WINDOWS:
    import msvcrt
else:
    import select
    import termios
    import tty

ARROWS = {
    b"\x1b[A": "up", b"\x1b[B": "down", b"\x1b[C": "right", b"\x1b[D": "left",
    b"\x1bOA": "up", b"\x1bOB": "down", b"\x1bOC": "right", b"\x1bOD": "left",
}
WIN_ARROWS = {"H": "up", "P": "down", "M": "right", "K": "left"}
NAMED = {"\r": "enter", "\n": "enter", "\x1b": "esc", "\x7f": "back", "\x08": "back", "\x03": "q"}


class KeyReader:
    def __init__(self) -> None:
        self.saved = None

    def __enter__(self) -> "KeyReader":
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.stop()

    def start(self) -> None:
        if not WINDOWS:
            fd = sys.stdin.fileno()
            self.saved = termios.tcgetattr(fd)
            tty.setcbreak(fd)

    def stop(self) -> None:
        if self.saved is not None:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, self.saved)
            self.saved = None

    @contextmanager
    def suspend(self):
        """Devuelve el teclado normal un rato (para un shell, git, input...)."""
        self.stop()
        try:
            yield
        finally:
            self.start()

    def key(self, timeout: float) -> str | None:
        """Espera una tecla hasta `timeout` segundos: 'up', 'enter', 'esc', 'e'..."""
        return self._key_windows(timeout) if WINDOWS else self._key_unix(timeout)

    def _key_unix(self, timeout: float) -> str | None:
        fd = sys.stdin.fileno()
        if not select.select([fd], [], [], timeout)[0]:
            return None
        data = os.read(fd, 64)
        for seq, name in ARROWS.items():
            if data.startswith(seq):
                return name
        if data.startswith(b"\x1b") and len(data) > 1:
            return None  # otra secuencia de escape: se ignora
        ch = data.decode("utf-8", errors="ignore")[:1]
        return NAMED.get(ch, ch.lower()) if ch else None

    def _key_windows(self, timeout: float) -> str | None:
        end = time.perf_counter() + timeout
        while not msvcrt.kbhit():
            if time.perf_counter() >= end:
                return None
            time.sleep(0.01)
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            return WIN_ARROWS.get(msvcrt.getwch())
        return NAMED.get(ch, ch.lower())
