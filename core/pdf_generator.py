"""Преобразование сохранённого HTML в PDF с помощью WeasyPrint."""

from __future__ import annotations

import os
from pathlib import Path

from config import PROJECT_ROOT

from .errors import GenerationError


class PdfGenerator:
    def generate(self, html_path: Path, output_path: Path) -> Path:
        """Атомарно создать PDF и проверить его сигнатуру."""

        if os.name == "posix" and "XDG_CACHE_HOME" not in os.environ:
            cache_dir = PROJECT_ROOT / "tmp" / "cache"
            cache_dir.mkdir(parents=True, exist_ok=True)
            os.environ["XDG_CACHE_HOME"] = str(cache_dir)
        try:
            from weasyprint import HTML
        except (ImportError, OSError) as exc:
            raise GenerationError(
                "WeasyPrint или его системные библиотеки недоступны; "
                "см. раздел диагностики в README.md"
            ) from exc

        output_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = output_path.with_name(f".{output_path.name}.tmp")
        try:
            HTML(
                filename=str(html_path.resolve()),
                base_url=PROJECT_ROOT.resolve().as_uri(),
            ).write_pdf(str(temporary))
            if not temporary.is_file() or temporary.stat().st_size < 5:
                raise GenerationError("WeasyPrint не создал непустой PDF")
            with temporary.open("rb") as stream:
                if stream.read(5) != b"%PDF-":
                    raise GenerationError("Созданный файл не имеет сигнатуры PDF")
            temporary.replace(output_path)
        except GenerationError:
            temporary.unlink(missing_ok=True)
            raise
        except Exception as exc:
            temporary.unlink(missing_ok=True)
            raise GenerationError(f"Не удалось создать PDF: {exc}") from exc
        return output_path
