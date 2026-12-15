from __future__ import annotations

import json
from pathlib import Path

import pytest
from pypdf import PdfReader

from config import DATA_DIR
from core.errors import ValidationError
from core.service import GenerationService


EXPECTED_TEXT = {
    "receipt": ("Товарный чек", "Бумага А4", "2 210,00 ₽"),
    "order": ("Заказ клиента", "Консультация", "13 100,00 ₽"),
    "quotation": ("Коммерческое предложение", "Ноутбук", "178 500,00 ₽"),
}


@pytest.mark.parametrize("extension", ["csv", "json"])
@pytest.mark.parametrize("name", sorted(EXPECTED_TEXT))
def test_all_sample_pdfs_are_readable_and_contain_expected_text(
    tmp_path: Path, name: str, extension: str
) -> None:
    service = GenerationService(
        html_dir=tmp_path / "html", pdf_dir=tmp_path / "pdf"
    )
    result = service.generate(DATA_DIR / f"{name}.{extension}")

    assert result.html.is_file()
    assert result.pdf.is_file()
    assert result.pdf.stat().st_size > 1_000
    reader = PdfReader(result.pdf)
    assert len(reader.pages) >= 1
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    for expected in EXPECTED_TEXT[name]:
        assert expected in text


def test_long_table_spans_pages_and_repeats_header(tmp_path: Path, valid_data: dict) -> None:
    valid_data["document_number"] = "КП-ДЛИННЫЙ"
    valid_data["items"] = [
        {
            "name": f"Очень длинное наименование учебной позиции номер {number} " * 2,
            "unit": "шт.",
            "quantity": "1.25",
            "unit_price": "12.34",
        }
        for number in range(1, 61)
    ]
    source = tmp_path / "long.json"
    source.write_text(json.dumps(valid_data, ensure_ascii=False), encoding="utf-8")
    service = GenerationService(
        html_dir=tmp_path / "html", pdf_dir=tmp_path / "pdf"
    )

    result = service.generate(source)
    reader = PdfReader(result.pdf)

    assert len(reader.pages) >= 3
    page_texts = [page.extract_text() or "" for page in reader.pages]
    table_pages = [text for text in page_texts if "позиции номер" in text]
    assert len(table_pages) >= 3
    assert all("Наименование" in text for text in table_pages)
    assert any("позиции номер 60" in text for text in page_texts)


def test_invalid_source_creates_no_output(tmp_path: Path, valid_data: dict) -> None:
    valid_data["items"][0]["unit_price"] = "-1"
    source = tmp_path / "invalid.json"
    source.write_text(json.dumps(valid_data, ensure_ascii=False), encoding="utf-8")
    html_dir = tmp_path / "html"
    pdf_dir = tmp_path / "pdf"
    service = GenerationService(html_dir=html_dir, pdf_dir=pdf_dir)

    with pytest.raises(ValidationError):
        service.generate(source)

    assert not list(html_dir.glob("*")) if html_dir.exists() else True
    assert not list(pdf_dir.glob("*")) if pdf_dir.exists() else True
