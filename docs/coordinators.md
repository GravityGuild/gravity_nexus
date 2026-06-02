# Coordinators

Feature logic that would otherwise live in `MainWindow` belongs in a coordinator under `app/ui/coordinators/`.

## Pattern

Each coordinator is a `QObject` subclass with three lifecycle methods:

| Method | Purpose |
|---|---|
| `wire_up()` | Connect signals, register matchers. Called once after construction. |
| `set_overlay_opacity(opacity)` | Forward opacity changes to any owned overlay. No-op by default. |
| `shutdown()` | Close overlays, clean up. Called from `MainWindow.closeEvent`. |

`MainWindow._build_coordinators()` constructs them, and `_connect_signals()` calls `wire_up()` on each. Opacity and shutdown are delegated by looping `self._coordinators`.

## Base classes

- **`Coordinator`** (`base.py`) — minimal base with no-op defaults for all three methods.
- **`OverlayCoordinator`** (`overlay_coordinator.py`) — extends `Coordinator` with `_show_overlay(overlay, position_key)`. Handles position save/restore from `OverlaySettings.positions`, opacity/scale application, and persistence on every move and dismiss. Use this when your coordinator shows a `BaseOverlayWindow`.

## When to add a coordinator

Add one whenever a new feature introduces:
- Signal connections that would otherwise go into `MainWindow._connect_signals`
- An overlay or popup with its own lifecycle and position persistence
- State that belongs to one feature area (e.g. a names cache, a matcher instance)

## Existing coordinators

| Coordinator | Trigger | Output |
|---|---|---|
| `AuthCoordinator` | `auth.logged_in/out`, `session_expired` | Sidebar user label, login dialog |
| `ParserStatusCoordinator` | Parser events, app state changes | Status bar, general/advanced pages |
| `RaidSubmitCoordinator` | `raid_log_detected` | `RaidSubmitOverlay` |
| `WhoLookupCoordinator` | `who_list_detected` (single result) | `WhoLookupOverlay` |
| `ItemSearchCoordinator` | `/t item` log line | Search popup → `ItemHistoryOverlay` |
| `ToolbarCoordinator` | App startup | `QuickToolbarOverlay` |
