"""UpdateService — checks GitHub Releases for new versions and manages installation."""
from __future__ import annotations

import logging
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Optional

import requests

from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot

from _version import __version__

log = logging.getLogger(__name__)

_GITHUB_REPO = "https://api.github.com/repos/GravityGuild/gravity_nexus"
_RELEASES_LATEST = f"{_GITHUB_REPO}/releases/latest"
_RELEASES_LIST = f"{_GITHUB_REPO}/releases"
_USER_AGENT = f"GravityNexus/{__version__}"
_GH_HEADERS = {
    "User-Agent": _USER_AGENT,
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

_PRE_RANK = {"alpha": 0, "beta": 1, "rc": 2}


def _parse_version(v: str) -> tuple:
    """Parse a semver string into a comparable tuple.

    Pre-releases sort below their stable counterpart: 1.0.0 > 1.0.0-beta > 1.0.0-alpha.
    A newer base version always wins: 1.0.1-alpha > 1.0.0.
    """
    v = v.lstrip("v")
    if "-" in v:
        base, pre_part = v.split("-", 1)
        numeric = tuple(int(x) for x in base.split("."))
        tokens = pre_part.split(".")
        pre_type = tokens[0].lower()
        pre_num = int(tokens[1]) if len(tokens) > 1 and tokens[1].isdigit() else 0
        pre_rank = _PRE_RANK.get(pre_type, -1)
        return numeric + (0, pre_rank, pre_num)
    return tuple(int(x) for x in v.split(".")) + (1, 0, 0)


class _UpdateCheckerThread(QThread):
    """Background thread: fetches the latest release from GitHub and compares versions."""

    result = Signal(str, str)  # (version, download_url)
    no_update = Signal()
    error = Signal(str)

    def __init__(self, channel: str, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._channel = channel

    def run(self) -> None:
        try:
            if self._channel == "pre-release":
                resp = requests.get(_RELEASES_LIST, headers=_GH_HEADERS, timeout=15)
                resp.raise_for_status()
                releases = resp.json()
                if not releases:
                    self.error.emit("No releases found on GitHub")
                    return
                data = releases[0]
            else:
                resp = requests.get(_RELEASES_LATEST, headers=_GH_HEADERS, timeout=15)
                resp.raise_for_status()
                data = resp.json()

            tag = data.get("tag_name", "")
            latest = tag.lstrip("v")
            if not latest:
                self.error.emit("Invalid version in GitHub release response")
                return

            try:
                latest_tuple = _parse_version(latest)
                current_tuple = _parse_version(__version__)
            except (ValueError, AttributeError) as exc:
                self.error.emit(f"Version parse error: {exc}")
                return

            if latest_tuple <= current_tuple:
                self.no_update.emit()
                return

            download_url = ""
            for asset in data.get("assets", []):
                name = asset.get("name", "")
                if name.startswith("GravityNexus_Setup_") and name.endswith(".exe"):
                    download_url = asset.get("browser_download_url", "")
                    break

            if not download_url:
                self.error.emit(f"No Windows installer asset found for release {latest}")
                return

            self.result.emit(latest, download_url)

        except requests.RequestException as exc:
            self.error.emit(f"Network error during update check: {exc}")
        except Exception as exc:  # noqa: BLE001
            self.error.emit(f"Update check failed: {exc}")


class _UpdateDownloaderThread(QThread):
    """Background thread: streams installer download from a GitHub asset URL."""

    progress = Signal(int)  # 0–100
    done = Signal(str)      # absolute path to installer
    error = Signal(str)

    def __init__(
        self,
        version: str,
        download_url: str,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self._version = version
        self._download_url = download_url

    def run(self) -> None:
        try:
            dest_dir = Path(tempfile.gettempdir()) / "gravity_nexus_update"
            dest_dir.mkdir(exist_ok=True)
            dest = dest_dir / f"GravityNexus_Setup_{self._version}.exe"

            for old in dest_dir.glob("GravityNexus_Setup_*.exe"):
                if old != dest:
                    try:
                        old.unlink()
                    except OSError:
                        pass

            resp = requests.get(
                self._download_url,
                headers={"User-Agent": _USER_AGENT},
                stream=True,
                timeout=120,
            )
            resp.raise_for_status()

            total = int(resp.headers.get("Content-Length", 0))
            downloaded = 0

            with dest.open("wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total > 0:
                            self.progress.emit(int(downloaded * 100 / total))

            self.progress.emit(100)
            self.done.emit(str(dest))

        except requests.RequestException as exc:
            self.error.emit(f"Download failed: {exc}")
        except OSError as exc:
            self.error.emit(f"File error during download: {exc}")
        except Exception as exc:  # noqa: BLE001
            self.error.emit(f"Unexpected download error: {exc}")


class UpdateService(QObject):
    """Manages application update checking and installation via GitHub Releases.

    Lifecycle:
        1. ``start()`` — call after the main window is visible; runs a background
           check immediately if ``check_for_updates`` is enabled in settings.
        2. ``check_for_updates()`` — fires ``_UpdateCheckerThread`` immediately.
        3. ``download_update(version, download_url)`` — fires ``_UpdateDownloaderThread``.
        4. ``install_and_restart(path)`` — launches installer silently then emits
           ``restart_requested`` so the composition root can call
           ``window.force_quit()``.
        5. ``shutdown()`` — stop all background threads on app close.
    """

    update_available = Signal(str, str)   # (version, download_url)
    download_started = Signal(str)        # (version,)
    update_downloaded = Signal(str, str)  # (version, installer_path)
    download_progress = Signal(int)       # 0–100
    update_status = Signal(str)
    update_error = Signal(str)
    restart_requested = Signal()

    def __init__(self, settings_svc) -> None:
        super().__init__()
        self._settings_svc = settings_svc
        self._checker: Optional[_UpdateCheckerThread] = None
        self._downloader: Optional[_UpdateDownloaderThread] = None
        self._periodic_timer: Optional[QTimer] = None
        self._downloading_version: str = ""
        self._downloading_url: str = ""

    # ── Public API ─────────────────────────────────────────────────────────────

    def start(self) -> None:
        """Re-surface any pending installer, check on startup, then schedule periodic checks."""
        general = self._settings_svc.settings.general

        # Re-surface any previously downloaded installer that hasn't been applied yet.
        if general.pending_installer_path and general.pending_installer_version:
            path = Path(general.pending_installer_path)
            if path.exists() and _parse_version(__version__) < _parse_version(general.pending_installer_version):
                _v, _p = general.pending_installer_version, str(path)
                # Defer until the event loop is running so win11toast fires in the right context.
                QTimer.singleShot(0, lambda: self.update_downloaded.emit(_v, _p))
            else:
                general.pending_installer_path = ""
                general.pending_installer_version = ""
                self._settings_svc.save()

        # Re-surface a previously found update that the user hasn't downloaded yet.
        if (
            general.available_update_version
            and general.available_update_url
            and _parse_version(general.available_update_version) > _parse_version(__version__)
        ):
            _v, _u = general.available_update_version, general.available_update_url
            QTimer.singleShot(0, lambda: self.update_available.emit(_v, _u))

        if not general.check_for_updates:
            return

        self.check_for_updates()

        interval_ms = general.update_check_interval_hours * 3600 * 1000
        self._periodic_timer = QTimer(self)
        self._periodic_timer.setInterval(interval_ms)
        self._periodic_timer.timeout.connect(self.check_for_updates)
        self._periodic_timer.start()
        log.debug("Periodic update checks scheduled every %d hours", general.update_check_interval_hours)

    def check_for_updates(self) -> None:
        """Immediately trigger an update check. No-op if one is already running."""
        if self._checker is not None:
            return

        channel = self._settings_svc.settings.general.update_channel
        log.info("Checking for updates via GitHub (channel: %s, current: v%s)", channel, __version__)

        self._checker = _UpdateCheckerThread(channel=channel, parent=self)
        self._checker.result.connect(self._on_update_found)
        self._checker.no_update.connect(self._on_no_update)
        self._checker.error.connect(self._on_check_error)
        self._checker.finished.connect(self._on_checker_finished)
        self._checker.start()

    def download_update(self, version: str, download_url: str) -> None:
        """Start downloading the installer for *version* from *download_url*."""
        if self._downloader is not None:
            self.download_started.emit(version)
            return

        general = self._settings_svc.settings.general
        general.available_update_version = ""
        general.available_update_url = ""
        self._settings_svc.save()

        self._downloading_version = version
        self._downloading_url = download_url
        log.info("Downloading update v%s", version)
        self.download_started.emit(version)
        self.update_status.emit(f"Downloading v{version}…")

        self._downloader = _UpdateDownloaderThread(version, download_url, parent=self)
        self._downloader.progress.connect(self.download_progress)
        self._downloader.done.connect(lambda path: self._on_download_done(version, path))
        self._downloader.error.connect(self._on_download_error)
        self._downloader.finished.connect(self._on_downloader_finished)
        self._downloader.start()

    def install_and_restart(self, installer_path: str) -> None:
        """Save settings, launch the installer silently, then signal force-quit."""
        log.info("Launching installer: %s", installer_path)
        general = self._settings_svc.settings.general
        general.pending_installer_path = ""
        general.pending_installer_version = ""
        self._settings_svc.save()

        flags = 0
        if sys.platform == "win32":
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP

        try:
            subprocess.Popen(
                [installer_path, "/SILENT", "/NORESTART"],
                creationflags=flags,
            )
        except OSError as exc:
            log.error("Failed to launch installer: %s", exc)
            self.update_error.emit(f"Could not launch installer: {exc}")
            return

        self.restart_requested.emit()

    def shutdown(self) -> None:
        """Stop all background threads before the application exits."""
        if self._periodic_timer is not None:
            self._periodic_timer.stop()
        if self._checker is not None:
            self._checker.quit()
            self._checker.wait(2000)
        if self._downloader is not None:
            self._downloader.quit()
            self._downloader.wait(2000)

    # ── Internal slots ─────────────────────────────────────────────────────────

    @Slot(str, str)
    def _on_update_found(self, version: str, download_url: str) -> None:
        general = self._settings_svc.settings.general

        # If this version is already downloaded and ready, don't overwrite the
        # "Restart & Install" state with a new "Update available" prompt.
        if (
            general.pending_installer_version == version
            and general.pending_installer_path
            and Path(general.pending_installer_path).exists()
        ):
            log.info("Update v%s already downloaded — skipping update_available", version)
            self._record_check_timestamp()
            self.update_status.emit(f"v{version} ready to install")
            return

        log.info("Update available: v%s", version)
        general.available_update_version = version
        general.available_update_url = download_url
        self._record_check_timestamp()
        self.update_available.emit(version, download_url)
        self.update_status.emit(f"Update available: v{version}")

    @Slot()
    def _on_no_update(self) -> None:
        log.info("No update available (current: v%s)", __version__)
        general = self._settings_svc.settings.general
        general.available_update_version = ""
        general.available_update_url = ""
        self._record_check_timestamp()
        self.update_status.emit(f"Up to date (v{__version__})")

    @Slot(str)
    def _on_check_error(self, msg: str) -> None:
        log.warning("Update check error: %s", msg)
        self.update_error.emit(msg)
        self.update_status.emit("Update check failed")

    @Slot(str, str)
    def _on_download_done(self, version: str, path: str) -> None:
        log.info("Update downloaded: v%s → %s", version, path)
        general = self._settings_svc.settings.general
        general.pending_installer_path = path
        general.pending_installer_version = version
        self._settings_svc.save()
        self.update_downloaded.emit(version, path)
        self.update_status.emit(f"v{version} ready to install")

    @Slot(str)
    def _on_download_error(self, msg: str) -> None:
        log.error("Download error: %s", msg)
        self.update_error.emit(msg)
        self.update_status.emit("Download failed")
        if self._downloading_version and self._downloading_url:
            self.update_available.emit(self._downloading_version, self._downloading_url)

    @Slot()
    def _on_checker_finished(self) -> None:
        if self._checker is not None:
            self._checker.deleteLater()
            self._checker = None

    @Slot()
    def _on_downloader_finished(self) -> None:
        if self._downloader is not None:
            self._downloader.deleteLater()
            self._downloader = None
        self._downloading_version = ""
        self._downloading_url = ""

    def _record_check_timestamp(self) -> None:
        self._settings_svc.settings.general.last_update_check_timestamp = time.time()
        self._settings_svc.save()
