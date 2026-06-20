"""DkpLookupOverlay — transient overlay showing DKP data for a character."""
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


class DkpLookupOverlay(BaseOverlayWindow):
    """Transient overlay showing DKP data after a character lookup.

    Signals
    -------
    dismissed():
        Emitted when the overlay closes for any reason.
    """

    dismissed = Signal()

    def __init__(
        self,
        character_name: str,
        char_data: Optional[dict] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__("DKP Lookup", parent)
        self._character_name = character_name
        self._seconds_left = _TIMEOUT_SECS
        self._timer: Optional[QTimer] = None

        self._fetching = False
        self._build_content()
        if char_data is not None:
            self._status_lbl.hide()
            self._populate(char_data)
        else:
            self._fetch_character()
        self._start_countdown()

        self.resize(380, 200)

    # ── Content construction ───────────────────────────────────────────────────

    def _build_content(self) -> None:
        self._status_lbl = ThemedLabel(
            f"Looking up {self._character_name}…",
            font_size=FontSize.MEDIUM,
            color_role=ColorRole.TEXT_SECONDARY,
        )
        self._status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_layout.addWidget(self._status_lbl)

        self._info_widget = QWidget()
        info_layout = QVBoxLayout(self._info_widget)
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(6)
        self._info_widget.hide()
        self.content_layout.addWidget(self._info_widget)

        # Character name
        self._name_lbl = ThemedLabel("", font_size=FontSize.XL, color_role=ColorRole.ACCENT_PRIMARY)
        info_layout.addWidget(self._name_lbl)

        info_layout.addWidget(HLine())

        # Current DKP (prominent)
        current_row = QHBoxLayout()
        current_row.setSpacing(8)
        current_row.setContentsMargins(0, 0, 0, 0)
        self._dkp_label = ThemedLabel("DKP:", font_size=FontSize.LARGE, color_role=ColorRole.TEXT_PRIMARY)
        self._dkp_value = ThemedLabel("", font_size=FontSize.LARGE, color_role=ColorRole.ACCENT_PRIMARY)
        current_row.addWidget(self._dkp_label)
        current_row.addWidget(self._dkp_value)
        current_row.addStretch()
        info_layout.addLayout(current_row)

        # Earned / spent (secondary)
        self._dkp_detail_lbl = ThemedLabel(
            "", font_size=FontSize.MEDIUM, color_role=ColorRole.TEXT_SECONDARY
        )
        info_layout.addWidget(self._dkp_detail_lbl)

        self.content_layout.addStretch()

        # Bottom row: countdown + dismiss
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

    def _fetch_character(self) -> None:
        svc = registry.get(IGravityBotService)
        svc.character_fetched.connect(self._on_character_fetched)
        self._fetching = True
        svc.fetch_character(self._character_name)

    def _on_character_fetched(self, success: bool, body: str) -> None:
        if not success:
            self._status_lbl.setText("Failed to fetch character data")
            self._status_lbl.set_color_role(ColorRole.ERROR)
            return

        try:
            char = json.loads(body)
        except Exception:
            self._status_lbl.setText("Error parsing character data")
            self._status_lbl.set_color_role(ColorRole.ERROR)
            return

        if not char:
            self._status_lbl.setText(f"{self._character_name} not in guild records")
            return

        self._status_lbl.hide()
        self._populate(char)

    def _populate(self, char: dict) -> None:
        self._name_lbl.setText(char.get("name", self._character_name))

        dkp = char.get("dkp")
        if dkp:
            self._dkp_value.setText(str(dkp.get("current", 0)))
            earned = dkp.get("earned", 0)
            spent = dkp.get("spent", 0)
            self._dkp_detail_lbl.setText(f"{earned} earned  |  {spent} spent")
        else:
            self._dkp_label.hide()
            self._dkp_value.hide()
            self._dkp_detail_lbl.setText("No DKP data available")

        self._info_widget.show()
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
                svc.character_fetched.disconnect(self._on_character_fetched)
            except RuntimeError:
                pass
        self.dismissed.emit()
        super().closeEvent(event)
