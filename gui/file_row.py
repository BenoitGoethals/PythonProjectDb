from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QWidget

# Column widths — must match gui/main_window.py column headers exactly
COL_DOT   = 20
COL_NAME  = 230
COL_SIZE  = 75
COL_ROWS  = 140
COL_TIME  = 58
SPACING   = 10
MARGINS   = (12, 5, 12, 5)


class FileRowWidget(QWidget):
    """One row in the file list: dot | name | size | progress | rows | time."""

    def __init__(self, path: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.path = path
        self._setup_ui()
        self.set_waiting()

    # ── UI construction ───────────────────────────────────────────────────────

    def _setup_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(*MARGINS)
        layout.setSpacing(SPACING)

        # Status dot
        self._dot = QLabel("●")
        self._dot.setFixedWidth(COL_DOT)
        self._dot.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # File name (monospace)
        self._name = QLabel(self.path.name)
        self._name.setFixedWidth(COL_NAME)
        font = QFont("Consolas, Menlo, monospace")
        font.setPointSize(11)
        self._name.setFont(font)
        self._name.setToolTip(str(self.path.resolve()))

        # File size
        size_kb = self.path.stat().st_size / 1024
        self._size = QLabel(f"{size_kb:,.0f} KB")
        self._size.setFixedWidth(COL_SIZE)
        self._size.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._size.setStyleSheet("color: #585b70;")

        # Progress bar
        self._bar = QProgressBar()
        self._bar.setRange(0, 1000)   # use 1000 steps for smooth updates
        self._bar.setValue(0)
        self._bar.setFixedHeight(14)
        self._bar.setTextVisible(False)

        # Row counter
        self._rows = QLabel("")
        self._rows.setFixedWidth(COL_ROWS)
        self._rows.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._rows.setStyleSheet("color: #6c7086; font-size: 11px;")

        # Duration
        self._time = QLabel("")
        self._time.setFixedWidth(COL_TIME)
        self._time.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._time.setStyleSheet("color: #6c7086; font-size: 11px;")

        layout.addWidget(self._dot)
        layout.addWidget(self._name)
        layout.addWidget(self._size)
        layout.addWidget(self._bar, stretch=1)
        layout.addWidget(self._rows)
        layout.addWidget(self._time)

    # ── State setters (called from async tasks on main thread) ────────────────

    def set_waiting(self) -> None:
        self._dot.setStyleSheet("color: #45475a; font-size: 10px;")
        self._bar.setValue(0)
        self._bar.setProperty("class", "")
        self._bar.setStyleSheet("")
        self._rows.setText("—")
        self._time.setText("")

    def set_running(self, total_rows: int) -> None:
        self._total = total_rows
        self._dot.setStyleSheet("color: #f9e2af; font-size: 10px;")   # yellow
        self._bar.setValue(0)
        self._rows.setText(f"0 / {total_rows:,}")
        self._time.setText("")

    def set_progress(self, current: int, total: int) -> None:
        steps = int(current / total * 1000) if total > 0 else 0
        self._bar.setValue(steps)
        self._rows.setText(f"{current:,} / {total:,}")

    def set_done(self, rows_inserted: int, rows_failed: int, duration: float, error: str | None) -> None:
        if error:
            self._dot.setStyleSheet("color: #f38ba8; font-size: 10px;")  # red
            self._bar.setStyleSheet("QProgressBar::chunk { background-color: #f38ba8; border-radius: 4px; }")
            self._bar.setValue(1000)
            self._rows.setText("failed")
            self._time.setText("")
        else:
            self._dot.setStyleSheet("color: #a6e3a1; font-size: 10px;")  # green
            self._bar.setValue(1000)
            self._rows.setText(f"{rows_inserted:,} rows")
            self._time.setText(f"{duration:.1f}s")

    def reset(self) -> None:
        self.set_waiting()
