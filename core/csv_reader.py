"""Чтение CSV с точкой с запятой или запятой и UTF-8 BOM."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any

from .errors import DataReadError, ValidationError


METADATA_FIELDS = (
    "document_type",
    "document_number",
    "document_date",
    "seller",
    "customer",
    "notes",
    "valid_until",
)
ITEM_FIELDS = ("name", "unit", "quantity", "unit_price")
REQUIRED_COLUMNS = set(METADATA_FIELDS) | set(ITEM_FIELDS)


def _delimiter(header_line: str) -> str:
    return ";" if header_line.count(";") >= header_line.count(",") else ","


def read_csv(path: Path) -> dict[str, Any]:
    """Прочитать CSV и проверить постоянство повторяющихся метаданных."""

    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise DataReadError(f"Не удалось прочитать CSV «{path}»: {exc}") from exc
    if not text.strip():
        raise ValidationError("CSV-файл пуст")

    first_line = next((line for line in text.splitlines() if line.strip()), "")
    delimiter = _delimiter(first_line)
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
        if reader.fieldnames is None:
            raise ValidationError("в CSV отсутствует строка заголовков")
        fieldnames = [name.strip() if name else "" for name in reader.fieldnames]
        if len(set(fieldnames)) != len(fieldnames):
            raise ValidationError("заголовки CSV не должны повторяться")
        missing = sorted(REQUIRED_COLUMNS - set(fieldnames))
        if missing:
            raise ValidationError(
                f"в CSV отсутствуют столбцы: {', '.join(missing)}"
            )
        reader.fieldnames = fieldnames
        rows = list(reader)
    except csv.Error as exc:
        raise DataReadError(f"Некорректный CSV «{path}»: {exc}") from exc

    if any(None in row for row in rows):
        raise ValidationError("в строке CSV больше значений, чем заголовков")
    rows = [row for row in rows if any((value or "").strip() for value in row.values())]
    if not rows:
        raise ValidationError("CSV не содержит позиций", field="items")

    first = rows[0]
    metadata = {field: first.get(field, "") for field in METADATA_FIELDS}
    items: list[dict[str, Any]] = []
    for item_index, row in enumerate(rows, start=2):
        for field in METADATA_FIELDS:
            current = (row.get(field) or "").strip()
            expected = (first.get(field) or "").strip()
            if current != expected:
                raise ValidationError(
                    "метаданные должны совпадать во всех строках CSV",
                    field=field,
                    row=item_index,
                )
        item = {field: row.get(field, "") for field in ITEM_FIELDS}
        item["_row"] = item_index
        items.append(item)
    metadata["items"] = items
    return metadata
