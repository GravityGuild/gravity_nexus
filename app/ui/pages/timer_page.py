"""Timers settings page."""
from __future__ import annotations

import json
from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter
from PySide6.QtWidgets import (
    QColorDialog,
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QScrollArea,
    QSizePolicy,
    QTabWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.registry import registry
from models.timer_model import TimerColorPreset, TimerData, TimerDefinition
from models.trigger_model import PrimaryEvent, Trigger, TimerAction as TriggerTimerAction


def _defn_to_trigger(defn: TimerDefinition) -> Trigger:
    """Convert a TimerDefinition to a Trigger for the new trigger editor."""
    pe = PrimaryEvent(event_type="text_match", text_pattern=defn.search_text)
    timer_action = TriggerTimerAction(label=defn.name, duration_seconds=defn.duration_secs)
    return Trigger(
        name=defn.trigger_name or defn.name,
        enabled=defn.enabled,
        primary_event=pe,
        actions=[timer_action],
    )


def _trigger_to_defn(trigger: Trigger, preset_name: str = "Default") -> TimerDefinition:
    """Convert a Trigger back to a TimerDefinition for the timer tree."""
    timer_act = next(
        (a for a in trigger.actions if isinstance(a, TriggerTimerAction)), None
    )
    return TimerDefinition(
        name=timer_act.label if timer_act else trigger.name,
        duration_secs=timer_act.duration_seconds if timer_act else 30,
        enabled=trigger.enabled,
        preset_name=preset_name,
        trigger_name=trigger.name,
        search_text=trigger.primary_event.text_pattern,
        use_regex=False,
    )
from services.game_data_loader import get_game_data_file
from services.protocols import ISettingsService
from theme.theme_spec import ColorRole
from theme.theme_manager import ThemeManager
from ui.cards.settings_card import SettingsCard
from ui.widgets.themed_button import ThemedButton
from ui.widgets.themed_widgets import NoScrollSlider, ThemedComboBox
from ui.widgets.timer_bar_widget import TimerBarWidget, TimerPreviewBar
from ui.widgets.timer_tree_widget import TimerTreeWidget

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
        accent_hex = ThemeManager.instance().get_color(ColorRole.ACCENT_PRIMARY)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self._color:
            border = QColor(accent_hex); border.setAlpha(100)
            p.setBrush(QColor(self._color))
            p.setPen(border)
        else:
            border = QColor(accent_hex); border.setAlpha(60)
            p.setBrush(QColor(17, 34, 64, 255))
            p.setPen(border)
        p.drawRoundedRect(1, 1, 19, 19, 4, 4)
        if not self._color:
            cross = QColor(accent_hex); cross.setAlpha(80)
            p.setPen(cross)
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
        border = QColor(ThemeManager.instance().get_color(ColorRole.ACCENT_PRIMARY))
        border.setAlpha(40)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(border)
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
        self._tabs.addTab(self._build_default_triggers_tab(), "Default Triggers")
        self._tabs.addTab(self._build_customization_tab(), "Customization")
        outer.addWidget(self._tabs)

    def _build_triggers_tab(self) -> QScrollArea:
        scroll, vl = self._make_tab_scroll()

        action_row = QHBoxLayout()
        add_timer_btn = ThemedButton("Add Timer", ThemedButton.VARIANT_SECONDARY)
        add_timer_btn.clicked.connect(self._open_add_dialog)
        add_cat_btn = ThemedButton("Add Category", ThemedButton.VARIANT_GHOST)
        add_cat_btn.clicked.connect(self._add_category)
        action_row.addWidget(add_timer_btn)
        action_row.addWidget(add_cat_btn)
        action_row.addStretch()
        vl.addLayout(action_row)

        self._timer_tree = TimerTreeWidget()
        self._timer_tree.setMinimumHeight(200)
        self._timer_tree.timer_edit_requested.connect(self._open_edit_dialog)
        self._timer_tree.add_timer_requested.connect(self._open_add_dialog_for)
        vl.addWidget(self._timer_tree, stretch=1)

        save_row = QHBoxLayout()
        save_btn = ThemedButton("Save Changes", ThemedButton.VARIANT_PRIMARY)
        save_btn.clicked.connect(self._save)
        save_row.addWidget(save_btn)
        save_row.addStretch()
        vl.addLayout(save_row)

        return scroll

    def _build_default_triggers_tab(self) -> QScrollArea:
        scroll, vl = self._make_tab_scroll()

        hint = QLabel("Enable or disable individual default triggers. Changes save automatically.")
        hint.setObjectName("PageSubtitle")
        hint.setWordWrap(True)
        vl.addWidget(hint)

        self._default_tree = TimerTreeWidget(readonly=True)
        self._default_tree.setMinimumHeight(200)
        self._default_tree.item_toggled.connect(self._on_default_toggled)
        vl.addWidget(self._default_tree, stretch=1)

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

    # ── Timer tree management ─────────────────────────────────────────────────

    def _preset_names(self) -> list[str]:
        return [r[0] for r in self._preset_rows]

    def _open_add_dialog(self) -> None:
        from ui.trigger_editor import TriggerEditorDialog
        dlg = TriggerEditorDialog(other_trigger_names=self._all_trigger_names(), parent=self)
        parent_item = self._timer_tree.current_category()

        def _on_save(trigger) -> None:  # noqa: ANN001
            defn = _trigger_to_defn(trigger)
            self._timer_tree.add_timer(defn, parent_item)

        dlg.trigger_saved.connect(_on_save)
        dlg.exec()

    def _open_add_dialog_for(self, parent_item: Optional[QTreeWidgetItem]) -> None:
        from ui.trigger_editor import TriggerEditorDialog
        dlg = TriggerEditorDialog(other_trigger_names=self._all_trigger_names(), parent=self)

        def _on_save(trigger) -> None:  # noqa: ANN001
            defn = _trigger_to_defn(trigger)
            self._timer_tree.add_timer(defn, parent_item)

        dlg.trigger_saved.connect(_on_save)
        dlg.exec()

    def _open_edit_dialog(self, item: QTreeWidgetItem) -> None:
        from ui.trigger_editor import TriggerEditorDialog
        defn: Optional[TimerDefinition] = item.data(0, Qt.ItemDataRole.UserRole)
        if defn is None:
            return
        trigger = _defn_to_trigger(defn)
        dlg = TriggerEditorDialog(
            trigger=trigger,
            other_trigger_names=self._all_trigger_names(),
            parent=self,
        )

        def _on_save(t) -> None:  # noqa: ANN001
            updated = _trigger_to_defn(t, preset_name=defn.preset_name)
            defn.name = updated.name
            defn.duration_secs = updated.duration_secs
            defn.enabled = updated.enabled
            defn.preset_name = updated.preset_name
            defn.trigger_name = updated.trigger_name
            defn.search_text = updated.search_text
            defn.use_regex = updated.use_regex
            self._timer_tree.refresh_timer_item(item)

        dlg.trigger_saved.connect(_on_save)
        dlg.exec()

    def _all_trigger_names(self) -> list[str]:
        return self._timer_tree.all_timer_names()

    def _add_category(self) -> None:
        name, ok = QInputDialog.getText(self, "New Category", "Category name:")
        if ok and name.strip():
            parent = self._timer_tree.current_category()
            cat = self._timer_tree.add_category(name.strip(), parent)
            if parent is not None:
                parent.setExpanded(True)
            self._timer_tree.setCurrentItem(cat)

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

    # ── Default triggers ──────────────────────────────────────────────────────

    def _load_default_triggers(self) -> None:
        path = get_game_data_file("default_timers.json")
        try:
            tree_data: list[dict] = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            tree_data = []
        self._default_tree.load_tree(tree_data)
        self._default_tree.apply_overrides(self._svc.settings.timer.default_timer_overrides)

    def _on_default_toggled(self, name: str, enabled: bool) -> None:
        self._svc.settings.timer.default_timer_overrides[name] = enabled
        self._svc.save()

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

        self._timer_tree.load_tree(ts.timers)
        self._load_default_triggers()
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

        ts.timers = self._timer_tree.to_tree()

        self._svc.save()
        self.settings_changed.emit(ts)
