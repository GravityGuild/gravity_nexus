"""ItemSearchCoordinator — /t item trigger, popup search, item history overlay."""
from __future__ import annotations

import json
from typing import Optional

from PySide6.QtCore import Slot

from services.matchers.item_search_matcher import ItemSearchMatcher
from ui.coordinators.overlay_coordinator import OverlayCoordinator
from ui.overlays.item_history_overlay import ItemHistoryOverlay
from ui.widgets.popup_search_bar import PopupSearchBar


class ItemSearchCoordinator(OverlayCoordinator):
    """Registers the item search log matcher, manages the popup and history overlay."""

    def __init__(self, parser_svc, bot_svc, svc, parent=None) -> None:  # noqa: ANN001
        super().__init__(svc, parent)
        self._parser_svc = parser_svc
        self._bot_svc = bot_svc
        self._matcher = ItemSearchMatcher(self)
        self._popup: Optional[PopupSearchBar] = None
        self._item_names_cache: list[str] = []

    def wire_up(self) -> None:
        self._matcher.item_search_triggered.connect(self._on_triggered)
        self._bot_svc.item_names_fetched.connect(self._on_names_fetched)
        self._parser_svc.register_matcher(self._matcher)

    # ── Slots ──────────────────────────────────────────────────────────────────

    @Slot()
    def _on_triggered(self) -> None:
        if not self._svc.settings.item_search.enabled:
            return
        if not self._item_names_cache:
            self._bot_svc.fetch_item_names()

        self._popup = PopupSearchBar(placeholder="Search items…")

        def _on_text(t: str) -> None:
            if self._popup is None:
                return
            t_low = t.lower()
            matches = [n for n in self._item_names_cache if t_low in n.lower()] if t else []
            self._popup.set_suggestions(matches[:50])

        self._popup.text_changed.connect(_on_text)
        self._popup.submitted.connect(self._on_submitted)
        self._popup.show_saved()

    @Slot(bool, str)
    def _on_names_fetched(self, success: bool, body: str) -> None:
        if not success:
            return
        try:
            self._item_names_cache = json.loads(body).get("item_names", [])
        except Exception:  # noqa: BLE001
            pass
        if self._popup is not None and self._popup.isVisible():
            t = self._popup.text()
            if t:
                t_low = t.lower()
                self._popup.set_suggestions(
                    [n for n in self._item_names_cache if t_low in n.lower()][:50]
                )

    @Slot(str)
    def _on_submitted(self, item_name: str) -> None:
        self._show_overlay(ItemHistoryOverlay(item_name), "item_history")
