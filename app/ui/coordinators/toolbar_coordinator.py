"""ToolbarCoordinator — Quick Toolbar overlay lifecycle and position persistence."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QApplication

from services.protocols import ISettingsService
from ui.coordinators.base import Coordinator
from ui.overlays.overlay_config import OVERLAY_CONFIG_MAP, resolve_default_position
from ui.overlays.quick_toolbar_overlay import QuickToolbarOverlay


class ToolbarCoordinator(Coordinator):
    """Creates and positions the Quick Toolbar overlay if the feature is enabled."""

    visibility_changed = Signal(bool)

    def __init__(self, svc: ISettingsService, positioning_manager, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self._svc = svc
        self._positioning_manager = positioning_manager
        self._overlay: Optional[QuickToolbarOverlay] = None

    # ── Coordinator protocol ──────────────────────────────────────────────────

    def wire_up(self) -> None:
        from feature_flags import feature_enabled  # noqa: PLC0415
        if not feature_enabled("quick_toolbar", self._svc.settings):
            return
        if not self._svc.settings.toolbar.enabled:
            return
        self._create_overlay()

    def set_overlay_opacity(self, opacity: float) -> None:
        if self._overlay is not None:
            try:
                self._overlay.set_overlay_opacity(opacity)
            except RuntimeError:
                self._overlay = None

    def shutdown(self) -> None:
        if self._overlay is not None:
            try:
                self._overlay.close()
            except RuntimeError:
                pass
            self._overlay = None

    # ── Public API ────────────────────────────────────────────────────────────

    @property
    def is_visible(self) -> bool:
        if self._overlay is None:
            return False
        try:
            return self._overlay.isVisible()
        except RuntimeError:
            return False

    def toggle(self) -> None:
        """Show the toolbar if hidden/gone, hide it if currently visible."""
        from feature_flags import feature_enabled  # noqa: PLC0415
        if not feature_enabled("quick_toolbar", self._svc.settings):
            return
        if self._overlay is not None:
            try:
                if self._overlay.isVisible():
                    self._overlay.hide()
                    self.visibility_changed.emit(False)
                else:
                    self._overlay.show()
                    self._overlay.raise_()
                    self.visibility_changed.emit(True)
                return
            except RuntimeError:
                self._overlay = None
        # Overlay not alive — create and show it
        self._svc.settings.toolbar.enabled = True
        self._svc.save()
        self._create_overlay()

    def apply_orientation(self, orientation: str) -> None:
        """Apply an orientation change to the live overlay."""
        if self._overlay is not None:
            try:
                self._overlay.set_orientation(orientation)
            except RuntimeError:
                self._overlay = None

    def apply_scale(self, _scale: float) -> None:
        """Recreate the live overlay at the new scale (scale is baked into button sizes at construction)."""
        if self._overlay is None:
            return
        was_visible = False
        try:
            was_visible = self._overlay.isVisible()
            pos = self._overlay.pos()
            positions = self._svc.settings.overlay.positions
            prev = positions.get("toolbar", (pos.x(), pos.y(), 0, 0))
            positions["toolbar"] = (pos.x(), pos.y(), prev[2] if len(prev) > 2 else 0, prev[3] if len(prev) > 3 else 0)
            self._svc.save()
            self._overlay.destroyed.disconnect(self._on_overlay_destroyed)
            self._overlay.close()
        except RuntimeError:
            pass
        self._overlay = None
        if was_visible:
            self._create_overlay()

    def apply_button_keys(self, keys: list[str]) -> None:
        """Apply a button-key change to the live overlay."""
        if self._overlay is not None:
            try:
                self._overlay.update_button_keys(keys)
            except RuntimeError:
                self._overlay = None

    # ── Private ───────────────────────────────────────────────────────────────

    def _create_overlay(self) -> None:
        overlay = QuickToolbarOverlay()
        self._overlay = overlay
        self._positioning_manager.set_toolbar_overlay(overlay)

        settings = self._svc.settings
        overlay.set_overlay_opacity(settings.overlay.opacity)

        saved = settings.overlay.positions.get("toolbar")
        if saved:
            overlay.move(saved[0], saved[1])
        else:
            screen = QApplication.primaryScreen().geometry()
            x, y = resolve_default_position(
                OVERLAY_CONFIG_MAP["toolbar"], overlay.width(), overlay.height(), screen
            )
            overlay.move(x, y)

        overlay.position_changed.connect(lambda: self._persist_position())
        overlay.destroyed.connect(self._on_overlay_destroyed)
        overlay.show()
        self.visibility_changed.emit(True)

    def _persist_position(self) -> None:
        if self._overlay is None:
            return
        try:
            p = self._overlay.pos()
            positions = self._svc.settings.overlay.positions
            prev = positions.get("toolbar", (p.x(), p.y()))
            positions["toolbar"] = (p.x(), p.y(), prev[2] if len(prev) > 2 else 0, prev[3] if len(prev) > 3 else 0)
            self._svc.save()
        except RuntimeError:
            pass

    def _on_overlay_destroyed(self) -> None:
        self._overlay = None
        self.visibility_changed.emit(False)
