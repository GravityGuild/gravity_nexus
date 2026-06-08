"""QuickToolbarOverlay — customizable always-on-top quick-action toolbar.

A single toggle button (chevron) always sits at the left/top of the bar.
Clicking it collapses the toolbar — action buttons hide and the window shrinks
to just the toggle — or expands it again.  No separate collapsed badge.

Orientation ("horizontal" | "vertical") and collapsed state are persisted in
``AppSettings.toolbar`` and can be changed live via the ⚙ config dialog.

Architecture
------------
Subclasses ``BaseOverlayWindow`` and overrides:
  * ``_build_ui``          — installs the toolbar frame (no drag area).
  * ``_build_corner_grips`` — no-op; position/size is controlled externally.
"""
from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import Qt, QRectF, QSize, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from theme.colors import ACCENT_CYAN_RGB, NAVY_BG_RGB
from ui.overlays.base_overlay_window import BaseOverlayWindow, _OverlayFrame
from ui.widgets import icon_pixmap, AppIcon
from ui.widgets.themed_button import ThemedButton

log = logging.getLogger(__name__)

# ── Layout constants ───────────────────────────────────────────────────────────
_GAP = 6  # spacing between buttons

# ── Available quick-action registry ───────────────────────────────────────────
# key → (display_label, tooltip)
_AVAILABLE_ACTIONS: dict[str, tuple[str, str]] = {
    "placeholder": ("Placeholder", "Placeholder quick-action button"),
}

_DEFAULT_BUTTONS: list[str] = ["placeholder"]


# ── Toolbar frame ──────────────────────────────────────────────────────────────

class _ToolbarFrame(_OverlayFrame):
    """Overlay frame with a uniform solid background — no header-bar tint."""

    def paintEvent(self, event) -> None:  # noqa: ANN001
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        op = self._bg_opacity
        cr, cg, cb = ACCENT_CYAN_RGB

        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 8, 8)
        p.setClipPath(clip)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(*NAVY_BG_RGB, int(255 * op)))
        p.drawRect(self.rect())

        p.setClipping(False)
        p.setPen(QPen(QColor(cr, cg, cb, int(70 * op)), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)

        p.end()


# ── Config dialog ──────────────────────────────────────────────────────────────

class ToolbarConfigDialog(QDialog):
    """Small dialog for configuring orientation and visible buttons.

    Signals
    -------
    orientation_changed(str):
        Emitted immediately on every combo change for live toolbar reflow.
    """

    orientation_changed = Signal(str)

    def __init__(
        self,
        current_orientation: str,
        enabled_keys: list[str],
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent, Qt.WindowType.Dialog)
        self.setWindowTitle("Configure Quick Toolbar")
        self.setWindowFlags(
            Qt.WindowType.Dialog | Qt.WindowType.WindowStaysOnTopHint
        )
        self._original_orientation = current_orientation
        self._current_orientation = current_orientation
        self._checkboxes: dict[str, QCheckBox] = {}
        self._build_ui(current_orientation, enabled_keys)

    def _build_ui(self, orientation: str, enabled_keys: list[str]) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(12)
        root.setContentsMargins(16, 16, 16, 16)

        form = QFormLayout()
        form.setHorizontalSpacing(12)
        self._orientation_combo = QComboBox()
        self._orientation_combo.addItem("Horizontal", "horizontal")
        self._orientation_combo.addItem("Vertical", "vertical")
        self._orientation_combo.setCurrentIndex(0 if orientation == "horizontal" else 1)
        self._orientation_combo.currentIndexChanged.connect(self._on_orientation_changed)
        form.addRow("Orientation:", self._orientation_combo)
        root.addLayout(form)

        root.addWidget(QLabel("Available Buttons:"))
        for key, (label, tooltip) in _AVAILABLE_ACTIONS.items():
            cb = QCheckBox(label)
            cb.setToolTip(tooltip)
            cb.setChecked(key in enabled_keys)
            self._checkboxes[key] = cb
            root.addWidget(cb)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self._on_cancel)
        root.addWidget(btns)

        self.setMinimumWidth(270)

    def _on_orientation_changed(self, _idx: int) -> None:
        self._current_orientation = self._orientation_combo.currentData()
        self.orientation_changed.emit(self._current_orientation)

    def _on_cancel(self) -> None:
        """Revert any live orientation preview before rejecting."""
        if self._current_orientation != self._original_orientation:
            self.orientation_changed.emit(self._original_orientation)
        self.reject()

    @property
    def selected_orientation(self) -> str:
        return self._orientation_combo.currentData()

    @property
    def enabled_button_keys(self) -> list[str]:
        return [k for k, cb in self._checkboxes.items() if cb.isChecked()]


# ── Main overlay ───────────────────────────────────────────────────────────────

class QuickToolbarOverlay(BaseOverlayWindow):
    """Frameless always-on-top quick-action toolbar.

    A toggle button collapses/expands the action buttons in place — no separate
    badge or special collapsed styling.  Position is locked by default; move it
    via the "Position Overlays" button in the Overlays settings page.
    """

    # ── Init ──────────────────────────────────────────────────────────────────

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        # Load persisted values BEFORE super().__init__ because that call
        # invokes self._build_ui(), which reads these attributes.
        self._orientation: str = "horizontal"
        self._collapsed: bool = False
        self._button_keys: list[str] = list(_DEFAULT_BUTTONS)

        try:
            from core.registry import registry
            from services.protocols import ISettingsService

            ts = registry.get(ISettingsService).settings.toolbar
            self._orientation = ts.orientation
            self._collapsed = ts.collapsed
            self._button_keys = (
                list(ts.button_keys) if ts.button_keys else list(_DEFAULT_BUTTONS)
            )
        except Exception:
            log.debug(
                "QuickToolbarOverlay: could not read toolbar settings — using defaults"
            )

        # Probe the theme's natural button height once so the toggle button and
        # its icons are sized to match action buttons at the current font scale.
        _probe = ThemedButton()
        self._btn_h: int = _probe.sizeHint().height()
        del _probe

        # Icons for the toggle button — must be set before super().__init__ which calls _build_ui.
        self._horizontal_open_icon = QIcon(icon_pixmap(AppIcon.CHEVRON_RIGHT_BOX_OUTLINE, size=self._btn_h))
        self._horizontal_close_icon = QIcon(icon_pixmap(AppIcon.CHEVRON_LEFT_BOX_OUTLINE, size=self._btn_h))
        self._vertical_open_icon = QIcon(icon_pixmap(AppIcon.CHEVRON_DOWN_BOX_OUTLINE, size=self._btn_h))
        self._vertical_close_icon = QIcon(icon_pixmap(AppIcon.CHEVRON_UP_BOX_OUTLINE, size=self._btn_h))

        self._toggle_btn: Optional[ThemedButton] = None
        self._action_btns: list[QWidget] = []

        super().__init__("Quick Toolbar", parent)
        self._apply_collapsed_state()

    # ── Override base class hooks ─────────────────────────────────────────────

    def _build_ui(self) -> None:
        """Install the toolbar frame — single toggle button, no separate collapsed badge."""
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)

        self._frame = _ToolbarFrame()
        self._frame.setObjectName("BaseOverlay")
        frame_layout = QVBoxLayout(self._frame)
        frame_layout.setContentsMargins(0, 6, 0, 6)
        frame_layout.setSpacing(0)

        self._content_widget = QWidget()
        self.content_layout = QVBoxLayout(self._content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(0)

        self._button_body = QWidget()
        self._populate_button_body()
        self.content_layout.addWidget(self._button_body)

        frame_layout.addWidget(self._content_widget)
        outer.addWidget(self._frame)

    def _build_corner_grips(self) -> None:
        """No-op — position and size are locked; no resize grips needed."""

    # ── Button body ───────────────────────────────────────────────────────────

    def _populate_button_body(self) -> None:
        """Populate *self._button_body* with buttons for the current orientation."""
        self._action_btns = []
        if self._orientation == "horizontal":
            body_layout = QHBoxLayout(self._button_body)
        else:
            body_layout = QVBoxLayout(self._button_body)

        body_layout.setContentsMargins(6, 0, 6, 0)
        body_layout.setSpacing(_GAP)
        body_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self._toggle_btn = ThemedButton(variant=ThemedButton.VARIANT_ICON)
        self._toggle_btn.setFixedSize(self._btn_h, self._btn_h)
        self._toggle_btn.setIconSize(QSize(self._btn_h, self._btn_h))
        self._toggle_btn.clicked.connect(self.toggle_collapsed)
        self._update_toggle_icon()
        body_layout.addWidget(self._toggle_btn)

        for key in self._button_keys:
            info = _AVAILABLE_ACTIONS.get(key)
            if info is None:
                continue
            label, tooltip = info
            btn = ThemedButton(label)
            btn.setToolTip(tooltip)
            if self._orientation != "horizontal":
                btn.setSizePolicy(
                    QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
                )
            body_layout.addWidget(btn)
            self._action_btns.append(btn)
            if self._collapsed:
                btn.hide()

        if self._orientation == "horizontal":
            body_layout.addStretch()

    def _rebuild_button_body(self) -> None:
        """Destroy and recreate the button body for the current orientation."""
        self.content_layout.removeWidget(self._button_body)
        self._button_body.deleteLater()
        self._button_body = QWidget()
        self._populate_button_body()
        self.content_layout.addWidget(self._button_body)

    # ── Public API ────────────────────────────────────────────────────────────

    def set_orientation(self, orientation: str) -> None:
        """Switch orientation and immediately reflow the button body."""
        if orientation not in ("horizontal", "vertical"):
            log.warning("QuickToolbarOverlay: invalid orientation %r", orientation)
            return
        if orientation == self._orientation:
            return
        self._orientation = orientation
        self._rebuild_button_body()
        self._save_settings()
        log.debug("QuickToolbarOverlay: orientation → %s", orientation)

    def toggle_collapsed(self) -> None:
        """Toggle between the collapsed icon and the expanded toolbar."""
        self._collapsed = not self._collapsed
        self._apply_collapsed_state()
        self._save_settings()

    def update_button_keys(self, keys: list[str]) -> None:
        """Replace the set of visible buttons and rebuild the body."""
        self._button_keys = list(keys)
        self._rebuild_button_body()
        self._save_settings()

    # ── Collapsed state ───────────────────────────────────────────────────────

    def _apply_collapsed_state(self) -> None:
        """Show/hide action buttons — the SetFixedSize layout constraint handles the resize."""
        for btn in self._action_btns:
            btn.setVisible(not self._collapsed)
        self._update_toggle_icon()

    def _update_toggle_icon(self) -> None:
        """Update the toggle button icon to reflect the current orientation and state."""
        if self._toggle_btn is None:
            return
        if self._orientation == "horizontal":
            icon = self._horizontal_open_icon if self._collapsed else self._horizontal_close_icon
        else:
            icon = self._vertical_open_icon if self._collapsed else self._vertical_close_icon
        self._toggle_btn.setIcon(icon)
        self._toggle_btn.setToolTip("Expand toolbar" if self._collapsed else "Collapse toolbar")

    # ── Config dialog ─────────────────────────────────────────────────────────

    def _open_config_dialog(self) -> None:
        dlg = ToolbarConfigDialog(
            current_orientation=self._orientation,
            enabled_keys=self._button_keys,
            parent=self,
        )
        dlg.orientation_changed.connect(self._on_live_orientation_change)

        if dlg.exec() == QDialog.DialogCode.Accepted:
            final_orientation = dlg.selected_orientation
            if final_orientation != self._orientation:
                self.set_orientation(final_orientation)

            final_keys = dlg.enabled_button_keys
            if final_keys != self._button_keys:
                self.update_button_keys(final_keys)

    def _on_live_orientation_change(self, orientation: str) -> None:
        """Apply orientation live (preview from config dialog — not yet saved)."""
        if orientation == self._orientation:
            return
        self._orientation = orientation
        self._rebuild_button_body()

    # ── Settings ──────────────────────────────────────────────────────────────

    def _save_settings(self) -> None:
        try:
            from core.registry import registry
            from services.protocols import ISettingsService

            svc = registry.get(ISettingsService)
            ts = svc.settings.toolbar
            ts.orientation = self._orientation
            ts.collapsed = self._collapsed
            ts.button_keys = list(self._button_keys)
            svc.save()
        except Exception:
            log.debug("QuickToolbarOverlay: could not save toolbar settings")

    # ── Events ────────────────────────────────────────────────────────────────

    def paintEvent(self, event) -> None:  # noqa: ANN001
        pass  # no drop-shadow; toolbar sits flush against its frame

    def closeEvent(self, event) -> None:  # noqa: ANN001
        self._save_settings()
        super().closeEvent(event)
