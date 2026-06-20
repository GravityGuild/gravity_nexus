"""Quick Toolbar settings page."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from core.registry import registry
from services.protocols import ISettingsService
from ui.cards.settings_card import SettingsCard
from ui.widgets.themed_button import ThemedButton
from ui.widgets.themed_widgets import NoScrollSlider, ThemedComboBox
from ui.widgets.toggle_switch import ToggleSwitch


class ToolbarPage(QWidget):
    """Configuration page for the Quick Toolbar overlay."""

    toggle_toolbar_requested = Signal()
    orientation_changed = Signal(str)
    scale_changed = Signal(float)
    buttons_changed = Signal(list)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("PageWrapper")
        self._svc = registry.get(ISettingsService)
        self._checkboxes: dict[str, QCheckBox] = {}
        self._toolbar_visible: bool = False
        self._build_ui()
        self._load_values()

    def _build_ui(self) -> None:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        inner = QWidget()
        inner.setObjectName("PageWrapper")
        vl = QVBoxLayout(inner)
        vl.setContentsMargins(24, 20, 24, 20)
        vl.setSpacing(16)
        scroll.setWidget(inner)

        title = QLabel("Quick Toolbar")
        title.setObjectName("PageTitle")
        vl.addWidget(title)

        sub = QLabel("Configure the in-game quick-action overlay toolbar.")
        sub.setObjectName("PageSubtitle")
        vl.addWidget(sub)
        vl.addSpacing(4)

        # ── Show toolbar ──────────────────────────────────────────────────────
        show_card = SettingsCard("Toolbar Overlay", "Open or restore the overlay window.")
        show_row = QHBoxLayout()
        self._show_btn = ThemedButton("Show Toolbar", ThemedButton.VARIANT_SECONDARY)
        self._show_btn.clicked.connect(self.toggle_toolbar_requested.emit)
        show_row.addWidget(self._show_btn)
        show_row.addStretch()
        show_card.add_layout(show_row)

        startup_row = QHBoxLayout()
        startup_lbl = QLabel("Show toolbar on startup")
        startup_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._enabled_toggle = ToggleSwitch(checked=True)
        startup_row.addWidget(startup_lbl)
        startup_row.addWidget(self._enabled_toggle)
        show_card.add_layout(startup_row)
        vl.addWidget(show_card)

        # ── Layout ────────────────────────────────────────────────────────────
        layout_card = SettingsCard("Layout", "Direction the toolbar opens when expanded.")
        orientation_row = QHBoxLayout()
        orientation_lbl = QLabel("Opens:")
        orientation_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._orientation_combo = ThemedComboBox()
        self._orientation_combo.addItem("Right", "right")
        self._orientation_combo.addItem("Left", "left")
        orientation_row.addWidget(orientation_lbl)
        orientation_row.addWidget(self._orientation_combo)
        layout_card.add_layout(orientation_row)

        size_row = QHBoxLayout()
        size_lbl = QLabel("Size:")
        size_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._size_slider = NoScrollSlider(Qt.Orientation.Horizontal)
        self._size_slider.setRange(50, 200)
        self._size_slider.setSingleStep(5)
        self._size_slider.setPageStep(25)
        self._size_slider.setFixedWidth(140)
        self._size_value_lbl = QLabel("100%")
        self._size_value_lbl.setFixedWidth(40)
        self._size_slider.valueChanged.connect(
            lambda v: self._size_value_lbl.setText(f"{v}%")
        )
        size_row.addWidget(size_lbl)
        size_row.addWidget(self._size_slider)
        size_row.addWidget(self._size_value_lbl)
        layout_card.add_layout(size_row)
        vl.addWidget(layout_card)

        # ── Buttons ───────────────────────────────────────────────────────────
        self._buttons_card = SettingsCard(
            "Buttons",
            "Choose which quick-action buttons appear on the toolbar.",
        )
        vl.addWidget(self._buttons_card)

        # ── Save ──────────────────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        save_btn = ThemedButton("Save Changes", ThemedButton.VARIANT_PRIMARY)
        save_btn.clicked.connect(self._save)
        btn_row.addWidget(save_btn)
        btn_row.addStretch()
        vl.addLayout(btn_row)

        vl.addStretch()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def set_toolbar_visible(self, visible: bool) -> None:
        """Update button label to reflect whether the toolbar is currently shown."""
        self._toolbar_visible = visible
        self._show_btn.setText("Hide Toolbar" if visible else "Show Toolbar")

    def refresh_available_actions(self) -> None:
        """Populate button checkboxes from registered toolbar actions (call after wire_up)."""
        from ui.overlays.quick_toolbar_overlay import _AVAILABLE_ACTIONS  # noqa: PLC0415

        enabled_keys = set(self._svc.settings.toolbar.button_keys)
        for key, (label, tooltip) in _AVAILABLE_ACTIONS.items():
            if key in self._checkboxes:
                continue
            cb = QCheckBox(label)
            cb.setToolTip(tooltip)
            cb.setChecked(key in enabled_keys)
            self._checkboxes[key] = cb
            self._buttons_card.add_widget(cb)

    def _load_values(self) -> None:
        ts = self._svc.settings.toolbar
        self._orientation_combo.setCurrentIndex(0 if ts.orientation == "right" else 1)
        scale_pct = round(ts.scale * 100)
        self._size_slider.setValue(scale_pct)
        self._size_value_lbl.setText(f"{scale_pct}%")
        self._enabled_toggle.set_checked(ts.enabled, animated=False)

    def _save(self) -> None:
        ts = self._svc.settings.toolbar

        new_orientation = self._orientation_combo.currentData()
        orientation_changed = new_orientation != ts.orientation
        ts.orientation = new_orientation

        new_scale = self._size_slider.value() / 100.0
        scale_changed = new_scale != ts.scale
        ts.scale = new_scale

        new_keys = [k for k, cb in self._checkboxes.items() if cb.isChecked()]
        buttons_changed = new_keys != ts.button_keys
        ts.button_keys = new_keys

        ts.enabled = self._enabled_toggle.is_checked()
        self._svc.save()

        if orientation_changed:
            self.orientation_changed.emit(new_orientation)
        if scale_changed:
            self.scale_changed.emit(new_scale)
        if buttons_changed:
            self.buttons_changed.emit(new_keys)
