from __future__ import annotations

from core.calculator import calculate_document
from core.html_generator import HtmlGenerator
from core.paths import allocate_output_paths, safe_filename_part
from core.validator import validate_document


def test_html_autoescapes_user_data(tmp_path, valid_data: dict) -> None:
    valid_data["seller"] = '<script>alert("x")</script>'
    document = calculate_document(validate_document(valid_data))
    output = tmp_path / "result.html"

    HtmlGenerator().generate(document, output)
    html = output.read_text(encoding="utf-8")

    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert '<html lang="ru">' in html
    assert '<meta charset="UTF-8">' in html
    assert 'href="file:' not in html
    assert 'href="/' not in html


def test_safe_filename_removes_path_traversal_and_windows_characters() -> None:
    result = safe_filename_part('../../CON:<опасный>?*\\номер')
    assert "/" not in result
    assert "\\" not in result
    assert ":" not in result
    assert ".." not in result
    assert "опасный" in result


def test_output_paths_stay_inside_directories_and_gain_suffix(tmp_path, valid_data: dict) -> None:
    valid_data["document_number"] = "../../чужой/файл"
    document = calculate_document(validate_document(valid_data))
    html_dir = tmp_path / "html"
    pdf_dir = tmp_path / "pdf"

    first_html, first_pdf = allocate_output_paths(
        document, "json", html_dir=html_dir, pdf_dir=pdf_dir
    )
    first_html.touch()
    second_html, second_pdf = allocate_output_paths(
        document, "json", html_dir=html_dir, pdf_dir=pdf_dir
    )

    assert first_html.parent == html_dir
    assert first_pdf.parent == pdf_dir
    assert second_html.stem.endswith("_2")
    assert second_pdf.stem.endswith("_2")
