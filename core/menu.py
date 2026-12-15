"""Повторяющееся консольное меню приложения."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from config import DATA_DIR, PDF_OUTPUT_DIR

from .errors import ApplicationError
from .file_opener import open_pdf
from .paths import resolve_input_path
from .sample_data import create_sample_files
from .service import GenerationService


LOGGER = logging.getLogger(__name__)
InputFunction = Callable[[str], str]
OutputFunction = Callable[[str], None]


class ConsoleMenu:
    def __init__(
        self,
        *,
        no_open: bool = False,
        input_function: InputFunction = input,
        output_function: OutputFunction = print,
        service: GenerationService | None = None,
        data_dir: Path = DATA_DIR,
        pdf_dir: Path = PDF_OUTPUT_DIR,
    ) -> None:
        self.no_open = no_open
        self.input = input_function
        self.output = output_function
        self.service = service or GenerationService()
        self.data_dir = data_dir
        self.pdf_dir = pdf_dir

    def run(self) -> None:
        while True:
            self._show_main()
            choice = self.input("Выберите действие (1–5): ").strip()
            if choice == "1":
                self._create_samples()
            elif choice == "2":
                self._generate("csv")
            elif choice == "3":
                self._generate("json")
            elif choice == "4":
                self._open_existing()
            elif choice == "5":
                self.output("Работа завершена.")
                return
            else:
                self.output("Неверный выбор. Введите число от 1 до 5.")

    def _show_main(self) -> None:
        self.output("=====================================")
        self.output("      ГЕНЕРАТОР PDF-ДОКУМЕНТОВ")
        self.output("=====================================")
        self.output("1. Создать учебные CSV и JSON")
        self.output("2. Сгенерировать PDF из CSV")
        self.output("3. Сгенерировать PDF из JSON")
        self.output("4. Открыть ранее созданный PDF")
        self.output("5. Выход")

    def _create_samples(self) -> None:
        try:
            result = create_sample_files(self.data_dir)
        except OSError as exc:
            LOGGER.exception("Ошибка создания учебных файлов")
            self.output(f"Ошибка: не удалось создать учебные файлы: {exc}")
            return
        self.output(f"Создано файлов: {len(result.created)}.")
        for path in result.created:
            self.output(f"  {path}")
        if result.skipped:
            self.output(
                f"Без изменений оставлено существующих файлов: {len(result.skipped)}."
            )

    def _source_choices(self, extension: str) -> list[Path] | None:
        files = sorted(self.data_dir.glob(f"*.{extension}")) if self.data_dir.exists() else []
        self.output(f"Доступные файлы {extension.upper()}:")
        if files:
            for index, path in enumerate(files, start=1):
                self.output(f"{index}. {path.name}")
            self.output("Все. Обработать все найденные файлы")
        else:
            self.output("Учебные файлы не найдены.")
        self.output("П. Ввести собственный путь")
        self.output("0. Вернуться в главное меню")
        choice = self.input("Выберите файл: ").strip().lower()
        if choice == "0":
            return None
        if choice in {"все", "all", "a"}:
            if not files:
                self.output("Нет файлов для пакетной обработки.")
                return None
            return files
        if choice in {"п", "p", "path"}:
            value = self.input("Введите путь к файлу (пустая строка — отмена): ").strip()
            if not value:
                self.output("Операция отменена.")
                return None
            path = resolve_input_path(value)
            return [path]
        try:
            number = int(choice)
        except ValueError:
            self.output("Неверный выбор файла.")
            return None
        if number < 1 or number > len(files):
            self.output("Файла с таким номером нет.")
            return None
        return [files[number - 1]]

    def _generate(self, extension: str) -> None:
        sources = self._source_choices(extension)
        if not sources:
            return
        last_pdf: Path | None = None
        for source in sources:
            try:
                result = self.service.generate(source, extension)
            except ApplicationError as exc:
                LOGGER.exception("Ошибка обработки %s", source)
                self.output(f"Ошибка в файле «{source}»: {exc}")
                continue
            except Exception as exc:
                LOGGER.exception("Непредвиденная ошибка обработки %s", source)
                self.output(f"Непредвиденная ошибка в файле «{source}»: {exc}")
                continue
            self.output(f"HTML создан: {result.html}")
            self.output(f"PDF создан: {result.pdf}")
            last_pdf = result.pdf
        if last_pdf is not None:
            self._open(last_pdf)

    def _open_existing(self) -> None:
        files = sorted(self.pdf_dir.glob("*.pdf")) if self.pdf_dir.exists() else []
        if not files:
            self.output("Ранее созданные PDF не найдены.")
            return
        self.output("Созданные PDF:")
        for index, path in enumerate(files, start=1):
            self.output(f"{index}. {path.name}")
        self.output("0. Вернуться в главное меню")
        choice = self.input("Выберите PDF: ").strip()
        if choice == "0":
            return
        try:
            number = int(choice)
        except ValueError:
            self.output("Неверный выбор PDF.")
            return
        if number < 1 or number > len(files):
            self.output("PDF с таким номером не найден.")
            return
        self._open(files[number - 1])

    def _open(self, path: Path) -> None:
        if self.no_open:
            self.output(f"Автоматическое открытие отключено. PDF: {path.resolve()}")
            return
        try:
            open_pdf(path)
        except ApplicationError as exc:
            LOGGER.warning("PDF сохранён, но не открыт: %s", exc)
            self.output(f"PDF сохранён, но не открыт: {exc}")
