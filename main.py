"""
CSV → DB Processor
==================
Two modes of operation:

  Watch mode  (default)
    python main.py
    Watches WATCH_DIR for new CSV files and processes each one as it arrives.
    Also processes any CSV files already present at startup.

  File mode
    python main.py file1.csv file2.csv ...
    Processes the given files once and exits. Glob patterns are supported:
      python main.py csv/*.csv

Config via environment variables (or .env file):
  WATCH_DIR   directory to watch          (default: csv_input)
  DB_DSN      asyncpg connection string   (default: postgres://postgres:postgres@localhost:5432/postgres)
  POOL_MIN    min pool connections        (default: 2)
  POOL_MAX    max pool connections        (default: 10)
"""
import argparse
import asyncio
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from config import Config
from db.pool import DatabasePool
from pipeline.analyser import CsvAnalyser
from pipeline.processor import CsvProcessor
from pipeline.summary import SummaryPrinter
from watcher.handler import CsvWatcher


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )


def _parse_args() -> list[Path]:
    """Return explicit file list from argv, or empty list for watch mode."""
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="CSV → PostgreSQL bulk loader",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  python main.py                        # watch mode\n"
            "  python main.py sales.csv orders.csv   # process specific files\n"
            "  python main.py csv/*.csv              # glob (shell expands it)\n"
        ),
    )
    parser.add_argument(
        "files",
        nargs="*",
        metavar="FILE",
        help="CSV files to process (omit to enter watch mode)",
    )
    args = parser.parse_args()
    paths = [Path(f) for f in args.files]

    # Validate that every supplied path exists and is a CSV
    bad = [p for p in paths if not p.exists() or p.suffix.lower() != ".csv"]
    if bad:
        for p in bad:
            print(f"  error: not found or not a CSV — {p}", file=sys.stderr)
        sys.exit(1)

    return paths


class App:
    """Wires all components together and runs the main event loop."""

    def __init__(self) -> None:
        _setup_logging()
        self._config = Config.from_env()
        self._pool = DatabasePool(self._config)
        self._analyser = CsvAnalyser()
        self._processor = CsvProcessor(self._pool, self._analyser)
        self._printer = SummaryPrinter()

    async def run(self, files: list[Path]) -> None:
        self._print_banner(files)

        async with self._pool:
            if files:
                await self._process_files(files)
            else:
                await self._watch_mode()

        logging.getLogger(__name__).info("Shutdown complete.")

    # ── Modes ─────────────────────────────────────────────────────────────────

    async def _watch_mode(self) -> None:
        """Process pre-existing CSVs then keep watching for new ones."""
        await self._process_files(sorted(self._config.watch_dir.glob("*.csv")))

        async with CsvWatcher(self._config) as watcher:
            logging.getLogger(__name__).info(
                "Ready. Drop CSV files into '%s'. Press Ctrl+C to stop.",
                self._config.watch_dir,
            )
            try:
                async for path in watcher.files():
                    asyncio.create_task(self._handle_file(path))
            except (KeyboardInterrupt, asyncio.CancelledError):
                pass

    async def _process_files(self, files: list[Path]) -> None:
        """Process a list of files concurrently and return when all are done."""
        if not files:
            return
        log = logging.getLogger(__name__)
        log.info("Processing %d file(s)...", len(files))
        await asyncio.gather(*(self._handle_file(p) for p in files))

    # ── Shared ────────────────────────────────────────────────────────────────

    async def _handle_file(self, path: Path) -> None:
        self._printer.print_columns(await self._analyser.analyse(path))
        result = await self._processor.process(path)
        self._printer.print_result(result)

    def _print_banner(self, files: list[Path]) -> None:
        mode = f"{len(files)} file(s)" if files else f"watch  {self._config.watch_dir.resolve()}"
        csv_files = sorted(self._config.watch_dir.glob("*.csv"))

        print()
        print("  ╔══════════════════════════════════════╗")
        print("  ║       CSV → DB  Processor            ║")
        print("  ╚══════════════════════════════════════╝")
        print(f"  Mode      : {mode}")
        print(f"  Database  : {self._config.db_dsn}")
        print(f"  Pool      : min={self._config.pool_min}  max={self._config.pool_max}")
        print()

        if csv_files:
            print(f"  CSV files in ./{self._config.watch_dir}/  ({len(csv_files)} found)")
            print("  " + "─" * 44)
            for i, p in enumerate(csv_files, start=1):
                size_kb = p.stat().st_size / 1024
                print(f"  {i:>3}.  {p.name:<30}  {size_kb:>8.1f} KB")
            print()
        else:
            print(f"  No CSV files found in ./{self._config.watch_dir}/")
            print()


if __name__ == "__main__":
    file_list = _parse_args()
    asyncio.run(App().run(file_list))
