"""MessageActionCard — show message action card for the trigger editor."""
from __future__ import annotations

from typing import Optional

from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QWidget,
)

from models.trigger_model import MessageAction
from theme.theme_spec import ColorRole
from theme.theme_manager import ThemeManager
from ui.trigger_editor.action_card_widget import ActionCardWidget

_POSITIONS = [
    ("Top center",    "top_center"),
    ("Bottom center", "bottom_center"),
    ("Top left",      "top_left"),
    ("Custom",        "custom"),
]


class MessageActionCard(ActionCardWidget):
    """Action card for displaying an on-screen message."""

    def __init__(self, initial: Optional[MessageAction] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(icon="💬", title="Show message", parent=parent)

        self._color = initial.color if initial else "#FFFFFF"

        # Text row
        text_row = QHBoxLayout()
        text_lbl = QLabel("Text")
        text_lbl.setFixedWidth(70)
        self._text_edit = QLineEdit()
        self._text_edit.setPlaceholderText("Message text")
        text_row.addWidget(text_lbl)
        text_row.addWidget(self._text_edit, 1)
        self.body_layout.addLayout(text_row)

        # Duration row
        dur_row = QHBoxLayout()
        dur_lbl = QLabel("Duration")
        dur_lbl.setFixedWidth(70)
        self._dur_spin = QSpinBox()
        self._dur_spin.setRange(1, 30)
        self._dur_spin.setValue(5)
        self._dur_spin.setFixedWidth(60)
        dur_row.addWidget(dur_lbl)
        dur_row.addWidget(self._dur_spin)
        dur_row.addWidget(QLabel("s"))
        dur_row.addStretch()
        self.body_layout.addLayout(dur_row)

        # Color row
        color_row = QHBoxLayout()
        color_lbl = QLabel("Color")
        color_lbl.setFixedWidth(70)
        self._color_btn = QPushButton()
        # self._color_btn.setFixedSize(32, 22)
        self._color_btn.clicked.connect(self._pick_color)
        self._refresh_color_btn()
        color_row.addWidget(color_lbl)
        color_row.addWidget(self._color_btn)
        color_row.addStretch()
        self.body_layout.addLayout(color_row)

        # Position row
        pos_row = QHBoxLayout()
        pos_lbl = QLabel("Position")
        pos_lbl.setFixedWidth(70)
        self._pos_combo = QComboBox()
        for label, data in _POSITIONS:
            self._pos_combo.addItem(label, data)
        pos_row.addWidget(pos_lbl)
        pos_row.addWidget(self._pos_combo)
        pos_row.addStretch()
        self.body_layout.addLayout(pos_row)

        if initial:
            self._text_edit.setText(initial.text)
            self._dur_spin.setValue(initial.duration_seconds)
            idx = next((i for i, (_, d) in enumerate(_POSITIONS) if d == initial.position), 0)
            self._pos_combo.setCurrentIndex(idx)

    def _pick_color(self) -> None:
        c = QColorDialog.getColor(QColor(self._color), self, "Message color")
        if c.isValid():
            self._color = c.name()
            self._refresh_color_btn()

    def _refresh_color_btn(self) -> None:
        border = ThemeManager.instance().get_color(ColorRole.ACCENT_PRIMARY)
        self._color_btn.setStyleSheet(
            f"background: {self._color}; border: 1px solid {border}60; border-radius: 3px;"
        )

    def to_model(self) -> MessageAction:
        return MessageAction(
            text=self._text_edit.text(),
            duration_seconds=self._dur_spin.value(),
            color=self._color,
            position=self._pos_combo.currentData() or "top_center",
        )
