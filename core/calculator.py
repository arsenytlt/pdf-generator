"""Денежные расчёты документа с Decimal и ROUND_HALF_UP."""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal, ROUND_HALF_UP

from .models import Document


MONEY_STEP = Decimal("0.01")


def calculate_document(document: Document) -> Document:
    """Рассчитать строки и итог как сумму округлённых строк."""

    calculated_items = []
    grand_total = Decimal("0.00")
    for line_number, item in enumerate(document.items, start=1):
        line_total = (item.quantity * item.unit_price).quantize(
            MONEY_STEP, rounding=ROUND_HALF_UP
        )
        calculated_items.append(
            replace(item, line_number=line_number, line_total=line_total)
        )
        grand_total += line_total
    return replace(
        document,
        items=tuple(calculated_items),
        grand_total=grand_total.quantize(MONEY_STEP),
    )
