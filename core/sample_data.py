"""Воспроизводимые учебные CSV и JSON для трёх типов документов."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from config import DATA_DIR


CSV_FIELDS = (
    "document_type",
    "document_number",
    "document_date",
    "seller",
    "customer",
    "notes",
    "valid_until",
    "name",
    "unit",
    "quantity",
    "unit_price",
)

SAMPLES: dict[str, dict[str, Any]] = {
    "receipt": {
        "document_type": "receipt",
        "document_number": "Ч-001",
        "document_date": "2026-12-14",
        "seller": "ООО «Учебная торговля»",
        "customer": "",
        "notes": "Оплата учебных канцелярских товаров",
        "valid_until": "",
        "items": [
            {"name": "Блокнот", "unit": "шт.", "quantity": "2", "unit_price": "350.00"},
            {"name": "Ручка", "unit": "шт.", "quantity": "3", "unit_price": "120.00"},
            {"name": "Папка", "unit": "шт.", "quantity": "1", "unit_price": "250.00"},
            {"name": "Бумага А4", "unit": "упак.", "quantity": "2", "unit_price": "450.00"},
        ],
    },
    "order": {
        "document_type": "order",
        "document_number": "З-001",
        "document_date": "2026-12-14",
        "seller": "ООО «Учебный сервис»",
        "customer": "ООО «Пример-Клиент»",
        "notes": "Учебный заказ на услуги",
        "valid_until": "",
        "items": [
            {"name": "Диагностика", "unit": "усл.", "quantity": "1", "unit_price": "1500.00"},
            {"name": "Настройка компьютера", "unit": "усл.", "quantity": "2", "unit_price": "2500.00"},
            {"name": "Установка ПО", "unit": "усл.", "quantity": "3", "unit_price": "1200.00"},
            {"name": "Консультация", "unit": "час", "quantity": "1.5", "unit_price": "2000.00"},
        ],
    },
    "quotation": {
        "document_type": "quotation",
        "document_number": "КП-001",
        "document_date": "2026-12-14",
        "seller": "ООО «Технология»",
        "customer": "ООО «Альфа»",
        "notes": "Учебный пример. Стоимость включает только перечисленные позиции.",
        "valid_until": "2027-01-14",
        "items": [
            {"name": "Ноутбук", "unit": "шт.", "quantity": "2", "unit_price": "65000.00"},
            {"name": "Монитор", "unit": "шт.", "quantity": "2", "unit_price": "18000.00"},
            {"name": "Клавиатура", "unit": "шт.", "quantity": "3", "unit_price": "2500.00"},
            {"name": "Настройка оборудования", "unit": "усл.", "quantity": "1", "unit_price": "5000.00"},
        ],
    },
}


@dataclass(frozen=True, slots=True)
class SampleCreationResult:
    created: tuple[Path, ...]
    skipped: tuple[Path, ...]


def _write_csv_exclusive(path: Path, sample: dict[str, Any]) -> None:
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=CSV_FIELDS,
            delimiter=";",
            lineterminator="\n",
        )
        writer.writeheader()
        metadata = {field: sample.get(field, "") for field in CSV_FIELDS[:7]}
        for item in sample["items"]:
            writer.writerow({**metadata, **item})


def _write_json_exclusive(path: Path, sample: dict[str, Any]) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(sample, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def create_sample_files(data_dir: Path = DATA_DIR) -> SampleCreationResult:
    """Создать отсутствующие образцы и никогда не перезаписывать существующие."""

    data_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    skipped: list[Path] = []
    for name, sample in SAMPLES.items():
        for extension, writer in (("csv", _write_csv_exclusive), ("json", _write_json_exclusive)):
            path = data_dir / f"{name}.{extension}"
            try:
                writer(path, sample)
            except FileExistsError:
                skipped.append(path.resolve())
            else:
                created.append(path.resolve())
    return SampleCreationResult(tuple(created), tuple(skipped))
