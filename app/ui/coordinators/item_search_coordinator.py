"""ItemSearchCoordinator — /t item trigger, popup search, item history overlay."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Slot

from services.game_data_loader import load_item_names
from services.matchers.item_search_matcher import ItemSearchMatcher
from services.search_index import TrigramSearchIndex
from ui.coordinators.overlay_coordinator import OverlayCoordinator
from ui.overlays.item_history_overlay import ItemHistoryOverlay
from ui.overlays.quick_toolbar_overlay import register_toolbar_action
from ui.widgets.popup_search_bar import PopupSearchBar


class ItemSearchCoordinator(OverlayCoordinator):
    """Registers the item search log matcher, manages the popup and history overlay."""

    def __init__(self, parser_svc, svc, parent=None) -> None:  # noqa: ANN001
        super().__init__(svc, parent)
        self._parser_svc = parser_svc
        self._matcher = ItemSearchMatcher(self)
        self._popup: Optional[PopupSearchBar] = None
        self._search_index: Optional[TrigramSearchIndex] = None

    def wire_up(self) -> None:
        self._matcher.item_search_triggered.connect(self._on_triggered)
        self._parser_svc.register_matcher(self._matcher)
        names = load_item_names()
        if names:
            self._search_index = TrigramSearchIndex(names)
        register_toolbar_action("item_search", "Item Search", "Search items", self.trigger)

    # ── Public triggers (toolbar shortcuts — bypass log-detection guard) ──────

    def trigger(self) -> None:
        self._show_popup()

    # ── Slots ──────────────────────────────────────────────────────────────────

    @Slot()
    def _on_triggered(self) -> None:
        if not self._svc.settings.item_search.enabled:
            return
        self._show_popup()

    def _show_popup(self) -> None:
        self._popup = PopupSearchBar(placeholder="Search items…")

        def _on_text(t: str) -> None:
            if self._popup is None or self._search_index is None:
                return
            self._popup.set_suggestions(self._search_index.search(t) if t else [])

        self._popup.text_changed.connect(_on_text)
        self._popup.submitted.connect(self._on_submitted)
        self._popup.show_saved()

    @Slot(str)
    def _on_submitted(self, item_name: str) -> None:
        self._show_overlay(ItemHistoryOverlay(item_name), "item_history")
