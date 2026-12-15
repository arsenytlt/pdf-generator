"""Безопасное построение путей к результатам."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from config import HTML_OUTPUT_DIR, PDF_OUTPUT_DIR, PROJECT_ROOT

from .errors import GenerationError
from .models import Document


WINDOWS_RESERVED = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{number}" for number in range(1, 10)),
    *(f"LPT{number}" for number in range(1, 10)),
}


def safe_filename_part(value: str, *, fallback: str = "document") -> str:
    """Сделать переносимый компонент имени без каталогов и спецсимволов."""

    normalized = unicodedata.normalize("NFKC", value).strip()
    cleaned = "".join(
        character if (character.isalnum() or character in "-_.") else "_"
        for character in normalized
    )
    cleaned = re.sub(r"_+", "_", cleaned).strip(" ._")
    if not cleaned:
        cleaned = fallback
    if cleaned.upper() in WINDOWS_RESERVED:
        cleaned = f"_{cleaned}"
    return cleaned[:80].rstrip(" ._") or fallback


def _assert_inside(path: Path, directory: Path) -> None:
    try:
        path.resolve().relative_to(directory.resolve())
    except ValueError as exc:
        raise GenerationError("Небезопасный путь к выходному файлу") from exc


def allocate_output_paths(
    document: Document,
    source_format: str,
    *,
    html_dir: Path = HTML_OUTPUT_DIR,
    pdf_dir: Path = PDF_OUTPUT_DIR,
) -> tuple[Path, Path]:
    """Выбрать свободную согласованную пару HTML/PDF без перезаписи."""

    html_dir.mkdir(parents=True, exist_ok=True)
    pdf_dir.mkdir(parents=True, exist_ok=True)
    stem = "_".join(
        (
            safe_filename_part(document.document_type, fallback="document"),
            safe_filename_part(document.document_number, fallback="number"),
            safe_filename_part(source_format.lower(), fallback="source"),
        )
    )
    suffix = 1
    while True:
        candidate = stem if suffix == 1 else f"{stem}_{suffix}"
        html_path = html_dir / f"{candidate}.html"
        pdf_path = pdf_dir / f"{candidate}.pdf"
        _assert_inside(html_path, html_dir)
        _assert_inside(pdf_path, pdf_dir)
        if not html_path.exists() and not pdf_path.exists():
            return html_path, pdf_path
        suffix += 1


def resolve_input_path(value: str) -> Path:
    """Разрешить относительный пользовательский путь от корня проекта."""

    path = Path(value).expanduser()
    return path if path.is_absolute() else PROJECT_ROOT / path
