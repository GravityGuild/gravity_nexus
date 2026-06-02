"""Coordinator — base class for MainWindow feature delegates."""
from __future__ import annotations

from PySide6.QtCore import QObject


class Coordinator(QObject):
    """Encapsulates one feature area: wires its own signals, manages its own state.

    MainWindow creates coordinators, calls ``wire_up()`` on each, then delegates
    opacity changes and shutdown via ``set_overlay_opacity`` / ``shutdown``.
    """

    def wire_up(self) -> None:
        """Connect signals and initialise state. Called once after construction."""

    def set_overlay_opacity(self, opacity: float) -> None:
        """Apply opacity to any overlay this coordinator owns. No-op by default."""

    def shutdown(self) -> None:
        """Clean up — close overlays, stop threads. No-op by default."""
