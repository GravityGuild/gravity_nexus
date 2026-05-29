"""ItemSearchMatcher — detects the /t item trigger line in the EQ log."""
from __future__ import annotations

import re
from typing import Optional

from PySide6.QtCore import QObject, Signal

from models.log_event import LogEvent
from services.matchers.base import LogMatcher

_ITEM_TRIGGER_RE: re.Pattern = re.compile(r"^item is not online at this time\.\s*$")


class ItemSearchMatcher(LogMatcher):
    """Detects ``/t item`` output and emits ``item_search_triggered``.

    Signals
    -------
    item_search_triggered():
        Emitted when the user typed ``/t item`` in-game.
    """

    DISPLAY_NAME = "Item Search Trigger"
    DESCRIPTION = "Detects /t item in the log and opens the item search popup."
    MATCHER_KEY = "item_search"
    ENABLED_BY_DEFAULT = True

    item_search_triggered = Signal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

    def process(self, event: LogEvent) -> None:
        idx = event.raw.find("] ")
        body = event.raw[idx + 2:] if idx != -1 else event.raw
        if _ITEM_TRIGGER_RE.match(body):
            self.item_search_triggered.emit()
