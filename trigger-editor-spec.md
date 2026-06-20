# Trigger Editor — PySide6 Implementation Spec

## Overview

A modal dialog (`QDialog`) for creating and editing log-based triggers in Gravity Nexus. Opens from the trigger tree menu. Two-column layout: left column is the condition builder, right column is the actions list. A footer bar holds global trigger settings and save/cancel buttons.

---

## File layout suggestion

```
ui/
  trigger_editor_dialog.py       # QDialog subclass — top-level entry point
  condition_panel.py             # Left column widget
  actions_panel.py               # Right column widget
  widgets/
    condition_row_widget.py      # Single condition row (operator + block + remove btn)
    condition_group_widget.py    # Nested group (advanced mode only)
    action_card_widget.py        # Base class for action cards
    sound_action_card.py         # Play sound action
    message_action_card.py       # Show message action
    timer_action_card.py         # Timer action (most complex)
models/
  trigger_model.py               # Dataclass: Trigger, Condition, ConditionGroup, Action*
```

---

## Dialog: `TriggerEditorDialog(QDialog)`

### Size and presentation
- Fixed width: `700px`, minimum height: `520px`, resizable vertically
- Opened with `dialog.exec()` (modal)
- Window title: `"Edit Trigger"` or `"New Trigger"`

### Layout (`QVBoxLayout`, no margins)

```
┌─────────────────────────────────────────────────────┐
│ Header bar                                          │
├────────────────────────┬────────────────────────────┤
│ Condition column       │ Actions column             │
│ (QScrollArea)          │ (QScrollArea)              │
├────────────────────────┴────────────────────────────┤
│ Footer bar                                          │
└─────────────────────────────────────────────────────┘
```

### Header bar (`QWidget`, fixed height ~44px)
- Left: `QLineEdit` for trigger name (font size 14px, no border, placeholder `"Trigger name"`)
- Left: `QLabel` category badge (e.g. `"spell"`) styled with colored background via stylesheet
- Right: `QCheckBox` labeled `"Enabled"` — toggles trigger active state
- Right: close button (`QPushButton` with `✕` icon, flat style)

### Column splitter
Use `QSplitter(Qt.Horizontal)` with initial sizes `[340, 340]`. User can drag to resize. Both sides wrapped in `QScrollArea` with `widgetResizable=True`.

### Footer bar (`QWidget`, fixed height ~42px)
- Left: `QLabel` `"Cooldown:"` + `QComboBox` with options `["None", "5s", "10s", "30s", "60s"]`
- Right: `QPushButton("Cancel")` (secondary style) + `QPushButton("Save trigger")` (primary/amber style)

---

## Left column: `ConditionPanel(QWidget)`

### Column header (fixed ~40px)
- Left: `QLabel("Condition")` — small caps style, muted color
- Right: mode toggle (see below)

### Mode toggle
Two-segment button group built from two `QPushButton`s side by side with a shared border:
- `"Simple"` (icon: list) | `"Advanced"` (icon: code/braces)
- Behaves like a radio — only one active at a time
- Active segment gets `background: palette mid` or a subtle fill; inactive is flat
- Switching mode calls `ConditionPanel.set_mode(mode: Literal["simple", "advanced"])`

### Simple mode (`QWidget`, shown when mode == "simple")

#### Primary event section
Label: `"Primary event"` (section label style — small, uppercase, muted)

A single `QWidget` with `QHBoxLayout` containing chained `QComboBox` widgets and `QLabel` connectors:

```
[event type ▾]  [spell name ▾]  "on"  [target ▾]
```

**Event type options:**
- `"spell wears off"`
- `"spell is cast"`
- `"spell is resisted"`
- `"item linked in chat"`
- `"tell received"`
- `"text matches…"` → reveals a `QLineEdit` for plain text input, replacing the spell/target combos

**Spell name combo:** pre-populated list of common EQ spells (Ensnare, Root, Slow, Torpor, Cripple, Malo, Tash, etc.) + `"Type name…"` which makes it editable (`setEditable(True)`)

**Target combo:** `["current target", "yourself", "any"]`

When event type changes, show/hide the spell and target combos as appropriate (e.g. "tell received" hides both).

#### Also require section
Label: `"Also require"`

A `QVBoxLayout` containing zero or more `ConditionRowWidget` instances, followed by an "add" row.

**`ConditionRowWidget`** (`QWidget`, ~32px tall):
```
[operator badge]  [condition block]  [✕]
```
- Operator badge: `QPushButton` styled as a colored pill, fixed width ~38px. Clicking cycles through valid operators for that row type: `AND → OR → NOT → AND` (WITHIN is only added via the "+ Within…" button, not cycled to). Display text: `"AND"`, `"OR"`, `"NOT"`. Color per operator:
  - AND: purple tint (`#EEEDFE` bg, `#3C3489` text)
  - OR: teal tint (`#E1F5EE` bg, `#085041` text)
  - NOT: red tint (`#FCEBEB` bg, `#791F1F` text)
  - WITHIN: amber tint (`#FAEEDA` bg, `#633806` text) — shows abbreviated `"WTHN"`
- Condition block: `QWidget` with `QHBoxLayout` — contents depend on condition type:
  - Context condition: single `QComboBox` (`"in combat"`, `"in a group"`, `"in a raid"`)
  - Trigger-fired condition: `QComboBox` populated with names of all other triggers in the project
  - WITHIN condition: trigger `QComboBox` + `QSpinBox` (seconds, range 1–60) + `"s"` label
- Remove button: flat `QPushButton` with `✕`, 20×20px, muted color

**Add row** (below condition rows):
```
[+ Condition]  [⧖ Within…]
```
Both are flat dashed-border `QPushButton`s. `"+ Condition"` appends a new `ConditionRowWidget` with operator `AND` and type `"context"`. `"Within…"` appends a `ConditionRowWidget` pre-set to WITHIN operator.

#### Summary box
A `QLabel` at the bottom of the simple mode panel. Read-only. Background: amber tint (`#FAEEDA`), border: `1px solid #EF9F27`, border-radius 6px, padding 8px. Text is re-generated on every condition change by `ConditionPanel._rebuild_summary()`. Wrap with `setWordWrap(True)`.

Summary generation logic:
```python
def _rebuild_summary(self) -> str:
    parts = [f"Fire when {self._describe_primary()}"]
    for row in self._condition_rows:
        parts.append(f"{row.operator} {row.describe()}")
    return " ".join(parts)
```

### Advanced mode (`QWidget`, shown when mode == "advanced")

A `QPlainTextEdit` (monospace font, e.g. `QFont("Courier New", 11)`) for free-form expression input.

#### Syntax hint chips
A `QWidget` with `FlowLayout` (implement a simple flow layout or use `QGridLayout` with wrapping) containing small flat `QPushButton`s for each snippet:
- `match(/regex/)`, `match("text")`, `fired("name")`, `within(expr, 5s)`, `context.inCombat`, `context.inRaid`, `context.inGroup`, `AND OR NOT ( )`
- Clicking a chip inserts its text at the cursor position in the `QPlainTextEdit`

#### Warning label
`QLabel` with amber background, shown always in advanced mode:
> "Switching back to simple mode will show a read-only summary — groups and raw regex can't be edited visually."

#### Summary box
Same style as simple mode. Re-generated on `textChanged` with a debounce (`QTimer` singleShot 400ms).

### Switching from advanced → simple
If the expression contains raw regex (`/…/`) or parenthesized groups:
- Replace the editable condition rows with a read-only `QLabel` showing the expression summary
- Show a `QLabel` below it: `"Expression contains advanced logic — switch to Advanced to edit."`
- Hide the "+ Condition" and "+ Within…" add buttons

If the expression is simple enough to round-trip (only flat AND/NOT/WITHIN conditions referencing named triggers), reconstruct the condition rows from the parsed expression.

---

## Right column: `ActionsPanel(QWidget)`

### Column header (fixed ~40px)
- Left: `QLabel("Actions")`
- No toggle — single mode

### Actions list
`QVBoxLayout` containing zero or more action card widgets, followed by an add-action row.

**Add-action row:**
```
[+ Sound]  [+ Message]  [+ Timer]
```
Three flat dashed-border `QPushButton`s. Each appends the corresponding action card to the layout.

### Base: `ActionCardWidget(QWidget)`
All action cards share this structure:

```
┌─ card border ──────────────────────────────┐
│ [icon]  [type label]              [✕]      │  ← header, shaded bg
├────────────────────────────────────────────┤
│  card body (type-specific fields)          │
└────────────────────────────────────────────┘
```

Card border: `QFrame` with `QVBoxLayout`, `setFrameShape(QFrame.StyledPanel)`, stylesheet-based border `1px solid <border-color>`, border-radius 8px.

Header: `QWidget` with `QHBoxLayout`, shaded background. Fixed height ~34px. Remove button flat `QPushButton` with `✕`.

---

### `SoundActionCard(ActionCardWidget)`

Header: speaker icon + `"Play sound"`

Body fields (each a `QHBoxLayout` row):
```
Label        Widget
──────────── ────────────────────────────────────
"File"       QLineEdit (read-only display) + QPushButton("Browse")
"Volume"     QSlider(Qt.Horizontal, 0–100) + QLabel showing "80%"
```

Browse button opens `QFileDialog.getOpenFileName` filtered to `.wav .mp3 .ogg`.

Slider `valueChanged` updates the percentage label.

---

### `MessageActionCard(ActionCardWidget)`

Header: chat-bubble icon + `"Show message"`

Body fields:
```
Label        Widget
──────────── ────────────────────────────────────
"Text"       QLineEdit (the message to display)
"Duration"   QSpinBox (seconds, 1–30) + "s" label
"Color"      QPushButton showing a colored swatch, opens QColorDialog
"Position"   QComboBox: ["Top center", "Bottom center", "Top left", "Custom"]
```

---

### `TimerActionCard(ActionCardWidget)`

Header: clock icon + `"Timer"`. Header and card border use amber accent color (`#EF9F27`).

#### Main fields
```
Label        Widget
──────────── ────────────────────────────────────
"Label"      QLineEdit (display name shown on timer, e.g. "Re-snare")
"Duration"   QSpinBox (1–600) + "seconds" label
"Warn at"    QSpinBox (0–60) + "s remaining" label
```

#### Sub-sections (three `QWidget` blocks, each with an amber left border — `border-left: 2px solid #EF9F27` via stylesheet, padding-left 10px)

**Sub-section 1: "If trigger fires again"**
`QLabel("If trigger fires again")` (small, uppercase, amber muted)
`QComboBox`:
- `"Restart the timer"` — cancels running timer, starts fresh
- `"Ignore — do nothing"` — running timer continues unchanged
- `"Stack a new timer"` — starts an additional parallel timer instance

**Sub-section 2: "End timer early when"**
`QLabel("End timer early when")`
`QComboBox` (`end_condition_combo`):
- `"Mob is killed"` — listens for kill message patterns
- `"Another trigger fires"` → reveals trigger selector below
- `"Never (always run to end)"`

`QComboBox` (`end_trigger_combo`): populated with all other trigger names. Visible only when `end_condition_combo` value is `"Another trigger fires"`. Connect `end_condition_combo.currentIndexChanged` to show/hide this widget.

Amber styling on `end_trigger_combo`: `background: #FAEEDA; border: 1px solid #EF9F27; color: #412402`

**Sub-section 3: "When timer ends"**
`QLabel("When timer ends")`
A mini action list — zero or more action chips (`QLabel` styled as colored pills, each with a small `✕`) + `QPushButton("+ Add")`.

Clicking `"+ Add"` opens a small `QMenu` with options: `"Play sound"`, `"Show message"`. Selecting one opens a compact inline form (a small `QDialog` or an inline expand) to configure just that nested action.

Nested action chip display format: `"⚡ sound: snare_done.wav"` or `"💬 message: SNARE NOW"`.

---

## Data model: `models/trigger_model.py`

```python
from dataclasses import dataclass, field
from typing import Literal, List, Optional

OperatorType = Literal["AND", "OR", "NOT", "WITHIN"]
EventType = Literal["spell_wears_off", "spell_cast", "spell_resisted",
                    "item_linked", "tell_received", "text_match"]
ConditionType = Literal["context", "trigger_fired", "within"]

@dataclass
class PrimaryEvent:
    event_type: EventType = "spell_wears_off"
    spell_name: str = ""
    target: str = "current_target"  # "current_target" | "self" | "any"
    text_pattern: str = ""          # used when event_type == "text_match"

@dataclass
class ConditionRow:
    operator: OperatorType = "AND"
    condition_type: ConditionType = "context"
    context_value: str = "inCombat"       # "inCombat" | "inGroup" | "inRaid"
    trigger_name: str = ""                # for trigger_fired / within
    within_seconds: int = 5               # for within

@dataclass
class SoundAction:
    type: str = "sound"
    file_path: str = ""
    volume: int = 80  # 0–100

@dataclass
class MessageAction:
    type: str = "message"
    text: str = ""
    duration_seconds: int = 5
    color: str = "#FFFFFF"
    position: str = "top_center"

@dataclass
class TimerAction:
    type: str = "timer"
    label: str = ""
    duration_seconds: int = 30
    warn_at_seconds: int = 5
    on_refire: Literal["restart", "ignore", "stack"] = "restart"
    end_condition: Literal["mob_killed", "trigger_fires", "never"] = "mob_killed"
    end_trigger_name: str = ""
    on_end_actions: List = field(default_factory=list)  # List[SoundAction | MessageAction]

ActionType = SoundAction | MessageAction | TimerAction

@dataclass
class Trigger:
    id: str = ""
    name: str = ""
    category: str = ""
    enabled: bool = True
    cooldown_seconds: int = 0
    condition_mode: Literal["simple", "advanced"] = "simple"
    primary_event: PrimaryEvent = field(default_factory=PrimaryEvent)
    condition_rows: List[ConditionRow] = field(default_factory=list)
    expression: str = ""   # used when condition_mode == "advanced"
    actions: List[ActionType] = field(default_factory=list)
```

---

## Signal contract

`TriggerEditorDialog` emits one signal on save:

```python
trigger_saved = Signal(Trigger)  # emitted when user clicks "Save trigger"
```

The dialog does not write to any store directly — the caller (tree menu / main window) connects to this signal and handles persistence.

---

## Styling notes

All colors below are for light mode. Apply via `setStyleSheet()` on individual widgets or the dialog root.

| Element | Style |
|---|---|
| Primary button (Save) | `background: #BA7517; color: white; border: none; border-radius: 6px; padding: 6px 14px` |
| Secondary button (Cancel) | `border: 1px solid palette(mid); border-radius: 6px; padding: 6px 12px` |
| Operator badge AND | `background: #EEEDFE; color: #3C3489; border: 1px solid #AFA9EC; border-radius: 4px` |
| Operator badge OR | `background: #E1F5EE; color: #085041; border: 1px solid #5DCAA5; border-radius: 4px` |
| Operator badge NOT | `background: #FCEBEB; color: #791F1F; border: 1px solid #F09595; border-radius: 4px` |
| Operator badge WITHIN | `background: #FAEEDA; color: #633806; border: 1px solid #EF9F27; border-radius: 4px` |
| Summary box | `background: #FAEEDA; border: 1px solid #EF9F27; border-radius: 6px; padding: 8px` |
| Timer card accent | `border: 1px solid #EF9F27` on card frame; `background: #FAEEDA` on header |
| Timer sub-section indent | `border-left: 2px solid #EF9F27; padding-left: 10px` |
| Section label | `font-size: 10px; font-weight: bold; text-transform: uppercase; color: palette(mid-text)` (approximate in Qt: set font + lighter palette color) |
| Warning label | `background: #FFF3CD; border: 1px solid #EF9F27; border-radius: 6px; padding: 6px 10px; color: #412402` |

For dark mode compatibility, prefer `QPalette` roles where possible and only hardcode colors for the semantic accent elements (amber, operator badges) which are intentionally fixed-color.

---

## Interaction details

### Condition operator cycling
```python
OPERATOR_CYCLE = ["AND", "OR", "NOT"]

def _cycle_operator(self):
    current = OPERATOR_CYCLE.index(self.operator)
    self.operator = OPERATOR_CYCLE[(current + 1) % len(OPERATOR_CYCLE)]
    self._update_badge_style()
```
WITHIN rows are not cycled — their operator is locked. The badge is non-clickable on WITHIN rows (or clicking does nothing).

### Summary rebuild debounce
```python
self._summary_timer = QTimer()
self._summary_timer.setSingleShot(True)
self._summary_timer.setInterval(300)
self._summary_timer.timeout.connect(self._rebuild_summary)

# connect to any condition change:
combo.currentIndexChanged.connect(self._summary_timer.start)
spinbox.valueChanged.connect(self._summary_timer.start)
```

### Mode switching guard
```python
def set_mode(self, mode: str):
    if mode == "simple" and self._expression_has_advanced_syntax():
        self._show_simple_readonly_view()
    else:
        self._show_simple_editable_view()
    self._mode = mode
    self._update_toggle_buttons()

def _expression_has_advanced_syntax(self) -> bool:
    expr = self._expression_edit.toPlainText()
    import re
    return bool(re.search(r'/.*?/', expr)) or '(' in expr
```

### Timer end-condition visibility
```python
self.end_condition_combo.currentIndexChanged.connect(
    lambda: self.end_trigger_combo.setVisible(
        self.end_condition_combo.currentData() == "trigger_fires"
    )
)
```

Use `addItem(label, userData)` so you can check `currentData()` rather than string-matching display text.

---

## Implementation order

1. `trigger_model.py` — dataclasses, no Qt dependency
2. `TriggerEditorDialog` shell — header, two-column splitter, footer, open/close
3. `ConditionPanel` simple mode — primary event selectors, summary box only (no condition rows yet)
4. `ConditionRowWidget` — operator badge cycling, condition block, remove
5. `ConditionPanel` simple mode — add/remove condition rows, summary rebuild
6. `SoundActionCard` and `MessageActionCard` — straightforward field layouts
7. `TimerActionCard` — main fields first, then three sub-sections, then nested on-end actions
8. `ActionsPanel` — card list, add-action buttons
9. `ConditionPanel` advanced mode — expression editor, hint chips, warning, summary
10. Mode toggle + round-trip / guard logic
11. `trigger_saved` signal wiring + caller integration