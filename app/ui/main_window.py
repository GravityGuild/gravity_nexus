"""MainWindow — frameless application shell.

Layout::

    ┌─ TitleBar (44px) ────────────────────────────────────────┐
    │ ┌─ Sidebar (240px) ─┐ ┌─ QStackedWidget ───────────────┐ │
    │ │                   │ │  Pages (scrollable)             │ │
    │ │                   │ │                                 │ │
    │ │  Navigation       │ │  SettingsCards                  │ │
    │ │  Status           │ │  OverlayPreview                 │ │
    │ └───────────────────┘ └─────────────────────────────────┘ │
    ├─ StatusBar (28px) ───────────────────────────────────────┤
    └──────────────────────────────────────────────────────────┘
"""
from __future__ import annotations

import sys
from typing import Optional

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from core.registry import registry
from services.fake_log_service import FakeLogService
from services.mock_data_provider import MockDataProvider
from services.protocols import IGravityBotService, ILogParserService, ISettingsService, IUpdateService
from ui.coordinators.auth_coordinator import AuthCoordinator
from ui.coordinators.base import Coordinator
from ui.coordinators.dkp_lookup_coordinator import DkpLookupCoordinator
from ui.coordinators.item_search_coordinator import ItemSearchCoordinator
from ui.coordinators.parser_status_coordinator import ParserStatusCoordinator
from ui.coordinators.raid_submit_coordinator import RaidSubmitCoordinator
from ui.coordinators.timer_coordinator import TimerCoordinator
from ui.coordinators.toolbar_coordinator import ToolbarCoordinator
from ui.coordinators.who_lookup_coordinator import WhoLookupCoordinator
from ui.coordinators.update_banner_coordinator import UpdateBannerCoordinator
from ui.coordinators.who_tell_coordinator import WhoTellCoordinator
from ui.overlays.positioning_overlay_manager import PositioningOverlayManager
from utils.resource_utils import get_asset
from ui.pages import (
    AboutPage,
    AdvancedPage,
    AppearancePage,
    DevToolsPage,
    FeatureFlagsPage,
    GeneralPage,
    GravityBotPage,
    NotificationsPage,
    OverlaysPage,
    PageConfig,
    ParsingPage,
    RaidToolsPage,
    TimerPage,
    ToolbarPage,
)
from ui.widgets.icon_label import AppIcon
from ui.widgets.update_banner import UpdateBanner
from ui.sidebar import Sidebar
from ui.statusbar import StatusBar
from ui.titlebar import TitleBar


class MainWindow(QWidget):
    """Application main window — frameless with translucent drop shadow."""

    def __init__(
        self,
        auth=None,      # AuthManager | None
        api=None,       # ApiClient | None
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._auth = auth
        self._api = api
        self._svc = registry.get(ISettingsService)
        self._mock_provider = MockDataProvider(update_interval_ms=2000)
        self._parser_svc = registry.get(ILogParserService)
        self._bot_svc = registry.get(IGravityBotService)
        self._fake_log_svc = FakeLogService(self)
        self._positioning_manager = PositioningOverlayManager(self._svc)
        self._timer_coord = TimerCoordinator(self)
        self._quitting: bool = False

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumSize(1100, 720)
        self.resize(1280, 820)
        self.setWindowTitle("Gravity Nexus")

        icon_path = get_asset("icons/full_logo.ico")
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self._build_ui()
        self._build_coordinators()
        self._connect_signals()
        self._auth_coord.init_state()
        self._restore_geometry()

        self._mock_provider.start()

    # ── UI construction ────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._content = QWidget()
        self._content.setObjectName("AppContent")
        content_layout = QVBoxLayout(self._content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        self._title_bar = TitleBar(self)
        content_layout.addWidget(self._title_bar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self._sidebar = Sidebar()
        self._update_banner = UpdateBanner()
        self._sidebar.set_update_banner(self._update_banner)
        body.addWidget(self._sidebar)

        self._stack = QStackedWidget()
        body.addWidget(self._stack)

        content_layout.addLayout(body, stretch=1)

        self._status_bar = StatusBar()
        content_layout.addWidget(self._status_bar)

        outer.addWidget(self._content)
        self._populate_pages()

    def _populate_pages(self) -> None:
        self._general_page = GeneralPage()
        self._raid_tools_page = RaidToolsPage()
        self._overlays_page = OverlaysPage(self._mock_provider)
        self._toolbar_page = ToolbarPage()
        self._timer_page = TimerPage()
        self._parsing_page = ParsingPage()
        self._advanced_page = AdvancedPage()

        configs: list[PageConfig] = [
            PageConfig("General", AppIcon.HOME, lambda: self._general_page),
            PageConfig("Raid Tools", AppIcon.WRENCH, lambda: self._raid_tools_page),
            PageConfig("Overlays", AppIcon.MONITOR_DASHBOARD, lambda: self._overlays_page),
            PageConfig("Quick Toolbar", AppIcon.COG_OUTLINE, lambda: self._toolbar_page, feature_flag="quick_toolbar"),
            PageConfig("Timers", AppIcon.CLOCK_OUTLINE, lambda: self._timer_page),
            PageConfig("Parsing", AppIcon.APPLICATION_BRACKETS, lambda: self._parsing_page, dev_only=True),
            PageConfig("Notifications", AppIcon.BELL, NotificationsPage, feature_flag="notifications_page"),
            PageConfig("Appearance", AppIcon.PALETTE, AppearancePage),
            PageConfig("Advanced", AppIcon.HAMMER_WRENCH, lambda: self._advanced_page),
            PageConfig("Gravity Bot", AppIcon.ROBOT, GravityBotPage, dev_only=True),
            PageConfig("Dev Tools", AppIcon.TEST_TUBE, lambda: DevToolsPage(self._fake_log_svc, self._timer_coord), dev_only=True),
            PageConfig("Feature Flags", AppIcon.CODE_BRACES, FeatureFlagsPage, dev_only=True),
            PageConfig("About", AppIcon.INFORMATION, AboutPage),
        ]

        self._toolbar_page_index = next(
            i for i, cfg in enumerate(configs) if cfg.label == "Quick Toolbar"
        )

        for cfg in configs:
            self._stack.addWidget(cfg.factory())
        self._sidebar.set_page_configs(configs)

    # ── Coordinators ──────────────────────────────────────────────────────────

    def _build_coordinators(self) -> None:
        self._auth_coord = AuthCoordinator(self._auth, self._sidebar, self._bot_svc, self)
        self._auth_coord.bring_to_foreground_requested.connect(self.bring_to_foreground)
        self._auth_coord.hide_requested.connect(self.hide)

        self._parser_status_coord = ParserStatusCoordinator(
            self._parser_svc, self._svc, self._status_bar,
            self._general_page, self._advanced_page, self._mock_provider,
            self._stack, self,
        )

        update_svc = registry.get(IUpdateService)
        self._coordinators: list[Coordinator] = [
            self._auth_coord,
            self._parser_status_coord,
            UpdateBannerCoordinator(update_svc, self._update_banner, self),
            RaidSubmitCoordinator(self._parser_svc, self._bot_svc, self._svc, self),
            WhoLookupCoordinator(self._parser_svc, self._svc, self),
            WhoTellCoordinator(self._parser_svc, self._bot_svc, self._svc, self),
            ItemSearchCoordinator(self._parser_svc, self._svc, self),
            DkpLookupCoordinator(self._parser_svc, self._bot_svc, self._svc, self),
            self._timer_coord,
        ]
        self._toolbar_coord = ToolbarCoordinator(self._svc, self._positioning_manager, self)
        self._coordinators.append(self._toolbar_coord)

    # ── Signals ────────────────────────────────────────────────────────────────

    def _connect_signals(self) -> None:
        self._sidebar.page_requested.connect(self._stack.setCurrentIndex)

        for c in self._coordinators:
            c.wire_up()

        self._bot_svc.connected_changed.connect(self._status_bar.set_grav_bot_connected)
        self._status_bar.set_grav_bot_connected(self._bot_svc.is_connected)

        self._overlays_page.position_overlays_requested.connect(self._positioning_manager.on_requested)
        self._overlays_page.cancel_position_overlays_requested.connect(self._positioning_manager.cancel)
        self._overlays_page.position_single_overlay_requested.connect(self._positioning_manager.show_single)
        self._overlays_page.save_single_overlay_requested.connect(self._positioning_manager.save_single)
        self._overlays_page.cancel_single_overlay_requested.connect(self._positioning_manager.cancel_single)
        self._overlays_page.opacity_changed.connect(self._on_overlay_opacity_changed)
        self._positioning_manager.set_all_closed_callback(self._overlays_page.reset_positioning_button)
        self._positioning_manager.set_single_dismissed_callback(self._overlays_page.on_single_overlay_dismissed)

        self._timer_page.settings_changed.connect(self._timer_coord.apply_settings)

        self._toolbar_page.toggle_toolbar_requested.connect(self._toolbar_coord.toggle)
        self._toolbar_page.orientation_changed.connect(self._toolbar_coord.apply_orientation)
        self._toolbar_page.scale_changed.connect(self._toolbar_coord.apply_scale)
        self._toolbar_page.buttons_changed.connect(self._toolbar_coord.apply_button_keys)
        self._toolbar_coord.visibility_changed.connect(self._toolbar_page.set_toolbar_visible)
        self._toolbar_page.set_toolbar_visible(self._toolbar_coord.is_visible)
        self._toolbar_page.refresh_available_actions()

    # ── Overlay opacity ────────────────────────────────────────────────────────

    @Slot(float)
    def _on_overlay_opacity_changed(self, opacity: float) -> None:
        for c in self._coordinators:
            c.set_overlay_opacity(opacity)
        for w in self._positioning_manager.active_overlays:
            try:
                w.set_overlay_opacity(opacity)
            except RuntimeError:
                pass

    # ── Public API ─────────────────────────────────────────────────────────────

    @Slot()
    def on_game_crashed(self) -> None:
        """EQ exited without a clean disconnect — clear character name and state."""
        self._parser_status_coord.on_game_crashed()

    # ── Geometry persistence ───────────────────────────────────────────────────

    def _restore_geometry(self) -> None:
        geom = self._svc.settings.window_geometry
        if geom:
            self.restoreGeometry(geom)

    def force_quit(self) -> None:
        """Perform a real application quit regardless of the minimize-to-tray setting."""
        self._quitting = True
        self.close()

    def closeEvent(self, event) -> None:  # noqa: ANN001
        if not self._quitting and self._svc.settings.general.minimize_to_tray:
            event.ignore()
            self.hide()
            tray: Optional[QSystemTrayIcon] = QApplication.instance().property("tray_icon")
            if tray and tray.supportsMessages():
                tray.showMessage(
                    "Gravity Nexus",
                    "Running in the system tray. Double-click the icon to restore.",
                    QSystemTrayIcon.MessageIcon.Information,
                    3000,
                )
            return

        self._mock_provider.stop()
        self._parser_svc.stop()
        self._bot_svc.shutdown()
        self._fake_log_svc.stop()
        if registry.is_registered(IUpdateService):
            registry.get(IUpdateService).shutdown()
        if self._api is not None:
            self._api.close()
        for c in self._coordinators:
            c.shutdown()
        self._svc.settings.window_geometry = bytes(self.saveGeometry())
        self._svc.save()
        super().closeEvent(event)
        QApplication.quit()

    # ── Window state / native resize+snap ─────────────────────────────────────

    def bring_to_foreground(self) -> None:
        """Show, un-minimize, and forcefully activate the window.

        On Windows, SetForegroundWindow is gated by focus-stealing prevention
        and silently fails when another process owns the foreground (e.g. the
        browser after OAuth).  AttachThreadInput grants our thread the same
        activation rights as the current foreground thread, making the call
        reliable regardless of which app the user was in.
        """
        self.show()
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()
        if sys.platform == "win32":
            import ctypes
            user32 = ctypes.windll.user32
            hwnd = int(self.winId())
            fg_hwnd = user32.GetForegroundWindow()
            fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None)
            my_tid = ctypes.windll.kernel32.GetCurrentThreadId()
            if fg_tid and fg_tid != my_tid:
                user32.AttachThreadInput(fg_tid, my_tid, True)
                user32.BringWindowToTop(hwnd)
                user32.SetForegroundWindow(hwnd)
                user32.AttachThreadInput(fg_tid, my_tid, False)
            else:
                user32.SetForegroundWindow(hwnd)

    def showEvent(self, event) -> None:  # noqa: ANN001
        super().showEvent(event)
        if sys.platform == "win32" and not hasattr(self, "_win32_frame_applied"):
            self._win32_frame_applied = True
            self._apply_win32_snap_frame()

    def _apply_win32_snap_frame(self) -> None:
        """Add WS_THICKFRAME to the Win32 window style.

        FramelessWindowHint strips this flag, but Windows requires it to trigger
        Aero Snap (drag-to-edge and Win+Arrow).  We add it back here and rely on
        WM_NCCALCSIZE (handled in nativeEvent) to collapse the native frame chrome
        to zero so the window still looks frameless.
        """
        import ctypes

        hwnd = int(self.winId())
        GWL_STYLE = -16
        WS_THICKFRAME = 0x00040000
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_STYLE)
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_STYLE, style | WS_THICKFRAME)
        ctypes.windll.user32.SetWindowPos(
            hwnd, None, 0, 0, 0, 0,
            0x0001 | 0x0002 | 0x0004 | 0x0020,  # NOSIZE|NOMOVE|NOZORDER|FRAMECHANGED
        )

    def nativeEvent(self, event_type, message):  # noqa: ANN001
        """Handle WM_NCCALCSIZE and WM_NCHITTEST for a frameless window that
        still supports native resize handles and Aero Snap."""
        if sys.platform == "win32" and event_type == b"windows_generic_MSG":
            import ctypes
            import ctypes.wintypes

            msg = ctypes.wintypes.MSG.from_address(int(message))

            if msg.message == 0x0083 and msg.wParam:  # WM_NCCALCSIZE, wParam=TRUE
                if self.isMaximized():
                    hwnd = int(self.winId())
                    monitor = ctypes.windll.user32.MonitorFromWindow(hwnd, 2)

                    class _RECT(ctypes.Structure):
                        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                                    ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

                    class _MONITORINFO(ctypes.Structure):
                        _fields_ = [("cbSize", ctypes.c_uint32), ("rcMonitor", _RECT),
                                    ("rcWork", _RECT), ("dwFlags", ctypes.c_uint32)]

                    mi = _MONITORINFO()
                    mi.cbSize = ctypes.sizeof(_MONITORINFO)
                    ctypes.windll.user32.GetMonitorInfoW(monitor, ctypes.byref(mi))
                    rc = ctypes.cast(msg.lParam, ctypes.POINTER(_RECT))
                    rc[0].left = mi.rcWork.left
                    rc[0].top = mi.rcWork.top
                    rc[0].right = mi.rcWork.right
                    rc[0].bottom = mi.rcWork.bottom

                return True, 0  # always collapse the WS_THICKFRAME non-client area

            if msg.message == 0x0084:  # WM_NCHITTEST
                from PySide6.QtCore import QPoint

                lx = ctypes.c_int16(msg.lParam & 0xFFFF).value
                ly = ctypes.c_int16((msg.lParam >> 16) & 0xFFFF).value
                pos = self.mapFromGlobal(QPoint(lx, ly))
                x, y = pos.x(), pos.y()
                w, h = self.width(), self.height()

                BORDER = 8
                TITLE_H = 44
                BTN_WIDTH = 130

                if not self.isMaximized():
                    if x < BORDER and y < BORDER:
                        return True, 13  # HTTOPLEFT
                    if x > w - BORDER and y < BORDER:
                        return True, 14  # HTTOPRIGHT
                    if x < BORDER and y > h - BORDER:
                        return True, 16  # HTBOTTOMLEFT
                    if x > w - BORDER and y > h - BORDER:
                        return True, 17  # HTBOTTOMRIGHT
                    if y < BORDER:
                        return True, 12  # HTTOP
                    if y > h - BORDER:
                        return True, 15  # HTBOTTOM
                    if x < BORDER:
                        return True, 10  # HTLEFT
                    if x > w - BORDER:
                        return True, 11  # HTRIGHT

                if y <= TITLE_H and x < w - BTN_WIDTH:
                    return True, 2  # HTCAPTION

                return True, 1  # HTCLIENT

        return super().nativeEvent(event_type, message)

    def paintEvent(self, event) -> None:  # noqa: ANN001
        super().paintEvent(event)
