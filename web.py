"""Запуск локального веб-интерфейса генератора PDF."""

from __future__ import annotations

import argparse

from config import configure_logging, ensure_directories
from webapp import create_app


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Локальный веб-интерфейс генератора PDF-документов"
    )
    parser.add_argument("--host", default="127.0.0.1", help="адрес сервера")
    parser.add_argument("--port", type=int, default=5000, help="порт сервера")
    parser.add_argument(
        "--debug", action="store_true", help="режим отладки Flask только для разработки"
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    ensure_directories()
    configure_logging()
    app = create_app()
    app.run(host=args.host, port=args.port, debug=args.debug)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
