"""TimerCoordinator — manages one or more floating TimerWindowOverlay instances."""
from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication

from core.registry import registry
from models.settings_model import TimerSettings
from models.timer_model import TimerData
from services.protocols import ISettingsService
from ui.coordinators.base import Coordinator
from ui.overlays.timer_window_overlay import TimerWindowOverlay

log = logging.getLogger(__name__)

_DEMO_TIMERS: list[tuple[str, int]] = [
    ("Torpor", 180),
    ("Clarity II", 120),
    ("Haste", 300),
]

_DEMO_POOL: list[tuple[str, int]] = [
    ("Torpor", 180),
    ("Clarity II", 120),
    ("Haste", 300),
    ("Rune V", 45),
    ("C3", 90),
    ("Manaskin", 60),
]


class TimerCoordinator(Coordinator):
    """Manages one or more floating TimerWindowOverlay instances."""

    def __init__(self, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self._windows: list[TimerWindowOverlay] = []
        self._demo_index = 0
        self._svc = registry.get(ISettingsService)

    def wire_up(self) -> None:
        pass
        # window = self._create_window()
        # for name, duration in _DEMO_TIMERS:
        #     window.add_timer(TimerData(name=name, duration_secs=duration))

    def shutdown(self) -> None:
        for window in list(self._windows):
            try:
                window.close()
            except RuntimeError:
                pass
        self._windows.clear()

    # ── Window factory ────────────────────────────────────────────────────────

    def _create_window(self, pos: Optional[QPoint] = None) -> TimerWindowOverlay:
        window = TimerWindowOverlay(self)
        window.apply_settings(self._svc.settings.timer)
        if pos is not None:
            window.move(pos.x() - 140, pos.y() - 24)
        else:
            screen = QApplication.primaryScreen().geometry()
            window.move(screen.right() - 320, screen.top() + 100)
        window.show()
        self._windows.append(window)
        return window

    # ── Settings propagation ──────────────────────────────────────────────────

    def apply_settings(self, ts: TimerSettings) -> None:
        """Propagate updated timer settings to all open overlay windows."""
        for window in self._windows:
            try:
                window.apply_settings(ts)
            except RuntimeError:
                pass

    # ── Coordinator callbacks ─────────────────────────────────────────────────

    def _on_dropped_outside(
        self,
        source_window: TimerWindowOverlay,
        data: TimerData,
        global_pos: QPoint,
    ) -> None:
        source_window.remove_timer(data.id)
        new_window = self._create_window(global_pos)
        new_window.add_timer(data)

    def _on_window_closed(self, window: TimerWindowOverlay) -> None:
        try:
            self._windows.remove(window)
        except ValueError:
            pass

    def add_demo_timer(self, window: TimerWindowOverlay) -> None:
        name, duration = _DEMO_POOL[self._demo_index % len(_DEMO_POOL)]
        self._demo_index += 1
        window.add_timer(TimerData(name=name, duration_secs=duration))

    # ── Public dev-tools API ──────────────────────────────────────────────────

    @property
    def window_count(self) -> int:
        return len(self._windows)

    @property
    def total_timer_count(self) -> int:
        total = 0
        for w in self._windows:
            try:
                total += w.timer_count
            except RuntimeError:
                pass
        return total

    def open_window(self) -> TimerWindowOverlay:
        """Create and show a new empty timer window."""
        return self._create_window()

    def add_timer(self, name: str, duration_secs: int) -> None:
        """Add a timer to the first open window, creating one if none exist."""
        data = TimerData(name=name, duration_secs=duration_secs)
        if self._windows:
            self._windows[0].add_timer(data)
        else:
            w = self._create_window()
            w.add_timer(data)
