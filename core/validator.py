"""Нормализация и проверка входных данных."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from .errors import ValidationError
from .models import Document, DocumentItem


DOCUMENT_TYPES = {"receipt", "order", "quotation"}
DECIMAL_PATTERN = re.compile(r"^[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)$")


def _text(
    value: Any,
    field: str,
    *,
    row: int | None = None,
    required: bool = False,
) -> str:
    if value is None:
        result = ""
    elif isinstance(value, str):
        result = value.strip()
    else:
        raise ValidationError("ожидалась строка", field=field, row=row)
    if required and not result:
        raise ValidationError("обязательное значение не заполнено", field=field, row=row)
    return result


def _date(value: Any, field: str, *, required: bool) -> date | None:
    text = _text(value, field, required=required)
    if not text:
        return None
    try:
        parsed = date.fromisoformat(text)
    except ValueError as exc:
        raise ValidationError(
            "ожидалась дата в формате YYYY-MM-DD", field=field
        ) from exc
    if parsed.isoformat() != text:
        raise ValidationError(
            "ожидалась дата в формате YYYY-MM-DD", field=field
        )
    return parsed


def parse_decimal(
    value: Any,
    field: str,
    *,
    row: int | None = None,
    positive: bool = False,
    non_negative: bool = False,
    max_fractional_digits: int | None = None,
) -> Decimal:
    """Разобрать однозначную десятичную запись без промежуточного float."""

    if isinstance(value, bool) or isinstance(value, float):
        raise ValidationError(
            "число должно быть строкой, целым или Decimal без float",
            field=field,
            row=row,
        )
    if isinstance(value, Decimal):
        number = value
    elif isinstance(value, int):
        number = Decimal(value)
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValidationError(
                "обязательное значение не заполнено", field=field, row=row
            )
        if "," in text and "." in text:
            raise ValidationError(
                "неоднозначный числовой формат: нельзя смешивать точку и запятую",
                field=field,
                row=row,
            )
        if not DECIMAL_PATTERN.fullmatch(text):
            raise ValidationError(
                "ожидалось десятичное число без разделителей тысяч",
                field=field,
                row=row,
            )
        try:
            number = Decimal(text.replace(",", "."))
        except InvalidOperation as exc:
            raise ValidationError("некорректное число", field=field, row=row) from exc
    else:
        raise ValidationError("ожидалось число", field=field, row=row)
    if not number.is_finite():
        raise ValidationError("число должно быть конечным", field=field, row=row)
    if positive and number <= 0:
        raise ValidationError("значение должно быть больше нуля", field=field, row=row)
    if non_negative and number < 0:
        raise ValidationError(
            "значение не может быть отрицательным", field=field, row=row
        )
    if max_fractional_digits is not None:
        fractional_digits = max(0, -number.as_tuple().exponent)
        if fractional_digits > max_fractional_digits:
            raise ValidationError(
                f"допустимо не более {max_fractional_digits} знаков после запятой",
                field=field,
                row=row,
            )
    return number


def validate_document(data: Mapping[str, Any]) -> Document:
    """Преобразовать словарь CSV/JSON в единую проверенную модель."""

    if not isinstance(data, Mapping):
        raise ValidationError("корневое значение должно быть объектом")

    document_type = _text(data.get("document_type"), "document_type", required=True)
    if document_type not in DOCUMENT_TYPES:
        allowed = ", ".join(sorted(DOCUMENT_TYPES))
        raise ValidationError(
            f"неподдерживаемый тип; допустимы: {allowed}", field="document_type"
        )

    document_number = _text(
        data.get("document_number"), "document_number", required=True
    )
    document_date = _date(data.get("document_date"), "document_date", required=True)
    assert document_date is not None
    seller = _text(data.get("seller"), "seller", required=True)
    customer = _text(
        data.get("customer"),
        "customer",
        required=document_type in {"order", "quotation"},
    )
    notes = _text(data.get("notes"), "notes")
    valid_until = _date(data.get("valid_until"), "valid_until", required=False)

    raw_items = data.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        raise ValidationError(
            "должен быть непустой массив позиций", field="items"
        )

    items: list[DocumentItem] = []
    for index, raw_item in enumerate(raw_items, start=1):
        if not isinstance(raw_item, Mapping):
            raise ValidationError(
                "позиция должна быть объектом", field="items", row=index
            )
        source_row_value = raw_item.get("_row")
        source_row = source_row_value if isinstance(source_row_value, int) else index
        name = _text(raw_item.get("name"), "name", row=source_row, required=True)
        unit = _text(raw_item.get("unit"), "unit", row=source_row, required=True)
        quantity = parse_decimal(
            raw_item.get("quantity"),
            "quantity",
            row=source_row,
            positive=True,
        )
        unit_price = parse_decimal(
            raw_item.get("unit_price"),
            "unit_price",
            row=source_row,
            non_negative=True,
            max_fractional_digits=2,
        )
        items.append(
            DocumentItem(
                name=name,
                unit=unit,
                quantity=quantity,
                unit_price=unit_price,
                source_row=source_row,
            )
        )

    return Document(
        document_type=document_type,
        document_number=document_number,
        document_date=document_date,
        seller=seller,
        customer=customer,
        notes=notes,
        valid_until=valid_until,
        items=tuple(items),
    )
