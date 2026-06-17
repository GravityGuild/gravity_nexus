"""ItemHistoryOverlay — shows item drop history after an item search submission."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Optional

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from core.registry import registry
from services.protocols import IGravityBotService
from theme.theme_spec import ColorRole, FontSize
from ui.overlays.base_overlay_window import BaseOverlayWindow
from ui.widgets import HLine
from ui.widgets.themed_button import ThemedButton
from ui.widgets.themed_label import ThemedLabel

log = logging.getLogger(__name__)

_TIMEOUT_SECS = 30


class ItemHistoryOverlay(BaseOverlayWindow):
    """Transient overlay showing item drop history after an item search.

    Signals
    -------
    dismissed():
        Emitted when the overlay closes for any reason.
    """

    dismissed = Signal()

    def __init__(
        self,
        item_name: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__("Item History", parent)
        self._item_name = item_name
        self._seconds_left = _TIMEOUT_SECS
        self._timer: Optional[QTimer] = None

        self._build_content()
        self._fetch_item_history()
        self._start_countdown()

        self.resize(420, 300)

    # ── Content construction ───────────────────────────────────────────────────

    def _build_content(self) -> None:
        self._status_lbl = ThemedLabel(
            f"Looking up {self._item_name}…",
            font_size=FontSize.MEDIUM,
            color_role=ColorRole.TEXT_SECONDARY,
        )
        self._status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_layout.addWidget(self._status_lbl)

        self._info_widget = QWidget()
        info_layout = QVBoxLayout(self._info_widget)
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(4)
        self._info_widget.hide()
        self.content_layout.addWidget(self._info_widget)

        # Item name
        self._name_lbl = ThemedLabel("", font_size=FontSize.XL, color_role=ColorRole.ACCENT_PRIMARY)
        info_layout.addWidget(self._name_lbl)

        info_layout.addWidget(HLine())

        # Stats row
        self._stats_lbl = ThemedLabel("", font_size=FontSize.MEDIUM, color_role=ColorRole.TEXT_SECONDARY)
        info_layout.addWidget(self._stats_lbl)

        info_layout.addSpacing(8)

        # Recent drops header + list
        self._drops_header_lbl = ThemedLabel("Recent Drops", font_size=FontSize.LARGE, color_role=ColorRole.TEXT_PRIMARY)
        info_layout.addWidget(self._drops_header_lbl)
        self._drops_lbl = ThemedLabel("", font_size=FontSize.MEDIUM, color_role=ColorRole.TEXT_SECONDARY, word_wrap=True)
        info_layout.addWidget(self._drops_lbl)

        self.content_layout.addStretch()

        # Item URL button — sits just above the bottom row
        self._url_btn = ThemedButton("View on website", ThemedButton.VARIANT_SECONDARY)
        self._url_btn.hide()
        self.content_layout.addWidget(self._url_btn)

        # Bottom row
        self._countdown_lbl = ThemedLabel(
            f"Auto-dismiss in {_TIMEOUT_SECS}s",
            font_size=FontSize.SMALL,
            color_role=ColorRole.TEXT_SECONDARY,
        )
        self._dismiss_btn = ThemedButton("Dismiss", ThemedButton.VARIANT_GHOST)
        self._dismiss_btn.clicked.connect(self.close)

        bottom_row = QHBoxLayout()
        bottom_row.addWidget(self._countdown_lbl)
        bottom_row.addStretch()
        bottom_row.addWidget(self._dismiss_btn)
        self.content_layout.addLayout(bottom_row)

    # ── Data loading ───────────────────────────────────────────────────────────

    def _fetch_item_history(self) -> None:
        svc = registry.get(IGravityBotService)
        svc.item_history_fetched.connect(self._on_item_history_fetched)
        svc.fetch_item_history(self._item_name)

    def _on_item_history_fetched(self, success: bool, body: str) -> None:
        if not success:
            self._status_lbl.setText("Failed to fetch item data")
            self._status_lbl.set_color_role(ColorRole.ERROR)
            return

        try:
            data = json.loads(body)
        except Exception:
            self._status_lbl.setText("Error parsing item data")
            self._status_lbl.set_color_role(ColorRole.ERROR)
            return

        if not data:
            self._status_lbl.setText(f"{self._item_name} not found")
            return

        self._status_lbl.hide()
        self._populate(data)

    def _populate(self, data: dict) -> None:
        self._name_lbl.setText(data.get("item_name", self._item_name))

        total = data.get("total_drops", 0)
        avg = data.get("avg_value")
        low = data.get("min_value")
        high = data.get("max_value")

        parts: list[str] = [f"{total} total drops"]
        if avg is not None:
            parts.append(f"avg {avg:g} dkp")
        if low is not None:
            parts.append(f"min {low:g}")
        if high is not None:
            parts.append(f"max {high:g}")

        self._stats_lbl.setText("  ·  ".join(parts))

        item_url = data.get("item_url", "")
        if item_url:
            self._url_btn.clicked.connect(lambda: self._open_url(item_url))
            self._url_btn.show()

        recent = data.get("recent", [])
        if recent:
            lines = []
            for drop in recent[:10]:
                member = drop.get("member_name", "?")
                value = drop.get("value", 0)
                ts = drop.get("item_date")
                date_str = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%m/%d/%Y") if ts else ""
                line = f"· {member}  —  {value:g} dkp"
                if date_str:
                    line += f"  ({date_str})"
                lines.append(line)
            self._drops_lbl.setText("\n".join(lines))
        else:
            self._drops_header_lbl.hide()
            self._drops_lbl.hide()

        self._info_widget.show()

    def _open_url(self, url: str) -> None:
        QDesktopServices.openUrl(QUrl(url))

    # ── Countdown ──────────────────────────────────────────────────────────────

    def _start_countdown(self) -> None:
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(1_000)

    def _tick(self) -> None:
        self._seconds_left -= 1
        self._countdown_lbl.setText(f"Auto-dismiss in {self._seconds_left}s")
        if self._seconds_left <= 0:
            self.close()

    # ── Close ──────────────────────────────────────────────────────────────────

    def closeEvent(self, event) -> None:  # noqa: ANN001
        if self._timer:
            self._timer.stop()
        try:
            svc = registry.get(IGravityBotService)
            svc.item_history_fetched.disconnect(self._on_item_history_fetched)
        except RuntimeError:
            pass
        self.dismissed.emit()
        super().closeEvent(event)
