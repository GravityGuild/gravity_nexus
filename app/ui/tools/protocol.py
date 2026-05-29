"""Protocol for raid tool widgets."""
from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from ui.cards.tool_card import ToolCard

if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget as _QWidgetBase
else:
    _QWidgetBase = object


class RaidTool(_QWidgetBase, Protocol):  # type: ignore[misc]
    """Any widget that can appear as a tool on the Raid Tools page."""

    @property
    def card(self) -> ToolCard: ...
