"""Raid Tools page — aggregates individual tool widgets."""
from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QVBoxLayout, QWidget

from ui.pages.pages import _make_page_scroll, _page_header
from ui.tools.dkp_me_tool import DkpMeTool
from ui.tools.dkp_search_tool import DkpSearchTool
from ui.tools.dkp_top_tool import DkpTopTool
from ui.tools.item_search_tool import ItemSearchTool
from ui.tools.protocol import RaidTool
from ui.tools.raid_log_capture_tool import RaidLogCaptureTool
from ui.tools.who_lookup_tool import WhoLookupTool
from ui.tools.who_me_tool import WhoMeTool
from ui.tools.who_search_tool import WhoSearchTool


class RaidToolsPage(QWidget):
    """Configuration and instructions for Raid Tools."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("PageWrapper")

        scroll, vl = _make_page_scroll()
        _page_header(vl, "Raid Tools", "Tools and utilities to help manage raids.")

        self._tools: list[RaidTool] = [
            RaidLogCaptureTool(),
            WhoLookupTool(),
            WhoSearchTool(),
            WhoMeTool(),
            ItemSearchTool(),
            DkpSearchTool(),
            DkpMeTool(),
            DkpTopTool(),
        ]
        for i, tool in enumerate(self._tools):
            vl.addWidget(tool)
            tool.card.set_expanded(False, animated=False)
            tool.card.expanded_changed.connect(
                lambda expanded, t=tool: self._on_tool_expanded(t, expanded)
            )

        vl.addStretch()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def _on_tool_expanded(self, source: RaidTool, expanded: bool) -> None:
        if not expanded:
            return
        for tool in self._tools:
            if tool is not source:
                tool.card.set_expanded(False)
