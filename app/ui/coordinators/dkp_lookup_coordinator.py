"""DkpLookupCoordinator — /t dkp popup search and /t dkpme instant lookup."""
from __future__ import annotations

import json
import logging
from typing import Optional

from PySide6.QtCore import Slot

from services.matchers.dkp_me_matcher import DkpMeMatcher
from services.matchers.dkp_search_matcher import DkpSearchMatcher
from services.matchers.dkp_top_matcher import DkpTopMatcher
from ui.coordinators.overlay_coordinator import OverlayCoordinator
from ui.overlays.dkp_lookup_overlay import DkpLookupOverlay
from ui.overlays.dkp_top_overlay import DkpTopOverlay
from ui.overlays.quick_toolbar_overlay import register_toolbar_action
from ui.widgets.character_autocomplete import CharacterAutocomplete
from ui.widgets.popup_search_bar import PopupSearchBar

log = logging.getLogger(__name__)


class DkpLookupCoordinator(OverlayCoordinator):
    """Registers DKP log matchers and manages the search popup and DKP overlay."""

    def __init__(self, parser_svc, bot_svc, svc, parent=None) -> None:  # noqa: ANN001
        super().__init__(svc, parent)
        self._parser_svc = parser_svc
        self._bot_svc = bot_svc
        self._search_matcher = DkpSearchMatcher(self)
        self._me_matcher = DkpMeMatcher(self)
        self._top_matcher = DkpTopMatcher(self)
        self._autocomplete = CharacterAutocomplete(bot_svc, self)
        self._popup: Optional[PopupSearchBar] = None

    def wire_up(self) -> None:
        self._search_matcher.dkp_search_triggered.connect(self._on_search_triggered)
        self._me_matcher.dkp_me_triggered.connect(self._on_me_triggered)
        self._top_matcher.dkp_top_triggered.connect(self._on_top_triggered)
        self._parser_svc.register_matcher(self._search_matcher)
        self._parser_svc.register_matcher(self._me_matcher)
        self._parser_svc.register_matcher(self._top_matcher)
        self._autocomplete.prime()
        register_toolbar_action("dkp_me", "DKP Me", "Show my DKP", self.trigger_me)
        register_toolbar_action("dkp_search", "DKP Search", "Search DKP by character", self.trigger_search)
        register_toolbar_action("dkp_top", "DKP Top", "Show DKP leaderboard", self.trigger_top)

    # ── Public triggers (toolbar shortcuts — bypass log-detection guard) ──────

    def trigger_me(self) -> None:
        self._bot_svc.my_character_fetched.connect(self._on_my_character_fetched)
        self._bot_svc.fetch_my_character(include="dkp")

    def trigger_search(self) -> None:
        self._popup = PopupSearchBar(placeholder="Search characters…")
        self._autocomplete.attach(self._popup)
        self._popup.submitted.connect(self._on_submitted)
        self._popup.show_saved()

    def trigger_top(self) -> None:
        self._show_overlay(DkpTopOverlay(), "dkp_top")

    # ── Slots ──────────────────────────────────────────────────────────────────

    @Slot()
    def _on_search_triggered(self) -> None:
        if not self._svc.settings.dkp_lookup.search_enabled:
            return
        self._popup = PopupSearchBar(placeholder="Search characters…")
        self._autocomplete.attach(self._popup)
        self._popup.submitted.connect(self._on_submitted)
        self._popup.show_saved()

    @Slot()
    def _on_me_triggered(self) -> None:
        if not self._svc.settings.dkp_lookup.me_enabled:
            return
        self._bot_svc.my_character_fetched.connect(self._on_my_character_fetched)
        self._bot_svc.fetch_my_character(include="dkp")

    @Slot(bool, str)
    def _on_my_character_fetched(self, success: bool, body: str) -> None:
        try:
            self._bot_svc.my_character_fetched.disconnect(self._on_my_character_fetched)
        except RuntimeError:
            pass

        if not success:
            log.warning("DkpLookupCoordinator: fetch_my_character failed")
            return

        try:
            data = json.loads(body)
            character_name = data.get("name", "")
        except Exception:  # noqa: BLE001
            log.warning("DkpLookupCoordinator: could not parse my_character response")
            return

        if not character_name:
            log.warning("DkpLookupCoordinator: no character linked to this account")
            return

        self._show_overlay(DkpLookupOverlay(character_name, char_data=data), "dkp_lookup")

    @Slot()
    def _on_top_triggered(self) -> None:
        if not self._svc.settings.dkp_lookup.top_enabled:
            return
        self._show_overlay(DkpTopOverlay(), "dkp_top")

    @Slot(str)
    def _on_submitted(self, character_name: str) -> None:
        self._bot_svc.character_dkp_fetched.connect(self._on_character_dkp_fetched)
        self._bot_svc.fetch_character_dkp(character_name)

    @Slot(bool, str)
    def _on_character_dkp_fetched(self, success: bool, body: str) -> None:
        try:
            self._bot_svc.character_dkp_fetched.disconnect(self._on_character_dkp_fetched)
        except RuntimeError:
            pass

        if not success:
            log.warning("DkpLookupCoordinator: fetch_character_dkp failed")
            return

        try:
            data = json.loads(body)
            character_name = data.get("character_name", "")
        except Exception:  # noqa: BLE001
            log.warning("DkpLookupCoordinator: could not parse character_dkp response")
            return

        if not character_name:
            return

        char_data = {"name": character_name, "dkp": data.get("dkp")}
        self._show_overlay(DkpLookupOverlay(character_name, char_data=char_data), "dkp_lookup")
