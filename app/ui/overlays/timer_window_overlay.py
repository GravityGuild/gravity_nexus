"""TimerWindowOverlay — floating window containing draggable countdown timer bars."""
from __future__ import annotations

import json
import logging
from typing import Optional, TYPE_CHECKING

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QVBoxLayout, QWidget

from models.timer_model import TimerData
from models.settings_model import TimerSettings
from theme.theme_spec import ColorRole
from theme.theme_manager import ThemeManager
from ui.overlays.base_overlay_window import BaseOverlayWindow
from ui.widgets.themed_button import ThemedButton
from ui.widgets.timer_bar_widget import TimerBarWidget, TIMER_MIME_TYPE

if TYPE_CHECKING:
    from ui.coordinators.timer_coordinator import TimerCoordinator

log = logging.getLogger(__name__)

# Module-level registry so dropEvent can look up the source window by id().
_WINDOW_REGISTRY: dict[int, "TimerWindowOverlay"] = {}


class _InsertIndicator(QWidget):
    """Transparent overlay that draws the drop-insertion line above all bar children."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._y: int = -1
        self.hide()

    def set_y(self, y: int) -> None:
        self._y = y
        if y >= 0:
            self.show()
            self.update()
        else:
            self.hide()

    def paintEvent(self, _event) -> None:  # noqa: ANN001
        p = QPainter(self)
        c = QColor(ThemeManager.instance().get_color(ColorRole.ACCENT_SECONDARY))
        c.setAlpha(220)
        p.setPen(QPen(c, 2))
        p.drawLine(0, self._y, self.width(), self._y)
        p.end()


class _TimerListPane(QWidget):
    """Inner widget that owns the timer bar layout and handles all drop events."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._indicator: _InsertIndicator = None  # type: ignore[assignment]  # guard childEvent during init
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 4, 0, 6)
        self._layout.setSpacing(2)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        self.setAcceptDrops(True)
        self._insert_index: int = -1
        self._indicator = _InsertIndicator(self)
        self._indicator.resize(self.size())

    # ── Drop target ───────────────────────────────────────────────────────────

    def dragEnterEvent(self, event) -> None:  # noqa: ANN001
        if event.mimeData().hasFormat(TIMER_MIME_TYPE):
            event.acceptProposedAction()

    def dragMoveEvent(self, event) -> None:  # noqa: ANN001
        if event.mimeData().hasFormat(TIMER_MIME_TYPE):
            self._insert_index = self._index_at(event.position().toPoint())
            event.acceptProposedAction()
            self._indicator.set_y(self._indicator_y())

    def dragLeaveEvent(self, _event) -> None:  # noqa: ANN001
        self._insert_index = -1
        self._indicator.set_y(-1)

    def dropEvent(self, event) -> None:  # noqa: ANN001
        if event.mimeData().hasFormat(TIMER_MIME_TYPE):
            insert_idx = self._index_at(event.position().toPoint())
            self._insert_index = -1
            self._indicator.set_y(-1)
            window = self._owner()
            if window is not None:
                window._handle_drop(event.mimeData(), insert_idx)

            event.acceptProposedAction()

    def _owner(self) -> Optional["TimerWindowOverlay"]:
        p = self.parent()
        while p is not None:
            if isinstance(p, TimerWindowOverlay):
                return p
            p = p.parent()
        return None

    # ── Layout helpers ────────────────────────────────────────────────────────

    def bar_widgets(self) -> list[TimerBarWidget]:
        result = []
        for i in range(self._layout.count()):
            item = self._layout.itemAt(i)
            if item:
                w = item.widget()
                if isinstance(w, TimerBarWidget):
                    result.append(w)
        return result

    def _index_at(self, pos: QPoint) -> int:
        bars = self.bar_widgets()
        if not bars:
            return 0
        for i, bar in enumerate(bars):
            if pos.y() < bar.y() + bar.height() // 2:
                return i
        return len(bars)

    # ── Insertion indicator ───────────────────────────────────────────────────

    def resizeEvent(self, event) -> None:  # noqa: ANN001
        super().resizeEvent(event)
        if self._indicator is not None:
            self._indicator.resize(self.size())
            self._indicator.raise_()

    def childEvent(self, event) -> None:  # noqa: ANN001
        super().childEvent(event)
        if self._indicator is not None:
            self._indicator.raise_()

    def _indicator_y(self) -> int:
        bars = self.bar_widgets()
        spacing = self._layout.spacing()
        if not bars:
            return 1
        if self._insert_index >= len(bars):
            last = bars[-1]
            return last.y() + last.height() + spacing // 2
        return max(1, bars[self._insert_index].y() - spacing // 2)


class TimerWindowOverlay(BaseOverlayWindow):
    """Floating window holding a vertical stack of countdown timer bars.

    Timers can be dragged out to form new windows or dropped in from other
    ``TimerWindowOverlay`` instances. Drag to reorder within the same window.
    Closes automatically when it becomes empty.
    """

    def __init__(
        self,
        coordinator: "TimerCoordinator",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__("Timers", parent)
        self._coordinator = coordinator
        _WINDOW_REGISTRY[id(self)] = self

        # Default settings — overridden by apply_settings() immediately after construction.
        self._bar_height = 20
        self._label_pos = "inside"
        self._time_pos = "inside"
        self._font_pt = 9

        self.content_layout.setContentsMargins(0, 0, 0, 0)  # 4, 4, 4, 4
        self.content_layout.setSpacing(0)

        self._pane = _TimerListPane()
        self.content_layout.addWidget(self._pane)
        self.content_layout.addStretch()

        add_btn = ThemedButton("+", ThemedButton.VARIANT_GHOST)
        add_btn.clicked.connect(lambda: coordinator.add_demo_timer(self))
        self.add_handle_action(add_btn)

        self.setMinimumWidth(240)
        self.resize(280, 50)

    @property
    def timer_count(self) -> int:
        return len(self._pane.bar_widgets())

    def _grow_if_needed(self) -> None:
        """Expand the window to fit content if needed — never shrinks."""
        self._pane._layout.invalidate()
        self._pane._layout.activate()
        needed_h = self.sizeHint().height()
        if needed_h > self.height():
            self.resize(self.width(), needed_h)

    def apply_settings(self, ts: TimerSettings) -> None:
        """Apply timer display settings to this window and all existing bars."""
        self._bar_height = ts.bar_height
        self._label_pos = ts.label_position
        self._time_pos = ts.time_position
        self._font_pt = ts.bar_font_size
        self._pane._layout.setSpacing(ts.bar_spacing)
        for bar in self._pane.bar_widgets():
            bar.apply_settings(ts.bar_height, ts.label_position, ts.time_position, ts.bar_font_size)
        self._grow_if_needed()

    def add_timer(self, data: TimerData, index: int = -1) -> None:
        bar = TimerBarWidget(
            data, id(self),
            bar_height=self._bar_height,
            label_pos=self._label_pos,
            time_pos=self._time_pos,
            font_pt=self._font_pt,
        )
        bar.dropped_outside.connect(
            lambda d, p, src=self: src._coordinator._on_dropped_outside(src, d, p)
        )

        bars = self._pane.bar_widgets()
        if index < 0 or index >= len(bars):
            self._pane._layout.addWidget(bar)
        else:
            self._pane._layout.insertWidget(index, bar)

        QTimer.singleShot(0, self._grow_if_needed)

    def remove_timer(self, timer_id: str) -> None:
        for bar in self._pane.bar_widgets():
            if bar.timer_data.id == timer_id:
                bar.hide()
                self._pane._layout.removeWidget(bar)
                bar.deleteLater()
                break
        QTimer.singleShot(0, self._close_if_empty)

    def _close_if_empty(self) -> None:
        if self.timer_count == 0:
            self.close()

    def _handle_drop(self, mime_data, insert_index: int) -> None:
        raw = bytes(mime_data.data(TIMER_MIME_TYPE))
        payload = json.loads(raw.decode("utf-8"))
        timer_id = payload["timer_id"]
        source_window_id = payload["source_window_id"]
        data = TimerData.from_dict(payload["timer_data"])

        source = _WINDOW_REGISTRY.get(source_window_id)
        if source is self:
            bars = self._pane.bar_widgets()
            old_idx = next(
                (i for i, b in enumerate(bars) if b.timer_data.id == timer_id), -1
            )
            self.remove_timer(timer_id)
            if old_idx >= 0 and insert_index > old_idx:
                insert_index -= 1
        elif source is not None:
            source.remove_timer(timer_id)

        self.add_timer(data, insert_index)

    def closeEvent(self, event) -> None:  # noqa: ANN001
        _WINDOW_REGISTRY.pop(id(self), None)
        self._coordinator._on_window_closed(self)
        super().closeEvent(event)
