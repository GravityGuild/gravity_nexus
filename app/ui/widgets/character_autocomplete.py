"""CharacterAutocomplete — shared character-name autocomplete for PopupSearchBar."""
from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Optional

from PySide6.QtCore import QObject, Slot

if TYPE_CHECKING:
    from services.protocols import IGravityBotService
    from ui.widgets.popup_search_bar import PopupSearchBar

log = logging.getLogger(__name__)


class CharacterAutocomplete(QObject):
    """Fetches, caches, and filters character names for a PopupSearchBar.

    Usage in a coordinator::

        self._char_ac = CharacterAutocomplete(bot_svc, parent=self)

        # in wire_up():
        self._char_ac.prime()

        # when creating a popup:
        self._popup = PopupSearchBar(placeholder="Search characters…")
        self._char_ac.attach(self._popup)

        # after a character lookup confirms an unknown name exists:
        self._char_ac.refresh()
    """

    def __init__(self, bot_svc: IGravityBotService, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._bot_svc = bot_svc
        self._names: list[str] = []
        self._popup: Optional[PopupSearchBar] = None
        bot_svc.character_names_fetched.connect(self._on_names_fetched)

    # ── Public API ─────────────────────────────────────────────────────────────

    def prime(self) -> None:
        """Eagerly load character names from cache or API (call once in wire_up)."""
        self._bot_svc.fetch_character_names_cached()

    def attach(self, popup: PopupSearchBar) -> None:
        """Wire autocomplete behaviour to a PopupSearchBar instance."""
        self._popup = popup
        popup.text_changed.connect(self._on_text_changed)
        popup.closed.connect(self._detach)

    def is_known(self, name: str) -> bool:
        """Return True if name matches a cached character (case-insensitive)."""
        needle = name.lower()
        return any(n.lower() == needle for n in self._names)

    def refresh(self) -> None:
        """Invalidate the cache and fetch fresh names from the API."""
        self._bot_svc.invalidate_character_names_cache()
        self._bot_svc.fetch_character_names_cached()

    # ── Private ────────────────────────────────────────────────────────────────

    def _detach(self) -> None:
        self._popup = None

    @Slot(bool, str)
    def _on_names_fetched(self, success: bool, body: str) -> None:
        if not success:
            return
        try:
            self._names = json.loads(body).get("names", [])
        except Exception:  # noqa: BLE001
            log.warning("CharacterAutocomplete: failed to parse names response")
            return
        if self._popup is not None and self._popup.isVisible():
            self._apply_filter(self._popup.text())

    @Slot(str)
    def _on_text_changed(self, text: str) -> None:
        if self._popup is None:
            return
        self._apply_filter(text)

    def _apply_filter(self, text: str) -> None:
        if self._popup is None:
            return
        if not text:
            self._popup.set_suggestions([])
            return
        low = text.lower()
        self._popup.set_suggestions([n for n in self._names if low in n.lower()][:20])
