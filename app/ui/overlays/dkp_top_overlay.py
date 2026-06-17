"""DkpTopOverlay — transient overlay showing the DKP leaderboard."""
from __future__ import annotations

import json
import logging
from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal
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
_DEFAULT_LIMIT = 10


class DkpTopOverlay(BaseOverlayWindow):
    """Transient overlay showing top members ranked by current DKP.

    Signals
    -------
    dismissed():
        Emitted when the overlay closes for any reason.
    """

    dismissed = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__("DKP Top", parent)
        self._seconds_left = _TIMEOUT_SECS
        self._timer: Optional[QTimer] = None
        self._fetching = False

        self._build_content()
        self._fetch_data()
        self._start_countdown()

        self.resize(380, 380)

    # ── Content construction ───────────────────────────────────────────────────

    def _build_content(self) -> None:
        self._status_lbl = ThemedLabel(
            "Loading DKP leaderboard…",
            font_size=FontSize.MEDIUM,
            color_role=ColorRole.TEXT_SECONDARY,
        )
        self._status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_layout.addWidget(self._status_lbl)

        self._list_widget = QWidget()
        self._list_layout = QVBoxLayout(self._list_widget)
        self._list_layout.setContentsMargins(0, 0, 0, 0)
        self._list_layout.setSpacing(4)
        self._list_widget.hide()
        self.content_layout.addWidget(self._list_widget)

        self.content_layout.addStretch()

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

    def _fetch_data(self) -> None:
        svc = registry.get(IGravityBotService)
        svc.dkp_top_fetched.connect(self._on_dkp_top_fetched)
        self._fetching = True
        svc.fetch_dkp_top(limit=_DEFAULT_LIMIT)

    def _on_dkp_top_fetched(self, success: bool, body: str) -> None:
        self._fetching = False
        try:
            svc = registry.get(IGravityBotService)
            svc.dkp_top_fetched.disconnect(self._on_dkp_top_fetched)
        except RuntimeError:
            pass

        if not success:
            self._status_lbl.setText("Failed to load DKP leaderboard")
            self._status_lbl.set_color_role(ColorRole.ERROR)
            return

        try:
            entries = json.loads(body)
        except Exception:  # noqa: BLE001
            self._status_lbl.setText("Error parsing leaderboard data")
            self._status_lbl.set_color_role(ColorRole.ERROR)
            return

        if not entries:
            self._status_lbl.setText("No DKP data available")
            return

        self._status_lbl.hide()
        self._populate(entries)

    def _populate(self, entries: list[dict]) -> None:
        # Header row
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)
        rank_hdr = ThemedLabel("#", font_size=FontSize.SMALL, color_role=ColorRole.TEXT_SECONDARY)
        rank_hdr.setFixedWidth(24)
        rank_hdr.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        name_hdr = ThemedLabel("Character", font_size=FontSize.SMALL, color_role=ColorRole.TEXT_SECONDARY)
        dkp_hdr = ThemedLabel("DKP", font_size=FontSize.SMALL, color_role=ColorRole.TEXT_SECONDARY)
        dkp_hdr.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        header.addWidget(rank_hdr)
        header.addWidget(name_hdr, stretch=1)
        header.addWidget(dkp_hdr)
        self._list_layout.addLayout(header)
        self._list_layout.addWidget(HLine())

        for entry in entries:
            rank = entry.get("rank", "")
            name = entry.get("character_name", "")
            current = entry.get("points_current", 0)

            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(8)

            rank_lbl = ThemedLabel(str(rank), font_size=FontSize.SMALL, color_role=ColorRole.TEXT_SECONDARY)
            rank_lbl.setFixedWidth(24)
            rank_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            name_lbl = ThemedLabel(name, font_size=FontSize.SMALL, color_role=ColorRole.TEXT_PRIMARY)

            dkp_lbl = ThemedLabel(str(current), font_size=FontSize.SMALL, color_role=ColorRole.ACCENT_PRIMARY)
            dkp_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            row.addWidget(rank_lbl)
            row.addWidget(name_lbl, stretch=1)
            row.addWidget(dkp_lbl)
            self._list_layout.addLayout(row)

        self._list_widget.show()
        self.adjustSize()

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
        if self._fetching:
            try:
                svc = registry.get(IGravityBotService)
                svc.dkp_top_fetched.disconnect(self._on_dkp_top_fetched)
            except RuntimeError:
                pass
        self.dismissed.emit()
        super().closeEvent(event)
