"""ActionsPanel — right column of the trigger editor."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from models.trigger_model import ActionType, MessageAction, SoundAction, TimerAction
from ui.trigger_editor.action_card_widget import ActionCardWidget
from ui.trigger_editor.message_action_card import MessageActionCard
from ui.trigger_editor.sound_action_card import SoundActionCard
from ui.trigger_editor.timer_action_card import TimerActionCard


class ActionsPanel(QWidget):
    """Right-column list of action cards with add buttons."""

    changed = Signal()

    def __init__(
        self,
        other_trigger_names: Optional[list[str]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._other_triggers = other_trigger_names or []
        self._cards: list[ActionCardWidget] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 8)
        root.setSpacing(8)

        root.addWidget(self._build_column_header())

        # Cards container
        self._cards_widget = QWidget()
        self._cards_layout = QVBoxLayout(self._cards_widget)
        self._cards_layout.setContentsMargins(0, 0, 0, 0)
        self._cards_layout.setSpacing(8)
        self._cards_layout.addStretch()
        root.addWidget(self._cards_widget, 1)

        root.addLayout(self._build_add_row())

    # ── Header ─────────────────────────────────────────────────────────────────

    def _build_column_header(self) -> QWidget:
        header = QWidget()
        header.setFixedHeight(40)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(0, 0, 0, 0)
        lbl = QLabel("ACTIONS")
        lbl.setObjectName("ActionsColumnLabel")
        hl.addWidget(lbl)
        hl.addStretch()
        return header

    # ── Add-action row ─────────────────────────────────────────────────────────

    def _build_add_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(6)
        for label, kind in (("+ Sound", "sound"), ("+ Message", "message"), ("+ Timer", "timer")):
            btn = QPushButton(label)
            btn.setObjectName("AddActionBtn")
            btn.clicked.connect(lambda _checked, k=kind: self._add_card(k))
            row.addWidget(btn)
        row.addStretch()
        return row

    # ── Card management ────────────────────────────────────────────────────────

    def _add_card(self, kind: str, initial: Optional[ActionType] = None) -> None:
        if kind == "sound":
            card: ActionCardWidget = SoundActionCard(
                initial=initial if isinstance(initial, SoundAction) else None
            )
        elif kind == "message":
            card = MessageActionCard(
                initial=initial if isinstance(initial, MessageAction) else None
            )
        else:
            card = TimerActionCard(
                other_trigger_names=self._other_triggers,
                initial=initial if isinstance(initial, TimerAction) else None,
            )
        card.remove_requested.connect(lambda c=card: self._remove_card(c))
        # Insert before the trailing stretch
        stretch_idx = self._cards_layout.count() - 1
        self._cards_layout.insertWidget(stretch_idx, card)
        self._cards.append(card)
        self.changed.emit()

    def _remove_card(self, card: ActionCardWidget) -> None:
        self._cards_layout.removeWidget(card)
        card.deleteLater()
        self._cards = [c for c in self._cards if c is not card]
        self.changed.emit()

    # ── Load / export ──────────────────────────────────────────────────────────

    def load_actions(self, actions: list[ActionType]) -> None:
        for action in actions:
            if isinstance(action, SoundAction):
                self._add_card("sound", action)
            elif isinstance(action, MessageAction):
                self._add_card("message", action)
            elif isinstance(action, TimerAction):
                self._add_card("timer", action)

    def to_actions(self) -> list[ActionType]:
        result: list[ActionType] = []
        for card in self._cards:
            if isinstance(card, SoundActionCard):
                result.append(card.to_model())
            elif isinstance(card, MessageActionCard):
                result.append(card.to_model())
            elif isinstance(card, TimerActionCard):
                result.append(card.to_model())
        return result
