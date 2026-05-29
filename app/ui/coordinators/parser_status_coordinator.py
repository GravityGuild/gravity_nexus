"""ParserStatusCoordinator — parser lifecycle and character state → status bar."""
from __future__ import annotations

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import QApplication

from ui.coordinators.base import Coordinator


class ParserStatusCoordinator(Coordinator):
    """Wires parser events to the status bar, general page, and advanced page."""

    def __init__(
        self,
        parser_svc,   # noqa: ANN001
        settings_svc, # noqa: ANN001
        status_bar,   # noqa: ANN001
        general_page, # noqa: ANN001
        advanced_page,# noqa: ANN001
        mock_provider,# noqa: ANN001
        stack,        # noqa: ANN001
        parent=None,  # noqa: ANN001
    ) -> None:
        super().__init__(parent)
        self._parser_svc = parser_svc
        self._svc = settings_svc
        self._status_bar = status_bar
        self._general_page = general_page
        self._advanced_page = advanced_page
        self._mock_provider = mock_provider
        self._stack = stack

    def wire_up(self) -> None:
        self._parser_svc.status_changed.connect(self._on_status_changed)
        self._parser_svc.active_file_changed.connect(self._on_active_file_changed)
        self._parser_svc.character_entered_game.connect(self._on_character_entered_game)
        self._parser_svc.character_at_select.connect(self._on_character_at_select)
        self._parser_svc.character_offline.connect(self._on_character_offline)

        self._general_page.start_parser_requested.connect(self._on_start_parser_requested)
        self._advanced_page.start_parser_requested.connect(self._on_sidebar_start_parser)
        self._advanced_page.stop_parser_requested.connect(self._parser_svc.stop)

        app = QApplication.instance()
        if app is not None:
            app.applicationStateChanged.connect(self._on_app_state_changed)

    # ── Public ─────────────────────────────────────────────────────────────────

    def on_game_crashed(self) -> None:
        self._status_bar.set_character("")
        self._status_bar.set_character_state("offline")

    # ── Slots ──────────────────────────────────────────────────────────────────

    @Slot(object)
    def _on_app_state_changed(self, state) -> None:  # noqa: ANN001
        if not self._svc.settings.general.reduce_update_rate_in_background:
            return
        background = state != Qt.ApplicationState.ApplicationActive
        self._parser_svc.set_background_mode(background)
        self._mock_provider.set_update_interval(10_000 if background else 2_000)

    def _on_start_parser_requested(self, log_directory: str) -> None:
        self._parser_svc.start(log_directory)

    def _on_sidebar_start_parser(self) -> None:
        directory = self._svc.settings.general.log_directory
        if directory:
            self._parser_svc.start(directory)
        else:
            self._stack.setCurrentIndex(0)

    def _on_active_file_changed(self, character: str) -> None:
        self._status_bar.set_parser_running(True, self._parser_svc.active_log_filename)
        self._status_bar.set_character(character)
        self._advanced_page.set_parser_status(True, character)
        self._general_page.update_parser_status(True, character)

    def _on_status_changed(self, status: str) -> None:
        if status == "running":
            return
        self._status_bar.set_parser_running(False)
        self._status_bar.set_character("")
        self._status_bar.set_character_state("offline")
        self._advanced_page.set_parser_status(False)
        self._general_page.update_parser_status(False)

    @Slot()
    def _on_character_entered_game(self) -> None:
        self._status_bar.set_character(self._parser_svc.active_character)
        self._status_bar.set_character_state("in_game")

    @Slot()
    def _on_character_at_select(self) -> None:
        self._status_bar.set_character(self._parser_svc.active_character)
        self._status_bar.set_character_state("at_select")

    @Slot()
    def _on_character_offline(self) -> None:
        self._status_bar.set_character("")
        self._status_bar.set_character_state("offline")
