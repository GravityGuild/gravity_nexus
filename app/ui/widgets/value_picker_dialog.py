"""ValuePickerDialog — generic searchable value picker with category filters and list/grid view."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from PySide6.QtCore import QPoint, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from theme.theme_spec import ColorRole, FontRole, FontSize
from theme.theme_manager import ThemeManager
from ui.widgets import ThemedButton, ThemedLabel, SearchBox

# ── Shared sizing constants ────────────────────────────────────────────────────
_MAX_GROUP_HEIGHT = 400
_LIST_ROW_H = 30
_ICON_LIST = QSize(24, 24)
_ICON_GRID = QSize(48, 48)
_GRID_CELL = QSize(80, 80)


# ── Public data types ──────────────────────────────────────────────────────────

@dataclass
class PickerItem:
    """A single selectable entry in the value picker."""

    id: str
    label: str
    pixmap: Optional[QPixmap] = None
    tags: Dict[str, str] = field(default_factory=dict)


@dataclass
class CategoryFilter:
    """A named category and its possible values, used to populate filter buttons."""

    name: str
    values: List[str]


# ── Internal accordion panel ───────────────────────────────────────────────────

class _GroupPanel(QWidget):
    """Collapsible accordion panel: an optional toggle header + inner QListWidget.

    ``group_name=None`` produces a headerless single panel (flat-list mode).
    """

    item_activated = Signal()
    selection_changed = Signal(object, object)  # (panel, PickerItem | None)

    def __init__(
        self,
        group_name: Optional[str],
        items: List[PickerItem],
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._group_name = group_name
        self._items = items
        self._is_expanded = True
        self._is_grid = False

        vl = QVBoxLayout(self)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(0)

        if group_name is not None:
            self._header_btn: Optional[ThemedButton] = ThemedButton(
                f"▼  {group_name}", variant=ThemedButton.VARIANT_GHOST
            )
            self._header_btn.setFixedHeight(32)
            self._header_btn.clicked.connect(self._toggle_collapse)
            vl.addWidget(self._header_btn)
        else:
            self._header_btn = None

        self._list = QListWidget()
        self._list.setObjectName("ValuePickerList")
        self._list.setIconSize(_ICON_LIST)
        self._list.setSpacing(2)
        self._list.setUniformItemSizes(True)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self._list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerItem)
        self._list.currentItemChanged.connect(self._on_current_changed)
        self._list.itemDoubleClicked.connect(lambda _item: self.item_activated.emit())
        vl.addWidget(self._list)

        for item in items:
            li = QListWidgetItem(item.label)
            if item.pixmap and not item.pixmap.isNull():
                li.setIcon(item.pixmap)
            li.setData(Qt.ItemDataRole.UserRole, item)
            self._list.addItem(li)

        self._update_list_height()

    # ── Collapse ───────────────────────────────────────────────────────────────

    def _toggle_collapse(self) -> None:
        self._is_expanded = not self._is_expanded
        if self._header_btn is not None:
            arrow = "▼" if self._is_expanded else "▶"
            self._header_btn.setText(f"{arrow}  {self._group_name}")
        self._update_list_height()

    # ── Height ─────────────────────────────────────────────────────────────────

    def _update_list_height(self) -> None:
        if not self._is_expanded:
            self._list.setFixedHeight(0)
            return
        if self._is_grid:
            self._list.setFixedHeight(_MAX_GROUP_HEIGHT)
            return
        visible = sum(
            1 for i in range(self._list.count()) if not self._list.item(i).isHidden()
        )
        self._list.setFixedHeight(min(visible * _LIST_ROW_H, _MAX_GROUP_HEIGHT))

    # ── Selection ──────────────────────────────────────────────────────────────

    def _on_current_changed(
        self, current: Optional[QListWidgetItem], _prev: Optional[QListWidgetItem]
    ) -> None:
        item = current.data(Qt.ItemDataRole.UserRole) if current is not None else None
        self.selection_changed.emit(self, item)

    def clear_selection_silently(self) -> None:
        self._list.blockSignals(True)
        self._list.clearSelection()
        self._list.setCurrentRow(-1)
        self._list.blockSignals(False)

    def current_picker_item(self) -> Optional[PickerItem]:
        li = self._list.currentItem()
        return li.data(Qt.ItemDataRole.UserRole) if li is not None else None

    # ── View mode ──────────────────────────────────────────────────────────────

    def set_view_mode(self, is_grid: bool) -> None:
        self._is_grid = is_grid
        if is_grid:
            self._list.setViewMode(QListWidget.ViewMode.IconMode)
            self._list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
            self._list.setIconSize(_ICON_GRID)
            self._list.setGridSize(_GRID_CELL)
            self._list.setWordWrap(True)
            self._list.setResizeMode(QListWidget.ResizeMode.Fixed)
        else:
            self._list.setViewMode(QListWidget.ViewMode.ListMode)
            self._list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerItem)
            self._list.setIconSize(_ICON_LIST)
            self._list.setGridSize(QSize())
            self._list.setWordWrap(False)
            self._list.setSpacing(2)
        self._update_list_height()

    # ── Filtering ──────────────────────────────────────────────────────────────

    def apply_filter(
        self, search: str, active_filters: Dict[str, Optional[str]]
    ) -> None:
        for i in range(self._list.count()):
            li = self._list.item(i)
            item: PickerItem = li.data(Qt.ItemDataRole.UserRole)
            visible = (not search) or (search in item.label.lower())
            if visible:
                for cat_name, val in active_filters.items():
                    if val is not None and item.tags.get(cat_name) != val:
                        visible = False
                        break
            li.setHidden(not visible)
        self._update_list_height()


# ── Dialog ─────────────────────────────────────────────────────────────────────

class ValuePickerDialog(QDialog):
    """Frameless modal for selecting a value from a searchable, filterable list.

    Items are grouped into collapsible accordion panels when ``group_by`` is set
    to a tag key present on :class:`PickerItem`.  Without ``group_by`` a single
    flat panel (no header) is shown instead.

    Emits ``item_selected`` with the chosen :class:`PickerItem` when the user
    clicks *Select* or double-clicks an item.
    """

    item_selected = Signal(object)  # PickerItem

    def __init__(
        self,
        items: Sequence[PickerItem],
        categories: Sequence[CategoryFilter] = (),
        title: str = "Select Value",
        group_by: Optional[str] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._items = list(items)
        self._categories = list(categories)
        self._active_filters: Dict[str, Optional[str]] = {c.name: None for c in categories}
        self._drag_pos: Optional[QPoint] = None
        self._cat_btns: Dict[str, ThemedButton] = {}
        self._title_text = title
        self._group_by = group_by
        self._panels: List[_GroupPanel] = []
        self._content_layout: Optional[QVBoxLayout] = None

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedSize(720, 560)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        self._build_ui()
        self._populate()

    # ── Paint ──────────────────────────────────────────────────────────────────

    def paintEvent(self, _event) -> None:  # noqa: ANN001
        tm = ThemeManager.instance()
        ac = QColor(tm.get_color(ColorRole.ACCENT_PRIMARY))
        bg = QColor(tm.get_color(ColorRole.BG_2))
        bg.setAlpha(252)
        w, h = self.width(), self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(bg)
        p.drawRoundedRect(0, 0, w, h, 12, 12)
        p.setBrush(Qt.BrushStyle.NoBrush)
        ac.setAlpha(230)
        p.setPen(QPen(ac, 1))
        p.drawRoundedRect(1, 1, w - 2, h - 2, 12, 12)
        p.end()

    # ── Drag ───────────────────────────────────────────────────────────────────

    def mousePressEvent(self, event) -> None:  # noqa: ANN001
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event) -> None:  # noqa: ANN001
        if self._drag_pos and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, _event) -> None:  # noqa: ANN001
        self._drag_pos = None

    # ── Centre on parent ───────────────────────────────────────────────────────

    def showEvent(self, _event) -> None:  # noqa: ANN001
        super().showEvent(_event)
        parent = self.parent()
        if isinstance(parent, QWidget):
            self.move(parent.window().frameGeometry().center() - self.rect().center())

    # ── UI construction ────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 2, 2, 2)
        root.setSpacing(0)
        root.addWidget(self._build_header())
        root.addWidget(self._build_toolbar())
        if self._categories:
            root.addWidget(self._build_filter_bar())
        root.addWidget(self._build_content(), 1)
        root.addWidget(self._build_footer())

    def _build_header(self) -> QWidget:
        header = QWidget()
        header.setObjectName("ValuePickerHeader")
        header.setFixedHeight(48)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(16, 0, 8, 0)
        hl.setSpacing(8)
        title_lbl = ThemedLabel(
            self._title_text, font_size=FontSize.LARGE, font_role=FontRole.DISPLAY
        )
        hl.addWidget(title_lbl, 1)
        close_btn = ThemedButton("×", variant=ThemedButton.VARIANT_GHOST)
        close_btn.setFixedSize(32, 32)
        close_btn.clicked.connect(self.reject)
        hl.addWidget(close_btn)
        return header

    def _build_toolbar(self) -> QWidget:
        toolbar = QWidget()
        hl = QHBoxLayout(toolbar)
        hl.setContentsMargins(12, 8, 12, 8)
        hl.setSpacing(8)

        self._search = SearchBox("Search…")
        self._search.text_changed.connect(lambda _: self._apply_filters())
        hl.addWidget(self._search, 1)

        self._list_btn = ThemedButton("≡ List", variant=ThemedButton.VARIANT_PRIMARY)
        self._list_btn.setFixedHeight(28)
        self._list_btn.clicked.connect(self._set_list_mode)

        self._grid_btn = ThemedButton("⊞ Grid", variant=ThemedButton.VARIANT_GHOST)
        self._grid_btn.setFixedHeight(28)
        self._grid_btn.clicked.connect(self._set_grid_mode)

        hl.addWidget(self._list_btn)
        hl.addWidget(self._grid_btn)
        return toolbar

    def _build_filter_bar(self) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setObjectName("ValuePickerFilterBar")
        scroll.setFixedHeight(44)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        inner = QWidget()
        hl = QHBoxLayout(inner)
        hl.setContentsMargins(12, 6, 12, 6)
        hl.setSpacing(8)

        for cat in self._categories:
            btn = ThemedButton(f"{cat.name}: ALL", variant=ThemedButton.VARIANT_GHOST)
            btn.setFixedHeight(28)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(
                lambda checked=False, c=cat, b=btn: self._show_category_menu(c, b)
            )
            self._cat_btns[cat.name] = btn
            hl.addWidget(btn)

        hl.addStretch()
        scroll.setWidget(inner)
        return scroll

    def _build_content(self) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        container = QWidget()
        self._content_layout = QVBoxLayout(container)
        self._content_layout.setContentsMargins(8, 4, 8, 4)
        self._content_layout.setSpacing(4)

        scroll.setWidget(container)
        return scroll

    def _build_footer(self) -> QWidget:
        footer = QWidget()
        footer.setFixedHeight(56)
        hl = QHBoxLayout(footer)
        hl.setContentsMargins(16, 8, 16, 8)
        hl.setSpacing(8)
        cancel_btn = ThemedButton("Cancel", variant=ThemedButton.VARIANT_GHOST)
        cancel_btn.clicked.connect(self.reject)
        hl.addWidget(cancel_btn)
        hl.addStretch()
        self._select_btn = ThemedButton("Select", variant=ThemedButton.VARIANT_PRIMARY)
        self._select_btn.setEnabled(False)
        self._select_btn.clicked.connect(self._on_select)
        hl.addWidget(self._select_btn)
        return footer

    # ── Data ───────────────────────────────────────────────────────────────────

    def _populate(self) -> None:
        assert self._content_layout is not None

        if self._group_by is None:
            self._add_panel(None, self._items)
        else:
            for group_name, group_items in self._build_groups():
                self._add_panel(group_name, group_items)

        self._content_layout.addStretch()

    def _build_groups(self) -> List[Tuple[str, List[PickerItem]]]:
        assert self._group_by is not None
        canonical: List[str] = next(
            (c.values for c in self._categories if c.name == self._group_by), []
        )
        buckets: Dict[str, List[PickerItem]] = {}
        for item in self._items:
            key = item.tags.get(self._group_by, "")
            buckets.setdefault(key, []).append(item)

        result: List[Tuple[str, List[PickerItem]]] = []
        seen: set = set()
        for name in canonical:
            if name in buckets:
                result.append((name, buckets[name]))
                seen.add(name)
        other = [i for k, items in buckets.items() if k not in seen for i in items]
        if other:
            result.append(("Other", other))
        return result

    def _add_panel(self, name: Optional[str], items: List[PickerItem]) -> None:
        assert self._content_layout is not None
        panel = _GroupPanel(name, items)
        panel.item_activated.connect(self._on_select)
        panel.selection_changed.connect(self._on_panel_selection_changed)
        self._panels.append(panel)
        self._content_layout.addWidget(panel)

    # ── Selection ──────────────────────────────────────────────────────────────

    def _on_panel_selection_changed(
        self, panel: _GroupPanel, item: Optional[PickerItem]
    ) -> None:
        if item is not None:
            for p in self._panels:
                if p is not panel:
                    p.clear_selection_silently()
        self._select_btn.setEnabled(
            any(p.current_picker_item() is not None for p in self._panels)
        )

    def _on_select(self) -> None:
        for panel in self._panels:
            item = panel.current_picker_item()
            if item is not None:
                self.item_selected.emit(item)
                self.accept()
                return

    # ── Filtering ──────────────────────────────────────────────────────────────

    def _apply_filters(self) -> None:
        search = self._search.text().lower().strip()
        for panel in self._panels:
            panel.apply_filter(search, self._active_filters)

    # ── View mode ──────────────────────────────────────────────────────────────

    def _set_list_mode(self) -> None:
        for panel in self._panels:
            panel.set_view_mode(False)
        self._list_btn.set_variant(ThemedButton.VARIANT_PRIMARY)
        self._grid_btn.set_variant(ThemedButton.VARIANT_GHOST)

    def _set_grid_mode(self) -> None:
        for panel in self._panels:
            panel.set_view_mode(True)
        self._list_btn.set_variant(ThemedButton.VARIANT_GHOST)
        self._grid_btn.set_variant(ThemedButton.VARIANT_PRIMARY)

    # ── Category menu ──────────────────────────────────────────────────────────

    def _show_category_menu(self, cat: CategoryFilter, btn: ThemedButton) -> None:
        menu = QMenu(self)
        all_act = menu.addAction("All")
        all_act.setCheckable(True)
        all_act.setChecked(self._active_filters[cat.name] is None)
        menu.addSeparator()
        for val in cat.values:
            act = menu.addAction(val)
            act.setCheckable(True)
            act.setChecked(self._active_filters[cat.name] == val)
        chosen = menu.exec(btn.mapToGlobal(QPoint(0, btn.height())))
        if chosen is None:
            return
        if chosen is all_act:
            self._active_filters[cat.name] = None
            btn.setText(f"{cat.name}: ALL")
        else:
            self._active_filters[cat.name] = chosen.text()
            btn.setText(f"{cat.name}: {chosen.text()}")
        self._apply_filters()
