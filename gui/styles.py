STYLESHEET = """
/* ── Base ─────────────────────────────────────────────────── */
QMainWindow, QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
    font-family: "Segoe UI", "SF Pro Display", system-ui, sans-serif;
    font-size: 13px;
}

/* ── Header / Footer ─────────────────────────────────────── */
QWidget#header {
    background-color: #181825;
    border-bottom: 1px solid #313244;
}
QWidget#col_header {
    background-color: #181825;
    border-bottom: 1px solid #313244;
}
QWidget#footer {
    background-color: #181825;
    border-top: 1px solid #313244;
}

/* ── Labels ──────────────────────────────────────────────── */
QLabel#app_title {
    font-size: 15px;
    font-weight: bold;
    color: #cdd6f4;
}
QLabel#subtitle {
    font-size: 11px;
    color: #6c7086;
}
QLabel#col_label {
    font-size: 10px;
    font-weight: bold;
    color: #585b70;
    letter-spacing: 1px;
}
QLabel#status_label {
    font-size: 11px;
    color: #6c7086;
}

/* ── Scroll area ─────────────────────────────────────────── */
QScrollArea {
    background-color: #1e1e2e;
    border: none;
}
QScrollBar:vertical {
    background: #181825;
    width: 6px;
    border-radius: 3px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #45475a;
    border-radius: 3px;
    min-height: 24px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }

/* ── Progress bars ───────────────────────────────────────── */
QProgressBar {
    border: none;
    border-radius: 4px;
    background-color: #313244;
}
QProgressBar::chunk {
    background-color: #89b4fa;
    border-radius: 4px;
}
QProgressBar#overall {
    background-color: #313244;
}
QProgressBar#overall::chunk {
    background-color: #a6e3a1;
}
QProgressBar#failed::chunk {
    background-color: #f38ba8;
}

/* ── Buttons ─────────────────────────────────────────────── */
QPushButton {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 16px;
    font-size: 12px;
}
QPushButton:hover  { background-color: #45475a; border-color: #585b70; }
QPushButton:pressed { background-color: #585b70; }
QPushButton#btn_primary {
    background-color: #89b4fa;
    color: #1e1e2e;
    border: none;
    font-weight: bold;
}
QPushButton#btn_primary:hover  { background-color: #b4befe; }
QPushButton#btn_primary:pressed { background-color: #74c7ec; }
QPushButton:disabled {
    background-color: #1e1e2e;
    color: #45475a;
    border-color: #313244;
}

/* ── Separator line ─────────────────────────────────────── */
QFrame[frameShape="4"] { color: #313244; }
"""
