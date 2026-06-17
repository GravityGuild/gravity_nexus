"""DKP Search tool widget."""
from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QVBoxLayout, QWidget

from core.registry import registry
from services.protocols import ISettingsService
from theme.theme_spec import ColorRole, FontSize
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
            "Use <b>/t dkp</b> in game to search for a character's DKP.",
            enabled=saved_enabled,
        )
        self._card.enabled_changed.connect(self._on_enabled_changed)

        self._build_overview()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._card)

    @property
    def card(self) -> ToolCard:
        return self._card

    def _build_overview(self) -> None:
        self._card.add_overview_widget(ThemedLabel(
            "Use <b>/t dkp</b> to open a search bar to find the current dkp for guild members.",
            font_size=FontSize.SMALL,
            color_role=ColorRole.TEXT_SECONDARY,
            word_wrap=True,
        ))
        self._card.add_overview_widget(ThemedLabel(
            "Autocomplete options can be selected with arrow keys, clicked on or tab completed when one option remains.",
            font_size=FontSize.SMALL,
            color_role=ColorRole.TEXT_SECONDARY,
            word_wrap=True,
        ))

    def _on_enabled_changed(self, enabled: bool) -> None:
        self._svc.settings.dkp_lookup.search_enabled = enabled
        self._svc.save()
