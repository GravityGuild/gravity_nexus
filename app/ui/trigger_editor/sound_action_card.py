"""SoundActionCard — play sound action card for the trigger editor."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QWidget,
)

from models.trigger_model import SoundAction
from ui.trigger_editor.action_card_widget import ActionCardWidget


class SoundActionCard(ActionCardWidget):
    """Action card for playing a sound file."""

    def __init__(self, initial: Optional[SoundAction] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(icon="🔊", title="Play sound", parent=parent)

        # File row
        file_row = QHBoxLayout()
        file_row.setSpacing(6)
        file_lbl = QLabel("File")
        file_lbl.setFixedWidth(60)
        self._file_edit = QLineEdit()
        self._file_edit.setReadOnly(True)
        self._file_edit.setPlaceholderText("No file selected")
        browse_btn = QPushButton("Browse")
        # browse_btn.setFixedWidth(70)
        browse_btn.clicked.connect(self._browse)
        file_row.addWidget(file_lbl)
        file_row.addWidget(self._file_edit, 1)
        file_row.addWidget(browse_btn)
        self.body_layout.addLayout(file_row)

        # Volume row
        vol_row = QHBoxLayout()
        vol_row.setSpacing(6)
        vol_lbl = QLabel("Volume")
        vol_lbl.setFixedWidth(60)
        self._slider = QSlider(Qt.Orientation.Horizontal)
        self._slider.setRange(0, 100)
        self._slider.setValue(80)
        self._vol_label = QLabel("80%")
        self._vol_label.setFixedWidth(36)
        self._slider.valueChanged.connect(lambda v: self._vol_label.setText(f"{v}%"))
        vol_row.addWidget(vol_lbl)
        vol_row.addWidget(self._slider, 1)
        vol_row.addWidget(self._vol_label)
        self.body_layout.addLayout(vol_row)

        if initial:
            self._file_edit.setText(initial.file_path)
            self._slider.setValue(initial.volume)

    def _browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Select sound file", "", "Audio files (*.wav *.mp3 *.ogg)"
        )
        if path:
            self._file_edit.setText(path)

    def to_model(self) -> SoundAction:
        return SoundAction(file_path=self._file_edit.text(), volume=self._slider.value())
