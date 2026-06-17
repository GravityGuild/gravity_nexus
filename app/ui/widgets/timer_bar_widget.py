"""TimerBarWidget — single countdown timer row with drag-out support."""
from __future__ import annotations

import json
from typing import Optional

from PySide6.QtCore import QMimeData, QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QDrag, QLinearGradient, QMouseEvent, QPainter
from PySide6.QtWidgets import (
    QHBoxLayout,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from models.timer_model import TimerData, TimerState
from theme.theme_spec import ColorRole, FontSize
from theme.theme_manager import ThemeManager
from ui.widgets.themed_label import ThemedLabel

TIMER_MIME_TYPE = "application/x-gravity-nexus-timer"
_DRAG_THRESHOLD = 10

# Text colors as QColor constants (bypasses QSS so they work in translucent windows).
# Light text + dark outline so they're readable on both the dark bar trough and the
# accent-coloured fill — mirrors TEXT_PRIMARY / BG_BASE / ERROR defaults.
_COLOR_TEXT = QColor(242, 246, 252, 255)   # near-white  (TEXT_PRIMARY default)
_COLOR_MUTED = QColor(162, 178, 210, 190)  # soft blue-grey (TEXT_MUTED default)
_COLOR_ERROR = QColor(255, 107, 107, 255)  # error red (ERROR default)
_COLOR_OUTLINE = QColor(3, 6, 15, 200)     # near-black (BG_BASE default)


class _DragHandle(QWidget):
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedWidth(14)
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

    def paintEvent(self, _event) -> None:  # noqa: ANN001
        accent = QColor(ThemeManager.instance().get_color(ColorRole.ACCENT_PRIMARY))
        accent.setAlpha(120)
        p = QPainter(self)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(accent)
        mid = self.height() // 2
        for dy in (-5, 0, 5):
            p.drawEllipse(3, mid + dy - 2, 3, 3)
        p.end()


class _TimerProgressBar(QWidget):
    """Progress bar drawn via paintEvent with optional outlined text overlays."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._value = 1000
        self._maximum = 1000
        self._danger = False
        self._name_text = ""
        self._time_text = ""
        self._show_name = False
        self._show_time = False
        self._name_color = _COLOR_TEXT
        self._time_color = _COLOR_TEXT
        self._custom_bar_color: Optional[QColor] = None
        self._custom_bg_color: Optional[QColor] = None
        self._font_pt: int = 9

    def setMaximum(self, v: int) -> None:
        self._maximum = v

    def setValue(self, v: int) -> None:
        if self._value != v:
            self._value = v
            self.update()

    def set_bar_color(self, color: str) -> None:
        danger = color == "danger"
        if danger != self._danger:
            self._danger = danger
            self.update()

    def set_name_text(self, text: str) -> None:
        if self._name_text != text:
            self._name_text = text
            if self._show_name:
                self.update()

    def set_time_text(self, text: str) -> None:
        if self._time_text != text:
            self._time_text = text
            if self._show_time:
                self.update()

    def set_show_overlays(self, show_name: bool, show_time: bool) -> None:
        if self._show_name != show_name or self._show_time != show_time:
            self._show_name = show_name
            self._show_time = show_time
            self.update()

    def set_name_color(self, color: QColor) -> None:
        if self._name_color != color:
            self._name_color = color
            if self._show_name:
                self.update()

    def set_time_color(self, color: QColor) -> None:
        if self._time_color != color:
            self._time_color = color
            if self._show_time:
                self.update()

    def set_custom_colors(self, bar_hex: str, bg_hex: str) -> None:
        self._custom_bar_color = QColor(bar_hex) if bar_hex else None
        self._custom_bg_color = QColor(bg_hex) if bg_hex else None
        self.update()

    def set_font_pt(self, pt: int) -> None:
        if self._font_pt != pt:
            self._font_pt = pt
            self.update()

    def paintEvent(self, _event) -> None:  # noqa: ANN001
        w, h = self.width(), self.height()
        if w <= 0 or h <= 0 or self._maximum <= 0:
            return

        r = 0
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        tm = ThemeManager.instance()
        bg = self._custom_bg_color or QColor(tm.get_color(ColorRole.BG_2))
        border = QColor(tm.get_color(ColorRole.ACCENT_PRIMARY))
        border.setAlpha(80)
        p.setPen(border)
        p.setBrush(bg)
        p.drawRoundedRect(0, 0, w, h, r, r)

        # Fill
        fill_w = max(0, int(w * self._value / self._maximum))
        if fill_w > 0:
            if self._danger:
                c1, c2 = QColor(255, 107, 107, 160), QColor(255, 107, 107, 220)
            elif self._custom_bar_color:
                bc = self._custom_bar_color
                c1 = QColor(bc.red(), bc.green(), bc.blue(), 180)
                c2 = QColor(bc.red(), bc.green(), bc.blue(), 240)
            else:
                accent = QColor(ThemeManager.instance().get_color(ColorRole.ACCENT_PRIMARY))
                c1 = QColor(accent.red(), accent.green(), accent.blue(), 180)
                c2 = QColor(accent.red(), accent.green(), accent.blue(), 240)
            grad = QLinearGradient(0.0, 0.0, float(fill_w), 0.0)
            grad.setColorAt(0.0, c1)
            grad.setColorAt(1.0, c2)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(grad)
            p.drawRoundedRect(0, 0, fill_w, h, r, r)

        # Overlay text (drawn after fill so it appears on top)
        f = p.font()
        f.setPointSize(self._font_pt)
        f.setBold(True)
        p.setFont(f)
        rect = QRect(6, 0, w - 12, h)
        if self._show_name and self._name_text:
            self._draw_outlined(p, self._name_text,
                                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                                rect, self._name_color
                                )
        if self._show_time and self._time_text:
            self._draw_outlined(p, self._time_text,
                                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                                rect, self._time_color
                                )

        p.end()

    @staticmethod
    def _draw_outlined(p: QPainter, text: str, flags: Qt.AlignmentFlag,
                       rect: QRect, color: QColor) -> None:
        p.setPen(_COLOR_OUTLINE)
        for dx, dy in ((-1, -1), (0, -1), (1, -1), (-1, 0),
                       (1, 0), (-1, 1), (0, 1), (1, 1)):
            p.drawText(rect.adjusted(dx, dy, dx, dy), int(flags), text)
        p.setPen(color)
        p.drawText(rect, int(flags), text)


class _BarPanel(QWidget):
    """Thin wrapper around _TimerProgressBar that also holds name/time overlay state."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self._progress = _TimerProgressBar()
        self._progress.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        layout.addWidget(self._progress, 1)

    def set_maximum(self, v: int) -> None:
        self._progress.setMaximum(v)

    def set_value(self, v: int) -> None:
        self._progress.setValue(v)

    def set_bar_color(self, color: str) -> None:
        self._progress.set_bar_color(color)

    def set_name_text(self, text: str) -> None:
        self._progress.set_name_text(text)

    def set_time_text(self, text: str) -> None:
        self._progress.set_time_text(text)

    def set_show_overlays(self, show_name: bool, show_time: bool) -> None:
        self._progress.set_show_overlays(show_name, show_time)

    def set_name_color(self, color: QColor) -> None:
        self._progress.set_name_color(color)

    def set_time_color(self, color: QColor) -> None:
        self._progress.set_time_color(color)

    def set_custom_colors(self, bar_hex: str, bg_hex: str) -> None:
        self._progress.set_custom_colors(bar_hex, bg_hex)

    def set_font_pt(self, pt: int) -> None:
        self._progress.set_font_pt(pt)


class TimerBarWidget(QWidget):
    """Single countdown timer bar.

    Drag the handle (or anywhere on the bar) to move this timer to another
    ``TimerWindowOverlay`` or to create a new one.

    Signals
    -------
    dropped_outside(TimerData, QPoint):
        Emitted when a QDrag for this bar ends without landing on a valid
        drop target. QPoint is the global cursor position at drop time.
    """

    dropped_outside = Signal(object, object)

    _TICK_MS = 250

    def __init__(
        self,
        data: TimerData,
        source_window_id: int,
        bar_height: int = 48,
        label_pos: str = "above",
        time_pos: str = "outside",
        font_pt: int = 9,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._data = data
        self._source_window_id = source_window_id
        self._press_pos: Optional[QPoint] = None
        self._label_pos = label_pos
        self._time_pos = time_pos

        self._build_ui()
        self._bar_panel.setFixedHeight(bar_height)
        self._bar_panel.set_custom_colors(data.bar_color, data.bg_color)
        self._bar_panel.set_font_pt(font_pt)
        self._reconfigure_layout()

        self._tick_timer = QTimer(self)
        self._tick_timer.timeout.connect(self._tick)
        self._tick_timer.start(self._TICK_MS)
        self._update_display()

    @property
    def timer_data(self) -> TimerData:
        return self._data

    def update_source_window_id(self, window_id: int) -> None:
        self._source_window_id = window_id

    def apply_settings(self, bar_height: int, label_pos: str, time_pos: str, font_pt: int = 9) -> None:
        self._label_pos = label_pos
        self._time_pos = time_pos
        self._bar_panel.setFixedHeight(bar_height)
        self._bar_panel.set_font_pt(font_pt)
        self._reconfigure_layout()
        self.updateGeometry()

    def set_custom_colors(self, bar_hex: str, bg_hex: str) -> None:
        self._bar_panel.set_custom_colors(bar_hex, bg_hex)

    @property
    def is_expired(self) -> bool:
        return self._data.state == TimerState.EXPIRED

    def reset(self) -> None:
        """Reset elapsed time and visual state to restart the countdown."""
        self._data.elapsed_secs = 0.0
        self._data.state = TimerState.RUNNING
        self._bar_panel.set_bar_color("")
        self._name_lbl.set_color_role(ColorRole.TEXT_PRIMARY)
        self._time_lbl.set_color_role(ColorRole.TEXT_PRIMARY)
        self._bar_panel.set_name_color(_COLOR_TEXT)
        self._bar_panel.set_time_color(_COLOR_TEXT)
        self._update_display()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        outer = QHBoxLayout(self)
        outer.setContentsMargins(2, 0, 8, 0)
        # outer.setSpacing(6)
        outer.setSpacing(0)

        self._handle = _DragHandle()
        outer.addWidget(self._handle)

        mid = QWidget()
        mid_layout = QVBoxLayout(mid)
        mid_layout.setContentsMargins(0, 0, 0, 0)
        mid_layout.setSpacing(2)

        self._name_lbl = ThemedLabel(
            self._data.name,
            font_size=FontSize.MEDIUM,
            color_role=ColorRole.TEXT_PRIMARY,
        )
        _sp = self._name_lbl.sizePolicy()
        _sp.setRetainSizeWhenHidden(False)
        self._name_lbl.setSizePolicy(_sp)
        mid_layout.addWidget(self._name_lbl)

        # Bar and time label share a row so _time_lbl stays aligned with the bar
        bar_row = QWidget()
        bar_row_layout = QHBoxLayout(bar_row)
        bar_row_layout.setContentsMargins(0, 0, 0, 0)
        # bar_row_layout.setSpacing(6)
        bar_row_layout.setSpacing(0)

        self._bar_panel = _BarPanel()
        self._bar_panel.set_name_text(self._data.name)
        bar_row_layout.addWidget(self._bar_panel, 1)
        self._bar_panel.set_maximum(1000)
        self._bar_panel.set_value(1000)

        self._time_lbl = ThemedLabel(
            "",
            font_size=FontSize.MEDIUM,
            color_role=ColorRole.TEXT_PRIMARY,
        )
        self._time_lbl.setFixedWidth(36)
        _tsp = self._time_lbl.sizePolicy()
        _tsp.setRetainSizeWhenHidden(False)
        self._time_lbl.setSizePolicy(_tsp)
        self._time_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        bar_row_layout.addWidget(self._time_lbl)

        mid_layout.addWidget(bar_row)
        outer.addWidget(mid, 1)

    def _reconfigure_layout(self) -> None:
        label_above = self._label_pos == "above"
        time_outside = self._time_pos == "outside"

        self._name_lbl.setVisible(label_above)
        self._time_lbl.setVisible(time_outside)

        self._bar_panel.set_show_overlays(
            show_name=not label_above,
            show_time=not time_outside,
        )

    # ── Timer tick ────────────────────────────────────────────────────────────

    def _tick(self) -> None:
        if self._data.state == TimerState.EXPIRED:
            return
        self._data.elapsed_secs += self._TICK_MS / 1000.0
        if self._data.elapsed_secs >= self._data.duration_secs:
            self._data.elapsed_secs = float(self._data.duration_secs)
            self._data.state = TimerState.EXPIRED
        self._update_display()

    def _update_display(self) -> None:
        expired = self._data.state == TimerState.EXPIRED
        remaining = self._data.remaining_secs
        mins = int(remaining) // 60
        secs = int(remaining) % 60
        time_str = f"{mins}:{secs:02d}"

        self._time_lbl.setText(time_str)
        self._bar_panel.set_time_text(time_str)
        self._bar_panel.set_value(int((1.0 - self._data.progress) * 1000))

        if expired:
            self._bar_panel.set_bar_color("danger")
            self._time_lbl.set_color_role(ColorRole.ERROR)
            self._name_lbl.set_color_role(ColorRole.TEXT_MUTED)
            self._bar_panel.set_name_color(_COLOR_MUTED)
            self._bar_panel.set_time_color(_COLOR_ERROR)

    # ── Drag initiation ───────────────────────────────────────────────────────

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if (
            self._press_pos is not None
            and event.buttons() & Qt.MouseButton.LeftButton
        ):
            delta = (event.position().toPoint() - self._press_pos).manhattanLength()
            if delta >= _DRAG_THRESHOLD:
                self._start_drag()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._press_pos = None
        super().mouseReleaseEvent(event)

    def _start_drag(self) -> None:
        self._press_pos = None  # prevent re-trigger after exec() returns
        self._tick_timer.stop()

        drag = QDrag(self)
        mime = QMimeData()
        mime.setData(
            TIMER_MIME_TYPE,
            json.dumps({
                "timer_id": self._data.id,
                "source_window_id": self._source_window_id,
                "timer_data": self._data.to_dict(),
            }
            ).encode("utf-8"),
        )
        drag.setMimeData(mime)
        drag.setPixmap(self.grab())

        result = drag.exec(Qt.DropAction.MoveAction)

        self._tick_timer.start(self._TICK_MS)

        if result == Qt.DropAction.IgnoreAction:
            from PySide6.QtGui import QCursor
            self.dropped_outside.emit(self._data, QCursor.pos())


class TimerPreviewBar(QWidget):
    """Lightweight static bar for settings page color previews.

    Renders at a fixed 65% fill with no tick timer — safe to create many instances.
    """

    def __init__(
        self,
        bar_color: str = "",
        bg_color: str = "",
        name: str = "",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._bar = _TimerProgressBar()
        self._bar.setMaximum(1000)
        self._bar.setValue(650)
        if name:
            self._bar.set_show_overlays(show_name=True, show_time=False)
            self._bar.set_name_text(name)
        layout.addWidget(self._bar)
        self._bar.set_custom_colors(bar_color, bg_color)

    def set_custom_colors(self, bar_hex: str, bg_hex: str) -> None:
        self._bar.set_custom_colors(bar_hex, bg_hex)
