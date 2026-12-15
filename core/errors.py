"""Пользовательские исключения с русскоязычными сообщениями."""

from __future__ import annotations


class ApplicationError(Exception):
    """Ожидаемая ошибка приложения, которую можно показать пользователю."""


class DataReadError(ApplicationError):
    """Ошибка чтения или разбора входного файла."""


class ValidationError(ApplicationError):
    """Ошибка проверки данных с необязательным полем и номером строки."""

    def __init__(
        self,
        message: str,
        *,
        field: str | None = None,
        row: int | None = None,
    ) -> None:
        self.message = message
        self.field = field
        self.row = row
        parts: list[str] = []
        if row is not None:
            parts.append(f"Строка {row}")
        if field:
            parts.append(f"поле «{field}»")
        prefix = ", ".join(parts)
        super().__init__(f"{prefix}: {message}" if prefix else message)


class GenerationError(ApplicationError):
    """Ошибка создания HTML или PDF."""


class FileOpenError(ApplicationError):
    """PDF сохранён, но системный просмотрщик запустить не удалось."""
