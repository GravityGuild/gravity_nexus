"""WhoLookupCoordinator — single-result /who detection and character overlay."""
from __future__ import annotations

from ui.coordinators.overlay_coordinator import OverlayCoordinator
from ui.overlays.who_lookup_overlay import WhoLookupOverlay


class WhoLookupCoordinator(OverlayCoordinator):
    """Shows the WhoLookupOverlay when a /who returns a single guild member."""

    def __init__(self, parser_svc, svc, parent=None) -> None:  # noqa: ANN001
        super().__init__(svc, parent)
        self._parser_svc = parser_svc

    def wire_up(self) -> None:
        self._parser_svc.who_list_detected.connect(self._on_who_list_detected)

    def _on_who_list_detected(self, entries: list, total: int) -> None:
        if total != 1 or len(entries) != 1:
            return
        entry = entries[0]
        settings = self._svc.settings
        if not settings.who_lookup.enabled:
            return
        active_char = self._parser_svc.active_character
        if (
            active_char
            and entry.name.lower() == active_char.lower()
            and not settings.who_lookup.show_own_character
        ):
            return
        self._show_overlay(WhoLookupOverlay(entry.name), "who_lookup")
