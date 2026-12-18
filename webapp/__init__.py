"""Фабрика локального веб-интерфейса генератора документов."""

from __future__ import annotations

import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from flask import Flask, Response, abort, jsonify, render_template, request, send_from_directory
from jinja2 import FileSystemLoader
from werkzeug.exceptions import RequestEntityTooLarge

from config import DATA_DIR, DOCUMENT_NAMES, PROJECT_ROOT
from core.errors import ApplicationError
from core.formatters import format_date, format_money, format_quantity
from core.models import GeneratedFiles
from core.service import GenerationService


LOGGER = logging.getLogger(__name__)
ALLOWED_EXTENSIONS = {"csv", "json"}
DEFAULT_UPLOAD_LIMIT = 2 * 1024 * 1024


def _available_samples(data_dir: Path) -> list[Path]:
    return sorted(
        path
        for path in data_dir.iterdir()
        if path.is_file() and path.suffix.lower().lstrip(".") in ALLOWED_EXTENSIONS
    ) if data_dir.is_dir() else []


def _recent_pdfs(pdf_dir: Path, limit: int = 8) -> list[dict[str, Any]]:
    if not pdf_dir.is_dir():
        return []
    paths = sorted(
        (path for path in pdf_dir.glob("*.pdf") if path.is_file()),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    return [
        {"name": path.name, "size_kb": max(1, round(path.stat().st_size / 1024))}
        for path in paths[:limit]
    ]


def create_app(
    config: dict[str, Any] | None = None,
    *,
    service: GenerationService | None = None,
    data_dir: Path = DATA_DIR,
) -> Flask:
    """Создать Flask-приложение с внедряемыми путями для тестов."""

    app = Flask(
        __name__,
        template_folder=str(PROJECT_ROOT / "web_templates"),
        static_folder=str(PROJECT_ROOT / "web_static"),
        static_url_path="/static",
    )
    app.config.from_mapping(
        MAX_CONTENT_LENGTH=DEFAULT_UPLOAD_LIMIT,
        UPLOAD_TEMP_DIR=PROJECT_ROOT / "tmp" / "web_uploads",
    )
    if config:
        app.config.update(config)
    app.jinja_loader = FileSystemLoader([
        str(PROJECT_ROOT / "web_templates"),
        str(PROJECT_ROOT / "templates"),
    ])

    generation_service = service or GenerationService()
    sample_dir = Path(app.config.get("DATA_DIR", data_dir)).expanduser().resolve()
    upload_temp_dir = Path(app.config["UPLOAD_TEMP_DIR"]).expanduser().resolve()
    app.extensions["generation_service"] = generation_service

    app.jinja_env.filters.update(
        format_date=format_date,
        format_money=format_money,
        format_quantity=format_quantity,
    )

    def render_home(
        *,
        error: str | None = None,
        result: GeneratedFiles | None = None,
        source_label: str | None = None,
        status: int = 200,
    ) -> tuple[str, int]:
        samples = _available_samples(sample_dir)
        return (
            render_template(
                "index.html",
                document_names=DOCUMENT_NAMES,
                error=error,
                max_upload_mb=app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024),
                recent_pdfs=_recent_pdfs(generation_service.pdf_dir),
                result=result,
                samples=samples,
                source_label=source_label,
            ),
            status,
        )

    @app.after_request
    def add_security_headers(response: Response) -> Response:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; "
            "style-src 'self'; script-src 'self'; base-uri 'self'; form-action 'self'"
        )
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.get("/")
    def index() -> tuple[str, int]:
        return render_home()

    @app.post("/generate")
    def generate() -> tuple[str, int]:
        source_mode = request.form.get("source_mode", "sample")
        try:
            if source_mode == "sample":
                sample_name = request.form.get("sample_name", "").strip()
                samples = {path.name: path for path in _available_samples(sample_dir)}
                source = samples.get(sample_name)
                if source is None:
                    return render_home(
                        error="Выберите учебный файл из списка.", status=400
                    )
                result = generation_service.generate(source)
                source_label = source.name
            elif source_mode == "upload":
                uploaded = request.files.get("source_file")
                if uploaded is None or not uploaded.filename:
                    return render_home(
                        error="Выберите CSV- или JSON-файл для загрузки.", status=400
                    )
                extension = Path(uploaded.filename).suffix.lower().lstrip(".")
                if extension not in ALLOWED_EXTENSIONS:
                    return render_home(
                        error="Поддерживаются только файлы CSV и JSON.", status=400
                    )
                upload_temp_dir.mkdir(parents=True, exist_ok=True)
                with TemporaryDirectory(prefix="request-", dir=upload_temp_dir) as directory:
                    source = Path(directory) / f"source.{extension}"
                    uploaded.save(source)
                    result = generation_service.generate(source, extension)
                source_label = uploaded.filename
            else:
                return render_home(error="Неизвестный способ выбора файла.", status=400)
        except ApplicationError as exc:
            LOGGER.warning("Веб-генерация отклонена: %s", exc)
            return render_home(error=str(exc), status=400)
        except OSError as exc:
            LOGGER.exception("Ошибка файловой системы при веб-генерации")
            return render_home(
                error=f"Не удалось сохранить результат: {exc}", status=500
            )

        return render_home(result=result, source_label=source_label)

    @app.get("/download/<kind>/<filename>")
    def download(kind: str, filename: str) -> Response:
        if Path(filename).name != filename:
            abort(404)
        if kind == "pdf" and Path(filename).suffix.lower() == ".pdf":
            directory = generation_service.pdf_dir
        elif kind == "html" and Path(filename).suffix.lower() == ".html":
            directory = generation_service.html_dir
        else:
            abort(404)
        return send_from_directory(directory, filename, as_attachment=True)

    @app.get("/health")
    def health() -> Response:
        return jsonify(status="ok", service="pdf-generator")

    @app.errorhandler(RequestEntityTooLarge)
    def file_too_large(_error: RequestEntityTooLarge) -> tuple[str, int]:
        limit_mb = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
        return render_home(
            error=f"Файл слишком большой. Максимальный размер — {limit_mb} МБ.",
            status=413,
        )

    @app.errorhandler(404)
    def page_not_found(_error: Exception) -> tuple[str, int]:
        return render_home(error="Страница или файл не найдены.", status=404)

    @app.errorhandler(405)
    def method_not_allowed(_error: Exception) -> tuple[str, int]:
        return render_home(error="Этот способ обращения к странице не поддерживается.", status=405)

    @app.errorhandler(500)
    def internal_error(error: Exception) -> tuple[str, int]:
        LOGGER.error("Внутренняя ошибка веб-приложения: %s", error)
        return render_home(
            error="Внутренняя ошибка приложения. Подробности записаны в журнал.",
            status=500,
        )

    return app
