import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Config:
    watch_dir: Path
    db_dsn: str
    pool_min: int
    pool_max: int

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            watch_dir=Path(os.getenv("WATCH_DIR", "csv_input")),
            db_dsn=os.getenv(
                "DB_DSN",
                "postgresql://postgres:postgres@localhost:5432/postgres",
            ),
            pool_min=int(os.getenv("POOL_MIN", "2")),
            pool_max=int(os.getenv("POOL_MAX", "10")),
        )
