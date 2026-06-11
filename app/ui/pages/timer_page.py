"""Timers settings page."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter
from PySide6.QtWidgets import (
    QColorDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.registry import registry
from models.timer_model import TimerColorPreset, TimerData, TimerDefinition
from services.protocols import ISettingsService
from theme.colors import ACCENT_CYAN_RGB
from ui.cards.settings_card import SettingsCard
from ui.widgets.themed_button import ThemedButton
from ui.widgets.themed_widgets import NoScrollSlider, ThemedComboBox
from ui.widgets.timer_bar_widget import TimerBarWidget, TimerPreviewBar
from ui.widgets.toggle_switch import ToggleSwitch

_DEFAULT_PRESETS: list[TimerColorPreset] = [
    TimerColorPreset("Default"),
    TimerColorPreset("Fire",   bar_color="#E8542A", bg_color="#1a0a08"),
    TimerColorPreset("Nature", bar_color="#3DAA5A", bg_color="#0a1a0e"),
    TimerColorPreset("Royal",  bar_color="#7B4FD1", bg_color="#0e0a1a"),
]


class _ColorSwatch(QWidget):
    """Small clickable color swatch. Left-click picks a color; right-click clears it."""

    color_changed = Signal(str)

    def __init__(self, color: str = "", tooltip: str = "", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedSize(22, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(f"{tooltip} — left-click to set, right-click to clear")
        self._color = color
        self._title = tooltip

    def color(self) -> str:
        return self._color

    def set_color(self, color: str) -> None:
        self._color = color
        self.update()
        self.color_changed.emit(color)

    def paintEvent(self, _event) -> None:  # noqa: ANN001
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cr, cg, cb = ACCENT_CYAN_RGB
        if self._color:
            p.setBrush(QColor(self._color))
            p.setPen(QColor(cr, cg, cb, 100))
        else:
            p.setBrush(QColor(17, 34, 64, 255))
            p.setPen(QColor(cr, cg, cb, 60))
        p.drawRoundedRect(1, 1, 19, 19, 4, 4)
        if not self._color:
            p.setPen(QColor(cr, cg, cb, 80))
            p.drawLine(4, 4, 17, 17)
            p.drawLine(17, 4, 4, 17)
        p.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            initial = QColor(self._color) if self._color else QColor(87, 199, 255)
            picked = QColorDialog.getColor(initial, self, self._title)
            if picked.isValid():
                self.set_color(picked.name())
        elif event.button() == Qt.MouseButton.RightButton:
            self.set_color("")
        super().mousePressEvent(event)


class _PreviewContainer(QWidget):
    """Dark-background container that mimics the overlay window appearance."""

    def paintEvent(self, _event) -> None:  # noqa: ANN001
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cr, cg, cb = ACCENT_CYAN_RGB
        p.setPen(QColor(cr, cg, cb, 40))
        p.setBrush(QColor(6, 12, 28, 255))
        p.drawRoundedRect(0, 0, self.width(), self.height(), 6, 6)
        p.end()


class TimerPage(QWidget):
    """Configuration page for countdown timer overlays."""

    settings_changed = Signal(object)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("PageWrapper")
        self._svc = registry.get(ISettingsService)
        self._timer_rows: list[tuple[ToggleSwitch, TimerDefinition, ThemedComboBox]] = []
        self._preset_rows: list[tuple[str, _ColorSwatch, _ColorSwatch, TimerPreviewBar, QWidget]] = []
        self._preview_bars: list[TimerBarWidget] = []
        self._build_ui()
        self._load_values()

        self._reset_timer = QTimer(self)
        self._reset_timer.timeout.connect(self._reset_expired_preview_bars)
        self._reset_timer.start(500)

    # ── UI construction ────────────────────────────────────────────────────────

    def _make_tab_scroll(self) -> tuple[QScrollArea, QVBoxLayout]:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        container = QWidget()
        vl = QVBoxLayout(container)
        vl.setContentsMargins(24, 16, 24, 16)
        vl.setSpacing(16)
        scroll.setWidget(container)
        return scroll, vl

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        header = QWidget()
        hl = QVBoxLayout(header)
        hl.setContentsMargins(24, 20, 24, 8)
        hl.setSpacing(4)
        title = QLabel("Timers")
        title.setObjectName("PageTitle")
        hl.addWidget(title)
        sub = QLabel("Configure timer appearance and manage your personal timer list.")
        sub.setObjectName("PageSubtitle")
        hl.addWidget(sub)
        outer.addWidget(header)

        self._tabs = QTabWidget()
        self._tabs.setObjectName("PageTabs")
        self._tabs.addTab(self._build_triggers_tab(), "Triggers")
        self._tabs.addTab(self._build_customization_tab(), "Customization")
        outer.addWidget(self._tabs)

    def _build_triggers_tab(self) -> QScrollArea:
        scroll, vl = self._make_tab_scroll()

        # ── My Timers ─────────────────────────────────────────────────────────
        timers_card = SettingsCard("My Timers", "Personal timers to track during your session.")

        add_row = QHBoxLayout()
        self._name_input = QLineEdit()
        self._name_input.setPlaceholderText("Timer name")
        self._name_input.setFixedWidth(160)
        self._min_spin = QSpinBox()
        self._min_spin.setRange(0, 99)
        self._min_spin.setSuffix(" min")
        self._min_spin.setFixedWidth(72)
        self._sec_spin = QSpinBox()
        self._sec_spin.setRange(0, 59)
        self._sec_spin.setSuffix(" sec")
        self._sec_spin.setFixedWidth(72)
        add_btn = ThemedButton("Add", ThemedButton.VARIANT_SECONDARY)
        add_btn.clicked.connect(self._add_timer)
        add_row.addWidget(self._name_input)
        add_row.addWidget(self._min_spin)
        add_row.addWidget(self._sec_spin)
        add_row.addWidget(add_btn)
        add_row.addStretch()
        timers_card.add_layout(add_row)

        self._timer_list = QWidget()
        self._timer_list_layout = QVBoxLayout(self._timer_list)
        self._timer_list_layout.setContentsMargins(0, 0, 0, 0)
        self._timer_list_layout.setSpacing(4)
        timers_card.add_widget(self._timer_list)

        vl.addWidget(timers_card)

        save_row = QHBoxLayout()
        save_btn = ThemedButton("Save Changes", ThemedButton.VARIANT_PRIMARY)
        save_btn.clicked.connect(self._save)
        save_row.addWidget(save_btn)
        save_row.addStretch()
        vl.addLayout(save_row)

        vl.addStretch()
        return scroll

    def _build_customization_tab(self) -> QScrollArea:
        scroll, vl = self._make_tab_scroll()

        # ── General ───────────────────────────────────────────────────────────
        general_card = SettingsCard("General", "Display options applied to all timer overlays.")

        label_row = QHBoxLayout()
        label_lbl = QLabel("Label position")
        label_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._label_pos_combo = ThemedComboBox()
        self._label_pos_combo.addItem("Above bar", "above")
        self._label_pos_combo.addItem("Inside bar", "inside")
        label_row.addWidget(label_lbl)
        label_row.addWidget(self._label_pos_combo)
        general_card.add_layout(label_row)

        time_row = QHBoxLayout()
        time_lbl = QLabel("Time remaining")
        time_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._time_pos_combo = ThemedComboBox()
        self._time_pos_combo.addItem("Outside bar", "outside")
        self._time_pos_combo.addItem("Inside bar", "inside")
        time_row.addWidget(time_lbl)
        time_row.addWidget(self._time_pos_combo)
        general_card.add_layout(time_row)

        height_row = QHBoxLayout()
        height_lbl = QLabel("Bar height")
        height_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._height_slider = NoScrollSlider(Qt.Orientation.Horizontal)
        self._height_slider.setRange(15, 40)
        self._height_slider.setSingleStep(2)
        self._height_slider.setPageStep(10)
        self._height_slider.setFixedWidth(140)
        self._height_value_lbl = QLabel("48 px")
        self._height_value_lbl.setFixedWidth(44)
        self._height_slider.valueChanged.connect(
            lambda v: self._height_value_lbl.setText(f"{v} px")
        )
        height_row.addWidget(height_lbl)
        height_row.addWidget(self._height_slider)
        height_row.addWidget(self._height_value_lbl)
        general_card.add_layout(height_row)

        spacing_row = QHBoxLayout()
        spacing_lbl = QLabel("Spacing between timers")
        spacing_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._spacing_slider = NoScrollSlider(Qt.Orientation.Horizontal)
        self._spacing_slider.setRange(0, 10)
        self._spacing_slider.setSingleStep(1)
        self._spacing_slider.setPageStep(4)
        self._spacing_slider.setFixedWidth(140)
        self._spacing_value_lbl = QLabel("2 px")
        self._spacing_value_lbl.setFixedWidth(44)
        self._spacing_slider.valueChanged.connect(
            lambda v: self._spacing_value_lbl.setText(f"{v} px")
        )
        spacing_row.addWidget(spacing_lbl)
        spacing_row.addWidget(self._spacing_slider)
        spacing_row.addWidget(self._spacing_value_lbl)
        general_card.add_layout(spacing_row)

        font_size_row = QHBoxLayout()
        font_size_lbl = QLabel("Font size")
        font_size_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._font_size_slider = NoScrollSlider(Qt.Orientation.Horizontal)
        self._font_size_slider.setRange(6, 18)
        self._font_size_slider.setSingleStep(1)
        self._font_size_slider.setPageStep(2)
        self._font_size_slider.setFixedWidth(140)
        self._font_size_value_lbl = QLabel("9 pt")
        self._font_size_value_lbl.setFixedWidth(44)
        self._font_size_slider.valueChanged.connect(
            lambda v: self._font_size_value_lbl.setText(f"{v} pt")
        )
        font_size_row.addWidget(font_size_lbl)
        font_size_row.addWidget(self._font_size_slider)
        font_size_row.addWidget(self._font_size_value_lbl)
        general_card.add_layout(font_size_row)

        self._label_pos_combo.currentIndexChanged.connect(self._refresh_preview)
        self._time_pos_combo.currentIndexChanged.connect(self._refresh_preview)
        self._height_slider.valueChanged.connect(self._refresh_preview)
        self._spacing_slider.valueChanged.connect(self._refresh_preview)
        self._font_size_slider.valueChanged.connect(self._refresh_preview)

        vl.addWidget(general_card)

        # ── Preview ───────────────────────────────────────────────────────────
        preview_card = SettingsCard("Preview", "Live preview — reflects your current settings above.")
        self._preview_container = _PreviewContainer()
        self._preview_layout = QVBoxLayout(self._preview_container)
        self._preview_layout.setContentsMargins(8, 8, 8, 8)
        self._preview_layout.setSpacing(2)
        for name, duration, elapsed in [("Clarity II", 300, 90), ("Haste", 300, 255)]:
            bar = TimerBarWidget(
                TimerData(name=name, duration_secs=duration, elapsed_secs=elapsed),
                source_window_id=0,
            )
            self._preview_layout.addWidget(bar)
            self._preview_bars.append(bar)
        preview_card.add_widget(self._preview_container)
        vl.addWidget(preview_card)

        # ── Color Presets ─────────────────────────────────────────────────────
        presets_card = SettingsCard("Color Presets", "Reusable bar styles — each timer can pick one.")

        preset_add_row = QHBoxLayout()
        preset_add_row.setSpacing(6)
        self._preset_name_input = QLineEdit()
        self._preset_name_input.setPlaceholderText("Preset name")
        self._preset_name_input.setFixedWidth(120)
        self._preset_bar_swatch = _ColorSwatch(tooltip="Bar color")
        self._preset_bg_swatch = _ColorSwatch(tooltip="Background color")
        preset_add_btn = ThemedButton("Add Preset", ThemedButton.VARIANT_SECONDARY)
        preset_add_btn.clicked.connect(self._add_preset_clicked)
        self._preset_name_input.returnPressed.connect(self._add_preset_clicked)
        preset_add_row.addWidget(self._preset_name_input)
        preset_add_row.addWidget(self._preset_bar_swatch)
        preset_add_row.addWidget(self._preset_bg_swatch)
        preset_add_row.addWidget(preset_add_btn)
        preset_add_row.addStretch()
        presets_card.add_layout(preset_add_row)

        self._preset_list = QWidget()
        self._preset_list_layout = QVBoxLayout(self._preset_list)
        self._preset_list_layout.setContentsMargins(0, 0, 0, 0)
        self._preset_list_layout.setSpacing(4)
        presets_card.add_widget(self._preset_list)

        vl.addWidget(presets_card)

        save_row = QHBoxLayout()
        save_btn = ThemedButton("Save Changes", ThemedButton.VARIANT_PRIMARY)
        save_btn.clicked.connect(self._save)
        save_row.addWidget(save_btn)
        save_row.addStretch()
        vl.addLayout(save_row)

        vl.addStretch()
        return scroll

    # ── Color Preset management ───────────────────────────────────────────────

    def _add_preset_clicked(self) -> None:
        name = self._preset_name_input.text().strip()
        if not name or any(r[0] == name for r in self._preset_rows):
            return
        preset = TimerColorPreset(
            name=name,
            bar_color=self._preset_bar_swatch.color(),
            bg_color=self._preset_bg_swatch.color(),
        )
        self._add_preset_row(preset)
        self._preset_name_input.clear()
        self._preset_bar_swatch.set_color("")
        self._preset_bg_swatch.set_color("")
        self._rebuild_preset_combos()

    def _add_preset_row(self, preset: TimerColorPreset) -> None:
        row = QHBoxLayout()
        row.setSpacing(6)

        name_lbl = QLabel(preset.name)
        name_lbl.setFixedWidth(80)

        bar_sw = _ColorSwatch(preset.bar_color, "Bar color")
        bg_sw = _ColorSwatch(preset.bg_color, "Background color")

        preview_wrap = _PreviewContainer()
        preview_wrap.setFixedHeight(28)
        pwl = QVBoxLayout(preview_wrap)
        pwl.setContentsMargins(4, 4, 4, 4)
        preview_bar = TimerPreviewBar(
            bar_color=preset.bar_color,
            bg_color=preset.bg_color,
            name=preset.name,
        )
        pwl.addWidget(preview_bar)

        del_btn = ThemedButton("×", ThemedButton.VARIANT_GHOST)
        del_btn.setFixedWidth(28)

        row.addWidget(name_lbl)
        row.addWidget(bar_sw)
        row.addWidget(bg_sw)
        row.addWidget(preview_wrap, 1)
        row.addWidget(del_btn)

        row_widget = QWidget()
        row_widget.setLayout(row)
        self._preset_list_layout.addWidget(row_widget)
        self._preset_rows.append((preset.name, bar_sw, bg_sw, preview_bar, row_widget))

        bar_sw.color_changed.connect(
            lambda c, pb=preview_bar, s2=bg_sw: pb.set_custom_colors(c, s2.color())
        )
        bg_sw.color_changed.connect(
            lambda c, pb=preview_bar, s1=bar_sw: pb.set_custom_colors(s1.color(), c)
        )
        del_btn.clicked.connect(lambda: self._remove_preset_row(preset.name, row_widget))

    def _remove_preset_row(self, name: str, row_widget: QWidget) -> None:
        row_widget.hide()
        self._preset_list_layout.removeWidget(row_widget)
        row_widget.deleteLater()
        self._preset_rows = [
            r for r in self._preset_rows if not (r[0] == name and r[4] is row_widget)
        ]
        self._rebuild_preset_combos()

    def _rebuild_preset_combos(self) -> None:
        names = [r[0] for r in self._preset_rows]
        for _, _d, combo in self._timer_rows:
            current = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            for n in names:
                combo.addItem(n, n)
            idx = combo.findData(current)
            combo.setCurrentIndex(max(0, idx))
            combo.blockSignals(False)

    # ── Timer list management ─────────────────────────────────────────────────

    def _add_timer_row(self, definition: TimerDefinition) -> None:
        row = QHBoxLayout()
        row.setSpacing(8)

        toggle = ToggleSwitch(checked=definition.enabled)

        name_lbl = QLabel(definition.name)
        name_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        mins = definition.duration_secs // 60
        secs = definition.duration_secs % 60
        dur_lbl = QLabel(f"{mins}:{secs:02d}")
        dur_lbl.setFixedWidth(40)
        dur_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        preset_combo = ThemedComboBox()
        preset_combo.setFixedWidth(100)
        for r in self._preset_rows:
            preset_combo.addItem(r[0], r[0])
        idx = preset_combo.findData(definition.preset_name)
        preset_combo.setCurrentIndex(max(0, idx))

        del_btn = ThemedButton("×", ThemedButton.VARIANT_GHOST)
        del_btn.setFixedWidth(28)

        row.addWidget(toggle)
        row.addWidget(name_lbl)
        row.addWidget(dur_lbl)
        row.addWidget(preset_combo)
        row.addWidget(del_btn)

        row_widget = QWidget()
        row_widget.setLayout(row)
        self._timer_list_layout.addWidget(row_widget)
        self._timer_rows.append((toggle, definition, preset_combo))

        del_btn.clicked.connect(lambda: self._remove_timer_row(row_widget, toggle))

    def _add_timer(self) -> None:
        name = self._name_input.text().strip()
        if not name:
            return
        mins = self._min_spin.value()
        secs = self._sec_spin.value()
        duration = mins * 60 + secs
        if duration <= 0:
            return
        definition = TimerDefinition(name=name, duration_secs=duration, enabled=True)
        self._add_timer_row(definition)
        self._name_input.clear()
        self._min_spin.setValue(0)
        self._sec_spin.setValue(0)

    def _remove_timer_row(self, row_widget: QWidget, toggle: ToggleSwitch) -> None:
        row_widget.hide()
        self._timer_list_layout.removeWidget(row_widget)
        row_widget.deleteLater()
        self._timer_rows = [(t, d, c) for t, d, c in self._timer_rows if t is not toggle]

    # ── Preview ───────────────────────────────────────────────────────────────

    def _refresh_preview(self, *_) -> None:
        bar_height = self._height_slider.value()
        label_pos = self._label_pos_combo.currentData()
        time_pos = self._time_pos_combo.currentData()
        spacing = self._spacing_slider.value()
        font_pt = self._font_size_slider.value()
        self._preview_layout.setSpacing(spacing)
        for bar in self._preview_bars:
            bar.apply_settings(bar_height, label_pos, time_pos, font_pt)

    def _reset_expired_preview_bars(self) -> None:
        for bar in self._preview_bars:
            if bar.is_expired:
                bar.reset()

    # ── Load / Save ───────────────────────────────────────────────────────────

    def _load_values(self) -> None:
        ts = self._svc.settings.timer

        self._label_pos_combo.setCurrentIndex(0 if ts.label_position == "above" else 1)
        self._time_pos_combo.setCurrentIndex(0 if ts.time_position == "outside" else 1)

        self._height_slider.setValue(ts.bar_height)
        self._height_value_lbl.setText(f"{ts.bar_height} px")

        self._spacing_slider.setValue(ts.bar_spacing)
        self._spacing_value_lbl.setText(f"{ts.bar_spacing} px")

        self._font_size_slider.setValue(ts.bar_font_size)
        self._font_size_value_lbl.setText(f"{ts.bar_font_size} pt")

        presets_data = ts.color_presets or [p.to_dict() for p in _DEFAULT_PRESETS]
        for d in presets_data:
            self._add_preset_row(TimerColorPreset.from_dict(d))

        for d in ts.timers:
            self._add_timer_row(TimerDefinition.from_dict(d))

        self._refresh_preview()

    def _save(self) -> None:
        ts = self._svc.settings.timer

        ts.label_position = self._label_pos_combo.currentData()
        ts.time_position = self._time_pos_combo.currentData()
        ts.bar_height = self._height_slider.value()
        ts.bar_spacing = self._spacing_slider.value()
        ts.bar_font_size = self._font_size_slider.value()

        ts.color_presets = [
            TimerColorPreset(name=r[0], bar_color=r[1].color(), bg_color=r[2].color()).to_dict()
            for r in self._preset_rows
        ]

        ts.timers = [
            TimerDefinition(
                name=d.name,
                duration_secs=d.duration_secs,
                enabled=t.is_checked(),
                preset_name=combo.currentData() or "",
            ).to_dict()
            for t, d, combo in self._timer_rows
        ]

        self._svc.save()
        self.settings_changed.emit(ts)
