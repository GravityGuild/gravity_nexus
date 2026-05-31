"""WhoTellCoordinator — /t who popup search and /t whome instant lookup."""
from __future__ import annotations

import json
import logging
from typing import Optional

from PySide6.QtCore import Slot

from services.matchers.who_me_matcher import WhoMeMatcher
from services.matchers.who_search_matcher import WhoSearchMatcher
from ui.coordinators.overlay_coordinator import OverlayCoordinator
from ui.overlays.who_lookup_overlay import WhoLookupOverlay
from ui.widgets.character_autocomplete import CharacterAutocomplete
from ui.widgets.popup_search_bar import PopupSearchBar

log = logging.getLogger(__name__)


class WhoTellCoordinator(OverlayCoordinator):
    """Registers who tell matchers and manages the search popup and who overlay."""

    def __init__(self, parser_svc, bot_svc, svc, parent=None) -> None:  # noqa: ANN001
        super().__init__(svc, parent)
        self._parser_svc = parser_svc
        self._bot_svc = bot_svc
        self._search_matcher = WhoSearchMatcher(self)
        self._me_matcher = WhoMeMatcher(self)
        self._autocomplete = CharacterAutocomplete(bot_svc, self)
        self._popup: Optional[PopupSearchBar] = None

    def wire_up(self) -> None:
        self._search_matcher.who_search_triggered.connect(self._on_search_triggered)
        self._me_matcher.who_me_triggered.connect(self._on_me_triggered)
        self._parser_svc.register_matcher(self._search_matcher)
        self._parser_svc.register_matcher(self._me_matcher)
        self._autocomplete.prime()

    # ── Slots ──────────────────────────────────────────────────────────────────

    @Slot()
    def _on_search_triggered(self) -> None:
        if not self._svc.settings.who_lookup.tell_search_enabled:
            return
        self._popup = PopupSearchBar(placeholder="Search characters…")
        self._autocomplete.attach(self._popup)
        self._popup.submitted.connect(self._on_submitted)
        self._popup.show_saved()

    @Slot()
    def _on_me_triggered(self) -> None:
        if not self._svc.settings.who_lookup.tell_me_enabled:
            return
        self._bot_svc.my_character_fetched.connect(self._on_my_character_fetched)
        self._bot_svc.fetch_my_character(include="alts,dkp,items")

    @Slot(bool, str)
    def _on_my_character_fetched(self, success: bool, body: str) -> None:
        try:
            self._bot_svc.my_character_fetched.disconnect(self._on_my_character_fetched)
        except RuntimeError:
            pass

        if not success:
            log.warning("WhoTellCoordinator: fetch_my_character failed")
            return

        try:
            data = json.loads(body)
            character_name = data.get("name", "")
        except Exception:  # noqa: BLE001
            log.warning("WhoTellCoordinator: could not parse my_character response")
            return

        if not character_name:
            log.warning("WhoTellCoordinator: no character linked to this account")
            return

        self._show_overlay(WhoLookupOverlay(character_name), "who_lookup")

    @Slot(str)
    def _on_submitted(self, character_name: str) -> None:
        self._show_overlay(WhoLookupOverlay(character_name), "who_lookup")
