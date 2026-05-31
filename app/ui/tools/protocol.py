"""Protocol for raid tool widgets."""
from __future__ import annotations

from typing import Protocol

from ui.cards.tool_card import ToolCard


class RaidTool(Protocol):
    """Any widget that can appear as a tool on the Raid Tools page."""

    @property
    def card(self) -> ToolCard: ...
