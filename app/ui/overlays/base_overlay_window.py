"""BaseOverlayWindow — frameless, transparent, always-on-top overlay base class.

Subclass this to create domain-specific overlay panels (DPS, timers, etc.).
Click-through mode uses Win32 on Windows; it is silently ignored elsewhere.
"""
from __future__ import annotations

from enum import Enum
from typing import Optional

from PySide6.QtCore import QPoint, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from theme import FontSize, ColorRole
from theme.theme_manager import ThemeManager
from ui.widgets import ThemedLabel, IconLabel, AppIcon
from ui.widgets.icon_label import ColorInput
from utils.platform_utils import set_window_click_through

def _qc(role: ColorRole, alpha: int = 255) -> QColor:
    """Return a QColor for the given ColorRole in the active theme, with optional alpha."""
    c = QColor(ThemeManager.instance().get_color(role))
    c.setAlpha(alpha)
    return c


# Minimum size the overlay may be shrunk to (pixels)
_MIN_W = 120
_MIN_H = 60
# Size of the invisible corner grab area
_GRIP = 14


class _Corner(Enum):
    TOP_LEFT = "top_left"
    TOP_RIGHT = "top_right"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_RIGHT = "bottom_right"


class _OverlayFrame(QWidget):
    """Inner frame that paints the overlay background at a dynamic opacity.

    Using a custom paintEvent (instead of setWindowOpacity) ensures only the
    background becomes translucent — child widgets retain full opacity.
    """

    _FALLBACK_HANDLE_H = 28

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._bg_opacity: float = 1.0
        self._handle_bar: QWidget | None = None

    def set_handle_bar(self, handle: QWidget) -> None:
        self._handle_bar = handle

    def set_bg_opacity(self, opacity: float) -> None:
        self._bg_opacity = opacity
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ANN001
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        op = self._bg_opacity
        h = (self._handle_bar.height() if self._handle_bar and self._handle_bar.height() > 0
             else self._FALLBACK_HANDLE_H)

        # Clip all background painting to the rounded frame shape
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 8, 8)
        p.setClipPath(clip)

        # Main background
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(_qc(ColorRole.BG_4, int(255 * op)))
        p.drawRect(self.rect())

        # Handle bar tint
        p.setBrush(_qc(ColorRole.BG_2, int(180 * op)))
        p.drawRect(0, 0, self.width(), h)

        # Handle bar bottom separator
        p.setClipping(False)
        p.setPen(QPen(_qc(ColorRole.ACCENT_PRIMARY, int(30 * op)), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawLine(0, h, self.width(), h)

        # Frame border — cosmetic pen (width=0) renders exactly 1 device pixel with antialiasing
        p.setPen(QPen(_qc(ColorRole.BG_6, 255), 0))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 0, 0)

        p.end()


class BaseOverlayWindow(QWidget):
    """Frameless, translucent, always-on-top overlay base.

    Features
    --------
    - Draggable via left-mouse on the handle bar area.
    - Corner-drag resizing via invisible grip widgets at each corner.
    - ``set_click_through(True)`` makes the window transparent to mouse events
      on Windows (Win32 WS_EX_TRANSPARENT); no-op on other platforms.
    - ``set_overlay_opacity(0.0 – 1.0)`` controls window-level opacity.
    - ``set_overlay_scale(0.5 – 3.0)`` scales the window size proportionally
      relative to the natural (100%) size set by the subclass via ``resize()``.
    - Subclasses add content to ``self.content_layout`` (a QVBoxLayout).

    Signals
    -------
    position_changed():
        Emitted whenever the window is moved or resized so callers can
        auto-save geometry without waiting for the overlay to close.
    """

    position_changed = Signal()

    def __init__(
        self,
        title: str = "Overlay",
        parent: Optional[QWidget] = None,
        title_centered: bool = False,
        header_only: bool = False,
        handle_icon: Optional[AppIcon] = None,
    ) -> None:
        super().__init__(
            parent,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        self._title = title
        self._header_only = header_only
        self._title_centered = title_centered
        self._handle_icon = handle_icon
        self._click_through = False
        self._drag_pos: Optional[QPoint] = None
        self._base_size: Optional[tuple[int, int]] = None  # captured on first scale call
        self._overlay_scale: float = 1.0
        self._corner_grips: list[_CornerGrip] = []

        self._build_ui()
        self._build_corner_grips()

    # ── UI construction ────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)  # shadow margin
        outer.setSpacing(0)

        self._frame = _OverlayFrame()
        self._frame.setObjectName("BaseOverlay")
        frame_layout = QVBoxLayout(self._frame)
        frame_layout.setContentsMargins(0, 0, 0, 0)
        frame_layout.setSpacing(0)

        # Handle bar (drag target + title)
        self._handle = _HandleBar(self._title, self, centered=self._title_centered, icon=self._handle_icon)
        self._handle.setObjectName("OverlayHandleBar")
        frame_layout.addWidget(self._handle)

        # Content area — subclasses populate this
        if not self._header_only:
            self._content_widget = QWidget()
            self.content_layout = QVBoxLayout(self._content_widget)
            self.content_layout.setContentsMargins(8, 6, 8, 8)
            self.content_layout.setSpacing(6)
            frame_layout.addWidget(self._content_widget, 1)

        outer.addWidget(self._frame)
        self._frame.set_handle_bar(self._handle)

    def _build_corner_grips(self) -> None:
        for corner in _Corner:
            grip = _CornerGrip(corner, self)
            self._corner_grips.append(grip)
            grip.raise_()
        self._reposition_grips()

    def _reposition_grips(self) -> None:
        w, h = self.width(), self.height()
        g = _GRIP
        for grip in self._corner_grips:
            c = grip.corner
            if c == _Corner.TOP_LEFT:
                grip.move(0, 0)
            elif c == _Corner.TOP_RIGHT:
                grip.move(w - g, 0)
            elif c == _Corner.BOTTOM_LEFT:
                grip.move(0, h - g)
            elif c == _Corner.BOTTOM_RIGHT:
                grip.move(w - g, h - g)

    def resizeEvent(self, event) -> None:  # noqa: ANN001
        super().resizeEvent(event)
        self._reposition_grips()
        self.position_changed.emit()

    def moveEvent(self, event) -> None:  # noqa: ANN001
        super().moveEvent(event)
        self.position_changed.emit()

    # ── Public API ─────────────────────────────────────────────────────────────

    def set_click_through(self, enabled: bool) -> None:
        """Enable or disable Win32 click-through mode."""
        hwnd = int(self.winId())
        ok = set_window_click_through(hwnd, enabled)
        if ok:
            self._click_through = enabled

    @property
    def click_through(self) -> bool:
        return self._click_through

    def add_handle_action(self, widget: QWidget) -> None:
        """Add a widget to the right side of the handle bar (e.g. icon buttons)."""
        self._handle.add_action(widget)

    def set_handle_icon(self, icon: AppIcon, color: ColorInput = ColorRole.TEXT_PRIMARY, size: int = 16) -> None:
        """Show and set the icon in the handle bar."""
        self._handle.set_icon(icon, color, size)

    def set_overlay_opacity(self, opacity: float) -> None:
        """Set overlay background opacity in the range 0.0 – 1.0.

        Only the background becomes translucent; child widgets (buttons, text)
        remain at full opacity since we paint the background directly rather
        than using setWindowOpacity which affects the entire window.
        """
        self._frame.set_bg_opacity(max(0.1, min(1.0, opacity)))

    def set_overlay_scale(self, scale: float) -> None:
        """Resize the window proportionally to *scale* (1.0 = 100%).

        The first time this is called the current window size is stored as the
        100 % baseline.  Subsequent calls resize relative to that baseline so
        calling ``set_overlay_scale(1.25)`` twice in a row is idempotent.
        """
        scale = max(0.25, min(4.0, scale))
        if self._base_size is None:
            s = self.size()
            self._base_size = (s.width(), s.height())
        bw, bh = self._base_size
        self._overlay_scale = scale
        self.resize(max(80, round(bw * scale)), max(40, round(bh * scale)))

    @property
    def overlay_scale(self) -> float:
        """Currently applied scale factor."""
        return self._overlay_scale

    # ── Drag support ───────────────────────────────────────────────────────────

    def start_drag(self, pos: QPoint) -> None:
        self._drag_pos = pos

    def do_drag(self, pos: QPoint) -> None:
        if self._drag_pos is not None:
            delta = pos - self._drag_pos
            self.move(self.pos() + delta)
            self._drag_pos = pos  # advance reference so delta stays incremental

    def stop_drag(self) -> None:
        self._drag_pos = None

    # ── Painting ───────────────────────────────────────────────────────────────

    def paintEvent(self, event) -> None:  # noqa: ANN001
        # Semi-transparent drop-shadow via the outer margin
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        shadow = QColor(0, 0, 0, 60)
        for i in range(5, 0, -1):
            shadow.setAlpha(12 * i)
            p.setPen(QPen(shadow, i * 2))
            p.drawRoundedRect(self.rect().adjusted(i, i, -i, -i), 10, 10)
        p.end()


# ── Private handle bar ────────────────────────────────────────────────────────


class _HandleBar(QWidget):
    """Drag bar at the top of an overlay window.

    Contains a glyph + title label on the left and an optional actions slot
    on the right (populated via ``add_action``).  Height is determined by the
    layout so no magic constant is needed.
    """

    def __init__(self, title: str, overlay: BaseOverlayWindow, centered: bool = False, icon: Optional[AppIcon] = None) -> None:
        super().__init__(overlay)
        self._overlay = overlay
        self.setCursor(Qt.CursorShape.SizeAllCursor)

        self._hbox = QHBoxLayout(self)
        self._hbox.setContentsMargins(8, 4, 8, 4)
        self._hbox.setSpacing(6)
        layout = self._hbox

        self._title_icon = IconLabel(
            icon or AppIcon.ARROW_ALL,
            "",
            color=ThemeManager.instance().get_color(ColorRole.TEXT_PRIMARY),
            size=16,
        )
        self._title_icon.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._title_icon.setVisible(icon is not None)
        layout.addWidget(self._title_icon)

        if centered:
            layout.addStretch()

        title_label = ThemedLabel(
            title,
            font_size=FontSize.LARGE,
            color_role=ColorRole.TEXT_PRIMARY,
        )
        layout.addWidget(title_label)
        layout.addStretch()

        self._actions = QHBoxLayout()
        self._actions.setSpacing(4)
        self._actions.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(self._actions)

    def add_action(self, widget: QWidget) -> None:
        """Append a widget (e.g. an icon button) to the right side of the handle bar."""
        self._actions.addWidget(widget)

    def set_icon(self, icon: AppIcon, color: ColorInput = ColorRole.TEXT_PRIMARY, size: int = 16):
        self._title_icon.set_icon(icon)
        self._title_icon.set_color(color)
        self._title_icon.set_size(size)
        self._title_icon.setVisible(True)

    def resizeEvent(self, event) -> None:  # noqa: ANN001
        super().resizeEvent(event)
        m = self._hbox.contentsMargins()
        btn_size = self.height() - m.top() - m.bottom()
        for i in range(self._actions.count()):
            item = self._actions.itemAt(i)
            if item and (w := item.widget()) and w.height() != btn_size:
                w.setFixedSize(btn_size, btn_size)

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


# ── Corner resize grips ───────────────────────────────────────────────────────


class _CornerGrip(QWidget):
    """Invisible grab widget placed at each corner of a ``BaseOverlayWindow``.

    Dragging any corner resizes the window in the appropriate direction while
    keeping the opposite corner anchored to the screen.
    """

    # Cursors for each corner
    _CURSORS = {
        _Corner.TOP_LEFT: Qt.CursorShape.SizeFDiagCursor,
        _Corner.TOP_RIGHT: Qt.CursorShape.SizeBDiagCursor,
        _Corner.BOTTOM_LEFT: Qt.CursorShape.SizeBDiagCursor,
        _Corner.BOTTOM_RIGHT: Qt.CursorShape.SizeFDiagCursor,
    }

    def __init__(self, corner: _Corner, overlay: "BaseOverlayWindow") -> None:
        super().__init__(overlay)
        self._corner = corner
        self._overlay = overlay
        self._drag_start_global: Optional[QPoint] = None
        self._drag_start_geo: Optional[QRect] = None

        self.setFixedSize(_GRIP, _GRIP)
        self.setCursor(self._CURSORS[corner])
        # Transparent so it doesn't obscure the shadow/content
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)

    @property
    def corner(self) -> _Corner:
        return self._corner

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_global = event.globalPosition().toPoint()
            geo = self._overlay.geometry()
            self._drag_start_geo = QRect(geo)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_start_global is None or self._drag_start_geo is None:
            return
        if not (event.buttons() & Qt.MouseButton.LeftButton):
            return

        delta = event.globalPosition().toPoint() - self._drag_start_global
        geo = QRect(self._drag_start_geo)
        dx, dy = delta.x(), delta.y()

        if self._corner == _Corner.TOP_LEFT:
            geo.setLeft(min(geo.left() + dx, geo.right() - _MIN_W))
            geo.setTop(min(geo.top() + dy, geo.bottom() - _MIN_H))
        elif self._corner == _Corner.TOP_RIGHT:
            geo.setRight(max(geo.right() + dx, geo.left() + _MIN_W))
            geo.setTop(min(geo.top() + dy, geo.bottom() - _MIN_H))
        elif self._corner == _Corner.BOTTOM_LEFT:
            geo.setLeft(min(geo.left() + dx, geo.right() - _MIN_W))
            geo.setBottom(max(geo.bottom() + dy, geo.top() + _MIN_H))
        elif self._corner == _Corner.BOTTOM_RIGHT:
            geo.setRight(max(geo.right() + dx, geo.left() + _MIN_W))
            geo.setBottom(max(geo.bottom() + dy, geo.top() + _MIN_H))

        self._overlay.setGeometry(geo)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_start_global = None
        self._drag_start_geo = None
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:  # noqa: ANN001
        """Draw a subtle accent triangle in the corner as a visual hint."""
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(_qc(ColorRole.ACCENT_PRIMARY, 60))

        size = _GRIP - 2
        c = self._corner
        from PySide6.QtGui import QPolygon  # noqa: PLC0415
        from PySide6.QtCore import QPoint as _QP  # noqa: PLC0415
        if c == _Corner.BOTTOM_RIGHT:
            pts = [_QP(size, 0), _QP(size, size), _QP(0, size)]
        elif c == _Corner.BOTTOM_LEFT:
            pts = [_QP(0, 0), _QP(size, size), _QP(0, size)]
        elif c == _Corner.TOP_RIGHT:
            pts = [_QP(0, 0), _QP(size, 0), _QP(size, size)]
        else:  # TOP_LEFT
            pts = [_QP(0, 0), _QP(size, 0), _QP(0, size)]

        p.drawPolygon(QPolygon(pts))
        p.end()

