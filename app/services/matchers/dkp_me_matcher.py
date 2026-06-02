"""DkpMeMatcher — detects the /t dkpme trigger line in the EQ log."""
from __future__ import annotations

import re
from typing import Optional

from PySide6.QtCore import QObject, Signal

from models.log_event import LogEvent
from services.matchers.base import LogMatcher

_DKP_ME_TRIGGER_RE: re.Pattern = re.compile(r"^dkpme is not online at this time\.\s*$")


class DkpMeMatcher(LogMatcher):
    """Detects ``/t dkpme`` output and emits ``dkp_me_triggered``.

    Signals
    -------
    dkp_me_triggered():
        Emitted when the user typed ``/t dkpme`` in-game.
    """

    DISPLAY_NAME = "My DKP Trigger"
    DESCRIPTION = "Detects /t dkpme in the log and looks up the authenticated user's DKP."
    MATCHER_KEY = "dkp_me"
    ENABLED_BY_DEFAULT = True

    dkp_me_triggered = Signal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

    def process(self, event: LogEvent) -> None:
        idx = event.raw.find("] ")
        body = event.raw[idx + 2:] if idx != -1 else event.raw
        if _DKP_ME_TRIGGER_RE.match(body):
            self.dkp_me_triggered.emit()
