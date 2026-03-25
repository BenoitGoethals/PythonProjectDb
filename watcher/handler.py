import asyncio
import logging
from pathlib import Path
from types import TracebackType

from watchdog.events import FileCreatedEvent, FileSystemEventHandler
from watchdog.observers import Observer

from config import Config

log = logging.getLogger(__name__)


class CsvEventHandler(FileSystemEventHandler):
    """
    Watchdog handler that runs on a background thread.
    Forwards new .csv paths to an asyncio.Queue via call_soon_threadsafe
    so the async side never has to deal with thread safety.
    """

    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        queue: asyncio.Queue[Path],
    ) -> None:
        super().__init__()
        self._loop = loop
        self._queue = queue

    def on_created(self, event: FileCreatedEvent) -> None:
        if event.is_directory:
            return
        path = Path(str(event.src_path))
        if path.suffix.lower() != ".csv":
            return
        log.info("Detected new CSV: %s", path.name)
        self._loop.call_soon_threadsafe(self._queue.put_nowait, path)


class CsvWatcher:
    """
    Async context manager that owns the watchdog Observer thread.
    Yields discovered CSV paths via the async generator files().
    """

    def __init__(self, config: Config) -> None:
        self._config = config
        self._queue: asyncio.Queue[Path] = asyncio.Queue()
        self._observer: Observer | None = None

    async def __aenter__(self) -> "CsvWatcher":
        self._config.watch_dir.mkdir(parents=True, exist_ok=True)
        loop = asyncio.get_event_loop()
        handler = CsvEventHandler(loop, self._queue)
        self._observer = Observer()
        self._observer.schedule(handler, str(self._config.watch_dir), recursive=False)
        self._observer.start()
        log.info("Watching '%s' for CSV files.", self._config.watch_dir)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._observer:
            self._observer.stop()
            self._observer.join()
            log.info("File watcher stopped.")

    async def files(self):
        """Async generator — yields Path objects as CSV files arrive."""
        while True:
            path = await self._queue.get()
            yield path
