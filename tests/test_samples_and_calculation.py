from __future__ import annotations

from decimal import Decimal

import pytest

from config import DATA_DIR
from core.calculator import calculate_document
from core.errors import ValidationError
from core.sample_data import create_sample_files
from core.service import GenerationService
from core.validator import parse_decimal, validate_document


EXPECTED_TOTALS = {
    "receipt": Decimal("2210.00"),
    "order": Decimal("13100.00"),
    "quotation": Decimal("178500.00"),
}


@pytest.mark.parametrize("name", sorted(EXPECTED_TOTALS))
def test_csv_and_json_have_identical_expected_totals(name: str) -> None:
    service = GenerationService()
    csv_document = service.load(DATA_DIR / f"{name}.csv")
    json_document = service.load(DATA_DIR / f"{name}.json")

    assert csv_document.grand_total == EXPECTED_TOTALS[name]
    assert json_document.grand_total == EXPECTED_TOTALS[name]
    assert csv_document.items == json_document.items
    assert len(csv_document.items) == 4


def test_sample_csv_uses_utf8_bom() -> None:
    assert (DATA_DIR / "receipt.csv").read_bytes().startswith(b"\xef\xbb\xbf")


def test_sample_creation_never_overwrites_existing_file(tmp_path) -> None:
    first = create_sample_files(tmp_path)
    protected = tmp_path / "receipt.json"
    protected.write_text("пользовательские данные", encoding="utf-8")

    second = create_sample_files(tmp_path)

    assert len(first.created) == 6
    assert len(second.created) == 0
    assert len(second.skipped) == 6
    assert protected.read_text(encoding="utf-8") == "пользовательские данные"


def test_round_half_up_is_applied_to_each_line(valid_data: dict) -> None:
    valid_data["items"] = [
        {"name": "Тест 1", "unit": "шт.", "quantity": "1.005", "unit_price": "1.00"},
        {"name": "Тест 2", "unit": "шт.", "quantity": "1.005", "unit_price": "1.00"},
    ]
    document = calculate_document(validate_document(valid_data))

    assert [item.line_total for item in document.items] == [
        Decimal("1.01"),
        Decimal("1.01"),
    ]
    assert document.grand_total == Decimal("2.02")


def test_decimal_comma_and_fractional_quantity_are_supported() -> None:
    assert parse_decimal("1,5", "quantity", positive=True) == Decimal("1.5")


@pytest.mark.parametrize("value", ["1,000.50", "1.000,50", "1 000,50", "1,2,3"])
def test_ambiguous_numbers_are_rejected(value: str) -> None:
    with pytest.raises(ValidationError, match="числ"):
        parse_decimal(value, "quantity", positive=True)


def test_price_with_more_than_two_fractional_digits_is_rejected(valid_data: dict) -> None:
    valid_data["items"][0]["unit_price"] = "10.001"
    with pytest.raises(ValidationError, match="не более 2"):
        validate_document(valid_data)


@pytest.mark.parametrize("value", ["0", "-1"])
def test_quantity_must_be_positive(valid_data: dict, value: str) -> None:
    valid_data["items"][0]["quantity"] = value
    with pytest.raises(ValidationError, match="больше нуля"):
        validate_document(valid_data)


def test_price_cannot_be_negative(valid_data: dict) -> None:
    valid_data["items"][0]["unit_price"] = "-0.01"
    with pytest.raises(ValidationError, match="отрицательным"):
        validate_document(valid_data)


def test_float_is_rejected_to_prevent_precision_loss(valid_data: dict) -> None:
    valid_data["items"][0]["quantity"] = 0.1
    with pytest.raises(ValidationError, match="float"):
        validate_document(valid_data)
