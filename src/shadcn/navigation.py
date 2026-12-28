"""可复用的侧栏导航壳：侧栏分组 / 分类 / 子菜单 + 顶栏 + 面包屑 + 页面栈。

它只负责导航和页面容器，不创建主窗口、标题栏、主题或用户菜单；可以直接放进
任何 QMainWindow / ShadWindow 的中央控件，也可以单独使用。示例：

    nav = NavigationInterface(brand="控制台", brand_icon=Shad.ShadIconType.IconName.House)
    nav.add_group("main")
    nav.add_item("home", "首页", HomePage(), group="main", icon=Icon.House)
    nav.add_category("settings", "设置", group="main", icon=Icon.Settings)
    nav.add_item("appearance", "外观", AppearancePage(), parent="settings")
    nav.set_home("home")
    nav.switch_to("home")
    window.setCentralWidget(nav)

图标可传 ShadIconType.IconName 枚举，也可传图标名（如 "House"）；None 表示无图标。
页面在 add_item 时立即创建（传 QWidget）或调用（传零参工厂）；路由不能重复。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from .bootstrap import load

Shad = load()

Icon = Shad.ShadIconType.IconName
Collapsible = Shad.ShadSidebarType.Collapsible
MenuButtonSize = Shad.ShadSidebarMenuButtonType.Size

#: ShadWindow 焦点环预留：16/24px 的标题栏左右留白扣除 3px。
_HEADER_MARGINS = (13, 0, 21, 0)
_HEADER_HEIGHT = 56
_SIDEBAR_MIN_WIDTH = 170
_SIDEBAR_MAX_WIDTH = 270
_SIDEBAR_WIDTH = 240

__all__ = ["NavigationInterface"]


def _icon(value: Any):
    """接受 None / IconName / 图标名，统一成 ShadIconType.IconName。"""
    if value is None:
        return Icon.None_
    if isinstance(value, str):
        name = value or "None_"
        try:
            return getattr(Icon, name)
        except AttributeError as error:
            raise ValueError("unknown icon: %r" % value) from error
    return value


@dataclass(frozen=True)
class _Group:
    key: str
    title: str
    button: Any


@dataclass(frozen=True)
class _Category:
    key: str
    title: str
    group_key: str
    button: Any


@dataclass(frozen=True)
class _Item:
    key: str
    title: str
    page: QWidget
    button: Any
    index: int
    group_key: str
    category_key: str | None


class NavigationInterface(QWidget):
    """侧栏导航 + 面包屑 + 页面栈，不依赖示例应用的主题和设置代码。

    公共控件（可自行调整样式或添加菜单）：``sidebar``、``sidebar_layout``、
    ``header``、``breadcrumb``、``page_stack``、``brand_button``（未设品牌时为 None）。
    ``currentChanged`` 只在当前页面真的改变时发出，参数为路由字符串。
    """

    currentChanged = Signal(str)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        brand: str | None = None,
        brand_icon: Any = None,
        brand_description: str = "",
        home_label: str = "首页",
    ) -> None:
        super().__init__(parent)
        self._groups: dict[str, _Group] = {}
        self._categories: dict[str, _Category] = {}
        self._items: dict[str, _Item] = {}
        self._route_order: list[str] = []
        self._button_routes: dict[Any, str] = {}
        self._current_route: str | None = None
        self._home_route: str | None = None
        self.home_label = home_label
        self.brand_button = None

        # 整块导航是任意 QWidget 的子控件；独立使用时不需要额外窗口。
        self._root_layout = QVBoxLayout(self)
        self._root_layout.setContentsMargins(0, 0, 0, 0)
        self._root_layout.setSpacing(0)
        self._root_layout.addWidget(Shad.ShadSeparator(Qt.Orientation.Horizontal, self))

        self.sidebar_layout = Shad.ShadSidebarLayout(self)
        self._root_layout.addWidget(self.sidebar_layout, 1)
        self.sidebar = Shad.ShadSidebar(self.sidebar_layout)
        self.sidebar.setExpandedWidthRange(_SIDEBAR_MIN_WIDTH, _SIDEBAR_MAX_WIDTH)
        self.sidebar.setExpandedWidth(_SIDEBAR_WIDTH)
        self.sidebar.setCollapsible(Collapsible.Icon)
        self.sidebar.setResizable(True)
        self.sidebar.setSubMenuExclusive(True)

        if brand:
            button = Shad.ShadSidebarMenuButton(_icon(brand_icon), brand, self.sidebar)
            button.setButtonSize(MenuButtonSize.Large)
            if brand_description:
                button.setDescription(brand_description)
            button.setSelectable(False)
            button.clicked.connect(self._on_brand_clicked)
            self.sidebar.headerLayout().addWidget(button)
            self.brand_button = button
        self.sidebar_layout.setSidebar(self.sidebar)

        self._main_area = QWidget(self.sidebar_layout)
        self._main_layout = QVBoxLayout(self._main_area)
        self._main_layout.setContentsMargins(0, 0, 0, 0)
        self._main_layout.setSpacing(0)

        self.header = QWidget(self._main_area)
        self.header.setFixedHeight(_HEADER_HEIGHT)
        self._header_layout = QHBoxLayout(self.header)
        self._header_layout.setContentsMargins(*_HEADER_MARGINS)
        self._header_layout.setSpacing(8)
        self._sidebar_trigger = Shad.ShadSidebarTrigger(self.sidebar, self.header)
        self._sidebar_trigger.setToolTip("切换侧栏（Ctrl+B / Cmd+B）")
        self._header_separator = Shad.ShadSeparator(Qt.Orientation.Vertical, self.header)
        self._header_separator.setFixedHeight(16)
        self.breadcrumb = Shad.ShadBreadcrumb(self.header)
        self.breadcrumb.linkClicked.connect(self._on_breadcrumb_clicked)
        self._header_layout.addWidget(self._sidebar_trigger)
        self._header_layout.addWidget(self._header_separator)
        self._header_layout.addWidget(self.breadcrumb)
        self._header_layout.addStretch(1)

        self.page_stack = Shad.ShadStackedWidget(self._main_area)
        self._main_layout.addWidget(self.header)
        self._main_layout.addWidget(Shad.ShadSeparator(Qt.Orientation.Horizontal, self._main_area))
        self._main_layout.addWidget(self.page_stack, 1)
        self.sidebar_layout.setContentWidget(self._main_area)

        self.sidebar.itemActivated.connect(self._on_item_activated)

    # ---- 构建导航 ----
    @staticmethod
    def _check_key(key: str, kind: str) -> None:
        if not isinstance(key, str) or not key:
            raise ValueError("%s key must be a non-empty string" % kind)

    def add_group(self, key: str, title: str = "") -> None:
        """在侧栏末尾添加分组；key 仅用于后续 group=/parent= 引用。"""
        self._check_key(key, "group")
        if key in self._groups:
            raise ValueError("duplicate group key: %r" % key)
        button = self.sidebar.addGroup(title)
        self._groups[key] = _Group(key, title, button)

    def add_category(self, key: str, title: str, *, group: str, icon: Any = None) -> None:
        """在分组中添加可展开的子菜单分类（本身不是页面）。"""
        self._check_key(key, "category")
        if key in self._categories:
            raise ValueError("duplicate category key: %r" % key)
        if group not in self._groups:
            raise KeyError("unknown group: %r" % group)
        button = self._groups[group].button.addItem(_icon(icon), title)
        self._categories[key] = _Category(key, title, group, button)

    def add_item(
        self,
        key: str,
        title: str,
        page: QWidget | Callable[[], QWidget],
        *,
        icon: Any = None,
        group: str | None = None,
        parent: str | None = None,
    ) -> None:
        """添加页面并加入导航；``group`` 直接挂分组，``parent`` 挂分类子菜单。

        两者必须且只能提供一个。page 可为现成 QWidget 或返回 QWidget 的零参工厂。
        """
        self._check_key(key, "item")
        if key in self._items:
            raise ValueError("duplicate item route: %r" % key)
        if (group is None) == (parent is None):
            raise ValueError("provide exactly one of group= or parent=")
        if group is not None:
            if group not in self._groups:
                raise KeyError("unknown group: %r" % group)
            group_key = group
            category_key = None
            group_button = self._groups[group].button
        else:
            if parent not in self._categories:
                raise KeyError("unknown category: %r" % parent)
            category = self._categories[parent]
            group_key = category.group_key
            category_key = parent
            group_button = category.button

        if isinstance(page, QWidget):
            widget = page
        elif callable(page):
            widget = page()
        else:
            raise TypeError("page must be a QWidget or a zero-argument factory")
        if not isinstance(widget, QWidget):
            raise TypeError("page factory must return a QWidget")

        if category_key is None:
            button = group_button.addItem(_icon(icon), title)
        else:
            # ShadSidebarMenuButton.addSubItem(text, icon=None)。分类子项默认无图标。
            button = group_button.addSubItem(title, _icon(icon))
        index = self.page_stack.addWidget(widget)
        self._items[key] = _Item(key, title, widget, button, index, group_key, category_key)
        self._route_order.append(key)
        self._button_routes[button] = key

    # ---- 公共查询 ----
    @property
    def current_route(self) -> str | None:
        """当前路由；还没有调用 switch_to 时为 None。"""
        return self._current_route

    @property
    def current_page(self) -> QWidget | None:
        if self._current_route is None:
            return None
        return self._items[self._current_route].page

    @property
    def routes(self) -> tuple[str, ...]:
        return tuple(self._route_order)

    @property
    def pages(self) -> tuple[QWidget, ...]:
        return tuple(self._items[key].page for key in self._route_order)

    def page(self, route: str) -> QWidget:
        """按路由取页面；未知路由抛 KeyError。"""
        return self._item(route).page

    def button(self, route: str) -> Any:
        """按路由取对应的侧栏按钮（ShadSidebarMenuButton）。"""
        return self._item(route).button

    def category_button(self, key: str) -> Any:
        """按分类 key 取可展开的子菜单按钮。"""
        try:
            return self._categories[key].button
        except KeyError:
            raise KeyError("unknown category: %r" % key) from None

    def route_at(self, index: int) -> str | None:
        """按page_stack 索引反查路由；没有页面时返回 None。"""
        for route in self._route_order:
            if self._items[route].index == index:
                return route
        return None

    def route_for_button(self, button: Any) -> str | None:
        """按侧栏按钮换路由（可用于自定义快捷键/外部菜单）。"""
        return self._button_routes.get(button)

    def _item(self, route: str) -> _Item:
        try:
            return self._items[route]
        except KeyError:
            raise KeyError("unknown route: %r" % route) from None

    # ---- 切换与面包屑 ----
    def set_home(self, route: str) -> None:
        """设置首页路由：品牌按钮回这里，非首页的面包屑以此处 home_label 为首项。"""
        self._item(route)
        self._home_route = route
        self._update_breadcrumb()

    def switch_to(self, route: str) -> None:
        """切换到指定页面；更新侧栏选中、展开所属分类，并在路由变化时发信号。"""
        item = self._item(route)
        self.sidebar.setActiveButton(item.button)
        if item.category_key is not None:
            self._categories[item.category_key].button.setSubMenuExpanded(True)
        self._navigate(item)

    def _on_item_activated(self, button: Any) -> None:
        route = self._button_routes.get(button)
        if route is None:
            return
        self._navigate(self._items[route])

    def _on_brand_clicked(self, *_args) -> None:
        if self._home_route is not None:
            self.switch_to(self._home_route)

    def _navigate(self, item: _Item) -> None:
        previous_route = self._current_route
        if self.page_stack.currentIndex() != item.index:
            self.page_stack.setCurrentIndex(item.index)
        self._current_route = item.key
        self._update_breadcrumb()
        if previous_route != item.key:
            self.currentChanged.emit(item.key)

    def _on_breadcrumb_clicked(self, index: int) -> None:
        if index == 0 and self._home_route is not None:
            self.switch_to(self._home_route)
            return
        if self._current_route is None:
            return
        category_key = self._items[self._current_route].category_key
        if category_key is not None:
            self._categories[category_key].button.setSubMenuExpanded(True)

    def _update_breadcrumb(self) -> None:
        route = self._current_route
        if route is None:
            return
        if route == self._home_route:
            self.breadcrumb.setPath([self.home_label])
            return
        item = self._items[route]
        path = [self.home_label] if self._home_route is not None else []
        if item.category_key is not None:
            path.append(self._categories[item.category_key].title)
        path.append(item.title)
        self.breadcrumb.setPath(path)
