# Raid Tools

Raid Tools are in-app configuration and instruction widgets for features that react to in-game log events. They live on the Raid Tools page (`app/ui/pages/raid_tools_page.py`) and let users enable/disable each feature, read how it works, and adjust its settings.

## Pattern

Each tool is a `QWidget` subclass in `app/ui/tools/` that owns a single `ToolCard`. The `ToolCard` is a collapsible accordion with an **Overview** tab and optional **Instructions** and **Settings** tabs.

```
MyTool(QWidget)
  └─ ToolCard
       ├─ Overview tab      — brief description of what the feature does (always present)
       ├─ Instructions tab  — optional; created lazily when add_instructions_widget/layout is first called
       └─ Settings tab      — optional; created with card.add_settings_tab()
```

All setting rows use `setting_row()` from `tool_helpers.py`, which returns a `(QWidget, ToggleSwitch)` pair. Persist changes immediately via `ISettingsService.save()`.

Expose the card via a `card` property so `RaidToolsPage` can wire up its accordion-exclusive behavior (collapsing others when one opens).

## When to add a raid tool

Add one when introducing a new player-facing feature that:
- Reacts to an in-game log event (triggered by a log matcher)
- Can be enabled or disabled independently
- Has instructions the user would benefit from reading once
- Has one or more configurable settings

Do **not** add a tool for internal settings or features that have no direct in-game trigger.

## What to add

1. **Tool widget** — create `app/ui/tools/my_feature_tool.py` subclassing `QWidget`. Build a `ToolCard`, populate its tabs, and expose `card` as a property. Connect `enabled_changed` to save the setting.

2. **Settings fields** — add any new toggles or values to the appropriate `AppSettings` dataclass. See [Settings](settings.md).

3. **Register on the page** — add the tool instance to the `self._tools` list in `RaidToolsPage.__init__`. Order determines display order.

4. **Coordinator + matcher** — the actual log-matching and overlay logic lives in a coordinator. See [Coordinators](coordinators.md) for how to wire that up. The tool widget only handles configuration; the coordinator handles runtime behavior.

## Existing tools

| Tool class | Feature | Setting key |
|---|---|---|
| `RaidLogCaptureTool` | `/who` raid log capture → discord attendance | `parsing.enabled_matchers["raid_log"]` |
| `WhoLookupTool` | `/who <name>` → character overlay | `who_lookup.enabled` |
| `ItemSearchTool` | `/t item` → item drop history popup | `item_search.enabled` |
