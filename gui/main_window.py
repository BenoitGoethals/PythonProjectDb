import asyncio
import logging
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFileDialog, QFrame, QHBoxLayout, QLabel,
    QMainWindow, QProgressBar, QPushButton,
    QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from config import Config
from db.pool import DatabasePool
from pipeline.analyser import CsvAnalyser
from pipeline.processor import CsvProcessor
from gui.file_row import (
    COL_DOT, COL_NAME, COL_ROWS, COL_SIZE, COL_TIME,
    MARGINS, SPACING, FileRowWidget,
)

log = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(
        self,
        config: Config,
        pool: DatabasePool,
        analyser: CsvAnalyser,
        processor: CsvProcessor,
    ) -> None:
        super().__init__()
        self._config = config
        self._pool = pool
        self._analyser = analyser
        self._processor = processor
        self._rows: dict[str, FileRowWidget] = {}
        self._processing = False

        self.setWindowTitle("CSV → DB Processor")
        self.setMinimumSize(940, 580)
        self.resize(1060, 680)

        self._build_ui()
        self._populate_from_dir()

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self._build_header())
        layout.addWidget(self._build_col_headers())
        layout.addWidget(self._build_file_list(), stretch=1)
        layout.addWidget(self._build_footer())

    def _build_header(self) -> QWidget:
        w = QWidget()
        w.setObjectName("header")
        h = QHBoxLayout(w)
        h.setContentsMargins(18, 14, 18, 14)
        h.setSpacing(12)

        # Left: title + db info
        info = QVBoxLayout()
        info.setSpacing(3)
        title = QLabel("CSV → DB Processor")
        title.setObjectName("app_title")
        db = QLabel(f"⬡  {self._config.db_dsn}")
        db.setObjectName("subtitle")
        pool_lbl = QLabel(
            f"Pool  min={self._config.pool_min}  max={self._config.pool_max}"
        )
        pool_lbl.setObjectName("subtitle")
        info.addWidget(title)
        info.addWidget(db)
        info.addWidget(pool_lbl)

        # Right: buttons
        btns = QHBoxLayout()
        btns.setSpacing(8)
        self._btn_add = QPushButton("＋  Add Files")
        self._btn_add.setFixedHeight(34)
        self._btn_add.clicked.connect(self._on_add_files)

        self._btn_reset = QPushButton("↺  Reset")
        self._btn_reset.setFixedHeight(34)
        self._btn_reset.clicked.connect(self._on_reset)

        self._btn_process = QPushButton("▶  Process All")
        self._btn_process.setObjectName("btn_primary")
        self._btn_process.setFixedHeight(34)
        self._btn_process.clicked.connect(self._on_process_all)

        btns.addWidget(self._btn_add)
        btns.addWidget(self._btn_reset)
        btns.addWidget(self._btn_process)

        h.addLayout(info)
        h.addStretch()
        h.addLayout(btns)
        return w

    def _build_col_headers(self) -> QWidget:
        w = QWidget()
        w.setObjectName("col_header")
        h = QHBoxLayout(w)
        h.setContentsMargins(*MARGINS)
        h.setSpacing(SPACING)

        def lbl(text: str, width: int | None = None, align=Qt.AlignmentFlag.AlignLeft) -> QLabel:
            l = QLabel(text.upper())
            l.setObjectName("col_label")
            if width:
                l.setFixedWidth(width)
            l.setAlignment(align | Qt.AlignmentFlag.AlignVCenter)
            return l

        right = Qt.AlignmentFlag.AlignRight
        h.addWidget(lbl("", COL_DOT))
        h.addWidget(lbl("File", COL_NAME))
        h.addWidget(lbl("Size", COL_SIZE, right))
        h.addWidget(lbl("Progress"), stretch=1)
        h.addWidget(lbl("Rows", COL_ROWS, right))
        h.addWidget(lbl("Time", COL_TIME, right))
        return w

    def _build_file_list(self) -> QScrollArea:
        self._list_container = QWidget()
        self._list_layout = QVBoxLayout(self._list_container)
        self._list_layout.setContentsMargins(0, 0, 0, 0)
        self._list_layout.setSpacing(0)
        self._list_layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self._list_container)
        return scroll

    def _build_footer(self) -> QWidget:
        w = QWidget()
        w.setObjectName("footer")
        h = QHBoxLayout(w)
        h.setContentsMargins(18, 10, 18, 10)
        h.setSpacing(14)

        self._lbl_overall = QLabel("0 / 0 files")
        self._lbl_overall.setFixedWidth(90)
        self._lbl_overall.setStyleSheet("font-size: 11px; color: #6c7086;")

        self._bar_overall = QProgressBar()
        self._bar_overall.setObjectName("overall")
        self._bar_overall.setRange(0, 100)
        self._bar_overall.setValue(0)
        self._bar_overall.setFixedHeight(10)
        self._bar_overall.setTextVisible(False)

        self._lbl_status = QLabel("Ready")
        self._lbl_status.setObjectName("status_label")
        self._lbl_status.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        self._lbl_status.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        h.addWidget(self._lbl_overall)
        h.addWidget(self._bar_overall, stretch=1)
        h.addWidget(self._lbl_status)
        return w

    # ── Populate ──────────────────────────────────────────────────────────────

    def _populate_from_dir(self) -> None:
        for path in sorted(self._config.watch_dir.glob("*.csv")):
            self._add_row(path)
        self._refresh_overall(0)

    def _add_row(self, path: Path) -> None:
        key = str(path.resolve())
        if key in self._rows:
            return
        row = FileRowWidget(path)
        self._rows[key] = row
        # insert before the trailing stretch
        self._list_layout.insertWidget(self._list_layout.count() - 1, row)

    # ── Button handlers ───────────────────────────────────────────────────────

    def _on_add_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Select CSV files", str(self._config.watch_dir), "CSV files (*.csv)"
        )
        for p in paths:
            self._add_row(Path(p))
        self._refresh_overall(0)

    def _on_reset(self) -> None:
        if self._processing:
            return
        for row in self._rows.values():
            row.reset()
        self._refresh_overall(0)
        self._set_status("Ready")

    def _on_process_all(self) -> None:
        if not self._processing:
            asyncio.ensure_future(self._process_all())

    # ── Async pipeline ────────────────────────────────────────────────────────

    async def _process_all(self) -> None:
        self._processing = True
        self._btn_process.setEnabled(False)
        self._btn_reset.setEnabled(False)

        try:
            self._set_status("Connecting to database…")
            if self._pool._pool is None:
                await self._pool.connect()

            rows = list(self._rows.values())
            done = 0
            total = len(rows)
            sem = asyncio.Semaphore(self._config.pool_max)

            self._set_status(f"Processing {total} file(s)…")

            async def handle(widget: FileRowWidget) -> None:
                nonlocal done
                async with sem:
                    try:
                        analysis = await self._analyser.analyse(widget.path)
                        widget.set_running(analysis.row_count)

                        result = await self._processor.process(
                            widget.path,
                            on_progress=widget.set_progress,
                            analysis=analysis,
                        )
                        widget.set_done(
                            result.rows_inserted,
                            result.rows_failed,
                            result.duration_seconds,
                            result.error,
                        )
                    except Exception as exc:
                        log.error("Unhandled error for %s: %s", widget.path.name, exc)
                        widget.set_done(0, 0, 0.0, str(exc))
                    finally:
                        done += 1
                        self._refresh_overall(done)

            await asyncio.gather(*(handle(w) for w in rows))
            self._set_status(f"Done — {done} file(s) processed")

        except Exception as exc:
            self._set_status(f"Error: {exc}")
            log.error("Process all failed: %s", exc)

        finally:
            self._processing = False
            self._btn_process.setEnabled(True)
            self._btn_reset.setEnabled(True)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _refresh_overall(self, done: int) -> None:
        total = len(self._rows)
        self._lbl_overall.setText(f"{done} / {total} files")
        self._bar_overall.setValue(int(done / total * 100) if total else 0)

    def _set_status(self, text: str) -> None:
        self._lbl_status.setText(text)
