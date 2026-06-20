"""ConditionPanel — left column of the trigger editor."""
from __future__ import annotations

import re
from typing import Optional

from PySide6.QtCore import Qt, QSize, QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from models.trigger_model import ConditionRow, PrimaryEvent, Trigger
from ui.trigger_editor.condition_row_widget import ConditionRowWidget

# Common EQ spell names for the spell combo
_COMMON_SPELLS = [
    "Ensnare", "Root", "Slow", "Torpor", "Cripple", "Malo", "Tash",
    "Yaulp", "Clarity", "Clarity II", "Haste", "Swift like the Wind",
    "Rune", "Aegolism", "Complete Heal", "Greater Heal", "Resurrection",
    "Bind Affinity", "Strength", "KEI", "Breeze", "Virtue",
    "Celestial Regeneration", "Song of Highsun", "Bellow of the Maelstrom",
]

_EVENT_TYPES = [
    ("Spell wears off",      "spell_wears_off"),
    ("Spell is cast",        "spell_cast"),
    ("Spell is resisted",    "spell_resisted"),
    ("Item linked in chat",  "item_linked"),
    ("Tell received",        "tell_received"),
    ("Text matches…",        "text_match"),
]

_TARGETS = [
    ("Current target", "current_target"),
    ("Yourself",       "self"),
    ("Any",            "any"),
]

_HINT_CHIPS = [
    'match(/regex/)', 'match("text")', 'fired("name")',
    'within(expr, 5s)', 'context.inCombat', 'context.inRaid',
    'context.inGroup', 'AND', 'OR', 'NOT', '(', ')',
]


class ConditionPanel(QWidget):
    """Left-column condition builder with simple/advanced mode toggle."""

    changed = Signal()

    def minimumSizeHint(self) -> QSize:
        return QSize(200, 300)

    def sizeHint(self) -> QSize:
        return QSize(300, 500)

    def __init__(
        self,
        other_trigger_names: Optional[list[str]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._other_triggers = other_trigger_names or []
        self._condition_rows: list[ConditionRowWidget] = []
        self._mode = "simple"

        self._summary_timer = QTimer(self)
        self._summary_timer.setSingleShot(True)
        self._summary_timer.setInterval(300)
        self._summary_timer.timeout.connect(self._rebuild_summary)

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 8)
        root.setSpacing(8)

        root.addWidget(self._build_column_header())
        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_simple_panel())   # index 0
        self._stack.addWidget(self._build_advanced_panel()) # index 1
        root.addWidget(self._stack, 1)

    # ── Column header ──────────────────────────────────────────────────────────

    def _build_column_header(self) -> QWidget:
        header = QWidget()
        header.setFixedHeight(40)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(0, 0, 0, 0)

        lbl = QLabel("CONDITION")
        lbl.setObjectName("ConditionColumnLabel")
        hl.addWidget(lbl)
        hl.addStretch()

        self._simple_btn = QPushButton("Simple")
        self._simple_btn.setObjectName("ModeToggleActive")
        self._simple_btn.setCheckable(False)
        self._simple_btn.clicked.connect(lambda: self.set_mode("simple"))

        self._advanced_btn = QPushButton("Advanced")
        self._advanced_btn.setObjectName("ModeToggleInactive")
        self._advanced_btn.setCheckable(False)
        self._advanced_btn.clicked.connect(lambda: self.set_mode("advanced"))

        hl.addWidget(self._simple_btn)
        hl.addWidget(self._advanced_btn)
        return header

    # ── Simple mode ────────────────────────────────────────────────────────────

    def _build_simple_panel(self) -> QWidget:
        panel = QWidget()
        vl = QVBoxLayout(panel)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(10)

        # ── Primary event card ────────────────────────────────────────────────
        evt_card = QFrame()
        evt_card.setObjectName("ConditionCard")
        evt_card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        evt_card_layout = QVBoxLayout(evt_card)
        evt_card_layout.setContentsMargins(10, 8, 10, 8)
        evt_card_layout.setSpacing(6)

        evt_lbl = QLabel("PRIMARY EVENT")
        evt_lbl.setObjectName("SectionLabel")
        evt_card_layout.addWidget(evt_lbl)

        # Row 1: event type
        self._event_type_combo = QComboBox()
        self._event_type_combo.setMinimumContentsLength(12)
        self._event_type_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        for label, data in _EVENT_TYPES:
            self._event_type_combo.addItem(label, data)
        self._event_type_combo.currentIndexChanged.connect(self._on_event_type_changed)
        self._event_type_combo.currentIndexChanged.connect(self._summary_timer.start)
        evt_card_layout.addWidget(self._event_type_combo)

        # Row 2: spell + target (shown for spell event types)
        self._spell_target_row = QWidget()
        evt_row2 = QHBoxLayout(self._spell_target_row)
        evt_row2.setContentsMargins(0, 0, 0, 0)
        evt_row2.setSpacing(6)

        self._spell_combo = QComboBox()
        self._spell_combo.setEditable(True)
        self._spell_combo.setMinimumContentsLength(10)
        self._spell_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        for s in _COMMON_SPELLS:
            self._spell_combo.addItem(s, s)
        self._spell_combo.addItem("Type name…", "")
        le = self._spell_combo.lineEdit()
        if le is not None:
            le.setPlaceholderText("Spell name")
            le.textChanged.connect(self._summary_timer.start)
        self._spell_combo.currentIndexChanged.connect(self._summary_timer.start)
        evt_row2.addWidget(self._spell_combo, 1)

        self._on_lbl = QLabel("on")
        evt_row2.addWidget(self._on_lbl)

        self._target_combo = QComboBox()
        self._target_combo.setFixedWidth(120)
        for label, data in _TARGETS:
            self._target_combo.addItem(label, data)
        self._target_combo.currentIndexChanged.connect(self._summary_timer.start)
        evt_row2.addWidget(self._target_combo)

        evt_card_layout.addWidget(self._spell_target_row)

        # Text pattern input (shown for text_match type)
        self._text_pattern_edit = QLineEdit()
        self._text_pattern_edit.setPlaceholderText("Text to match")
        self._text_pattern_edit.setVisible(False)
        self._text_pattern_edit.textChanged.connect(self._summary_timer.start)
        evt_card_layout.addWidget(self._text_pattern_edit)

        self._use_regex_check = QCheckBox("Use Regular Expressions")
        self._use_regex_check.setChecked(False)
        self._use_regex_check.setVisible(False)
        self._use_regex_check.stateChanged.connect(self._summary_timer.start)
        evt_card_layout.addWidget(self._use_regex_check)

        vl.addWidget(evt_card)

        # Also require section
        also_lbl = QLabel("ALSO REQUIRE")
        also_lbl.setObjectName("SectionLabel")
        vl.addWidget(also_lbl)

        self._rows_container = QWidget()
        self._rows_layout = QVBoxLayout(self._rows_container)
        self._rows_layout.setContentsMargins(0, 0, 0, 0)
        self._rows_layout.setSpacing(4)
        vl.addWidget(self._rows_container)

        add_row = QHBoxLayout()
        add_row.setSpacing(6)
        self._add_condition_btn = QPushButton("+ Add Condition")
        self._add_condition_btn.setObjectName("AddConditionBtn")
        self._add_condition_btn.clicked.connect(self._show_add_condition_menu)
        add_row.addWidget(self._add_condition_btn)
        add_row.addStretch()
        self._add_row_layout = add_row
        vl.addLayout(add_row)

        # Summary box
        self._summary_label = QLabel()
        self._summary_label.setObjectName("ConditionSummary")
        self._summary_label.setWordWrap(True)
        self._summary_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        vl.addWidget(self._summary_label)

        vl.addStretch()
        self._simple_panel = panel
        self._rebuild_summary()
        return panel

    def _build_advanced_panel(self) -> QWidget:
        panel = QWidget()
        vl = QVBoxLayout(panel)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(8)

        warning = QLabel(
            "Switching back to simple mode will show a read-only summary — "
            "groups and raw regex can't be edited visually."
        )
        warning.setObjectName("AdvancedWarning")
        warning.setWordWrap(True)
        vl.addWidget(warning)

        self._expression_edit = QPlainTextEdit()
        self._expression_edit.setPlaceholderText("Enter condition expression…")
        self._expression_edit.setMinimumHeight(80)
        self._expression_edit.textChanged.connect(self._summary_timer.start)
        vl.addWidget(self._expression_edit)

        # Hint chips (3 per row to avoid horizontal overflow)
        chips_widget = QWidget()
        chips_layout = QGridLayout(chips_widget)
        chips_layout.setContentsMargins(0, 0, 0, 0)
        chips_layout.setSpacing(4)
        cols = 3
        for i, chip_text in enumerate(_HINT_CHIPS):
            btn = QPushButton(chip_text)
            btn.setObjectName("HintChip")
            btn.clicked.connect(lambda _checked, t=chip_text: self._insert_hint(t))
            chips_layout.addWidget(btn, i // cols, i % cols)
        vl.addWidget(chips_widget)

        # Summary box (read-only in advanced mode)
        self._adv_summary_label = QLabel()
        self._adv_summary_label.setObjectName("ConditionSummary")
        self._adv_summary_label.setWordWrap(True)
        self._adv_summary_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        vl.addWidget(self._adv_summary_label)

        vl.addStretch()
        return panel

    # ── Mode toggle ────────────────────────────────────────────────────────────

    def set_mode(self, mode: str) -> None:
        if mode == "simple" and self._expression_has_advanced_syntax():
            self._show_simple_readonly_view()
        elif mode == "simple":
            self._show_simple_editable_view()
        self._mode = mode
        self._stack.setCurrentIndex(0 if mode == "simple" else 1)
        self._update_toggle_buttons()
        self._rebuild_summary()

    def _update_toggle_buttons(self) -> None:
        self._simple_btn.setObjectName(
            "ModeToggleActive" if self._mode == "simple" else "ModeToggleInactive"
        )
        self._advanced_btn.setObjectName(
            "ModeToggleActive" if self._mode == "advanced" else "ModeToggleInactive"
        )
        for btn in (self._simple_btn, self._advanced_btn):
            style = btn.style()
            if style:
                style.unpolish(btn)
                style.polish(btn)

    def _expression_has_advanced_syntax(self) -> bool:
        expr = self._expression_edit.toPlainText()
        return bool(re.search(r"/.*?/", expr)) or "(" in expr

    def _show_simple_readonly_view(self) -> None:
        for row in self._condition_rows:
            row.setEnabled(False)
        for i in range(self._add_row_layout.count()):
            item = self._add_row_layout.itemAt(i)
            w = item.widget() if item else None
            if w is not None:
                w.setVisible(False)

    def _show_simple_editable_view(self) -> None:
        for row in self._condition_rows:
            row.setEnabled(True)
        for i in range(self._add_row_layout.count()):
            item = self._add_row_layout.itemAt(i)
            w = item.widget() if item else None
            if w is not None:
                w.setVisible(True)

    # ── Condition rows ─────────────────────────────────────────────────────────

    def _show_add_condition_menu(self) -> None:
        menu = QMenu(self)
        menu.addAction("Context", lambda: self._add_context_row())
        menu.addAction("Trigger Fired", lambda: self._add_trigger_fired_row())
        menu.addAction("Within Time", lambda: self._add_within_row())
        pos = self._add_condition_btn.mapToGlobal(
            self._add_condition_btn.rect().bottomLeft()
        )
        menu.exec(pos)

    def _add_context_row(self, operator: str = "AND", initial: Optional[ConditionRow] = None) -> ConditionRowWidget:
        row = ConditionRowWidget(
            condition_type="context",
            operator=operator,  # type: ignore[arg-type]
            other_trigger_names=self._other_triggers,
            initial=initial,
        )
        row.changed.connect(self._summary_timer.start)
        row.remove_requested.connect(lambda r=row: self._remove_row(r))
        self._rows_layout.addWidget(row)
        self._condition_rows.append(row)
        self._summary_timer.start()
        return row

    def _add_trigger_fired_row(self, operator: str = "AND", initial: Optional[ConditionRow] = None) -> ConditionRowWidget:
        row = ConditionRowWidget(
            condition_type="trigger_fired",
            operator=operator,  # type: ignore[arg-type]
            other_trigger_names=self._other_triggers,
            initial=initial,
        )
        row.changed.connect(self._summary_timer.start)
        row.remove_requested.connect(lambda r=row: self._remove_row(r))
        self._rows_layout.addWidget(row)
        self._condition_rows.append(row)
        self._summary_timer.start()
        return row

    def _add_within_row(self, initial: Optional[ConditionRow] = None) -> ConditionRowWidget:
        row = ConditionRowWidget(
            condition_type="within",
            operator="WITHIN",
            other_trigger_names=self._other_triggers,
            initial=initial,
        )
        row.changed.connect(self._summary_timer.start)
        row.remove_requested.connect(lambda r=row: self._remove_row(r))
        self._rows_layout.addWidget(row)
        self._condition_rows.append(row)
        self._summary_timer.start()
        return row

    def _remove_row(self, row: ConditionRowWidget) -> None:
        self._rows_layout.removeWidget(row)
        row.deleteLater()
        self._condition_rows = [r for r in self._condition_rows if r is not row]
        self._summary_timer.start()

    # ── Primary event helpers ──────────────────────────────────────────────────

    def _on_event_type_changed(self) -> None:
        event_type = self._event_type_combo.currentData()
        show_spell = event_type in ("spell_wears_off", "spell_cast", "spell_resisted")
        show_text = event_type == "text_match"
        self._spell_target_row.setVisible(show_spell)
        self._text_pattern_edit.setVisible(show_text)
        self._use_regex_check.setVisible(show_text)

    def _insert_hint(self, text: str) -> None:
        cursor = self._expression_edit.textCursor()
        cursor.insertText(text)
        self._expression_edit.setFocus()

    # ── Summary rebuild ────────────────────────────────────────────────────────

    def _describe_primary(self) -> str:
        etype: str = self._event_type_combo.currentData() or "spell_wears_off"
        if etype == "text_match":
            pattern = self._text_pattern_edit.text().strip()
            suffix = " (regex)" if self._use_regex_check.isChecked() else ""
            return f'text matches "{pattern}"{suffix}' if pattern else f"text matches …{suffix}"
        if etype == "item_linked":
            return "item is linked in chat"
        if etype == "tell_received":
            return "a tell is received"
        spell = self._spell_combo.currentText().strip()
        target = self._target_combo.currentText().lower()
        labels = {
            "spell_wears_off": f'"{spell}" wears off on {target}',
            "spell_cast": f'"{spell}" is cast on {target}',
            "spell_resisted": f'"{spell}" is resisted on {target}',
        }
        return labels.get(etype, etype)

    def _rebuild_summary(self) -> None:
        if self._mode == "advanced":
            expr = self._expression_edit.toPlainText().strip()
            text = f"Fire when {expr}" if expr else "No condition set."
            self._adv_summary_label.setText(text)
            return

        parts = [f"Fire when {self._describe_primary()}"]
        for row in self._condition_rows:
            op = row._operator  # noqa: SLF001
            parts.append(f"{op} {row.describe()}")
        text = " ".join(p for p in parts if p.strip())
        self._summary_label.setText(text or "No condition set.")

    # ── Load / export ──────────────────────────────────────────────────────────

    def load_trigger(self, trigger: Trigger) -> None:
        self._mode = trigger.condition_mode

        # Primary event
        pe = trigger.primary_event
        idx = next((i for i, (_, d) in enumerate(_EVENT_TYPES) if d == pe.event_type), 0)
        self._event_type_combo.setCurrentIndex(idx)
        self._spell_combo.setCurrentText(pe.spell_name)
        tidx = next((i for i, (_, d) in enumerate(_TARGETS) if d == pe.target), 0)
        self._target_combo.setCurrentIndex(tidx)
        self._text_pattern_edit.setText(pe.text_pattern)
        self._use_regex_check.setChecked(pe.use_regex)
        self._on_event_type_changed()

        # Condition rows
        for row_model in trigger.condition_rows:
            if row_model.condition_type == "within":
                self._add_within_row(initial=row_model)
            elif row_model.condition_type == "trigger_fired":
                self._add_trigger_fired_row(operator=row_model.operator, initial=row_model)
            else:
                self._add_context_row(operator=row_model.operator, initial=row_model)

        # Advanced expression
        self._expression_edit.setPlainText(trigger.expression)

        self.set_mode(trigger.condition_mode)

    def to_primary_event(self) -> PrimaryEvent:
        etype: str = self._event_type_combo.currentData() or "spell_wears_off"
        return PrimaryEvent(
            event_type=etype,  # type: ignore[arg-type]
            spell_name=self._spell_combo.currentText().strip(),
            target=self._target_combo.currentData() or "current_target",
            text_pattern=self._text_pattern_edit.text().strip(),
            use_regex=self._use_regex_check.isChecked(),
        )

    def to_condition_rows(self) -> list[ConditionRow]:
        return [r.to_model() for r in self._condition_rows]

    def to_expression(self) -> str:
        return self._expression_edit.toPlainText().strip()

    def current_mode(self) -> str:
        return self._mode
