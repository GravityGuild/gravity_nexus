"""TimerTreeWidget — file-explorer-style tree for organising timer triggers."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMenu,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

from models.timer_model import TimerDefinition
from theme.theme_spec import ColorRole
from theme.theme_manager import ThemeManager
from ui.widgets.icon_label import AppIcon, icon_pixmap
from ui.widgets.toggle_switch import ToggleSwitch

_ITEM_CATEGORY = QTreeWidgetItem.ItemType.UserType + 1
_ITEM_TIMER = QTreeWidgetItem.ItemType.UserType + 2

# Data roles stored on items
_ROLE_DEFN = Qt.ItemDataRole.UserRole  # TimerDefinition on timer items
_ROLE_TOGGLE = Qt.ItemDataRole.UserRole + 1  # ToggleSwitch reference (rebuilt after drag)

class _SelectionDelegate(QStyledItemDelegate):
    """Restricts selection highlight to the content area (visualRect), not the indent gutter."""

    def paint(self, painter, option, index) -> None:
        if option.state & QStyle.StateFlag.State_Selected:
            opt = QStyleOptionViewItem(option)
            opt.state &= ~QStyle.StateFlag.State_Selected
            super().paint(painter, opt, index)
            view = option.widget
            if view is not None:
                sel = QColor(ThemeManager.instance().get_color(ColorRole.ACCENT_PRIMARY))
                sel.setAlpha(45)
                painter.fillRect(view.visualRect(index), sel)
        else:
            super().paint(painter, option, index)


class TimerTreeWidget(QTreeWidget):
    """Tree widget for managing timer triggers with category folders.

    Supports drag-and-drop reordering, collapsible categories, and double-click
    to open the edit dialog.
    """

    timer_edit_requested = Signal(QTreeWidgetItem)
    add_timer_requested = Signal(object)  # argument: parent QTreeWidgetItem or None
    item_toggled = Signal(str, bool)  # (timer name, enabled)

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        *,
        readonly: bool = False,
    ) -> None:
        super().__init__(parent)
        self._readonly = readonly

        self.setColumnCount(1)
        self.setHeaderHidden(True)

        if readonly:
            self.setDragDropMode(QAbstractItemView.DragDropMode.NoDragDrop)
            self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
            self.setObjectName("TimerTreeReadonly")
        else:
            self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
            self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
            self.setObjectName("TimerTree")
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.setIndentation(20)
        self.setAnimated(True)
        self.setExpandsOnDoubleClick(False)

        if not readonly:
            self.customContextMenuRequested.connect(self._show_context_menu)
            self.setItemDelegate(_SelectionDelegate(self))
        self.itemDoubleClicked.connect(self._on_double_click)

        accent_hex = ThemeManager.instance().get_color(ColorRole.ACCENT_PRIMARY)
        self._px_expanded = icon_pixmap(AppIcon.CHEVRON_DOWN, size=14, color=accent_hex)
        self._px_collapsed = icon_pixmap(AppIcon.CHEVRON_RIGHT, size=14, color=accent_hex)

    # ── Mouse handling ─────────────────────────────────────────────────────────

    def mousePressEvent(self, event) -> None:  # noqa: ANN001
        if self.itemAt(event.position().toPoint()) is None:
            self.clearSelection()
            self.setCurrentItem(None)
        super().mousePressEvent(event)

    # ── Branch painting ────────────────────────────────────────────────────────

    def drawBranches(self, painter, rect, index) -> None:  # noqa: ANN001
        item = self.itemFromIndex(index)
        if item is None or item.childCount() == 0:
            return
        px = self._px_expanded if item.isExpanded() else self._px_collapsed
        x = rect.left() + (rect.width() - px.width()) // 2
        y = rect.top() + (rect.height() - px.height()) // 2
        painter.drawPixmap(x, y, px)

    # ── Public API ─────────────────────────────────────────────────────────────

    def add_category(
        self, name: str, parent_item: Optional[QTreeWidgetItem] = None
    ) -> QTreeWidgetItem:
        item = QTreeWidgetItem([name], _ITEM_CATEGORY)
        item.setFlags(
            Qt.ItemFlag.ItemIsEnabled
            | Qt.ItemFlag.ItemIsSelectable
            | Qt.ItemFlag.ItemIsDragEnabled
            | Qt.ItemFlag.ItemIsDropEnabled
        )
        fg = QColor(ThemeManager.instance().get_color(ColorRole.ACCENT_PRIMARY))
        fg.setAlpha(200)
        item.setForeground(0, fg)
        if parent_item is not None:
            parent_item.addChild(item)
        else:
            self.addTopLevelItem(item)
        item.setExpanded(True)
        return item

    def add_timer(
        self,
        defn: TimerDefinition,
        parent_item: Optional[QTreeWidgetItem] = None,
    ) -> QTreeWidgetItem:
        item = QTreeWidgetItem([""], _ITEM_TIMER)
        item.setFlags(
            Qt.ItemFlag.ItemIsEnabled
            | Qt.ItemFlag.ItemIsSelectable
            | Qt.ItemFlag.ItemIsDragEnabled
        )
        item.setData(0, _ROLE_DEFN, defn)
        if parent_item is not None:
            parent_item.addChild(item)
        else:
            self.addTopLevelItem(item)
        self._set_timer_widget(item)
        return item

    def load_tree(self, data: list[dict]) -> None:
        self.clear()
        for d in data:
            self._load_node(d, None)

    def to_tree(self) -> list[dict]:
        result = []
        for i in range(self.topLevelItemCount()):
            item = self.topLevelItem(i)
            if item is not None:
                result.append(self._item_to_dict(item))
        return result

    def apply_overrides(self, overrides: dict[str, bool]) -> None:
        """Set toggle state for each timer whose name appears in *overrides*."""
        self._apply_overrides_to(self.invisibleRootItem(), overrides)

    def get_overrides(self) -> dict[str, bool]:
        """Return {name: enabled} for every timer item currently in the tree."""
        result: dict[str, bool] = {}
        self._collect_overrides(self.invisibleRootItem(), result)
        return result

    def _apply_overrides_to(
        self, parent: QTreeWidgetItem, overrides: dict[str, bool]
    ) -> None:
        for i in range(parent.childCount()):
            child = parent.child(i)
            if child.type() == _ITEM_TIMER:
                defn: TimerDefinition = child.data(0, _ROLE_DEFN)
                if defn is not None and defn.name in overrides:
                    defn.enabled = overrides[defn.name]
                    self._set_timer_widget(child)
            self._apply_overrides_to(child, overrides)

    def _collect_overrides(
        self, parent: QTreeWidgetItem, result: dict[str, bool]
    ) -> None:
        for i in range(parent.childCount()):
            child = parent.child(i)
            if child.type() == _ITEM_TIMER:
                toggle: Optional[ToggleSwitch] = child.data(0, _ROLE_TOGGLE)
                defn: TimerDefinition = child.data(0, _ROLE_DEFN)
                if defn is not None and toggle is not None:
                    result[defn.name] = toggle.is_checked()
            self._collect_overrides(child, result)

    def current_category(self) -> Optional[QTreeWidgetItem]:
        """Return the selected category item, or the parent category if a timer is selected."""
        item = self.currentItem()
        if item is None:
            return None
        if item.type() == _ITEM_CATEGORY:
            return item
        if item.type() == _ITEM_TIMER and item.parent() is not None:
            parent = item.parent()
            if parent.type() == _ITEM_CATEGORY:
                return parent
        return None

    # ── Drag-drop ──────────────────────────────────────────────────────────────

    def dropEvent(self, event) -> None:  # noqa: ANN001
        # Before the drop, capture enabled states keyed by item id()
        enabled_map: dict[int, bool] = {}
        self._capture_enabled(self.invisibleRootItem(), enabled_map)

        super().dropEvent(event)

        # Restore toggle widgets (setItemWidget is cleared by InternalMove)
        self._rebuild_timer_widgets(self.invisibleRootItem(), enabled_map)

    def _capture_enabled(
        self, parent: QTreeWidgetItem, out: dict[int, bool]
    ) -> None:
        for i in range(parent.childCount()):
            child = parent.child(i)
            if child.type() == _ITEM_TIMER:
                toggle = child.data(0, _ROLE_TOGGLE)
                defn: TimerDefinition = child.data(0, _ROLE_DEFN)
                if toggle is not None:
                    out[id(defn)] = toggle.is_checked()
            self._capture_enabled(child, out)

    def _rebuild_timer_widgets(
        self, parent: QTreeWidgetItem, enabled_map: dict[int, bool]
    ) -> None:
        for i in range(parent.childCount()):
            child = parent.child(i)
            if child.type() == _ITEM_TIMER:
                defn: TimerDefinition = child.data(0, _ROLE_DEFN)
                if defn is not None:
                    # Restore enabled state captured before the drop
                    if id(defn) in enabled_map:
                        defn.enabled = enabled_map[id(defn)]
                    self._set_timer_widget(child)
            self._rebuild_timer_widgets(child, enabled_map)

    # ── Widget helpers ─────────────────────────────────────────────────────────

    def _set_timer_widget(self, item: QTreeWidgetItem) -> None:
        defn: TimerDefinition = item.data(0, _ROLE_DEFN)
        if defn is None:
            return
        row = QWidget()
        row.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        hl = QHBoxLayout(row)
        hl.setContentsMargins(4, 2, 4, 2)
        hl.setSpacing(8)

        toggle = ToggleSwitch(checked=defn.enabled)
        toggle.toggled.connect(lambda checked, d=defn: setattr(d, "enabled", checked))
        toggle.toggled.connect(lambda checked, n=defn.name: self.item_toggled.emit(n, checked))

        name_lbl = QLabel(defn.name)
        name_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        hl.addWidget(toggle)
        hl.addWidget(name_lbl)
        hl.addStretch()

        self.setItemWidget(item, 0, row)
        item.setData(0, _ROLE_TOGGLE, toggle)

    # ── Serialisation ──────────────────────────────────────────────────────────

    def _item_to_dict(self, item: QTreeWidgetItem) -> dict:
        if item.type() == _ITEM_CATEGORY:
            return {
                "type": "category",
                "name": item.text(0),
                "expanded": item.isExpanded(),
                "children": [
                    self._item_to_dict(item.child(i))
                    for i in range(item.childCount())
                ],
            }
        defn: TimerDefinition = item.data(0, _ROLE_DEFN)
        toggle: Optional[ToggleSwitch] = item.data(0, _ROLE_TOGGLE)
        enabled = toggle.is_checked() if toggle is not None else defn.enabled
        return TimerDefinition(
            name=defn.name,
            duration_secs=defn.duration_secs,
            enabled=enabled,
            preset_name=defn.preset_name,
        ).to_dict()

    def _load_node(
        self, d: dict, parent_item: Optional[QTreeWidgetItem]
    ) -> None:
        if d.get("type") == "category":
            cat_item = self.add_category(d["name"], parent_item)
            cat_item.setExpanded(d.get("expanded", True))
            for child in d.get("children", []):
                self._load_node(child, cat_item)
        else:
            defn = TimerDefinition.from_dict(d)
            self.add_timer(defn, parent_item)

    # ── Context menu ───────────────────────────────────────────────────────────

    def _show_context_menu(self, pos) -> None:  # noqa: ANN001
        item = self.itemAt(pos)
        menu = QMenu(self)

        if item is None:
            menu.addAction("Add Timer", lambda: self.add_timer_requested.emit(None))
            menu.addAction("Add Category", self._add_category_root)
        elif item.type() == _ITEM_CATEGORY:
            menu.addAction("Add Timer Here", lambda: self._request_add_timer_to(item))
            menu.addAction("Add Sub-Category", lambda: self._add_sub_category(item))
            menu.addSeparator()
            menu.addAction("Rename", lambda: self._rename_category(item))
            menu.addAction("Delete", lambda: self._delete_item(item))
        elif item.type() == _ITEM_TIMER:
            menu.addAction("Edit", lambda: self.timer_edit_requested.emit(item))
            menu.addSeparator()
            menu.addAction("Delete", lambda: self._delete_item(item))

        menu.exec(self.viewport().mapToGlobal(pos))

    # ── Double-click ───────────────────────────────────────────────────────────

    def _on_double_click(self, item: QTreeWidgetItem, _: int) -> None:
        if self._readonly:
            return
        if item.type() == _ITEM_TIMER:
            self.timer_edit_requested.emit(item)
        elif item.type() == _ITEM_CATEGORY:
            self._rename_category(item)

    # ── Category operations ────────────────────────────────────────────────────

    def _add_category_root(self) -> None:
        name, ok = QInputDialog.getText(self, "New Category", "Category name:")
        if ok and name.strip():
            cat = self.add_category(name.strip())
            self.setCurrentItem(cat)

    def _add_sub_category(self, parent_item: QTreeWidgetItem) -> None:
        name, ok = QInputDialog.getText(self, "New Sub-Category", "Category name:")
        if ok and name.strip():
            cat = self.add_category(name.strip(), parent_item)
            parent_item.setExpanded(True)
            self.setCurrentItem(cat)

    def _rename_category(self, item: QTreeWidgetItem) -> None:
        current_name = item.text(0)
        name, ok = QInputDialog.getText(
            self, "Rename Category", "Category name:", text=current_name
        )
        if ok and name.strip():
            item.setText(0, name.strip())

    def _delete_item(self, item: QTreeWidgetItem) -> None:
        parent = item.parent()
        if parent is not None:
            parent.removeChild(item)
        else:
            idx = self.indexOfTopLevelItem(item)
            if idx >= 0:
                self.takeTopLevelItem(idx)

    def refresh_timer_item(self, item: QTreeWidgetItem) -> None:
        """Rebuild the row widget for a timer item after its definition changes."""
        self._set_timer_widget(item)

    def all_timer_names(self) -> list[str]:
        """Return the names of all timer items in the tree."""
        names: list[str] = []
        def _collect(parent: Optional[QTreeWidgetItem]) -> None:
            count = parent.childCount() if parent else self.topLevelItemCount()
            for i in range(count):
                item = parent.child(i) if parent else self.topLevelItem(i)
                if item is None:
                    continue
                if item.type() == _ITEM_TIMER:
                    defn = item.data(0, Qt.ItemDataRole.UserRole)
                    if defn:
                        names.append(defn.name)
                elif item.type() == _ITEM_CATEGORY:
                    _collect(item)
        _collect(None)
        return names

    def _request_add_timer_to(self, parent_item: QTreeWidgetItem) -> None:
        self.setCurrentItem(parent_item)
        self.add_timer_requested.emit(parent_item)
