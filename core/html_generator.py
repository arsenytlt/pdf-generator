"""Создание промежуточного HTML через строгие шаблоны Jinja2."""

from __future__ import annotations

import os
from pathlib import Path

from jinja2 import (
    Environment,
    FileSystemLoader,
    StrictUndefined,
    TemplateError,
    select_autoescape,
)

from config import DOCUMENT_NAMES, DOCUMENT_TEMPLATES, TEMPLATES_DIR

from .errors import GenerationError
from .formatters import format_date, format_money, format_quantity
from .models import Document


class HtmlGenerator:
    """Рендерер HTML, не выполняющий бизнес-расчётов."""

    def __init__(self, templates_dir: Path = TEMPLATES_DIR) -> None:
        self.templates_dir = templates_dir
        self.environment = Environment(
            loader=FileSystemLoader(str(templates_dir)),
            autoescape=select_autoescape(("html", "xml")),
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self.environment.filters.update(
            format_date=format_date,
            format_money=format_money,
            format_quantity=format_quantity,
        )

    def generate(self, document: Document, output_path: Path) -> Path:
        if not document.is_calculated:
            raise GenerationError("HTML можно создать только после расчёта документа")
        template_name = DOCUMENT_TEMPLATES.get(document.document_type)
        if template_name is None:
            raise GenerationError(
                f"Для типа «{document.document_type}» не настроен шаблон"
            )
        try:
            try:
                styles_uri = Path(
                    os.path.relpath(
                        (self.templates_dir / "styles.css").resolve(),
                        start=output_path.parent.resolve(),
                    )
                ).as_posix()
            except ValueError:
                # На Windows каталоги могут находиться на разных дисках.
                styles_uri = (self.templates_dir / "styles.css").resolve().as_uri()
            template = self.environment.get_template(template_name)
            html = template.render(
                document=document,
                document_name=DOCUMENT_NAMES[document.document_type],
                styles_uri=styles_uri,
            )
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(html, encoding="utf-8")
        except (OSError, TemplateError) as exc:
            raise GenerationError(f"Не удалось создать HTML: {exc}") from exc
        return output_path
