"""RaidSubmitCoordinator — raid log detection and submit overlay lifecycle."""
from __future__ import annotations

from ui.coordinators.overlay_coordinator import OverlayCoordinator
from ui.overlays.raid_submit_overlay import RaidSubmitOverlay


class RaidSubmitCoordinator(OverlayCoordinator):
    """Shows the RaidSubmitOverlay when a raid log is detected in the parser."""

    def __init__(self, parser_svc, bot_svc, svc, parent=None) -> None:  # noqa: ANN001
        super().__init__(svc, parent)
        self._parser_svc = parser_svc
        self._bot_svc = bot_svc

    def wire_up(self) -> None:
        self._parser_svc.raid_log_detected.connect(self._on_raid_log_detected)

    def _on_raid_log_detected(self, arg_vals: list) -> None:
        raw_lines = arg_vals[0]
        full_who_log: str = arg_vals[1]

        from datetime import datetime, timedelta, timezone  # noqa: PLC0415
        date_from = (datetime.now(timezone.utc) - timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M:%S")
        self._bot_svc.fetch_raids(date_from=date_from, limit=5)

        overlay = RaidSubmitOverlay(raw_names=raw_lines, full_who_log=full_who_log)
        self._show_overlay(overlay, "raid_submit")
