"""DKP Top tool widget."""
from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QVBoxLayout, QWidget

from core.registry import registry
from services.protocols import ISettingsService
from theme.spec import ColorRole, FontSize
from ui.cards.tool_card import ToolCard
from ui.widgets import HLine
from ui.widgets.themed_label import ThemedLabel


class DkpTopTool(QWidget):
    """DKP Top tool — shows the DKP leaderboard on /t dkptop."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._svc = registry.get(ISettingsService)

        saved_enabled = self._svc.settings.dkp_lookup.top_enabled

        self._card = ToolCard(
            "DKP Top (/t dkptop)",
            "Use /t dkptop in game to show the DKP leaderboard.",
            enabled=saved_enabled,
        )
        self._card.enabled_changed.connect(self._on_enabled_changed)

        self._build_overview()
        self._build_instructions()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._card)

    @property
    def card(self) -> ToolCard:
        return self._card

    def _build_overview(self) -> None:
        self._card.add_overview_widget(ThemedLabel(
            "Shows an overlay with the top guild members ranked by current DKP when "
            "you type /t dkptop in game.",
            font_size=FontSize.SMALL,
            color_role=ColorRole.TEXT_SECONDARY,
            word_wrap=True,
        ))

    def _build_instructions(self) -> None:
        self._card.add_instructions_widget(ThemedLabel(
            "Type the following in EverQuest to view the DKP leaderboard:",
            color_role=ColorRole.TEXT_PRIMARY,
            word_wrap=True,
        ))
        self._card.add_instructions_widget(ThemedLabel(
            "/t dkptop",
            color_role=ColorRole.TEXT_SECONDARY,
            font_size=FontSize.SMALL,
            word_wrap=True,
        ))
        self._card.add_instructions_widget(HLine())
        self._card.add_instructions_widget(ThemedLabel(
            "An overlay will appear showing the top guild members ranked by their "
            "current DKP balance.",
            color_role=ColorRole.TEXT_PRIMARY,
            word_wrap=True,
        ))

    def _on_enabled_changed(self, enabled: bool) -> None:
        self._svc.settings.dkp_lookup.top_enabled = enabled
        self._svc.save()
