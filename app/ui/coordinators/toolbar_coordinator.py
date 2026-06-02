"""ToolbarCoordinator — Quick Toolbar overlay lifecycle and position persistence."""
from __future__ import annotations

from PySide6.QtWidgets import QApplication

from ui.coordinators.overlay_coordinator import OverlayCoordinator
from ui.overlays.overlay_config import OVERLAY_CONFIG_MAP, resolve_default_position
from ui.overlays.quick_toolbar_overlay import QuickToolbarOverlay


class ToolbarCoordinator(OverlayCoordinator):
    """Creates and positions the Quick Toolbar overlay if the feature is enabled."""

    def __init__(self, svc, positioning_manager, parent=None) -> None:  # noqa: ANN001
        super().__init__(svc, parent)
        self._positioning_manager = positioning_manager

    def wire_up(self) -> None:
        from feature_flags import feature_enabled  # noqa: PLC0415
        if not feature_enabled("quick_toolbar", self._svc.settings):
            return
        if not self._svc.settings.toolbar.enabled:
            return

        overlay = QuickToolbarOverlay()
        self._overlay = overlay
        self._positioning_manager.set_toolbar_overlay(overlay)

        settings = self._svc.settings
        overlay.set_overlay_opacity(settings.overlay.opacity)
        overlay.set_overlay_scale(settings.overlay.scale)

        saved = settings.overlay.positions.get("toolbar")
        if saved:
            overlay.move(saved[0], saved[1])
        else:
            screen = QApplication.primaryScreen().geometry()
            x, y = resolve_default_position(
                OVERLAY_CONFIG_MAP["toolbar"], overlay.width(), overlay.height(), screen
            )
            overlay.move(x, y)

        overlay.position_changed.connect(lambda o=overlay: self._persist_position(o, "toolbar"))
        overlay.show()
