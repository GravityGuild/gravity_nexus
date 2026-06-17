"""SectionHeader and StatusIndicator widgets."""
from __future__ import annotations

from typing import Optional

from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QWidget

from theme.theme_spec import ColorRole
from theme.theme_manager import ThemeManager
from ui.widgets.h_line import HLine

# ── SectionHeader ─────────────────────────────────────────────────────────────


class SectionHeader(QWidget):
    """A labelled divider row used above groups of settings."""

    def __init__(self, title: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 4)
        layout.setSpacing(10)

        label = QLabel(title.upper())
        label.setObjectName("SectionHeader")
        label.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        layout.addWidget(label)

        line = HLine()
        layout.addWidget(line)


# ── StatusIndicator ───────────────────────────────────────────────────────────

_STATUS_COLOR_ROLES: dict[str, ColorRole] = {
    "online": ColorRole.SUCCESS,
    "offline": ColorRole.TEXT_SECONDARY,
    "warning": ColorRole.WARNING,
    "error": ColorRole.ERROR,
    "connecting": ColorRole.ACCENT_PRIMARY,
}


class StatusIndicator(QWidget):
    """A small coloured dot paired with a text label showing connection state."""

    def __init__(
        self,
        label: str = "",
        status: str = "offline",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._status = status

        hl = QHBoxLayout(self)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(6)

        self._dot = _DotWidget(status)
        hl.addWidget(self._dot)

        self._label = QLabel(label)
        self._label.setObjectName("StatusBarText")
        hl.addWidget(self._label)

    def set_status(self, status: str, label: str | None = None) -> None:
        self._status = status
        self._dot.set_status(status)
        if label is not None:
            self._label.setText(label)

    def set_label(self, label: str) -> None:
        self._label.setText(label)


class _DotWidget(QWidget):
    def __init__(self, status: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._status = status
        self.setFixedSize(8, 8)

    def set_status(self, status: str) -> None:
        self._status = status
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ANN001
        role = _STATUS_COLOR_ROLES.get(self._status, ColorRole.TEXT_SECONDARY)
        base = QColor(ThemeManager.instance().get_color(role))
        brush_c = QColor(base); brush_c.setAlpha(220)
        pen_c = QColor(base); pen_c.setAlpha(100)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(brush_c)
        p.setPen(QPen(pen_c, 1))
        p.drawEllipse(1, 1, 6, 6)
        p.end()

