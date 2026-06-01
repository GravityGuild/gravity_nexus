"""UpdateBanner — compact sidebar card for app update states."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QFontMetrics
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


# TODO - might not need with updated button padding
class _AutoFitButton(QPushButton):
    """QPushButton that shrinks its font until the label fits the button width."""

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit_font()

    def setText(self, text: str) -> None:
        super().setText(text)
        self._fit_font()

    def _fit_font(self) -> None:
        text = self.text()
        if not text or self.width() <= 0:
            return
        # 18px padding + 1px border per side = ~38px total; use 40 for safety
        available = self.width() - 0  #10
        if available <= 0:
            return
        if self.fontMetrics().horizontalAdvance(text) <= available:
            return
        # QSS stores px sizes as points internally so font().pixelSize() == -1;
        # fontMetrics().height() (ascent+descent) is a reliable starting proxy.
        px = self.font().pixelSize()
        if px <= 0:
            px = self.fontMetrics().height()
        font = QFont(self.font())
        font.setPixelSize(px)
        fm = QFontMetrics(font)
        while px > 7 and fm.horizontalAdvance(text) > available:
            px -= 1
            font.setPixelSize(px)
            fm = QFontMetrics(font)
        self.setStyleSheet(f"font-size: {px}px;")


class UpdateBanner(QWidget):
    """Compact card shown in the sidebar just above the profile section when an update is pending.

    Transitions through three visible states:
    - available   : update found, offer to download
    - downloading : download in progress with progress bar
    - ready       : installer on disk, offer to install or defer
    """

    update_now_clicked = Signal(str, str)  # (version, download_url)
    install_clicked = Signal(str)  # installer_path
    dismissed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("UpdateBanner")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._version: str = ""
        self._url: str = ""
        self._path: str = ""

        self._build_ui()
        self.hide()

    # ── Layout ─────────────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(8)

        self._label = QLabel()
        self._label.setObjectName("UpdateBannerLabel")
        self._label.setWordWrap(True)
        layout.addWidget(self._label)

        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setTextVisible(False)
        self._progress.hide()
        layout.addWidget(self._progress)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_row.setContentsMargins(4, 4, 4, 4)

        self._primary_btn = _AutoFitButton()
        self._primary_btn.setProperty("variant", "primary")
        self._primary_btn.clicked.connect(self._on_primary)
        btn_row.addWidget(self._primary_btn, 1)

        self._secondary_btn = _AutoFitButton()
        self._secondary_btn.setProperty("variant", "ghost")
        self._secondary_btn.clicked.connect(self._on_secondary)
        btn_row.addWidget(self._secondary_btn, 1)

        self._btn_container = QWidget()
        self._btn_container.setLayout(btn_row)
        layout.addWidget(self._btn_container)

    # ── Public API ─────────────────────────────────────────────────────────────

    def show_available(self, version: str, url: str) -> None:
        self._version = version
        self._url = url
        self._set_state("available")
        self._label.setText(f"Update v{version} is available")
        self._progress.hide()
        self._primary_btn.setText("Update Now")
        self._primary_btn.show()
        self._secondary_btn.setText("Dismiss")
        self._secondary_btn.show()
        self._btn_container.show()
        self.show()

    def show_downloading(self, version: str) -> None:
        self._version = version
        self._set_state("downloading")
        self._label.setText(f"Downloading v{version}…")
        self._progress.setValue(0)
        self._progress.show()
        self._btn_container.hide()
        self.show()

    def set_progress(self, pct: int) -> None:
        self._progress.setValue(pct)

    def show_ready(self, version: str, path: str) -> None:
        self._version = version
        self._path = path
        self._set_state("ready")
        self._label.setText(f"v{version} ready to install")
        self._progress.hide()
        self._primary_btn.setText("Restart && Install")
        self._primary_btn.show()
        self._secondary_btn.setText("Later")
        self._secondary_btn.show()
        self._btn_container.show()
        self.show()

    def hide_banner(self) -> None:
        self.hide()

    # ── Internal ───────────────────────────────────────────────────────────────

    def _set_state(self, state: str) -> None:
        self.setProperty("state", state)
        self._label.setProperty("state", state)
        self.style().unpolish(self)
        self.style().polish(self)
        self._label.style().unpolish(self._label)
        self._label.style().polish(self._label)

    def _on_primary(self) -> None:
        state = self.property("state")
        if state == "available":
            self.update_now_clicked.emit(self._version, self._url)
        elif state == "ready":
            self.install_clicked.emit(self._path)

    def _on_secondary(self) -> None:
        self.dismissed.emit()
