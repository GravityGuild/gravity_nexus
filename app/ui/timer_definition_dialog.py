"""TimerDefinitionDialog — frameless modal for adding or editing a TimerDefinition."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QColor, QMouseEvent, QPainter
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from models.timer_model import TimerDefinition
from theme.theme_spec import ColorRole, FontSize
from theme.theme_manager import ThemeManager
from ui.widgets import ThemedButton, ThemedComboBox, ThemedLabel, ThemedLineEdit, ToggleSwitch


# TODO: Not sure this is needed
class TimerDefinitionDialog(QDialog):
    """Frameless modal for adding or editing a single TimerDefinition.

    Pass *definition* to open in edit mode (fields pre-populated).
    On accept, *accepted_definition* holds the result; it is None on cancel.
    """

    def __init__(
        self,
        preset_names: list[str],
        definition: Optional[TimerDefinition] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._preset_names = preset_names
        self._definition = definition
        self._drag_pos: Optional[QPoint] = None
        self.accepted_definition: Optional[TimerDefinition] = None

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.setMinimumWidth(360)

        self._build_ui()
        self._load_values()

    # ── Paint ──────────────────────────────────────────────────────────────────

    def paintEvent(self, _event) -> None:  # noqa: ANN001
        tm = ThemeManager.instance()
        border = QColor(tm.get_color(ColorRole.ACCENT_PRIMARY))
        border.setAlpha(70)
        bg = QColor(tm.get_color(ColorRole.BG_2))
        bg.setAlpha(252)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(border)
        p.setBrush(bg)
        p.drawRoundedRect(1, 1, self.width() - 2, self.height() - 2, 12, 12)
        p.end()

    # ── Drag ───────────────────────────────────────────────────────────────────

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos is not None:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    # ── UI construction ────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(20)

        title_text = "Edit Timer" if self._definition else "Add Timer"
        title = ThemedLabel(title_text, font_size=FontSize.LARGE, color_role=ColorRole.ACCENT_PRIMARY)
        root.addWidget(title)

        form = QVBoxLayout()
        form.setSpacing(12)

        # ── Trigger section ────────────────────────────────────────────────────
        trigger_hdr = ThemedLabel("Trigger", font_size=FontSize.SMALL, color_role=ColorRole.TEXT_SECONDARY)
        form.addWidget(trigger_hdr)

        tname_row = QHBoxLayout()
        tname_lbl = QLabel("Trigger Name")
        tname_lbl.setFixedWidth(100)
        self._trigger_name_input = ThemedLineEdit("Trigger name")
        tname_row.addWidget(tname_lbl)
        tname_row.addWidget(self._trigger_name_input)
        form.addLayout(tname_row)

        search_row = QHBoxLayout()
        search_lbl = QLabel("Search Text")
        search_lbl.setFixedWidth(100)
        self._search_text_input = ThemedLineEdit("Text to match in log")
        search_row.addWidget(search_lbl)
        search_row.addWidget(self._search_text_input)
        form.addLayout(search_row)

        regex_row = QHBoxLayout()
        regex_lbl = QLabel("Use Regex")
        regex_lbl.setFixedWidth(100)
        self._use_regex_toggle = ToggleSwitch(checked=False)
        regex_row.addWidget(regex_lbl)
        regex_row.addWidget(self._use_regex_toggle)
        regex_row.addStretch()
        form.addLayout(regex_row)

        # ── Timer section ──────────────────────────────────────────────────────
        timer_hdr = ThemedLabel("Timer", font_size=FontSize.SMALL, color_role=ColorRole.TEXT_SECONDARY)
        form.addWidget(timer_hdr)

        name_row = QHBoxLayout()
        name_lbl = QLabel("Name")
        name_lbl.setFixedWidth(100)
        self._name_input = ThemedLineEdit("Timer name")
        name_row.addWidget(name_lbl)
        name_row.addWidget(self._name_input)
        form.addLayout(name_row)

        dur_row = QHBoxLayout()
        dur_lbl = QLabel("Duration")
        dur_lbl.setFixedWidth(100)
        self._min_spin = QSpinBox()
        self._min_spin.setRange(0, 99)
        self._min_spin.setSuffix(" min")
        self._min_spin.setFixedWidth(80)
        self._sec_spin = QSpinBox()
        self._sec_spin.setRange(0, 59)
        self._sec_spin.setSuffix(" sec")
        self._sec_spin.setFixedWidth(80)
        dur_row.addWidget(dur_lbl)
        dur_row.addWidget(self._min_spin)
        dur_row.addSpacing(6)
        dur_row.addWidget(self._sec_spin)
        dur_row.addStretch()
        form.addLayout(dur_row)

        enabled_row = QHBoxLayout()
        enabled_lbl = QLabel("Enabled")
        enabled_lbl.setFixedWidth(100)
        self._enabled_toggle = ToggleSwitch(checked=True)
        enabled_row.addWidget(enabled_lbl)
        enabled_row.addWidget(self._enabled_toggle)
        enabled_row.addStretch()
        form.addLayout(enabled_row)

        preset_row = QHBoxLayout()
        preset_lbl = QLabel("Preset")
        preset_lbl.setFixedWidth(100)
        self._preset_combo = ThemedComboBox()
        for name in self._preset_names:
            self._preset_combo.addItem(name, name)
        preset_row.addWidget(preset_lbl)
        preset_row.addWidget(self._preset_combo)
        preset_row.addStretch()
        form.addLayout(preset_row)

        root.addLayout(form)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = ThemedButton("Cancel", ThemedButton.VARIANT_GHOST)
        cancel_btn.clicked.connect(self.reject)
        save_btn = ThemedButton("Save", ThemedButton.VARIANT_PRIMARY)
        save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(cancel_btn)
        btn_row.addSpacing(8)
        btn_row.addWidget(save_btn)
        root.addLayout(btn_row)

    def _load_values(self) -> None:
        if self._definition is None:
            return
        d = self._definition
        self._trigger_name_input.setText(d.trigger_name)
        self._search_text_input.setText(d.search_text)
        self._use_regex_toggle.set_checked(d.use_regex, animated=False)
        self._name_input.setText(d.name)
        self._min_spin.setValue(d.duration_secs // 60)
        self._sec_spin.setValue(d.duration_secs % 60)
        self._enabled_toggle.set_checked(d.enabled, animated=False)
        idx = self._preset_combo.findData(d.preset_name)
        self._preset_combo.setCurrentIndex(max(0, idx))

    # ── Actions ────────────────────────────────────────────────────────────────

    def _on_save(self) -> None:
        name = self._name_input.text().strip()
        if not name:
            return
        duration = self._min_spin.value() * 60 + self._sec_spin.value()
        if duration <= 0:
            return
        self.accepted_definition = TimerDefinition(
            name=name,
            duration_secs=duration,
            enabled=self._enabled_toggle.is_checked(),
            preset_name=self._preset_combo.currentData() or "",
            trigger_name=self._trigger_name_input.text().strip(),
            search_text=self._search_text_input.text().strip(),
            use_regex=self._use_regex_toggle.is_checked(),
        )
        self.accept()
