"""HLine — themed horizontal separator widget."""
from __future__ import annotations

from typing import Optional

from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from theme.theme_spec import ColorRole
from theme.theme_manager import ThemeManager


class HLine(QWidget):
    """A 1 px horizontal rule drawn in the accent colour."""

    def __init__(
        self,
        color: Optional[tuple[int, int, int]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._color = color
        self.setFixedHeight(1)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event) -> None:  # noqa: ANN001
        if self._color is not None:
            c = QColor(*self._color)
        else:
            c = QColor(ThemeManager.instance().get_color(ColorRole.ACCENT_PRIMARY))
        c.setAlpha(35)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(c, 1))
        mid = self.height() // 2
        p.drawLine(0, mid, self.width(), mid)
        p.end()
