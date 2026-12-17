from __future__ import annotations

import io
from pathlib import Path

import pytest

from config import DATA_DIR
from core.service import GenerationService
from webapp import create_app


@pytest.fixture
def web_client(tmp_path: Path):
    service = GenerationService(
        html_dir=tmp_path / "output" / "html",
        pdf_dir=tmp_path / "output" / "pdf",
    )
    app = create_app(
        {
            "TESTING": True,
            "UPLOAD_TEMP_DIR": tmp_path / "uploads",
        },
        service=service,
        data_dir=DATA_DIR,
    )
    return app.test_client(), service


def test_home_page_is_russian_and_lists_samples(web_client) -> None:
    client, _service = web_client

    response = client.get("/")

    assert response.status_code == 200
    assert "Из данных — в аккуратный PDF" in response.text
    assert "receipt.json" in response.text
    assert "Учебный товарный чек · JSON" in response.text
    assert "Order · CSV" not in response.text
    assert response.headers["Content-Security-Policy"].startswith("default-src 'self'")
    assert response.headers["X-Frame-Options"] == "DENY"


def test_health_endpoint(web_client) -> None:
    client, _service = web_client

    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"service": "pdf-generator", "status": "ok"}


def test_generate_from_sample_and_download_both_formats(web_client) -> None:
    client, service = web_client

    response = client.post(
        "/generate",
        data={"source_mode": "sample", "sample_name": "receipt.json"},
    )

    assert response.status_code == 200
    assert "Документ готов" in response.text
    assert "2 210,00 ₽" in response.text
    pdf_path = next(service.pdf_dir.glob("*.pdf"))
    html_path = next(service.html_dir.glob("*.html"))

    pdf_response = client.get(f"/download/pdf/{pdf_path.name}")
    html_response = client.get(f"/download/html/{html_path.name}")

    assert pdf_response.status_code == 200
    assert pdf_response.data.startswith(b"%PDF-")
    assert pdf_response.headers["Content-Disposition"].startswith("attachment")
    assert html_response.status_code == 200
    assert b'<html lang="ru">' in html_response.data


def test_generate_from_uploaded_json(web_client) -> None:
    client, service = web_client
    content = (DATA_DIR / "quotation.json").read_bytes()

    response = client.post(
        "/generate",
        data={
            "source_mode": "upload",
            "source_file": (io.BytesIO(content), "моё предложение.json"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert "моё предложение.json" in response.text
    assert "178 500,00 ₽" in response.text
    assert len(list(service.pdf_dir.glob("*.pdf"))) == 1


@pytest.mark.parametrize("filename", ["payload.exe", "document.txt", "archive.json.zip"])
def test_upload_rejects_unsupported_extensions(web_client, filename: str) -> None:
    client, service = web_client

    response = client.post(
        "/generate",
        data={
            "source_mode": "upload",
            "source_file": (io.BytesIO(b"test"), filename),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert "Поддерживаются только файлы CSV и JSON" in response.text
    assert not list(service.pdf_dir.glob("*.pdf"))


def test_invalid_uploaded_data_creates_no_pdf(web_client) -> None:
    client, service = web_client

    response = client.post(
        "/generate",
        data={
            "source_mode": "upload",
            "source_file": (io.BytesIO(b'{"document_type":"unknown"}'), "invalid.json"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert "Документ не создан" in response.text
    assert not list(service.pdf_dir.glob("*.pdf"))


def test_sample_selection_cannot_escape_data_directory(web_client) -> None:
    client, service = web_client

    response = client.post(
        "/generate",
        data={"source_mode": "sample", "sample_name": "../SPEC.md"},
    )

    assert response.status_code == 400
    assert "Выберите учебный файл из списка" in response.text
    assert not list(service.pdf_dir.glob("*.pdf"))


def test_upload_limit_returns_russian_error(tmp_path: Path) -> None:
    service = GenerationService(
        html_dir=tmp_path / "html",
        pdf_dir=tmp_path / "pdf",
    )
    app = create_app(
        {
            "TESTING": True,
            "MAX_CONTENT_LENGTH": 128,
            "UPLOAD_TEMP_DIR": tmp_path / "uploads",
        },
        service=service,
        data_dir=DATA_DIR,
    )

    response = app.test_client().post(
        "/generate",
        data={
            "source_mode": "upload",
            "source_file": (io.BytesIO(b"x" * 1024), "large.json"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 413
    assert "Файл слишком большой" in response.text


def test_missing_download_has_russian_404(web_client) -> None:
    client, _service = web_client

    response = client.get("/download/pdf/missing.pdf")

    assert response.status_code == 404
    assert "Страница или файл не найдены" in response.text
