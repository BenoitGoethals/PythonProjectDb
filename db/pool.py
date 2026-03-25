import logging
from types import TracebackType
from typing import AsyncGenerator

import asyncpg

from config import Config

log = logging.getLogger(__name__)


class DatabasePool:
    """Async context manager that owns the asyncpg connection pool lifecycle."""

    def __init__(self, config: Config) -> None:
        self._config = config
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        log.info(
            "Creating connection pool (min=%d, max=%d)...",
            self._config.pool_min,
            self._config.pool_max,
        )
        self._pool = await asyncpg.create_pool(
            dsn=self._config.db_dsn,
            min_size=self._config.pool_min,
            max_size=self._config.pool_max,
        )
        log.info("Connection pool ready.")

    async def disconnect(self) -> None:
        if self._pool:
            await self._pool.close()
            self._pool = None
            log.info("Connection pool closed.")

    def acquire(self) -> "asyncpg.pool.PoolConnectionProxy":
        if self._pool is None:
            raise RuntimeError("DatabasePool is not connected. Call connect() first.")
        return self._pool.acquire()

    async def __aenter__(self) -> "DatabasePool":
        await self.connect()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.disconnect()
