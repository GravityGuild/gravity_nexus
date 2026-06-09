"""QuickToolbarOverlay — customizable always-on-top quick-action toolbar.

A single toggle button (chevron) always sits at the left/top of the bar.
Clicking it collapses the toolbar — action buttons hide and the window shrinks
to just the toggle — or expands it again.  No separate collapsed badge.

A lock button at the right/bottom of the expanded bar toggles position
locking.  When unlocked a DOTS_GRID drag handle appears left of the toggle so
the toolbar can be dragged to a new location.

Orientation ("horizontal" | "vertical") and collapsed/locked state are
persisted in ``AppSettings.toolbar`` and can be changed live via the ⚙ config
dialog.

Architecture
------------
Subclasses ``BaseOverlayWindow`` and overrides:
  * ``_build_ui``          — installs the toolbar frame (no drag area).
  * ``_build_corner_grips`` — no-op; position/size is controlled externally.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Optional

from PySide6.QtCore import Qt, QRectF, QSize, Signal
from PySide6.QtGui import QColor, QIcon, QMouseEvent, QPainter, QPainterPath, QPen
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
_AVAILABLE_ACTIONS: dict[str, tuple[str, str]] = {}
# key → callable invoked when the toolbar button is clicked
_action_handlers: dict[str, Callable[[], None]] = {}

_DEFAULT_BUTTONS: list[str] = []


def register_toolbar_action(
    key: str,
    label: str,
    tooltip: str,
    handler: Callable[[], None],
) -> None:
    """Register a quick-action that coordinators can expose on the toolbar.

    Coordinators call this in ``wire_up()``; the toolbar reads ``_AVAILABLE_ACTIONS``
    to populate the config-dialog checkboxes.  Handlers are looked up at click-time
    so registration order vs. toolbar creation order does not matter.
    """
    _AVAILABLE_ACTIONS[key] = (label, tooltip)
    _action_handlers[key] = handler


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


# ── Drag handle ────────────────────────────────────────────────────────────────

class _DragHandle(QWidget):
    """Slim DOTS_GRID strip that drags the parent overlay when unlocked."""

    _W = 14  # narrow width so it takes minimal horizontal space

    def __init__(self, overlay: "QuickToolbarOverlay", height: int = 28) -> None:
        super().__init__(overlay)
        self._overlay = overlay
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        self.setFixedSize(self._W, height)
        self.setToolTip("Drag to reposition toolbar")

        lbl = QLabel(self)
        lbl.setFixedSize(self._W, height)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setPixmap(icon_pixmap(AppIcon.DOTS_GRID, size=self._W))
        lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._overlay.start_drag(event.globalPosition().toPoint())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._overlay.do_drag(event.globalPosition().toPoint())
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._overlay.stop_drag()
        super().mouseReleaseEvent(event)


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
    badge or special collapsed styling.  A lock button at the far end of the
    expanded bar toggles whether the toolbar can be repositioned; when unlocked
    a DOTS_GRID drag handle appears to the left of the toggle button.
    """

    # ── Init ──────────────────────────────────────────────────────────────────

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        # Load persisted values BEFORE super().__init__ because that call
        # invokes self._build_ui(), which reads these attributes.
        self._orientation: str = "horizontal"
        self._collapsed: bool = False
        self._locked: bool = True
        self._button_keys: list[str] = list(_DEFAULT_BUTTONS)

        try:
            from core.registry import registry
            from services.protocols import ISettingsService

            ts = registry.get(ISettingsService).settings.toolbar
            self._orientation = ts.orientation
            self._collapsed = ts.collapsed
            self._locked = ts.locked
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

        # Icons for the lock button
        self._lock_icon = QIcon(icon_pixmap(AppIcon.LOCK, size=self._btn_h))
        self._lock_open_icon = QIcon(icon_pixmap(AppIcon.LOCK_OPEN, size=self._btn_h))

        # Icon for the config button
        self._cog_icon = QIcon(icon_pixmap(AppIcon.COG, size=self._btn_h))

        self._toggle_btn: Optional[ThemedButton] = None
        self._lock_btn: Optional[ThemedButton] = None
        self._config_btn: Optional[ThemedButton] = None
        self._lock_config_stack: Optional[QWidget] = None
        self._drag_handle: Optional[_DragHandle] = None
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

        # Collapse/expand toggle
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
            # Look up the handler at click-time so registration order doesn't matter.
            btn.clicked.connect(self._make_action_click(key))
            body_layout.addWidget(btn)
            self._action_btns.append(btn)
            if self._collapsed:
                btn.hide()

        if self._orientation == "horizontal":
            body_layout.addStretch()

        # Lock + Config vertically stacked at the far end, sized to fit bar height
        _small_h = max(12, (self._btn_h - 2) // 2)

        stack = QWidget()
        stack_layout = QVBoxLayout(stack)
        stack_layout.setContentsMargins(0, 0, 0, 0)
        stack_layout.setSpacing(2)
        stack_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self._lock_btn = ThemedButton(variant=ThemedButton.VARIANT_ICON)
        self._lock_btn.setFixedSize(_small_h, _small_h)
        self._lock_btn.setIconSize(QSize(_small_h, _small_h))
        self._lock_btn.clicked.connect(self.toggle_locked)
        self._update_lock_icon()
        stack_layout.addWidget(self._lock_btn)

        self._config_btn = ThemedButton(variant=ThemedButton.VARIANT_ICON)
        self._config_btn.setFixedSize(_small_h, _small_h)
        self._config_btn.setIconSize(QSize(_small_h, _small_h))
        self._config_btn.setIcon(self._cog_icon)
        self._config_btn.setToolTip("Configure toolbar")
        self._config_btn.clicked.connect(self._open_config_dialog)
        stack_layout.addWidget(self._config_btn)

        self._lock_config_stack = stack
        self._lock_config_stack.setVisible(not self._collapsed)
        body_layout.addWidget(self._lock_config_stack)

        # Drag handle — right of lock/config stack, only visible when unlocked and expanded
        self._drag_handle = _DragHandle(self, height=self._btn_h)
        self._drag_handle.setVisible(not self._locked and not self._collapsed)
        body_layout.addWidget(self._drag_handle)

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

    def toggle_locked(self) -> None:
        """Toggle position lock — shows/hides the drag handle."""
        self._locked = not self._locked
        self._apply_locked_state()
        self._save_settings()

    def update_button_keys(self, keys: list[str]) -> None:
        """Replace the set of visible buttons and rebuild the body."""
        self._button_keys = list(keys)
        self._rebuild_button_body()
        self._save_settings()

    # ── Action dispatch ───────────────────────────────────────────────────────

    @staticmethod
    def _make_action_click(key: str) -> Callable[[], None]:
        """Return a click handler that resolves the registered handler at call-time."""
        def _dispatch() -> None:
            handler = _action_handlers.get(key)
            if handler is not None:
                handler()
            else:
                log.debug("QuickToolbarOverlay: no handler registered for action %r", key)
        return _dispatch

    # ── Collapsed / locked state ──────────────────────────────────────────────

    def _apply_collapsed_state(self) -> None:
        """Show/hide action buttons and the lock/config stack — SetFixedSize handles the resize."""
        for btn in self._action_btns:
            btn.setVisible(not self._collapsed)
        if self._lock_config_stack is not None:
            self._lock_config_stack.setVisible(not self._collapsed)
        if self._drag_handle is not None:
            self._drag_handle.setVisible(not self._locked)
        self._update_toggle_icon()

    def _apply_locked_state(self) -> None:
        """Show/hide the drag handle on the trailing edge of the toolbar."""
        if self._drag_handle is None:
            self._update_lock_icon()
            return
        # Handle is on the trailing edge — showing/hiding it expands/shrinks the
        # window away from the lock button, so no position compensation is needed.
        self._drag_handle.setVisible(not self._locked and not self._collapsed)
        self._update_lock_icon()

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

    def _update_lock_icon(self) -> None:
        """Update the lock button icon to reflect the current locked state."""
        if self._lock_btn is None:
            return
        icon = self._lock_icon if self._locked else self._lock_open_icon
        self._lock_btn.setIcon(icon)
        self._lock_btn.setToolTip("Unlock toolbar position" if self._locked else "Lock toolbar position")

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
            ts.locked = self._locked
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
