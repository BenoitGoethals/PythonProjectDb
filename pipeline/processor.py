import asyncio
import csv
import io
import logging
import time
from collections.abc import Callable
from pathlib import Path

import aiofiles
import asyncpg

from db.pool import DatabasePool
from pipeline.analyser import CsvAnalyser
from pipeline.models import AnalysisResult, ProcessResult

log = logging.getLogger(__name__)

# Rows per COPY batch — larger = faster, but less granular progress updates
COPY_BATCH = 1_000


class CsvProcessor:
    """
    Orchestrates the full CSV → DB pipeline for a single file.
    Uses PostgreSQL COPY protocol for bulk inserts (20-50× faster than row-by-row).

    Pipeline per file:
      1. Read + cast all rows in Python (no DB connection held)
      2. Acquire connection → transaction
      3. DROP / CREATE table
      4. COPY records in batches → report progress
    """

    def __init__(self, pool: DatabasePool, analyser: CsvAnalyser) -> None:
        self._pool = pool
        self._analyser = analyser

    # ── Public ────────────────────────────────────────────────────────────────

    async def process(
        self,
        path: Path,
        on_progress: Callable[[int, int], None] | None = None,
        analysis: AnalysisResult | None = None,
    ) -> ProcessResult:
        log.info("[%s] ▶ Processing → table '%s'",
                 path.name, CsvAnalyser.sanitize_name(path.stem))
        start = time.perf_counter()

        try:
            if analysis is None:
                analysis = await self._analyser.analyse(path)

            # Step 1 — read & cast entirely in Python, no DB connection held
            log.info("[%s] Reading and casting %d rows...",
                     path.name, analysis.row_count)
            records, pre_failed = await self._prepare_records(analysis)

            # Step 2 — DB: drop → create → COPY
            inserted, copy_failed = await self._run_pipeline(
                analysis, records, on_progress
            )

            return ProcessResult(
                table_name=analysis.table_name,
                rows_inserted=inserted,
                rows_failed=pre_failed + copy_failed,
                duration_seconds=time.perf_counter() - start,
                analysis=analysis,
            )

        except Exception as exc:
            log.error("[%s] ✘ Failed: %s", path.name, exc)
            return ProcessResult(
                table_name=CsvAnalyser.sanitize_name(path.stem),
                rows_inserted=0,
                rows_failed=0,
                duration_seconds=time.perf_counter() - start,
                analysis=analysis or AnalysisResult(
                    table_name=CsvAnalyser.sanitize_name(path.stem),
                    columns=[],
                    row_count=0,
                    source_path=path,
                ),
                error=str(exc),
            )

    # ── Step 1: read + cast (pure Python, no DB) ──────────────────────────────

    async def _prepare_records(
        self, analysis: AnalysisResult
    ) -> tuple[list[tuple], int]:
        """Read the CSV and cast every value. Returns (records, skipped_count)."""
        async with aiofiles.open(
            analysis.source_path, newline="", encoding="utf-8-sig"
        ) as f:
            content = await f.read()

        cols = analysis.columns
        raw_rows = list(csv.reader(io.StringIO(content)))[1:]   # skip header

        records: list[tuple] = []
        skipped = 0

        for raw in raw_rows:
            if not any(raw):
                continue
            padded = (raw + [""] * len(cols))[: len(cols)]
            try:
                records.append(tuple(
                    self._analyser.cast_value(v, c.pg_type)
                    for v, c in zip(padded, cols)
                ))
            except Exception as exc:
                skipped += 1
                log.debug("[%s] Cast failed, row skipped: %s", analysis.source_path.name, exc)

        return records, skipped

    # ── Step 2: DB pipeline ───────────────────────────────────────────────────

    async def _run_pipeline(
        self,
        analysis: AnalysisResult,
        records: list[tuple],
        on_progress: Callable[[int, int], None] | None,
    ) -> tuple[int, int]:
        async with self._pool.acquire() as conn:
            async with conn.transaction():
                await self._drop_and_create(conn, analysis)
                inserted, failed = await self._copy_batched(
                    conn, analysis, records, on_progress
                )
        return inserted, failed

    async def _drop_and_create(
        self, conn: asyncpg.Connection, analysis: AnalysisResult
    ) -> None:
        table = analysis.table_name
        col_defs = ", ".join(f'"{c.name}" {c.pg_type}' for c in analysis.columns)
        await conn.execute(f'DROP TABLE IF EXISTS "{table}"')
        await conn.execute(
            f'CREATE TABLE "{table}" (id SERIAL PRIMARY KEY, {col_defs})'
        )
        log.info("[%s] Table '%s' created.", analysis.source_path.name, table)

    async def _copy_batched(
        self,
        conn: asyncpg.Connection,
        analysis: AnalysisResult,
        records: list[tuple],
        on_progress: Callable[[int, int], None] | None,
    ) -> tuple[int, int]:
        """COPY records in batches — orders of magnitude faster than execute()."""
        cols = [c.name for c in analysis.columns]
        total = len(records)
        inserted = failed = 0

        log.info("[%s] COPY %d records in batches of %d...",
                 analysis.source_path.name, total, COPY_BATCH)

        for offset in range(0, total, COPY_BATCH):
            batch = records[offset: offset + COPY_BATCH]
            try:
                await conn.copy_records_to_table(
                    analysis.table_name,
                    records=batch,
                    columns=cols,
                )
                inserted += len(batch)
            except Exception as exc:
                failed += len(batch)
                log.warning("[%s] Batch at offset %d failed: %s",
                            analysis.source_path.name, offset, exc)

            if on_progress:
                on_progress(inserted + failed, total)
                await asyncio.sleep(0)   # yield to Qt event loop

        return inserted, failed
