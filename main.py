import sys
from typing import Any

from logging_config import configure_logging
from database import build_database
from menu import main_menu


def main() -> int:
    configure_logging()
    stations: dict[Any, Any] = build_database()
    try:
        main_menu(stations=stations)
    except KeyboardInterrupt:
        print("\n\n  Exiting. Safe travels! 🚆")
    return 0


if __name__ == "__main__":
    sys.exit(main())