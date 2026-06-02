"""AuthCoordinator — login, logout, and session-expiry handling."""
from __future__ import annotations


from PySide6.QtCore import Signal, Slot
from PySide6.QtWidgets import QApplication

from ui.coordinators.base import Coordinator


class AuthCoordinator(Coordinator):
    """Handles authentication state changes and keeps the sidebar user label in sync.

    Signals
    -------
    bring_to_foreground_requested():
        Emitted after a successful login so the main window can raise itself.
    hide_requested():
        Emitted before showing a login dialog so the main window hides first.
    """

    bring_to_foreground_requested = Signal()
    hide_requested = Signal()

    def __init__(self, auth, sidebar, bot_svc, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self._auth = auth
        self._sidebar = sidebar
        self._bot_svc = bot_svc

    def wire_up(self) -> None:
        if self._auth is None:
            return
        self._auth.session_expired.connect(self._on_session_expired)
        self._auth.logged_in.connect(self._on_logged_in)
        self._auth.logged_out.connect(self._on_logged_out)
        self._sidebar.logout_requested.connect(self._auth.logout)

    def init_state(self) -> None:
        """Sync sidebar user label with the current auth state."""
        if self._auth and self._auth.is_authenticated() and self._auth._username:
            self._sidebar.set_user(self._auth._username)

    # ── Slots ──────────────────────────────────────────────────────────────────

    @Slot()
    def _on_logged_in(self) -> None:
        if self._auth and self._auth._username:
            self._sidebar.set_user(self._auth._username)
        self._bot_svc.connect_bot()
        self.bring_to_foreground_requested.emit()

    @Slot()
    def _on_logged_out(self) -> None:
        self._sidebar.clear_user()
        self._bot_svc.disconnect_bot()
        self.hide_requested.emit()
        self._show_login_dialog()

    @Slot()
    def _on_session_expired(self) -> None:
        self.hide_requested.emit()
        self._show_login_dialog()

    def _show_login_dialog(self) -> None:
        from PySide6.QtWidgets import QDialog  # noqa: PLC0415
        from ui.login_dialog import LoginDialog  # noqa: PLC0415
        dialog = LoginDialog(self._auth)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            QApplication.quit()
