"""Независимое от системной локали форматирование для шаблонов."""

from __future__ import annotations

from datetime import date
from decimal import Decimal


def format_date(value: date | None) -> str:
    return value.strftime("%d.%m.%Y") if value is not None else ""


def format_money(value: Decimal | None) -> str:
    if value is None:
        return ""
    grouped = f"{value:,.2f}".replace(",", " ").replace(".", ",")
    return f"{grouped} ₽"


def format_quantity(value: Decimal) -> str:
    if value == 0:
        return "0"
    normalized = format(value.normalize(), "f")
    return normalized.replace(".", ",")
