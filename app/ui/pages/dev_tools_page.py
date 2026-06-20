"""DevToolsPage — developer utilities: log injection, auth tools, and app state."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Optional

from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.registry import registry
from services.fake_log_service import PRESETS, FakeLogService
from services.protocols import IAuthService, ILogParserService, ISettingsService
from theme.theme_spec import ColorRole, FontRole, FontSize
from ui.cards.settings_card import SettingsCard
from ui.widgets.themed_button import ThemedButton
from ui.widgets.themed_label import ThemedLabel
from ui.widgets.themed_widgets import ThemedComboBox, ThemedLineEdit
from ui.widgets.popup_search_bar import PopupSearchBar
from ui.widgets.value_picker_dialog import CategoryFilter, PickerItem, ValuePickerDialog
from utils.resource_utils import get_app_dir

if TYPE_CHECKING:
    from ui.coordinators.timer_coordinator import TimerCoordinator

log = logging.getLogger(__name__)


def _decode_jwt_exp(token: str) -> str | None:
    """Return a human-readable expiry string decoded from a JWT, or None on failure."""
    import base64  # noqa: PLC0415
    import json    # noqa: PLC0415
    from datetime import datetime, timezone  # noqa: PLC0415
    try:
        payload_b64 = token.split(".")[1]
        padding = (4 - len(payload_b64) % 4) % 4
        payload = json.loads(base64.urlsafe_b64decode(payload_b64 + "=" * padding))
        exp = payload.get("exp")
        if exp:
            return datetime.fromtimestamp(exp, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        pass
    return None


_SPEED_OPTIONS: list[tuple[str, int]] = [
    ("Slow (1 s / line)", 1000),
    ("Normal (500 ms / line)", 500),
    ("Fast (200 ms / line)", 200),
    ("Very Fast (50 ms / line)", 50),
    ("Instant", 0),
]

_MAX_FEED_LINES = 200

_SAMPLE_ZONES: list[str] = [
    "Ak'Anon", "Befallen", "Castle Mistmoore", "Crushbone", "East Commonlands",
    "Erudin", "Felwithe", "East Freeport", "Lower Guk", "Upper Guk", "Halas",
    "High Keep", "Highpass Hold", "Kelethin", "Kithicor Forest",
    "Lavastorm Mountains", "Najena", "Neriak", "Nektulos Forest",
    "Oasis of Marr", "Ocean of Tears", "Permafrost Caverns",
    "Plane of Air", "Plane of Fear", "Plane of Hate", "Plane of Sky",
    "Qeynos Hills", "Rathe Mountains", "Rivervale", "Runnyeye Citadel",
    "Solusek's Eye", "South Karana", "Splitpaw Lair", "Steamfont Mountains",
    "The Feerott", "The Hole", "Unrest",
]


class DevToolsPage(QWidget):
    """Developer utilities page: log injection, auth tools, and app state."""

    def __init__(
        self,
        fake_log_svc: FakeLogService,
        timer_coord: Optional["TimerCoordinator"] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("PageWrapper")
        self._svc = fake_log_svc
        self._timer_coord = timer_coord
        self._parser_svc = registry.get(ILogParserService)
        self._replay_file_path: Optional[Path] = None
        self._search_popup: Optional[PopupSearchBar] = None

        self._build_ui()
        self._connect_signals()
        self._refresh_session_state()

    # ── UI construction ────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        header = QWidget()
        hl = QVBoxLayout(header)
        hl.setContentsMargins(24, 20, 24, 8)
        hl.setSpacing(4)

        title = ThemedLabel(
            "Dev Tools",
            font_size=FontSize.XL,
            color_role=ColorRole.TEXT_PRIMARY,
            font_role=FontRole.DISPLAY,
        )
        title.setObjectName("PageTitle")
        hl.addWidget(title)

        sub = ThemedLabel(
            "Developer utilities: log injection, auth tools, and app state.",
            font_size=FontSize.SMALL,
            color_role=ColorRole.TEXT_SECONDARY,
            word_wrap=True,
        )
        sub.setObjectName("PageSubtitle")
        hl.addWidget(sub)
        outer.addWidget(header)

        self._tabs = QTabWidget()
        self._tabs.setObjectName("PageTabs")
        self._tabs.addTab(self._build_log_injection_tab(), "Log Injection")
        self._tabs.addTab(self._build_auth_tab(), "Auth")
        self._tabs.addTab(self._build_app_tab(), "App")
        self._tabs.addTab(self._build_widgets_tab(), "Widgets")
        outer.addWidget(self._tabs)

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

    def _build_log_injection_tab(self) -> QScrollArea:
        scroll, vl = self._make_tab_scroll()

        session_card = SettingsCard(
            "Test Session",
            "Start a fake-log session so the parser tails a temporary file. "
            "Any active real-log session will be paused while the test session is running.",
        )
        char_row = QHBoxLayout()
        char_lbl = ThemedLabel("Character:")
        char_lbl.setFixedWidth(80)
        self._char_name_edit = ThemedLineEdit("TestDummy")
        self._char_name_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        char_row.addWidget(char_lbl)
        char_row.addWidget(self._char_name_edit)
        char_row.addStretch()
        session_card.add_layout(char_row)

        session_btn_row = QHBoxLayout()
        self._start_session_btn = ThemedButton("▶  Start Test Session", ThemedButton.VARIANT_PRIMARY)
        self._stop_session_btn = ThemedButton("■  Stop Test Session", ThemedButton.VARIANT_DANGER)
        self._stop_session_btn.setEnabled(False)
        session_btn_row.addWidget(self._start_session_btn)
        session_btn_row.addWidget(self._stop_session_btn)
        session_btn_row.addStretch()
        session_card.add_layout(session_btn_row)
        self._session_status_lbl = ThemedLabel(
            "Session inactive", font_size=FontSize.SMALL, color_role=ColorRole.TEXT_MUTED
        )
        session_card.add_widget(self._session_status_lbl)
        vl.addWidget(session_card)

        manual_card = SettingsCard(
            "Manual Injection",
            "Type any EQ log message body below. The EQ timestamp bracket is added automatically.",
        )
        inject_row = QHBoxLayout()
        self._manual_edit = ThemedLineEdit("e.g.  You have entered Plane of Time.")
        self._manual_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._manual_btn = ThemedButton("Inject", ThemedButton.VARIANT_SECONDARY)
        self._manual_btn.setEnabled(False)
        inject_row.addWidget(self._manual_edit)
        inject_row.addWidget(self._manual_btn)
        manual_card.add_layout(inject_row)
        self._manual_edit.returnPressed.connect(self._on_inject_manual)
        self._manual_btn.clicked.connect(self._on_inject_manual)
        vl.addWidget(manual_card)

        preset_card = SettingsCard(
            "Preset Scenarios",
            "Inject a pre-built scenario to test specific matchers.",
        )
        preset_row = QHBoxLayout()
        self._preset_combo = ThemedComboBox()
        for name in PRESETS:
            self._preset_combo.addItem(name)
        self._preset_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._preset_btn = ThemedButton("Inject Preset", ThemedButton.VARIANT_SECONDARY)
        self._preset_btn.setEnabled(False)
        preset_row.addWidget(self._preset_combo)
        preset_row.addWidget(self._preset_btn)
        preset_card.add_layout(preset_row)
        self._preset_btn.clicked.connect(self._on_inject_preset)
        vl.addWidget(preset_card)

        replay_card = SettingsCard(
            "File Replay",
            "Load a plain-text file (one log-line body per line) and replay "
            "it at a chosen speed. EQ timestamps are added automatically.",
        )
        file_row = QHBoxLayout()
        self._replay_file_edit = ThemedLineEdit("No file selected")
        self._replay_file_edit.setReadOnly(True)
        self._replay_file_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        browse_btn = ThemedButton("Browse…", ThemedButton.VARIANT_SECONDARY)
        browse_btn.clicked.connect(self._on_browse_replay_file)
        file_row.addWidget(self._replay_file_edit)
        file_row.addWidget(browse_btn)
        replay_card.add_layout(file_row)

        speed_row = QHBoxLayout()
        speed_lbl = ThemedLabel("Speed:")
        self._speed_combo = ThemedComboBox()
        for label, _ in _SPEED_OPTIONS:
            self._speed_combo.addItem(label)
        self._speed_combo.setCurrentIndex(1)
        speed_row.addWidget(speed_lbl)
        speed_row.addWidget(self._speed_combo)
        speed_row.addStretch()
        replay_card.add_layout(speed_row)

        self._replay_progress = QProgressBar()
        self._replay_progress.setVisible(False)
        self._replay_progress.setTextVisible(True)
        self._replay_progress.setFixedHeight(16)
        replay_card.add_widget(self._replay_progress)

        replay_btn_row = QHBoxLayout()
        self._replay_start_btn = ThemedButton("▶  Start Replay", ThemedButton.VARIANT_PRIMARY)
        self._replay_start_btn.setEnabled(False)
        self._replay_stop_btn = ThemedButton("■  Stop Replay", ThemedButton.VARIANT_DANGER)
        self._replay_stop_btn.setEnabled(False)
        replay_btn_row.addWidget(self._replay_start_btn)
        replay_btn_row.addWidget(self._replay_stop_btn)
        replay_btn_row.addStretch()
        replay_card.add_layout(replay_btn_row)
        self._replay_start_btn.clicked.connect(self._on_start_replay)
        self._replay_stop_btn.clicked.connect(self._on_stop_replay)
        vl.addWidget(replay_card)

        feed_card = SettingsCard(
            "Live Feed",
            "Lines injected into the fake log file will appear here in real time.",
        )
        self._feed = QPlainTextEdit()
        self._feed.setReadOnly(True)
        self._feed.setMaximumBlockCount(_MAX_FEED_LINES)
        self._feed.setFixedHeight(220)
        feed_card.add_widget(self._feed)
        clear_feed_btn = ThemedButton("Clear Feed", ThemedButton.VARIANT_SECONDARY)
        clear_feed_btn.clicked.connect(self._feed.clear)
        feed_card.add_widget(clear_feed_btn)
        vl.addWidget(feed_card)

        vl.addStretch()
        return scroll

    def _build_auth_tab(self) -> QScrollArea:
        scroll, vl = self._make_tab_scroll()

        token_card = SettingsCard(
            "Access Token",
            "View or copy the JWT access token for the current session.",
        )
        token_row = QHBoxLayout()
        self._token_field = QLineEdit()
        self._token_field.setReadOnly(True)
        self._token_field.setPlaceholderText("Not authenticated")
        token_row.addWidget(self._token_field)

        self._reveal_btn = ThemedButton("Show", ThemedButton.VARIANT_SECONDARY)
        self._reveal_btn.clicked.connect(self._on_reveal_toggled)
        token_row.addWidget(self._reveal_btn)

        self._copy_btn = ThemedButton("Copy", ThemedButton.VARIANT_SECONDARY)
        self._copy_btn.clicked.connect(self._on_copy_token)
        token_row.addWidget(self._copy_btn)
        token_card.add_layout(token_row)

        self._expiry_lbl = ThemedLabel("", font_size=FontSize.SMALL, color_role=ColorRole.TEXT_MUTED)
        token_card.add_widget(self._expiry_lbl)
        vl.addWidget(token_card)

        vl.addStretch()
        self._token_visible = False
        self._refresh_token_display()
        return scroll

    def _build_app_tab(self) -> QScrollArea:
        scroll, vl = self._make_tab_scroll()

        wizard_card = SettingsCard(
            "Setup Wizard",
            "Reset the first-run flag so the setup wizard runs again on next launch.",
        )
        wizard_row = QHBoxLayout()
        wizard_lbl = ThemedLabel("Wizard completed flag", color_role=ColorRole.TEXT_SECONDARY)
        wizard_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._reset_wizard_btn = ThemedButton("Reset", ThemedButton.VARIANT_SECONDARY)
        self._reset_wizard_btn.clicked.connect(self._on_reset_wizard)
        wizard_row.addWidget(wizard_lbl)
        wizard_row.addWidget(self._reset_wizard_btn)
        wizard_card.add_layout(wizard_row)

        self._wizard_reset_lbl = ThemedLabel(
            "Wizard will run again on next launch.",
            font_size=FontSize.SMALL,
            color_role=ColorRole.SUCCESS,
        )
        self._wizard_reset_lbl.setVisible(False)
        wizard_card.add_widget(self._wizard_reset_lbl)
        vl.addWidget(wizard_card)

        vl.addStretch()
        return scroll

    def _build_widgets_tab(self) -> QScrollArea:
        scroll, vl = self._make_tab_scroll()

        search_card = SettingsCard(
            "Popup Search Bar",
            "Open the popup search bar. Type to filter the sample P99 zone list — "
            "suggestions appear above or below depending on where the popup is anchored.",
        )

        placeholder_row = QHBoxLayout()
        placeholder_lbl = ThemedLabel("Placeholder:")
        placeholder_lbl.setFixedWidth(90)
        self._search_placeholder_edit = ThemedLineEdit("Search zones…")
        self._search_placeholder_edit.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        placeholder_row.addWidget(placeholder_lbl)
        placeholder_row.addWidget(self._search_placeholder_edit)
        search_card.add_layout(placeholder_row)

        btn_row = QHBoxLayout()
        self._open_search_btn = ThemedButton("Open Search Bar", ThemedButton.VARIANT_PRIMARY)
        self._open_search_btn.clicked.connect(self._on_open_search_bar)
        btn_row.addWidget(self._open_search_btn)
        btn_row.addStretch()
        search_card.add_layout(btn_row)

        self._search_result_lbl = ThemedLabel(
            "No result yet.", font_size=FontSize.SMALL, color_role=ColorRole.TEXT_MUTED
        )
        search_card.add_widget(self._search_result_lbl)
        vl.addWidget(search_card)

        vl.addWidget(self._build_timer_card())
        vl.addWidget(self._build_value_picker_card())

        vl.addStretch()
        return scroll

    def _build_value_picker_card(self) -> SettingsCard:
        self._picker_items: Optional[list[PickerItem]] = None

        card = SettingsCard(
            "Value Picker",
            "Generic picker modal with text search, category filters, and list/grid view modes. "
            "Loaded from imglst.dat — browse EverQuest item icons.",
        )

        self._picker_result_lbl = ThemedLabel(
            "No item selected.", font_size=FontSize.SMALL, color_role=ColorRole.TEXT_MUTED
        )
        card.add_widget(self._picker_result_lbl)

        btn_row = QHBoxLayout()
        open_btn = ThemedButton("Open Picker", ThemedButton.VARIANT_PRIMARY)
        open_btn.clicked.connect(self._on_open_value_picker)
        btn_row.addWidget(open_btn)
        btn_row.addStretch()
        card.add_layout(btn_row)

        return card

    def _on_open_value_picker(self) -> None:
        if self._picker_items is None:
            self._picker_items = self._load_picker_items()
        cats = [CategoryFilter("Name Group", ["A – D", "E – L", "M – R", "S – Z"])]
        dlg = ValuePickerDialog(self._picker_items, cats, title="Select EQ Item", group_by="Name Group", parent=self)
        dlg.item_selected.connect(
            lambda item: self._picker_result_lbl.setText(f"Selected: {item.label}")
        )
        dlg.exec()

    def _load_picker_items(self) -> list[PickerItem]:
        dat_path = get_app_dir() / "resources" / "imglst.dat"
        img_dir = get_app_dir() / "resources" / "images"
        items: list[PickerItem] = []
        try:
            with dat_path.open(encoding="utf-8", errors="replace") as f:
                for line in f:
                    parts = line.strip().split("\t")
                    if len(parts) < 3:
                        continue
                    name, img_file = parts[1], parts[2]
                    img_path = img_dir / img_file
                    px = QPixmap(str(img_path)) if img_path.exists() else QPixmap()
                    sig = name
                    for prefix in ("The ", "An ", "A "):
                        if name.startswith(prefix):
                            sig = name[len(prefix):]
                            break
                    letter = sig[0].upper() if sig else "?"
                    if letter <= "D":
                        group = "A – D"
                    elif letter <= "L":
                        group = "E – L"
                    elif letter <= "R":
                        group = "M – R"
                    else:
                        group = "S – Z"
                    items.append(
                        PickerItem(id=img_file, label=name, pixmap=px, tags={"Name Group": group})
                    )
        except Exception:
            log.exception("Failed to load picker items from imglst.dat")
        return items

    def _build_timer_card(self) -> SettingsCard:
        card = SettingsCard(
            "Timer Windows",
            "Test the floating timer window system — add timers, open new windows, "
            "then drag bars between windows or to empty space.",
        )

        add_row = QHBoxLayout()
        name_lbl = ThemedLabel("Name:")
        name_lbl.setFixedWidth(42)
        self._timer_name_edit = ThemedLineEdit("Buff Name")
        self._timer_name_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        dur_lbl = ThemedLabel("Secs:")
        dur_lbl.setFixedWidth(38)
        self._timer_dur_edit = ThemedLineEdit("60")
        self._timer_dur_edit.setFixedWidth(60)
        self._add_timer_btn = ThemedButton("Add Timer", ThemedButton.VARIANT_PRIMARY)
        self._add_timer_btn.clicked.connect(self._on_add_timer)
        add_row.addWidget(name_lbl)
        add_row.addWidget(self._timer_name_edit)
        add_row.addWidget(dur_lbl)
        add_row.addWidget(self._timer_dur_edit)
        add_row.addWidget(self._add_timer_btn)
        card.add_layout(add_row)

        action_row = QHBoxLayout()
        new_win_btn = ThemedButton("New Window", ThemedButton.VARIANT_SECONDARY)
        new_win_btn.clicked.connect(self._on_new_timer_window)
        action_row.addWidget(new_win_btn)
        action_row.addStretch()
        card.add_layout(action_row)

        status_row = QHBoxLayout()
        self._timer_status_lbl = ThemedLabel(
            "", font_size=FontSize.SMALL, color_role=ColorRole.TEXT_MUTED
        )
        refresh_btn = ThemedButton("Refresh", ThemedButton.VARIANT_GHOST)
        refresh_btn.clicked.connect(self._refresh_timer_status)
        status_row.addWidget(self._timer_status_lbl)
        status_row.addStretch()
        status_row.addWidget(refresh_btn)
        card.add_layout(status_row)

        self._refresh_timer_status()
        return card

    # ── Signal wiring ──────────────────────────────────────────────────────────

    def _connect_signals(self) -> None:
        self._start_session_btn.clicked.connect(self._on_start_session)
        self._stop_session_btn.clicked.connect(self._on_stop_session)

        self._svc.session_started.connect(self._refresh_session_state)
        self._svc.session_stopped.connect(self._refresh_session_state)
        self._svc.line_injected.connect(self._on_line_injected)
        self._svc.replay_started.connect(self._on_replay_started)
        self._svc.replay_finished.connect(self._on_replay_finished)
        self._svc.replay_progress.connect(self._on_replay_progress)

    # ── Session handlers ───────────────────────────────────────────────────────

    @Slot()
    def _on_start_session(self) -> None:
        self._svc.start(self._parser_svc, character_name=self._char_name_edit.text())

    @Slot()
    def _on_stop_session(self) -> None:
        self._svc.stop()

    @Slot()
    def _refresh_session_state(self) -> None:
        active = self._svc.is_active
        self._char_name_edit.setReadOnly(active)
        self._start_session_btn.setEnabled(not active)
        self._stop_session_btn.setEnabled(active)
        self._manual_btn.setEnabled(active)
        self._preset_btn.setEnabled(active)
        self._replay_start_btn.setEnabled(active and self._replay_file_path is not None)
        if active:
            self._session_status_lbl.setText(
                f'✓  Session active — tailing fake log for character "{self._svc.character_name}"'
            )
            self._session_status_lbl.set_color_role(ColorRole.SUCCESS)
        else:
            self._session_status_lbl.setText("Session inactive")
            self._session_status_lbl.set_color_role(ColorRole.TEXT_MUTED)

    # ── Manual injection ───────────────────────────────────────────────────────

    @Slot()
    def _on_inject_manual(self) -> None:
        text = self._manual_edit.text().strip()
        if not text or not self._svc.is_active:
            return
        self._svc.inject_line(text)
        self._manual_edit.clear()

    # ── Preset injection ───────────────────────────────────────────────────────

    @Slot()
    def _on_inject_preset(self) -> None:
        name = self._preset_combo.currentText()
        if name and self._svc.is_active:
            self._svc.inject_preset(name)

    # ── File replay ────────────────────────────────────────────────────────────

    @Slot()
    def _on_browse_replay_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Log Replay File", "", "Text files (*.txt);;All files (*.*)"
        )
        if path:
            self._replay_file_path = Path(path)
            self._replay_file_edit.setText(path)
            self._replay_start_btn.setEnabled(self._svc.is_active)

    @Slot()
    def _on_start_replay(self) -> None:
        if not self._replay_file_path or not self._svc.is_active:
            return
        try:
            raw_lines = self._replay_file_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError as exc:
            log.error("Failed to read replay file: %s", exc)
            return
        lines = [ln for ln in raw_lines if ln.strip()]
        if not lines:
            return
        interval_ms = _SPEED_OPTIONS[self._speed_combo.currentIndex()][1]
        self._replay_progress.setValue(0)
        self._replay_progress.setMaximum(len(lines))
        self._svc.replay_lines(lines, interval_ms=interval_ms)

    @Slot()
    def _on_stop_replay(self) -> None:
        self._svc.stop_replay()

    # ── Live feed ──────────────────────────────────────────────────────────────

    @Slot(str)
    def _on_line_injected(self, raw: str) -> None:
        self._feed.appendPlainText(raw)
        sb = self._feed.verticalScrollBar()
        sb.setValue(sb.maximum())

    # ── Replay state callbacks ─────────────────────────────────────────────────

    @Slot()
    def _on_replay_started(self) -> None:
        self._replay_progress.setVisible(True)
        self._replay_start_btn.setEnabled(False)
        self._replay_stop_btn.setEnabled(True)

    @Slot()
    def _on_replay_finished(self) -> None:
        self._replay_stop_btn.setEnabled(False)
        self._replay_start_btn.setEnabled(self._svc.is_active and self._replay_file_path is not None)
        self._replay_progress.setVisible(False)

    @Slot(int, int)
    def _on_replay_progress(self, current: int, total: int) -> None:
        self._replay_progress.setValue(current)
        self._replay_progress.setFormat(f"{current} / {total} lines")

    # ── Access token helpers ───────────────────────────────────────────────────

    def _refresh_token_display(self) -> None:
        auth = registry.get(IAuthService)
        token = auth.get_access_token()
        has_token = token is not None
        self._reveal_btn.setEnabled(has_token)
        self._copy_btn.setEnabled(has_token)
        if not has_token:
            self._token_field.setText("")
            self._expiry_lbl.setText("")
            return
        if self._token_visible:
            self._token_field.setText(token)
        else:
            self._token_field.setText(f"{token[:10]}  •••••••••••••••••••••••  {token[-6:]}")
        expiry = _decode_jwt_exp(token)
        self._expiry_lbl.setText(f"Expires: {expiry}" if expiry else "")

    @Slot()
    def _on_reveal_toggled(self) -> None:
        self._token_visible = not self._token_visible
        self._reveal_btn.setText("Hide" if self._token_visible else "Show")
        self._refresh_token_display()

    @Slot()
    def _on_copy_token(self) -> None:
        token = registry.get(IAuthService).get_access_token()
        if token:
            QApplication.clipboard().setText(token)
            self._copy_btn.setText("✓ Copied")
            QTimer.singleShot(1_500, lambda: self._copy_btn.setText("Copy"))

    @Slot()
    def _on_reset_wizard(self) -> None:
        svc = registry.get(ISettingsService)
        svc.settings.setup_wizard_completed = False
        svc.save()
        self._reset_wizard_btn.setEnabled(False)
        self._wizard_reset_lbl.setVisible(True)

    # ── Search bar widget test ─────────────────────────────────────────────────

    @Slot()
    def _on_open_search_bar(self) -> None:
        placeholder = self._search_placeholder_edit.text() or "Search…"
        self._search_popup = PopupSearchBar(placeholder=placeholder)

        def on_text(t: str) -> None:
            t_low = t.lower()
            matches = [z for z in _SAMPLE_ZONES if t_low in z.lower()] if t else []
            self._search_popup.set_suggestions(matches)  # type: ignore[union-attr]

        self._search_popup.text_changed.connect(on_text)
        self._search_popup.submitted.connect(self._on_search_submitted)
        self._search_popup.show_saved()

    @Slot(str)
    def _on_search_submitted(self, value: str) -> None:
        self._search_result_lbl.setText(f'Submitted: "{value}"')
        self._search_result_lbl.set_color_role(ColorRole.ACCENT_PRIMARY)

    # ── Timer windows ──────────────────────────────────────────────────────────

    @Slot()
    def _on_add_timer(self) -> None:
        if self._timer_coord is None:
            return
        name = self._timer_name_edit.text().strip() or "Timer"
        try:
            duration = max(1, min(3600, int(self._timer_dur_edit.text())))
        except ValueError:
            duration = 60
        self._timer_coord.add_timer(name, duration)
        self._refresh_timer_status()

    @Slot()
    def _on_new_timer_window(self) -> None:
        if self._timer_coord is not None:
            self._timer_coord.open_window()
            self._refresh_timer_status()

    def _refresh_timer_status(self) -> None:
        if self._timer_coord is None:
            self._timer_status_lbl.setText("Timer coordinator not available.")
            return
        w = self._timer_coord.window_count
        t = self._timer_coord.total_timer_count
        self._timer_status_lbl.setText(
            f"{w} window{'s' if w != 1 else ''}, {t} timer{'s' if t != 1 else ''}"
        )
