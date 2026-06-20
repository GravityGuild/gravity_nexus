"""ActionCardWidget — base class for trigger action cards."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.widgets import ThemedButton, icon_pixmap, AppIcon


class ActionCardWidget(QFrame):
    """Card frame with a shaded header and a body area for type-specific fields.

    Subclasses populate ``body_layout`` with their own fields.
    """

    remove_requested = Signal()

    def __init__(
        self,
        icon: str,
        title: str,
        card_object_name: str = "ActionCard",
        header_object_name: str = "ActionCardHeader",
        title_object_name: str = "ActionCardTitle",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName(card_object_name)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header ─────────────────────────────────────────────────────────────
        header = QWidget()
        header.setObjectName(header_object_name)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(10, 6, 6, 6)
        header_layout.setSpacing(6)
        header.setFixedHeight(34)

        icon_lbl = QLabel(icon)
        icon_lbl.setFixedWidth(18)
        header_layout.addWidget(icon_lbl)

        title_lbl = QLabel(title)
        title_lbl.setObjectName(title_object_name)
        header_layout.addWidget(title_lbl, 1)

        remove_btn = ThemedButton(text="", variant=ThemedButton.VARIANT_ICON)
        remove_btn.setIcon(icon_pixmap(AppIcon.CLOSE, ThemedButton.ICON_SIZE))
        remove_btn.setObjectName("RemoveBtn")
        remove_btn.setFixedSize(20, 20)
        remove_btn.clicked.connect(self.remove_requested)
        header_layout.addWidget(remove_btn)

        root.addWidget(header)

        # ── Body ───────────────────────────────────────────────────────────────
        body = QWidget()
        self._body_layout = QVBoxLayout(body)
        self._body_layout.setContentsMargins(12, 10, 12, 10)
        self._body_layout.setSpacing(8)
        root.addWidget(body)

    @property
    def body_layout(self) -> QVBoxLayout:
        return self._body_layout
