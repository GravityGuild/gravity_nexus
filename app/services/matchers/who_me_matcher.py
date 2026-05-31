"""WhoMeMatcher — detects the /t whome trigger line in the EQ log."""
from __future__ import annotations

import re
from typing import Optional

from PySide6.QtCore import QObject, Signal

from models.log_event import LogEvent
from services.matchers.base import LogMatcher

_WHO_ME_TRIGGER_RE: re.Pattern = re.compile(r"^whome is not online at this time\.\s*$")


class WhoMeMatcher(LogMatcher):
    """Detects ``/t whome`` output and emits ``who_me_triggered``.

    Signals
    -------
    who_me_triggered():
        Emitted when the user typed ``/t whome`` in-game.
    """

    DISPLAY_NAME = "My Who Trigger"
    DESCRIPTION = "Detects /t whome in the log and looks up the authenticated user's character info."
    MATCHER_KEY = "who_me"
    ENABLED_BY_DEFAULT = True

    who_me_triggered = Signal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

    def process(self, event: LogEvent) -> None:
        idx = event.raw.find("] ")
        body = event.raw[idx + 2:] if idx != -1 else event.raw
        if _WHO_ME_TRIGGER_RE.match(body):
            self.who_me_triggered.emit()
