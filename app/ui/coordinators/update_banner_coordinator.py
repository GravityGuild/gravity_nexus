"""UpdateBannerCoordinator — wires UpdateService signals to the UpdateBanner widget."""
from __future__ import annotations

import logging

from PySide6.QtCore import Slot

from ui.coordinators.base import Coordinator
from ui.widgets.update_banner import UpdateBanner

log = logging.getLogger(__name__)


class UpdateBannerCoordinator(Coordinator):
    """Connects update service events to the banner and routes user actions back."""

    def __init__(self, update_svc, banner: UpdateBanner, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self._update_svc = update_svc
        self._banner     = banner
        self._dismissed_version: str = ""

    def wire_up(self) -> None:
        self._update_svc.update_available.connect(self._on_available)
        self._update_svc.download_started.connect(self._banner.show_downloading)
        self._update_svc.download_progress.connect(self._banner.set_progress)
        self._update_svc.update_downloaded.connect(self._on_downloaded)
        self._banner.update_now_clicked.connect(self._on_update_now)
        self._banner.install_clicked.connect(self._update_svc.install_and_restart)
        self._banner.dismissed.connect(self._on_dismissed)

    # ── Slots ──────────────────────────────────────────────────────────────────

    @Slot(str, str)
    def _on_available(self, version: str, url: str) -> None:
        if version == self._dismissed_version:
            return
        log.debug("UpdateBannerCoordinator: showing available banner for v%s", version)
        self._banner.show_available(version, url)

    @Slot(str, str)
    def _on_downloaded(self, version: str, path: str) -> None:
        log.debug("UpdateBannerCoordinator: showing ready banner for v%s", version)
        self._dismissed_version = ""
        self._banner.show_ready(version, path)

    @Slot(str, str)
    def _on_update_now(self, version: str, url: str) -> None:
        self._update_svc.download_update(version, url)

    @Slot()
    def _on_dismissed(self) -> None:
        self._dismissed_version = self._banner._version  # noqa: SLF001
        self._banner.hide_banner()
