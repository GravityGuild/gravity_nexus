"""WhoSearchMatcher — detects the /t who trigger line in the EQ log."""
from __future__ import annotations

import re
from typing import Optional

from PySide6.QtCore import QObject, Signal

from models.log_event import LogEvent
from services.matchers.base import LogMatcher

_WHO_TRIGGER_RE: re.Pattern = re.compile(r"^who is not online at this time\.\s*$")


class WhoSearchMatcher(LogMatcher):
    """Detects ``/t who`` output and emits ``who_search_triggered``.

    Signals
    -------
    who_search_triggered():
        Emitted when the user typed ``/t who`` in-game.
    """

    DISPLAY_NAME = "Who Search Trigger"
    DESCRIPTION = "Detects /t who in the log and opens the character who search popup."
    MATCHER_KEY = "who_search"
    ENABLED_BY_DEFAULT = True

    who_search_triggered = Signal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

    def process(self, event: LogEvent) -> None:
        idx = event.raw.find("] ")
        body = event.raw[idx + 2:] if idx != -1 else event.raw
        if _WHO_TRIGGER_RE.match(body):
            self.who_search_triggered.emit()
