"""Windows Action Center toast notification helper."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Callable, Optional

from PySide6.QtCore import QObject, Signal

try:
    from win11toast import notify as _notify  # type: ignore[import-untyped]
    from winrt.windows.ui.notifications import ToastActivatedEventArgs  # type: ignore[import-untyped]
    _AVAILABLE = True
except ImportError:
    _AVAILABLE = False

log = logging.getLogger(__name__)

# Must match set_app_user_model_id() in main.py and the installer registry entry.
_APP_ID = "com.gravitynexus.app"
_BTN_CONFIRM = {"activationType": "foreground", "arguments": "confirm", "content": ""}
_BTN_DISMISS = {"activationType": "foreground", "arguments": "dismiss", "content": "Dismiss"}


def _is_dismissed(args) -> bool:
    """Return True if the user clicked Dismiss rather than the action button."""
    if isinstance(args, dict):
        return args.get("arguments") == "dismiss"
    return "dismiss" in str(args).lower()


def _register_aumid(icon_path: Path) -> None:
    """Write AUMID to HKCU so foreground activation works without the installer.

    The installer registers under HKLM (takes precedence); this covers dev runs.
    """
    try:
        import winreg
        key_path = rf"Software\Classes\AppUserModelId\{_APP_ID}"
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_WRITE) as key:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, "Gravity Nexus")
            if icon_path.exists():
                winreg.SetValueEx(key, "IconUri", 0, winreg.REG_SZ, str(icon_path))
    except Exception:
        log.debug("Could not register AUMID in HKCU", exc_info=True)


class TrayNotifier(QObject):
    """Shows Windows Action Center notifications with action buttons.

    win11toast callbacks fire on a background thread; Qt signals route them
    safely back to the main thread via automatic queued connections.
    """

    download_requested = Signal(str, str)  # (version, url)
    install_requested = Signal(str)        # (installer_path,)

    def __init__(self, icon_path: Path, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._icon = str(icon_path) if icon_path.exists() else None
        self._notifications: list = []  # keep notification objects alive until dismissed
        if _AVAILABLE:
            _register_aumid(icon_path)

    @property
    def available(self) -> bool:
        return _AVAILABLE

    def show_update_available(self, version: str, url: str) -> None:
        if not _AVAILABLE:
            return

        def _on_click(args) -> None:
            if not _is_dismissed(args):
                self.download_requested.emit(version, url)

        self._show(
            f"Update available: v{version}",
            "Download in the background and install when ready.",
            on_click=_on_click,
            buttons=[{**_BTN_CONFIRM, "content": "Update Now"}, _BTN_DISMISS],
        )

    def show_update_ready(self, version: str, path: str) -> None:
        if not _AVAILABLE:
            return

        def _on_click(args) -> None:
            if not _is_dismissed(args):
                self.install_requested.emit(path)

        self._show(
            f"v{version} is ready to install",
            "The app will close and the installer will run.",
            on_click=_on_click,
            buttons=[{**_BTN_CONFIRM, "content": "Restart & Install"}, {**_BTN_DISMISS, "content": "Later"}],
        )

    def _show(self, title: str, body: str, on_click: Optional[Callable] = None, **kwargs) -> None:
        try:
            notification = _notify(title, body, icon=self._icon, app_id=_APP_ID, duration="long", **kwargs)
            if on_click is not None and notification is not None:
                def _handler(_, event) -> None:
                    try:
                        e = ToastActivatedEventArgs._from(event)
                        on_click({"arguments": e.arguments})
                    except Exception:
                        log.exception("Notification activated handler error")
                notification.add_activated(_handler)
                self._notifications.append(notification)
        except Exception:
            log.exception("Failed to show tray notification")
