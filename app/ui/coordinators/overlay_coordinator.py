"""OverlayCoordinator — base for coordinators that manage a BaseOverlayWindow."""
from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QApplication

from services.protocols import ISettingsService
from ui.coordinators.base import Coordinator
from ui.overlays.base_overlay_window import BaseOverlayWindow
from ui.overlays.overlay_config import OVERLAY_CONFIG_MAP, resolve_default_position
from ui.overlays.positioning_overlay_manager import PositioningOverlayManager


class OverlayCoordinator(Coordinator):
    """Coordinator subclass with shared position save/restore, opacity, and shutdown.

    Subclasses call ``_show_overlay(overlay, position_key)`` to display and track
    an overlay. Position is persisted automatically on every move and on dismiss.
    """

    def __init__(self, svc: ISettingsService, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self._svc = svc
        self._overlay: Optional[BaseOverlayWindow] = None

    def set_overlay_opacity(self, opacity: float) -> None:
        if self._overlay is not None:
            try:
                self._overlay.set_overlay_opacity(opacity)
            except RuntimeError:
                pass

    def shutdown(self) -> None:
        if self._overlay is not None:
            try:
                self._overlay.close()
            except RuntimeError:
                pass

    # ── Protected helpers ──────────────────────────────────────────────────────

    def _show_overlay(
        self,
        overlay: BaseOverlayWindow,
        position_key: str,
        *,
        restore_size: bool = True,
    ) -> None:
        """Replace any current overlay with *overlay*, apply settings, and show it."""
        if self._overlay is not None:
            try:
                self._overlay.close()
            except RuntimeError:
                pass
        self._overlay = overlay

        settings = self._svc.settings
        overlay.set_overlay_opacity(settings.overlay.opacity)
        overlay.set_overlay_scale(settings.overlay.scale)

        saved = settings.overlay.positions.get(position_key)
        if saved:
            x, y, w, h = saved
            if restore_size and w > 0 and h > 0:
                overlay.resize(w, h)
            x, y = PositioningOverlayManager.clamp_to_screen(x, y, w, h)
            overlay.move(x, y)
        else:
            screen = QApplication.primaryScreen().geometry()
            x, y = resolve_default_position(
                OVERLAY_CONFIG_MAP[position_key],
                overlay.width(),
                overlay.height(),
                screen,
            )
            overlay.move(x, y)

        overlay.show()
        overlay.dismissed.connect(lambda o=overlay: self._persist_position(o, position_key))
        overlay.position_changed.connect(lambda o=overlay: self._persist_position(o, position_key))

    def _persist_position(self, overlay: BaseOverlayWindow, position_key: str) -> None:
        try:
            p = overlay.pos()
            s = overlay.size()
            self._svc.settings.overlay.positions[position_key] = (p.x(), p.y(), s.width(), s.height())
            self._svc.save()
        except RuntimeError:
            pass
