"""ConditionRowWidget — a single condition row in the trigger editor."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QWidget,
)

from models.trigger_model import ConditionRow, OperatorType
from ui.widgets import ThemedButton, AppIcon, icon_pixmap

_OPERATOR_CYCLE: list[OperatorType] = ["AND", "OR", "NOT"]

_CONTEXT_OPTIONS = [
    ("In combat", "inCombat"),
    ("In a group", "inGroup"),
    ("In a raid", "inRaid"),
]


class ConditionRowWidget(QFrame):
    """One condition row rendered as a card: [operator badge] [condition block] [✕]."""

    remove_requested = Signal()
    changed = Signal()

    def __init__(
        self,
        condition_type: str = "context",
        operator: OperatorType = "AND",
        other_trigger_names: Optional[list[str]] = None,
        initial: Optional[ConditionRow] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("ConditionCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self._condition_type = condition_type
        self._operator: OperatorType = operator
        self._other_triggers = other_trigger_names or []

        hl = QHBoxLayout(self)
        hl.setContentsMargins(10, 8, 8, 8)
        hl.setSpacing(8)

        self._badge = QPushButton()
        self._badge.setFixedSize(38, 22)
        hl.addWidget(self._badge)

        self._block = self._build_block(condition_type)
        hl.addWidget(self._block, 1)

        remove_btn = ThemedButton(text="", variant=ThemedButton.VARIANT_ICON)
        remove_btn.setIcon(icon_pixmap(AppIcon.CLOSE, ThemedButton.ICON_SIZE))
        remove_btn.setObjectName("RemoveBtn")
        remove_btn.setFixedSize(20, 20)
        remove_btn.clicked.connect(self.remove_requested)
        hl.addWidget(remove_btn)

        if operator == "WITHIN":
            self._badge.setEnabled(False)
        else:
            self._badge.clicked.connect(self._cycle_operator)

        self._update_badge()

        if initial:
            self._load(initial)

    # ── Badge ──────────────────────────────────────────────────────────────────

    def _cycle_operator(self) -> None:
        idx = _OPERATOR_CYCLE.index(self._operator) if self._operator in _OPERATOR_CYCLE else 0
        self._operator = _OPERATOR_CYCLE[(idx + 1) % len(_OPERATOR_CYCLE)]
        self._update_badge()
        self.changed.emit()

    def _update_badge(self) -> None:
        display = "WTHN" if self._operator == "WITHIN" else str(self._operator)
        self._badge.setText(display)
        self._badge.setProperty("operator", self._operator)
        style = self._badge.style()
        if style:
            style.unpolish(self._badge)
            style.polish(self._badge)

    # ── Condition block ────────────────────────────────────────────────────────

    def _build_block(self, condition_type: str) -> QWidget:
        block = QWidget()
        hl = QHBoxLayout(block)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(6)

        if condition_type == "context":
            combo = QComboBox()
            for label, data in _CONTEXT_OPTIONS:
                combo.addItem(label, data)
            combo.currentIndexChanged.connect(self.changed)
            self._context_combo = combo
            hl.addWidget(combo)

        elif condition_type == "trigger_fired":
            combo = QComboBox()
            combo.setEditable(True)
            for name in self._other_triggers:
                combo.addItem(name, name)
            combo.currentIndexChanged.connect(self.changed)
            le = combo.lineEdit()
            if le is not None:
                le.textChanged.connect(self.changed)
            self._trigger_combo = combo
            hl.addWidget(combo)

        elif condition_type == "within":
            combo = QComboBox()
            combo.setEditable(True)
            for name in self._other_triggers:
                combo.addItem(name, name)
            combo.currentIndexChanged.connect(self.changed)
            le2 = combo.lineEdit()
            if le2 is not None:
                le2.textChanged.connect(self.changed)
            self._trigger_combo = combo
            hl.addWidget(combo)

            spin = QSpinBox()
            spin.setRange(1, 60)
            spin.setValue(5)
            spin.setFixedWidth(60)
            spin.valueChanged.connect(self.changed)
            self._within_spin = spin
            hl.addWidget(spin)

            hl.addWidget(QLabel("s"))

        hl.addStretch()
        return block

    def _load(self, row: ConditionRow) -> None:
        self._operator = row.operator
        self._update_badge()
        if self._condition_type == "context" and hasattr(self, "_context_combo"):
            for i, (_, data) in enumerate(_CONTEXT_OPTIONS):
                if data == row.context_value:
                    self._context_combo.setCurrentIndex(i)
                    break
        elif self._condition_type in ("trigger_fired", "within") and hasattr(self, "_trigger_combo"):
            self._trigger_combo.setCurrentText(row.trigger_name)
            if self._condition_type == "within" and hasattr(self, "_within_spin"):
                self._within_spin.setValue(row.within_seconds)

    # ── Model export ───────────────────────────────────────────────────────────

    def to_model(self) -> ConditionRow:
        row = ConditionRow(operator=self._operator, condition_type=self._condition_type)
        if self._condition_type == "context" and hasattr(self, "_context_combo"):
            row.context_value = self._context_combo.currentData() or "inCombat"
        elif self._condition_type in ("trigger_fired", "within") and hasattr(self, "_trigger_combo"):
            row.trigger_name = self._trigger_combo.currentText().strip()
            if self._condition_type == "within" and hasattr(self, "_within_spin"):
                row.within_seconds = self._within_spin.value()
        return row

    def describe(self) -> str:
        if self._condition_type == "context" and hasattr(self, "_context_combo"):
            return self._context_combo.currentText().lower()
        if self._condition_type == "trigger_fired" and hasattr(self, "_trigger_combo"):
            name = self._trigger_combo.currentText().strip()
            return f'trigger "{name}" has fired'
        if self._condition_type == "within" and hasattr(self, "_trigger_combo"):
            name = self._trigger_combo.currentText().strip()
            secs = self._within_spin.value() if hasattr(self, "_within_spin") else 5
            return f'trigger "{name}" fired within {secs}s'
        return ""
