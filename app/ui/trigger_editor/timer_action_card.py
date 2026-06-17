"""TimerActionCard — timer action card for the trigger editor."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from models.trigger_model import MessageAction, SoundAction, TimerAction
from ui.trigger_editor.action_card_widget import ActionCardWidget
from ui.widgets import ThemedButton, icon_pixmap, AppIcon


class _AmberBorder(QWidget):
    """2-px amber left-border line for sub-sections."""

    def paintEvent(self, _event) -> None:  # noqa: ANN001
        p = QPainter(self)
        p.fillRect(0, 0, self.width(), self.height(), QColor(216, 179, 106, 90))
        p.end()


class _NestedActionChip(QWidget):
    """Pill chip representing a nested on-end action."""

    remove_requested = Signal()

    def __init__(self, label: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        hl = QHBoxLayout(self)
        hl.setContentsMargins(6, 2, 4, 2)
        hl.setSpacing(4)
        lbl = QLabel(label)
        lbl.setObjectName("ActionChip")
        hl.addWidget(lbl)
        rm = ThemedButton(text="", variant=ThemedButton.VARIANT_ICON)
        rm.setIcon(icon_pixmap(AppIcon.CLOSE, ThemedButton.ICON_SIZE))
        rm.setObjectName("RemoveBtn")
        rm.setFixedSize(16, 16)
        rm.clicked.connect(self.remove_requested)
        hl.addWidget(rm)


class TimerActionCard(ActionCardWidget):
    """Action card for starting a countdown timer — most complex card type."""

    def __init__(
        self,
        other_trigger_names: Optional[list[str]] = None,
        initial: Optional[TimerAction] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(
            icon="⏱",
            title="Timer",
            card_object_name="TimerActionCard",
            header_object_name="TimerActionCardHeader",
            title_object_name="TimerActionCardTitle",
            parent=parent,
        )
        self._other_triggers = other_trigger_names or []
        self._on_end_actions: list[tuple[object, _NestedActionChip]] = []

        # ── Main fields ────────────────────────────────────────────────────────
        label_row = QHBoxLayout()
        label_lbl = QLabel("Label")
        label_lbl.setFixedWidth(70)
        self._label_edit = QLineEdit()
        self._label_edit.setPlaceholderText("Timer label (e.g. Re-snare)")
        label_row.addWidget(label_lbl)
        label_row.addWidget(self._label_edit, 1)
        self.body_layout.addLayout(label_row)

        dur_row = QHBoxLayout()
        dur_lbl = QLabel("Duration")
        dur_lbl.setFixedWidth(70)
        self._dur_spin = QSpinBox()
        self._dur_spin.setRange(1, 600)
        self._dur_spin.setValue(30)
        self._dur_spin.setFixedWidth(70)
        dur_row.addWidget(dur_lbl)
        dur_row.addWidget(self._dur_spin)
        dur_row.addWidget(QLabel("seconds"))
        dur_row.addStretch()
        self.body_layout.addLayout(dur_row)

        warn_row = QHBoxLayout()
        warn_lbl = QLabel("Warn at")
        warn_lbl.setFixedWidth(70)
        self._warn_spin = QSpinBox()
        self._warn_spin.setRange(0, 60)
        self._warn_spin.setValue(5)
        self._warn_spin.setFixedWidth(70)
        warn_row.addWidget(warn_lbl)
        warn_row.addWidget(self._warn_spin)
        warn_row.addWidget(QLabel("s remaining"))
        warn_row.addStretch()
        self.body_layout.addLayout(warn_row)

        # ── Sub-section 1: on refire ───────────────────────────────────────────
        s1, s1_vl = self._make_sub_section("If trigger fires again")
        self._refire_combo = QComboBox()
        self._refire_combo.addItem("Restart the timer",   "restart")
        self._refire_combo.addItem("Ignore — do nothing", "ignore")
        self._refire_combo.addItem("Stack a new timer",   "stack")
        s1_vl.addWidget(self._refire_combo)
        self.body_layout.addWidget(s1)

        # ── Sub-section 2: end condition ───────────────────────────────────────
        s2, s2_vl = self._make_sub_section("End timer early when")
        self._end_cond_combo = QComboBox()
        self._end_cond_combo.addItem("Mob is killed",              "mob_killed")
        self._end_cond_combo.addItem("Another trigger fires",      "trigger_fires")
        self._end_cond_combo.addItem("Never (always run to end)",  "never")
        s2_vl.addWidget(self._end_cond_combo)

        self._end_trigger_combo = QComboBox()
        self._end_trigger_combo.setObjectName("EndTriggerCombo")
        self._end_trigger_combo.setEditable(True)
        for name in self._other_triggers:
            self._end_trigger_combo.addItem(name, name)
        self._end_trigger_combo.setVisible(False)
        s2_vl.addWidget(self._end_trigger_combo)

        self._end_cond_combo.currentIndexChanged.connect(
            lambda: self._end_trigger_combo.setVisible(
                self._end_cond_combo.currentData() == "trigger_fires"
            )
        )
        self.body_layout.addWidget(s2)

        # ── Sub-section 3: on end actions ─────────────────────────────────────
        s3, s3_vl = self._make_sub_section("When timer ends")
        self._chips_row = QHBoxLayout()
        self._chips_row.setSpacing(4)
        self._chips_row.addStretch()
        s3_vl.addLayout(self._chips_row)

        add_end_btn = ThemedButton(text="+ Add")
        add_end_btn.setObjectName("AddCardConditionBtn")
        add_end_btn.setFixedWidth(70)
        add_end_btn.clicked.connect(self._add_end_action)
        end_btn_row = QHBoxLayout()
        end_btn_row.addWidget(add_end_btn)
        end_btn_row.addStretch()
        s3_vl.addLayout(end_btn_row)
        self.body_layout.addWidget(s3)

        if initial:
            self._load(initial)

    # ── Sub-section builder ────────────────────────────────────────────────────

    def _make_sub_section(self, title: str) -> tuple[QWidget, QVBoxLayout]:
        outer = QWidget()
        hl = QHBoxLayout(outer)
        hl.setContentsMargins(0, 4, 0, 4)
        hl.setSpacing(8)

        border = _AmberBorder()
        border.setFixedWidth(2)
        hl.addWidget(border, 0, Qt.AlignmentFlag.AlignLeft)

        content = QWidget()
        vl = QVBoxLayout(content)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(5)

        header_lbl = QLabel(title.upper())
        header_lbl.setObjectName("TimerSubSectionLabel")
        vl.addWidget(header_lbl)

        hl.addWidget(content, 1)
        return outer, vl

    # ── On-end nested actions ──────────────────────────────────────────────────

    def _add_end_action(self) -> None:
        menu = QMenu(self)
        menu.addAction("Play sound",    lambda: self._insert_end_action("sound"))
        menu.addAction("Show message",  lambda: self._insert_end_action("message"))
        sender = self.sender()
        if sender:
            menu.exec(sender.mapToGlobal(sender.rect().bottomLeft()))

    def _insert_end_action(self, kind: str) -> None:
        if kind == "sound":
            action: SoundAction | MessageAction = SoundAction()
            label = "🔊 sound: (no file)"
        else:
            action = MessageAction()
            label = "💬 message: (empty)"
        chip = _NestedActionChip(label)
        idx = self._chips_row.count() - 1  # before the stretch
        self._chips_row.insertWidget(idx, chip)
        entry = (action, chip)
        self._on_end_actions.append(entry)
        chip.remove_requested.connect(lambda e=entry: self._remove_end_action(e))

    def _remove_end_action(self, entry: tuple) -> None:
        action, chip = entry
        self._chips_row.removeWidget(chip)
        chip.deleteLater()
        self._on_end_actions = [e for e in self._on_end_actions if e is not entry]

    # ── Load / export ──────────────────────────────────────────────────────────

    def _load(self, data: TimerAction) -> None:
        self._label_edit.setText(data.label)
        self._dur_spin.setValue(data.duration_seconds)
        self._warn_spin.setValue(data.warn_at_seconds)
        idx = self._refire_combo.findData(data.on_refire)
        if idx >= 0:
            self._refire_combo.setCurrentIndex(idx)
        idx = self._end_cond_combo.findData(data.end_condition)
        if idx >= 0:
            self._end_cond_combo.setCurrentIndex(idx)
        self._end_trigger_combo.setCurrentText(data.end_trigger_name)
        self._end_trigger_combo.setVisible(data.end_condition == "trigger_fires")

    def to_model(self) -> TimerAction:
        return TimerAction(
            label=self._label_edit.text().strip(),
            duration_seconds=self._dur_spin.value(),
            warn_at_seconds=self._warn_spin.value(),
            on_refire=self._refire_combo.currentData() or "restart",
            end_condition=self._end_cond_combo.currentData() or "mob_killed",
            end_trigger_name=self._end_trigger_combo.currentText().strip(),
            on_end_actions=[a for a, _ in self._on_end_actions],
        )
