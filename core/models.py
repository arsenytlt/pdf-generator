"""Единая внутренняя модель документа."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True, slots=True)
class DocumentItem:
    """Проверенная позиция документа."""

    name: str
    unit: str
    quantity: Decimal
    unit_price: Decimal
    source_row: int | None = field(default=None, compare=False, repr=False)
    line_number: int = 0
    line_total: Decimal | None = None


@dataclass(frozen=True, slots=True)
class Document:
    """Проверенный документ; суммы добавляются модулем calculator."""

    document_type: str
    document_number: str
    document_date: date
    seller: str
    customer: str
    notes: str
    valid_until: date | None
    items: tuple[DocumentItem, ...]
    grand_total: Decimal | None = None

    @property
    def is_calculated(self) -> bool:
        return self.grand_total is not None and all(
            item.line_total is not None and item.line_number > 0 for item in self.items
        )


@dataclass(frozen=True, slots=True)
class GeneratedFiles:
    """Пути к результатам одной генерации."""

    source: Path
    html: Path
    pdf: Path
    document: Document
