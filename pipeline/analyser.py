import csv
import io
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import aiofiles

from pipeline.models import AnalysisResult, ColumnMeta

_DATE_FMTS = ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y"]
_BOOL_SET = {"true", "false", "yes", "no", "1", "0", "t", "f"}


class CsvAnalyser:
    """
    Stateless CSV analysis: reads a file, infers PostgreSQL column types,
    and returns an AnalysisResult. Safe to share across concurrent tasks.
    """

    SAMPLE_ROWS = 500

    # ── Public API ────────────────────────────────────────────────────────────

    async def analyse(self, path: Path) -> AnalysisResult:
        """Read the CSV file and return an AnalysisResult with inferred schema."""
        async with aiofiles.open(path, newline="", encoding="utf-8-sig") as f:
            content = await f.read()

        rows = list(csv.reader(io.StringIO(content)))
        if not rows:
            raise ValueError(f"CSV file is empty: {path}")

        raw_headers = rows[0]
        data_rows = rows[1:]
        sample = data_rows[: self.SAMPLE_ROWS]

        columns = [
            self._infer_column(
                name=raw_headers[i],
                samples=[row[i] for row in sample if i < len(row)],
            )
            for i in range(len(raw_headers))
        ]

        return AnalysisResult(
            table_name=self.sanitize_name(path.stem),
            columns=columns,
            row_count=len(data_rows),
            source_path=path,
        )

    # ── Helpers (static — no instance state needed) ───────────────────────────

    @staticmethod
    def sanitize_name(raw: str) -> str:
        name = re.sub(r"[^a-zA-Z0-9_]", "_", raw.strip().lower())
        if name and name[0].isdigit():
            name = "_" + name
        return name or "_col"

    @staticmethod
    def cast_value(value: str, pg_type: str) -> Any:
        """Cast a raw CSV string to the matching Python type for asyncpg."""
        v = value.strip()
        if not v:
            return None
        if pg_type == "BIGINT":
            return int(v)
        if pg_type == "DOUBLE PRECISION":
            return float(v)
        if pg_type == "DATE":
            for fmt in _DATE_FMTS:
                try:
                    return datetime.strptime(v, fmt).date()
                except ValueError:
                    continue
            return None
        if pg_type == "BOOLEAN":
            return v.lower() in {"true", "yes", "1", "t"}
        return v  # TEXT

    # ── Private ───────────────────────────────────────────────────────────────

    def _infer_column(self, name: str, samples: list[str]) -> ColumnMeta:
        clean = [v.strip() for v in samples if v.strip()]
        nullable = len(clean) < len(samples)
        pg_type = self._infer_pg_type(clean)
        return ColumnMeta(
            name=self.sanitize_name(name),
            pg_type=pg_type,
            nullable=nullable,
        )

    @staticmethod
    def _infer_pg_type(clean: list[str]) -> str:
        if not clean:
            return "TEXT"
        try:
            [int(v) for v in clean]
            return "BIGINT"
        except ValueError:
            pass
        try:
            [float(v) for v in clean]
            return "DOUBLE PRECISION"
        except ValueError:
            pass
        for fmt in _DATE_FMTS:
            try:
                [datetime.strptime(v, fmt) for v in clean[:20]]
                return "DATE"
            except ValueError:
                continue
        if all(v.lower() in _BOOL_SET for v in clean):
            return "BOOLEAN"
        return "TEXT"
