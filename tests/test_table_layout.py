"""Проверки полноты таблиц и переноса текста при реальном PDF-рендеринге."""

import io
import json
from html.parser import HTMLParser

import pdfplumber
import pytest

from core.service import GenerationService
from webapp import create_app


class TableCells(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.cells = []
        self.current = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag in {"td", "th"}:
            self.current = []

    def handle_data(self, data):
        if self.current is not None:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag in {"td", "th"} and self.current is not None:
            self.cells.append("".join(self.current).strip())
            self.current = None


@pytest.mark.parametrize("surface", ["html", "web"])
def test_all_document_values_are_in_cells(tmp_path, valid_data, surface):
    valid_data["seller"] = 'Поставщик <оборудования> & услуг'
    valid_data["notes"] = "Первая строка\nВторая строка"
    valid_data["items"] = [
        {"name": f"Позиция {i}", "unit": "час", "quantity": "1.5", "unit_price": "12.34"}
        for i in range(1, 9)
    ]
    source = tmp_path / "source.json"
    source.write_text(json.dumps(valid_data, ensure_ascii=False), encoding="utf-8")
    service = GenerationService(html_dir=tmp_path / "html", pdf_dir=tmp_path / "pdf")
    if surface == "html":
        html = service.generate(source).html.read_text(encoding="utf-8")
    else:
        app = create_app(
            {"TESTING": True, "UPLOAD_TEMP_DIR": tmp_path / "uploads"}, service=service
        )
        response = app.test_client().post("/generate", data={
            "source_mode": "upload",
            "source_file": (io.BytesIO(source.read_bytes()), "source.json"),
        })
        assert response.status_code == 200
        html = response.text
    cells = TableCells(html).cells
    for value in (
        "Коммерческое предложение", "КП-001", "14.12.2026", valid_data["seller"],
        valid_data["customer"], valid_data["notes"], "14.01.2027", "8",
        "№", "Наименование", "Ед. изм.", "Количество", "Цена", "Сумма",
        "1,5", "12,34 ₽", "18,51 ₽", "148,08 ₽",
        *(f"Позиция {i}" for i in range(1, 9)),
    ):
        assert value in cells
    assert "<оборудования>" not in html


def test_pdf_wraps_and_centers_long_values_inside_bordered_cells(tmp_path, valid_data):
    long_name = "ДлинноеНаименованиеБезПробелов" * 5
    valid_data["seller"] = "Поставщик" * 35
    valid_data["notes"] = "Первая строка\nВторая строка"
    valid_data["items"] = [{
        "name": long_name, "unit": "единицаИзмерения" * 3,
        "quantity": "1.1234567890123456789", "unit_price": "123456789012.34",
    }]
    source = tmp_path / "long.json"
    source.write_text(json.dumps(valid_data, ensure_ascii=False), encoding="utf-8")
    result = GenerationService(
        html_dir=tmp_path / "Каталог с пробелами" / "html",
        pdf_dir=tmp_path / "pdf",
    ).generate(source)

    with pdfplumber.open(result.pdf) as pdf:
        page = pdf.pages[0]
        tables = page.find_tables()
        # PDF-инструмент может объединить соседние таблицы по общим границам.
        item_table, row_index = next(
            (table, index + 1)
            for table in tables
            for index, row in enumerate(table.extract())
            if "Наименование" in row and "№" in row
        )
        row_cells = [cell for cell in item_table.rows[row_index].cells if cell]
        assert len(row_cells) == 6
        name_box = row_cells[1]
        name_text = page.crop(name_box).extract_text()
        assert "\n" in name_text
        assert name_text.replace("\n", "") == long_name
        # Каждая строка каждого значения центрирована в своей ячейке.
        for bbox in row_cells:
            lines = page.crop(bbox).extract_text_lines()
            assert lines
            for line in lines:
                # Извлечение не учитывает пробел на конце перенесённой строки.
                assert abs((line["x0"] + line["x1"]) / 2 - (bbox[0] + bbox[2]) / 2) < 2
            assert abs((lines[0]["top"] + lines[-1]["bottom"]) / 2 - (bbox[1] + bbox[3]) / 2) < 2
        # Ни длинные слова, ни большие числа не выходят за поля A4.
        for page in pdf.pages:
            assert all(39 <= char["x0"] <= char["x1"] <= page.width - 39 for char in page.chars)
