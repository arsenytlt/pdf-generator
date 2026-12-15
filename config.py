"""Конфигурация путей и журналирования приложения."""

from __future__ import annotations

import logging
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
TEMPLATES_DIR = PROJECT_ROOT / "templates"
FONTS_DIR = PROJECT_ROOT / "fonts"
DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "logs"
OUTPUT_DIR = PROJECT_ROOT / "output"
HTML_OUTPUT_DIR = OUTPUT_DIR / "html"
PDF_OUTPUT_DIR = OUTPUT_DIR / "pdf"

DOCUMENT_TEMPLATES = {
    "receipt": "receipt.html",
    "order": "order.html",
    "quotation": "quotation.html",
}

DOCUMENT_NAMES = {
    "receipt": "Учебный товарный чек",
    "order": "Заказ клиента",
    "quotation": "Коммерческое предложение",
}


def ensure_directories() -> None:
    """Создать рабочие каталоги, если они ещё не существуют."""

    for directory in (DATA_DIR, LOGS_DIR, HTML_OUTPUT_DIR, PDF_OUTPUT_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def configure_logging() -> None:
    """Настроить UTF-8 журнал без повторного добавления обработчиков."""

    ensure_directories()
    root_logger = logging.getLogger()
    if any(getattr(handler, "name", None) == "pdf-generator-file" for handler in root_logger.handlers):
        return

    handler = logging.FileHandler(LOGS_DIR / "pdf_generator.log", encoding="utf-8")
    handler.name = "pdf-generator-file"
    handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    )
    root_logger.addHandler(handler)
    root_logger.setLevel(logging.INFO)
