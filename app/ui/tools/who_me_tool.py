"""My Who tool widget."""
from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QVBoxLayout, QWidget

from core.registry import registry
from services.protocols import ISettingsService
from theme.theme_spec import ColorRole, FontSize
from ui.cards.tool_card import ToolCard
from ui.widgets import HLine
from ui.widgets.themed_label import ThemedLabel


class WhoMeTool(QWidget):
    """My Who tool — instantly shows your own character info on /t whome."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._svc = registry.get(ISettingsService)

        saved_enabled = self._svc.settings.who_lookup.tell_me_enabled

        self._card = ToolCard(
            "My Character Info (/t whome)",
            "Use <b>/t whome</b> in game to look up your own character.",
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
            "Shows an overlay with your character info when you type <b>/t whome</b> in game.",
            font_size=FontSize.SMALL,
            color_role=ColorRole.TEXT_SECONDARY,
            word_wrap=True,
        ))

    def _on_enabled_changed(self, enabled: bool) -> None:
        self._svc.settings.who_lookup.tell_me_enabled = enabled
        self._svc.save()
