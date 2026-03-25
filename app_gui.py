"""
Desktop GUI entry point.
Run:  python app_gui.py
"""
import asyncio
import logging
import sys

from dotenv import load_dotenv

load_dotenv()

import qasync
from PyQt6.QtWidgets import QApplication

from config import Config
from db.pool import DatabasePool
from gui.main_window import MainWindow
from gui.styles import STYLESHEET
from pipeline.analyser import CsvAnalyser
from pipeline.processor import CsvProcessor


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )


async def _run_app(pool: DatabasePool, window: MainWindow) -> None:
    window.show()
    # Run until the window is closed
    while window.isVisible():
        await asyncio.sleep(0.05)
    # Clean up pool if connected
    if pool._pool is not None:
        await pool.disconnect()


def main() -> None:
    _setup_logging()

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)

    config = Config.from_env()
    pool = DatabasePool(config)
    analyser = CsvAnalyser()
    processor = CsvProcessor(pool, analyser)

    window = MainWindow(config, pool, analyser, processor)

    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)
    with loop:
        loop.run_until_complete(_run_app(pool, window))


if __name__ == "__main__":
    main()
