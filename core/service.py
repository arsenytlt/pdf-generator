"""Прикладной конвейер: чтение, проверка, расчёт, HTML и PDF."""

from __future__ import annotations

import logging
from pathlib import Path

from config import HTML_OUTPUT_DIR, PDF_OUTPUT_DIR

from .calculator import calculate_document
from .csv_reader import read_csv
from .errors import DataReadError
from .html_generator import HtmlGenerator
from .json_reader import read_json
from .models import Document, GeneratedFiles
from .paths import allocate_output_paths
from .pdf_generator import PdfGenerator
from .validator import validate_document


LOGGER = logging.getLogger(__name__)


class GenerationService:
    """Тестируемый фасад полного конвейера генерации."""

    def __init__(
        self,
        *,
        html_dir: Path = HTML_OUTPUT_DIR,
        pdf_dir: Path = PDF_OUTPUT_DIR,
        html_generator: HtmlGenerator | None = None,
        pdf_generator: PdfGenerator | None = None,
    ) -> None:
        self.html_dir = html_dir
        self.pdf_dir = pdf_dir
        self.html_generator = html_generator or HtmlGenerator()
        self.pdf_generator = pdf_generator or PdfGenerator()

    def load(self, source: Path, source_format: str | None = None) -> Document:
        source = source.expanduser().resolve()
        if not source.is_file():
            raise DataReadError(f"Файл не найден: {source}")
        file_format = (source_format or source.suffix.lstrip(".")).lower()
        if file_format == "csv":
            raw = read_csv(source)
        elif file_format == "json":
            raw = read_json(source)
        else:
            raise DataReadError(f"Неподдерживаемый формат файла: {file_format}")
        return calculate_document(validate_document(raw))

    def generate(self, source: Path, source_format: str | None = None) -> GeneratedFiles:
        source = source.expanduser().resolve()
        file_format = (source_format or source.suffix.lstrip(".")).lower()
        LOGGER.info("Начата генерация из %s", source)
        document = self.load(source, file_format)
        html_path, pdf_path = allocate_output_paths(
            document,
            file_format,
            html_dir=self.html_dir,
            pdf_dir=self.pdf_dir,
        )
        self.html_generator.generate(document, html_path)
        self.pdf_generator.generate(html_path, pdf_path)
        LOGGER.info("Создан PDF %s", pdf_path)
        return GeneratedFiles(
            source=source,
            html=html_path.resolve(),
            pdf=pdf_path.resolve(),
            document=document,
        )
