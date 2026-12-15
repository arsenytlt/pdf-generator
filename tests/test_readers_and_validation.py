from __future__ import annotations

import csv
import json
from decimal import Decimal

import pytest

from core.csv_reader import read_csv
from core.errors import DataReadError, ValidationError
from core.json_reader import read_json
from core.validator import validate_document


HEADERS = [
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
]


def _row(**changes: str) -> dict[str, str]:
    row = {
        "document_type": "order",
        "document_number": "З-ТЕСТ",
        "document_date": "2026-12-14",
        "seller": "ООО «Поставщик; и партнёры»",
        "customer": "ООО «Клиент, тест»",
        "notes": "Поле; с разделителем, кавычками «пример»",
        "valid_until": "",
        "name": "Настройка; расширенная",
        "unit": "усл.",
        "quantity": "1,5",
        "unit_price": "10.00",
    }
    row.update(changes)
    return row


def test_csv_handles_bom_quotes_and_delimiters_inside_fields(tmp_path) -> None:
    path = tmp_path / "сложный пример.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=HEADERS, delimiter=";")
        writer.writeheader()
        writer.writerow(_row())

    document = validate_document(read_csv(path))

    assert document.seller == "ООО «Поставщик; и партнёры»"
    assert document.items[0].name == "Настройка; расширенная"
    assert document.items[0].quantity == Decimal("1.5")


def test_comma_delimited_csv_is_supported(tmp_path) -> None:
    path = tmp_path / "comma.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=HEADERS, delimiter=",")
        writer.writeheader()
        writer.writerow(_row(quantity="2"))

    document = validate_document(read_csv(path))
    assert document.customer == "ООО «Клиент, тест»"


def test_csv_rejects_inconsistent_metadata(tmp_path) -> None:
    path = tmp_path / "bad.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=HEADERS, delimiter=";")
        writer.writeheader()
        writer.writerow(_row())
        writer.writerow(_row(seller="Другой продавец"))

    with pytest.raises(ValidationError, match="Строка 3.*seller"):
        read_csv(path)


def test_json_numbers_are_parsed_directly_as_decimal(tmp_path, valid_data: dict) -> None:
    path = tmp_path / "number.json"
    text = json.dumps(valid_data, ensure_ascii=False).replace('"quantity": "2"', '"quantity": 0.1', 1)
    path.write_text(text, encoding="utf-8")

    raw = read_json(path)
    assert raw["items"][0]["quantity"] == Decimal("0.1")
    assert validate_document(raw).items[0].quantity == Decimal("0.1")


def test_json_scientific_number_is_exact_decimal(tmp_path, valid_data: dict) -> None:
    path = tmp_path / "scientific.json"
    text = json.dumps(valid_data, ensure_ascii=False).replace(
        '"quantity": "2"', '"quantity": 1.25e1', 1
    )
    path.write_text(text, encoding="utf-8")

    raw = read_json(path)

    assert raw["items"][0]["quantity"] == Decimal("12.5")
    assert validate_document(raw).items[0].quantity == Decimal("12.5")


def test_json_rejects_duplicate_keys(tmp_path) -> None:
    path = tmp_path / "duplicate.json"
    path.write_text('{"document_type":"receipt","document_type":"order"}', encoding="utf-8")
    with pytest.raises(DataReadError, match="повторяющийся ключ"):
        read_json(path)


@pytest.mark.parametrize("date_value", ["14.12.2026", "2026-02-30", ""])
def test_invalid_document_date_is_rejected(valid_data: dict, date_value: str) -> None:
    valid_data["document_date"] = date_value
    with pytest.raises(ValidationError, match="document_date"):
        validate_document(valid_data)


def test_order_requires_customer(valid_data: dict) -> None:
    valid_data["document_type"] = "order"
    valid_data["customer"] = ""
    with pytest.raises(ValidationError, match="customer"):
        validate_document(valid_data)


def test_receipt_allows_empty_customer(valid_data: dict) -> None:
    valid_data["document_type"] = "receipt"
    valid_data["customer"] = ""
    assert validate_document(valid_data).customer == ""


def test_empty_item_name_reports_row(valid_data: dict) -> None:
    valid_data["items"][0]["name"] = ""
    with pytest.raises(ValidationError, match="Строка 1.*name"):
        validate_document(valid_data)


def test_empty_items_are_rejected(valid_data: dict) -> None:
    valid_data["items"] = []
    with pytest.raises(ValidationError, match="непустой массив"):
        validate_document(valid_data)
