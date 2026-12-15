"""Чтение JSON без преобразования чисел во float."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

from .errors import DataReadError, ValidationError


def _reject_constant(value: str) -> None:
    raise ValueError(f"неконечное число {value}")


def _object_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"повторяющийся ключ {key}")
        result[key] = value
    return result


def read_json(path: Path) -> dict[str, Any]:
    """Прочитать JSON, сохраняя точность чисел через Decimal."""

    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise DataReadError(f"Не удалось прочитать JSON «{path}»: {exc}") from exc
    try:
        value = json.loads(
            text,
            parse_float=Decimal,
            parse_int=Decimal,
            parse_constant=_reject_constant,
            object_pairs_hook=_object_without_duplicates,
        )
    except (json.JSONDecodeError, ValueError) as exc:
        raise DataReadError(f"Некорректный JSON «{path}»: {exc}") from exc
    if not isinstance(value, dict):
        raise ValidationError("корневое значение JSON должно быть объектом")
    items = value.get("items")
    if isinstance(items, list):
        for index, item in enumerate(items, start=1):
            if isinstance(item, dict):
                item["_row"] = index
    return value
