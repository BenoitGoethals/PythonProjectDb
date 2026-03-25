from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ColumnMeta:
    name: str       # sanitized, SQL-safe
    pg_type: str    # e.g. "BIGINT", "DOUBLE PRECISION", "DATE", "TEXT"
    nullable: bool  # True if any blank value was seen in the sample


@dataclass
class AnalysisResult:
    table_name: str
    columns: list[ColumnMeta]
    row_count: int          # total data rows (excluding header)
    source_path: Path


@dataclass
class ProcessResult:
    table_name: str
    rows_inserted: int
    rows_failed: int
    duration_seconds: float
    analysis: AnalysisResult
    error: str | None = None  # None on success

    @property
    def success(self) -> bool:
        return self.error is None
