"""Безопасный запуск системного просмотрщика PDF."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path

from .errors import FileOpenError


def open_pdf(path: Path) -> None:
    """Открыть PDF на Windows/macOS/Linux без shell=True."""

    resolved = path.resolve()
    if not resolved.is_file():
        raise FileOpenError(f"PDF не найден: {resolved}")

    system = platform.system()
    try:
        if system == "Windows":
            startfile = getattr(os, "startfile", None)
            if startfile is None:
                raise FileOpenError("os.startfile недоступен в этой среде Windows")
            startfile(str(resolved))
            return
        if system == "Darwin":
            subprocess.Popen(["open", str(resolved)])
            return
        if system == "Linux":
            if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
                raise FileOpenError(
                    "графическая сессия не обнаружена; файл сохранён и доступен по пути выше"
                )
            opener = shutil.which("xdg-open")
            if opener is None:
                raise FileOpenError("команда xdg-open не найдена")
            subprocess.Popen([opener, str(resolved)])
            return
        raise FileOpenError(f"автоматическое открытие не поддерживается для {system}")
    except FileOpenError:
        raise
    except OSError as exc:
        raise FileOpenError(f"не удалось запустить просмотрщик: {exc}") from exc
