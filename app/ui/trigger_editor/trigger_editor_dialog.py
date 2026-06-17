"""TriggerEditorDialog — frameless modal for creating and editing triggers."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QAbstractSpinBox,
    QApplication,
    QSlider,
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from models.trigger_model import Trigger
from theme.theme_spec import ColorRole
from theme.theme_manager import ThemeManager
from ui.widgets import ThemedButton


class _WheelBlocker(QObject):
    """App-level event filter that swallows wheel events on scroll-sensitive
    widgets that are descendants of a given dialog."""

    def __init__(self, dialog: QDialog) -> None:
        super().__init__(dialog)
        self._dialog = dialog

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: ANN001
        if event.type() == QEvent.Type.Wheel and isinstance(
            obj, (QAbstractSpinBox, QComboBox, QSlider)
        ):
            w = obj.parent()
            while w is not None:
                if w is self._dialog:
                    # Forward to the nearest scroll-area ancestor so the panel
                    # still scrolls, then consume so the widget value doesn't change.
                    ancestor = obj.parent()
                    while ancestor is not None:
                        if isinstance(ancestor, QAbstractScrollArea):
                            QApplication.sendEvent(ancestor.viewport(), event)
                            break
                        ancestor = ancestor.parent()
                    return True
                w = w.parent()
        return False


class TriggerEditorDialog(QDialog):
    """Frameless modal dialog for building or editing a trigger.

    Emits ``trigger_saved`` with the resulting :class:`Trigger` when the user
    clicks *Save trigger*.  The dialog does not persist data itself.
    """

    trigger_saved = Signal(Trigger)

    def __init__(
        self,
        trigger: Optional[Trigger] = None,
        other_trigger_names: Optional[list[str]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._trigger = trigger
        self._other_triggers = other_trigger_names or []

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.setObjectName("TriggerEditorDialog")
        self.setFixedWidth(900)
        self.setMinimumHeight(700)
        self.resize(900, 750)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        self._build_ui()
        if trigger:
            self._load_trigger(trigger)

        app = QApplication.instance()
        if app:
            self._wheel_blocker = _WheelBlocker(self)
            app.installEventFilter(self._wheel_blocker)
            self.finished.connect(lambda _: app.removeEventFilter(self._wheel_blocker))

    # ── Paint ──────────────────────────────────────────────────────────────────

    def paintEvent(self, _event) -> None:  # noqa: ANN001
        tm = ThemeManager.instance()
        ac = QColor(tm.get_color(ColorRole.ACCENT_PRIMARY))
        bg = QColor(tm.get_color(ColorRole.BG_2))
        bg.setAlpha(252)
        w, h = self.width(), self.height()

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background fill (painted first; child widgets sit on top with a 2 px margin)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(bg)
        p.drawRoundedRect(0, 0, w, h, 12, 12)

        # Border — visible in the 2 px gap left by the root layout margin
        p.setBrush(Qt.BrushStyle.NoBrush)
        ac.setAlpha(230)
        p.setPen(QPen(ac, 1))
        p.drawRoundedRect(1, 1, w - 2, h - 2, 12, 12)

        p.end()

    # ── Position ───────────────────────────────────────────────────────────────

    def showEvent(self, _event) -> None:  # noqa: ANN001
        super().showEvent(_event)
        parent = self.parent()
        if isinstance(parent, QWidget):
            self.move(parent.window().frameGeometry().center() - self.rect().center())

    # ── UI construction ────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 2, 2, 2)  # leave room for the painted border
        root.setSpacing(0)

        root.addWidget(self._build_header())
        root.addWidget(self._build_body(), 1)
        root.addWidget(self._build_footer())

    def _build_header(self) -> QWidget:
        header = QWidget()
        header.setObjectName("TriggerEditorHeader")
        header.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        header.setFixedHeight(44)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(14, 0, 10, 0)
        hl.setSpacing(8)

        self._name_edit = QLineEdit()
        self._name_edit.setObjectName("TriggerNameInput")
        self._name_edit.setPlaceholderText("Trigger name")
        hl.addWidget(self._name_edit, 1)

        self._category_badge = QLabel()
        self._category_badge.setObjectName("CategoryBadge")
        self._category_badge.setVisible(False)
        hl.addWidget(self._category_badge)

        self._enabled_check = QCheckBox("Enabled")
        self._enabled_check.setChecked(True)
        hl.addWidget(self._enabled_check)

        return header

    def _build_body(self) -> QWidget:
        from ui.trigger_editor.condition_panel import ConditionPanel
        from ui.trigger_editor.actions_panel import ActionsPanel

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # Left — condition panel in a scroll area
        self._condition_panel = ConditionPanel(other_trigger_names=self._other_triggers)
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        left_scroll.setWidget(self._condition_panel)

        # Right — actions panel in a scroll area
        self._actions_panel = ActionsPanel(other_trigger_names=self._other_triggers)
        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        right_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        right_scroll.setWidget(self._actions_panel)

        splitter.addWidget(left_scroll)
        splitter.addWidget(right_scroll)
        splitter.setSizes([340, 340])

        body = QWidget()
        body.setObjectName("TriggerEditorBody")
        body.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        bl = QVBoxLayout(body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(0)
        bl.addWidget(splitter)
        return body

    def _build_footer(self) -> QWidget:
        footer = QWidget()
        footer.setObjectName("TriggerEditorFooter")
        footer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        footer.setFixedHeight(64)
        hl = QHBoxLayout(footer)
        hl.setContentsMargins(14, 10, 14, 10)
        hl.setSpacing(8)

        hl.addWidget(QLabel("Cooldown:"))

        self._cooldown_combo = QComboBox()
        self._cooldown_combo.setFixedWidth(90)
        for label, secs in [("None", 0), ("5s", 5), ("10s", 10), ("30s", 30), ("60s", 60)]:
            self._cooldown_combo.addItem(label, secs)
        hl.addWidget(self._cooldown_combo)

        hl.addStretch()

        cancel_btn = ThemedButton("Cancel", ThemedButton.VARIANT_SECONDARY)
        cancel_btn.setMinimumWidth(110)
        cancel_btn.clicked.connect(self.reject)
        hl.addWidget(cancel_btn)

        save_btn = ThemedButton("Save", ThemedButton.VARIANT_PRIMARY)
        save_btn.setMinimumWidth(110)
        save_btn.clicked.connect(self._on_save)
        hl.addWidget(save_btn)

        return footer

    # ── Load / save ────────────────────────────────────────────────────────────

    def _load_trigger(self, trigger: Trigger) -> None:
        self._name_edit.setText(trigger.name)
        self._enabled_check.setChecked(trigger.enabled)

        if trigger.category:
            self._category_badge.setText(trigger.category)
            self._category_badge.setVisible(True)

        idx = self._cooldown_combo.findData(trigger.cooldown_seconds)
        if idx >= 0:
            self._cooldown_combo.setCurrentIndex(idx)

        self._condition_panel.load_trigger(trigger)
        self._actions_panel.load_actions(trigger.actions)

    def _on_save(self) -> None:
        name = self._name_edit.text().strip()
        if not name:
            self._name_edit.setFocus()
            return

        t = self._trigger or Trigger()
        t.name = name
        t.enabled = self._enabled_check.isChecked()
        t.cooldown_seconds = self._cooldown_combo.currentData() or 0
        t.condition_mode = self._condition_panel.current_mode()
        t.primary_event = self._condition_panel.to_primary_event()
        t.condition_rows = self._condition_panel.to_condition_rows()
        t.expression = self._condition_panel.to_expression()
        t.actions = self._actions_panel.to_actions()

        self.trigger_saved.emit(t)
        self.accept()
