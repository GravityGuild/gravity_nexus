"""DKP Search tool widget."""
from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QVBoxLayout, QWidget

from core.registry import registry
from services.protocols import ISettingsService
from theme.spec import ColorRole, FontSize
from ui.cards.tool_card import ToolCard
from ui.widgets import HLine
from ui.widgets.themed_label import ThemedLabel


class DkpSearchTool(QWidget):
    """DKP Search tool — opens a character search popup on /t dkp."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._svc = registry.get(ISettingsService)

        saved_enabled = self._svc.settings.dkp_lookup.search_enabled

        self._card = ToolCard(
            "DKP Search (/t dkp)",
            "Use /t dkp in game to search for a character's DKP.",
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
            "Opens a character search popup when you type /t dkp in game. "
            "Search by character name and select a result to view their current, "
            "earned, and spent DKP.",
            font_size=FontSize.SMALL,
            color_role=ColorRole.TEXT_SECONDARY,
            word_wrap=True,
        ))

    def _build_instructions(self) -> None:
        self._card.add_instructions_widget(ThemedLabel(
            "Type the following in EverQuest to trigger the DKP search:",
            color_role=ColorRole.TEXT_PRIMARY,
            word_wrap=True,
        ))
        self._card.add_instructions_widget(ThemedLabel(
            "/t dkp",
            color_role=ColorRole.TEXT_SECONDARY,
            font_size=FontSize.SMALL,
            word_wrap=True,
        ))
        self._card.add_instructions_widget(HLine())
        self._card.add_instructions_widget(ThemedLabel(
            "A search bar will appear. Start typing a character name to see suggestions, "
            "then press Enter or click a suggestion to view the DKP overlay.",
            color_role=ColorRole.TEXT_PRIMARY,
            word_wrap=True,
        ))

    def _on_enabled_changed(self, enabled: bool) -> None:
        self._svc.settings.dkp_lookup.search_enabled = enabled
        self._svc.save()
