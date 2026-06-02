"""DkpSearchMatcher — detects the /t dkp trigger line in the EQ log."""
from __future__ import annotations

import re
from typing import Optional

from PySide6.QtCore import QObject, Signal

from models.log_event import LogEvent
from services.matchers.base import LogMatcher

_DKP_TRIGGER_RE: re.Pattern = re.compile(r"^dkp is not online at this time\.\s*$")


class DkpSearchMatcher(LogMatcher):
    """Detects ``/t dkp`` output and emits ``dkp_search_triggered``.

    Signals
    -------
    dkp_search_triggered():
        Emitted when the user typed ``/t dkp`` in-game.
    """

    DISPLAY_NAME = "DKP Search Trigger"
    DESCRIPTION = "Detects /t dkp in the log and opens the character DKP search popup."
    MATCHER_KEY = "dkp_search"
    ENABLED_BY_DEFAULT = True

    dkp_search_triggered = Signal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

    def process(self, event: LogEvent) -> None:
        idx = event.raw.find("] ")
        body = event.raw[idx + 2:] if idx != -1 else event.raw
        if _DKP_TRIGGER_RE.match(body):
            self.dkp_search_triggered.emit()
