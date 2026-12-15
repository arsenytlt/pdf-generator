from __future__ import annotations

from pathlib import Path

import pytest

from core import file_opener
from core.errors import FileOpenError
from core.menu import ConsoleMenu


def test_menu_rejects_invalid_choice_and_exits() -> None:
    answers = iter(["что-то", "5"])
    output: list[str] = []
    menu = ConsoleMenu(
        input_function=lambda _prompt: next(answers),
        output_function=output.append,
        no_open=True,
    )

    menu.run()

    assert any("Неверный выбор" in line for line in output)
    assert output[-1] == "Работа завершена."


def test_no_open_mode_does_not_call_system_opener(tmp_path, monkeypatch) -> None:
    path = tmp_path / "test.pdf"
    path.write_bytes(b"%PDF-test")
    output: list[str] = []
    monkeypatch.setattr("core.menu.open_pdf", lambda _path: pytest.fail("не должен вызываться"))
    menu = ConsoleMenu(no_open=True, output_function=output.append)

    menu._open(path)

    assert "отключено" in output[-1]


def test_windows_uses_startfile(tmp_path, monkeypatch) -> None:
    path = tmp_path / "test.pdf"
    path.write_bytes(b"%PDF-test")
    calls: list[str] = []
    monkeypatch.setattr(file_opener.platform, "system", lambda: "Windows")
    monkeypatch.setattr(file_opener.os, "startfile", calls.append, raising=False)

    file_opener.open_pdf(path)

    assert calls == [str(path.resolve())]


def test_macos_uses_open_without_shell(tmp_path, monkeypatch) -> None:
    path = tmp_path / "test.pdf"
    path.write_bytes(b"%PDF-test")
    calls: list[list[str]] = []
    monkeypatch.setattr(file_opener.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(file_opener.subprocess, "Popen", lambda args: calls.append(args))

    file_opener.open_pdf(path)

    assert calls == [["open", str(path.resolve())]]


def test_linux_without_display_keeps_pdf_and_reports_error(tmp_path, monkeypatch) -> None:
    path = tmp_path / "test.pdf"
    path.write_bytes(b"%PDF-test")
    monkeypatch.setattr(file_opener.platform, "system", lambda: "Linux")
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)

    with pytest.raises(FileOpenError, match="графическая сессия"):
        file_opener.open_pdf(path)
    assert path.is_file()


def test_open_existing_handles_empty_directory(tmp_path) -> None:
    output: list[str] = []
    menu = ConsoleMenu(pdf_dir=tmp_path, output_function=output.append)

    menu._open_existing()

    assert output == ["Ранее созданные PDF не найдены."]
