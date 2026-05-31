"""DkpTopMatcher — detects the /t dkptop trigger line in the EQ log."""
from __future__ import annotations

import re
from typing import Optional

from PySide6.QtCore import QObject, Signal

from models.log_event import LogEvent
from services.matchers.base import LogMatcher

_DKP_TOP_TRIGGER_RE: re.Pattern = re.compile(r"^dkptop is not online at this time\.\s*$")


class DkpTopMatcher(LogMatcher):
    """Detects ``/t dkptop`` output and emits ``dkp_top_triggered``.

    Signals
    -------
    dkp_top_triggered():
        Emitted when the user typed ``/t dkptop`` in-game.
    """

    DISPLAY_NAME = "DKP Top Trigger"
    DESCRIPTION = "Detects /t dkptop in the log and opens the DKP leaderboard overlay."
    MATCHER_KEY = "dkp_top"
    ENABLED_BY_DEFAULT = True

    dkp_top_triggered = Signal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

    def process(self, event: LogEvent) -> None:
        idx = event.raw.find("] ")
        body = event.raw[idx + 2:] if idx != -1 else event.raw
        if _DKP_TOP_TRIGGER_RE.match(body):
            self.dkp_top_triggered.emit()
