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
Standalone ``QWidget`` subclass — sets its own window flags (frameless,
always-on-top, tool) and manages drag/opacity/scale directly without
inheriting ``BaseOverlayWindow``.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Optional

from PySide6.QtCore import QEvent, QObject, Qt, QPoint, QRectF, QSize, Signal
from PySide6.QtGui import QColor, QHelpEvent, QIcon, QMouseEvent, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLayout,
    QVBoxLayout,
    QWidget,
)

from theme.theme_spec import ColorRole
from theme.theme_manager import ThemeManager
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

class _ToolbarFrame(QWidget):
    """Overlay frame with a uniform solid background — no header-bar tint."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._bg_opacity: float = 1.0

    def set_bg_opacity(self, opacity: float) -> None:
        self._bg_opacity = opacity
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ANN001
        tm = ThemeManager.instance()
        op = self._bg_opacity

        def _qc(role: ColorRole, alpha: int = 255) -> QColor:
            c = QColor(tm.get_color(role))
            c.setAlpha(alpha)
            return c

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 8, 8)
        p.setClipPath(clip)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(_qc(ColorRole.BG_1, int(255 * op)))
        p.drawRect(self.rect())

        p.setClipping(False)
        p.setPen(QPen(_qc(ColorRole.ACCENT_PRIMARY, int(70 * op)), 1))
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


# ── Scaled tooltip ─────────────────────────────────────────────────────────────

class _TooltipPopup(QWidget):
    """Borderless popup painted to match the toolbar frame style."""

    def paintEvent(self, _event) -> None:
        tm = ThemeManager.instance()
        bg = QColor(tm.get_color(ColorRole.BG_1))
        bg.setAlpha(240)
        border = QColor(tm.get_color(ColorRole.ACCENT_PRIMARY))
        border.setAlpha(80)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 6, 6)
        p.setClipPath(clip)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(bg)
        p.drawRect(self.rect())
        p.setClipping(False)
        p.setPen(QPen(border, 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)
        p.end()


class _ScaledTooltip(QObject):
    """Event-filter that replaces Qt's native tooltip with a size-proportional popup."""

    def __init__(self, btn_h: int, parent: QWidget) -> None:
        super().__init__(parent)
        self._font_px: int = max(9, round(btn_h * 0.30))
        self._popup: Optional[_TooltipPopup] = None

    def attach(self, widget: QWidget) -> None:
        widget.installEventFilter(self)

    def hide_popup(self) -> None:
        if self._popup is not None:
            try:
                self._popup.close()
            except RuntimeError:
                pass
            self._popup = None

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        etype = event.type()
        if etype == QEvent.Type.ToolTip:
            if isinstance(obj, QWidget) and isinstance(event, QHelpEvent):
                text = obj.toolTip()
                if text:
                    self._show(event.globalPos(), text)
            return True
        if etype in (QEvent.Type.Leave, QEvent.Type.MouseButtonPress, QEvent.Type.Hide):
            self.hide_popup()
        return False

    def _show(self, pos: QPoint, text: str) -> None:
        self.hide_popup()
        popup = _TooltipPopup(
            None,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        popup.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        popup.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        lbl = QLabel(text)
        pal = lbl.palette()
        pal.setColor(QPalette.ColorRole.WindowText, QColor(ThemeManager.instance().get_color(ColorRole.TEXT_PRIMARY)))
        lbl.setPalette(pal)
        f = lbl.font()
        f.setPixelSize(self._font_px)
        lbl.setFont(f)

        lay = QVBoxLayout(popup)
        lay.setContentsMargins(8, 5, 8, 5)
        lay.addWidget(lbl)
        popup.adjustSize()

        screen = QApplication.screenAt(pos) or QApplication.primaryScreen()
        geo = screen.availableGeometry()
        x = min(pos.x() + 8, geo.right() - popup.width() - 4)
        y = pos.y() + 18
        if y + popup.height() > geo.bottom():
            y = pos.y() - popup.height() - 6
        popup.move(x, y)
        popup.show()
        self._popup = popup


# ── Main overlay ───────────────────────────────────────────────────────────────

class QuickToolbarOverlay(QWidget):
    """Frameless always-on-top quick-action toolbar.

    A toggle button collapses/expands the action buttons in place — no separate
    badge or special collapsed styling.  A lock button at the far end of the
    expanded bar toggles whether the toolbar can be repositioned; when unlocked
    a DOTS_GRID drag handle appears to the left of the toggle button.
    """

    position_changed = Signal()

    # ── Init ──────────────────────────────────────────────────────────────────

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        # Load persisted values BEFORE super().__init__ because that call
        # invokes self._build_ui(), which reads these attributes.
        self._orientation: str = "right"
        self._collapsed: bool = False
        self._locked: bool = True
        self._button_keys: list[str] = list(_DEFAULT_BUTTONS)
        self._scale: float = 1.0

        try:
            from core.registry import registry
            from services.protocols import ISettingsService

            ts = registry.get(ISettingsService).settings.toolbar
            self._orientation = ts.orientation
            self._collapsed = ts.collapsed
            self._locked = ts.locked
            self._scale = max(0.25, min(4.0, ts.scale))
            self._button_keys = (
                list(ts.button_keys) if ts.button_keys else list(_DEFAULT_BUTTONS)
            )
        except Exception:
            log.debug(
                "QuickToolbarOverlay: could not read toolbar settings — using defaults"
            )

        # Probe the theme's natural button height, then apply the user's scale
        # so all fixed-size widgets (buttons, icons, drag handle) scale together.
        _probe = ThemedButton()
        self._btn_h: int = round(_probe.sizeHint().height() * self._scale)
        del _probe

        # Toggle-button chevron icons — arrow points in the direction the bar will expand.
        self._chevron_right_icon = QIcon(icon_pixmap(AppIcon.CHEVRON_RIGHT_BOX_OUTLINE, size=self._btn_h))
        self._chevron_left_icon = QIcon(icon_pixmap(AppIcon.CHEVRON_LEFT_BOX_OUTLINE, size=self._btn_h))

        # Icons for the lock button
        self._lock_icon = QIcon(icon_pixmap(AppIcon.LOCK, size=self._btn_h))
        self._lock_open_icon = QIcon(icon_pixmap(AppIcon.LOCK_OPEN, size=self._btn_h))

        # Icon for the minimize button
        self._minimize_icon = QIcon(icon_pixmap(AppIcon.WINDOW_MINIMIZE, size=self._btn_h))

        self._toggle_btn: Optional[ThemedButton] = None
        self._lock_btn: Optional[ThemedButton] = None
        self._minimize_btn: Optional[ThemedButton] = None
        self._lock_config_stack: Optional[QWidget] = None
        self._drag_handle: Optional[_DragHandle] = None
        self._action_btns: list[QWidget] = []

        self._drag_pos: Optional[QPoint] = None
        self._restoring_from_minimized: bool = False

        super().__init__(
            parent,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowTitle("Gravity Nexus - Toolbar")

        self._build_ui()
        self._apply_collapsed_state()

    # ── Override base class hooks ─────────────────────────────────────────────

    def _build_ui(self) -> None:
        """Install the toolbar frame — single toggle button, no separate collapsed badge."""
        self._scaled_tooltip = _ScaledTooltip(self._btn_h, self)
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

    # ── Button body ───────────────────────────────────────────────────────────

    def _populate_button_body(self) -> None:
        """Populate *self._button_body* with buttons for the current open direction."""
        self._action_btns = []
        body_layout = QHBoxLayout(self._button_body)
        body_layout.setContentsMargins(6, 0, 6, 0)
        body_layout.setSpacing(_GAP)
        body_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        # ── Toggle button ─────────────────────────────────────────────────────
        self._toggle_btn = ThemedButton(variant=ThemedButton.VARIANT_ICON)
        self._toggle_btn.setFixedSize(self._btn_h, self._btn_h)
        self._toggle_btn.setIconSize(QSize(self._btn_h, self._btn_h))
        self._toggle_btn.clicked.connect(self.toggle_collapsed)
        self._update_toggle_icon()
        self._scaled_tooltip.attach(self._toggle_btn)

        # ── Action buttons ────────────────────────────────────────────────────
        for key in self._button_keys:
            info = _AVAILABLE_ACTIONS.get(key)
            if info is None:
                continue
            label, tooltip = info
            btn = ThemedButton(label)
            btn.setObjectName("ToolbarActionButton")
            btn.setFixedHeight(self._btn_h)
            btn.setToolTip(tooltip)
            btn.clicked.connect(self._make_action_click(key))
            self._scaled_tooltip.attach(btn)
            self._action_btns.append(btn)
            if self._collapsed:
                btn.hide()

        # ── Minimize + Lock stack ─────────────────────────────────────────────
        _small_h = max(12, (self._btn_h - 2) // 2)
        stack = QWidget()
        stack_layout = QVBoxLayout(stack)
        stack_layout.setContentsMargins(0, 0, 0, 0)
        stack_layout.setSpacing(2)
        stack_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self._minimize_btn = ThemedButton(variant=ThemedButton.VARIANT_ICON)
        self._minimize_btn.setFixedSize(_small_h, _small_h)
        self._minimize_btn.setIconSize(QSize(_small_h, _small_h))
        self._minimize_btn.setIcon(self._minimize_icon)
        self._minimize_btn.setToolTip("Minimise to taskbar")
        self._minimize_btn.clicked.connect(self.showMinimized)
        self._scaled_tooltip.attach(self._minimize_btn)
        stack_layout.addWidget(self._minimize_btn)

        self._lock_btn = ThemedButton(variant=ThemedButton.VARIANT_ICON)
        self._lock_btn.setFixedSize(_small_h, _small_h)
        self._lock_btn.setIconSize(QSize(_small_h, _small_h))
        self._lock_btn.clicked.connect(self.toggle_locked)
        self._update_lock_icon()
        self._scaled_tooltip.attach(self._lock_btn)
        stack_layout.addWidget(self._lock_btn)

        self._lock_config_stack = stack
        self._lock_config_stack.setVisible(not self._collapsed)

        # ── Drag handle ───────────────────────────────────────────────────────
        self._drag_handle = _DragHandle(self, height=self._btn_h)
        self._drag_handle.setVisible(not self._locked)
        self._scaled_tooltip.attach(self._drag_handle)

        # ── Assemble: "right" opens actions to the right of toggle,
        #              "left"  opens actions to the left of toggle.  ──────────
        if self._orientation == "left":
            body_layout.addWidget(self._drag_handle)
            body_layout.addWidget(self._lock_config_stack)
            body_layout.addStretch()
            for btn in reversed(self._action_btns):
                body_layout.addWidget(btn)
            body_layout.addWidget(self._toggle_btn)
        else:  # "right" (default)
            body_layout.addWidget(self._toggle_btn)
            for btn in self._action_btns:
                body_layout.addWidget(btn)
            body_layout.addStretch()
            body_layout.addWidget(self._lock_config_stack)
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
        """Switch open direction ("left" | "right") and immediately reflow the button body."""
        if orientation not in ("left", "right"):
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
        """Show/hide action buttons and the lock/minimize stack — SetFixedSize handles the resize."""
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
        self._drag_handle.setVisible(not self._locked)
        self._update_lock_icon()

    def _update_toggle_icon(self) -> None:
        """Update the toggle button icon — arrow points in the direction the bar expands."""
        if self._toggle_btn is None:
            return
        if self._orientation == "left":
            # Collapsed: arrow left (will expand left); Expanded: arrow right (will collapse right)
            icon = self._chevron_left_icon if self._collapsed else self._chevron_right_icon
        else:  # "right"
            # Collapsed: arrow right (will expand right); Expanded: arrow left (will collapse left)
            icon = self._chevron_right_icon if self._collapsed else self._chevron_left_icon
        self._toggle_btn.setIcon(icon)
        self._toggle_btn.setToolTip("Expand toolbar" if self._collapsed else "Collapse toolbar")

    def _update_lock_icon(self) -> None:
        """Update the lock button icon to reflect the current locked state."""
        if self._lock_btn is None:
            return
        icon = self._lock_icon if self._locked else self._lock_open_icon
        self._lock_btn.setIcon(icon)
        self._lock_btn.setToolTip("Unlock toolbar position" if self._locked else "Lock toolbar position")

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

    # ── Overlay API ───────────────────────────────────────────────────────────

    def set_overlay_opacity(self, opacity: float) -> None:
        """Set overlay background opacity in the range 0.0 – 1.0."""
        self._frame.set_bg_opacity(max(0.1, min(1.0, opacity)))

    def start_drag(self, pos: QPoint) -> None:
        self._drag_pos = pos

    def do_drag(self, pos: QPoint) -> None:
        if self._drag_pos is not None:
            delta = pos - self._drag_pos
            self.move(self.pos() + delta)
            self._drag_pos = pos

    def stop_drag(self) -> None:
        self._drag_pos = None

    # ── Events ────────────────────────────────────────────────────────────────

    def moveEvent(self, event) -> None:  # noqa: ANN001
        super().moveEvent(event)
        self.position_changed.emit()

    def resizeEvent(self, event) -> None:  # noqa: ANN001
        # In "left" mode the toggle button sits at the right edge.  Qt grows
        # windows from the top-left by default, which would shift the toggle.
        # Instead, keep the right edge fixed so the bar expands leftward.
        if self._orientation == "left" and event.oldSize().isValid():
            delta = event.size().width() - event.oldSize().width()
            if delta != 0:
                self.move(self.x() - delta, self.y())
        super().resizeEvent(event)
        self.position_changed.emit()

    def paintEvent(self, event) -> None:  # noqa: ANN001
        pass  # no drop-shadow; toolbar sits flush against its frame

    def closeEvent(self, event) -> None:  # noqa: ANN001
        self._save_settings()
        super().closeEvent(event)
