"""Точка входа консольного генератора PDF."""

from __future__ import annotations

import argparse

from config import configure_logging, ensure_directories
from core.menu import ConsoleMenu


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Генератор русскоязычных PDF-документов из CSV и JSON"
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="не запускать системный просмотрщик PDF",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    ensure_directories()
    configure_logging()
    try:
        ConsoleMenu(no_open=args.no_open).run()
    except (KeyboardInterrupt, EOFError):
        print("\nРабота прервана пользователем.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
