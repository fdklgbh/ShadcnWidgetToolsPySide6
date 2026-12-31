"""主窗口：1:1 移植 ShadcnWidgetToolsExample/MainWindow.cpp。"""

from __future__ import annotations

import functools
import importlib
import inspect
import traceback

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from shiboken6 import isValid

from .pages import registry
from .pages.example import add_stay_on_top_button, keep
from . import APP_NAME, WINDOW_TITLE
from shadcn import __version__ as APP_VERSION
from shadcn.bootstrap import load
from shadcn.navigation import NavigationInterface

Shad = load()

Icon = Shad.ShadIconType.IconName
MenuButtonSize = Shad.ShadSidebarMenuButtonType.Size
Placement = Shad.ShadPlacementType

# MainWindow.cpp 中的常量
MINIMUM_WIDTH = 800
MINIMUM_HEIGHT = 600

USER_NAME = "shadcn"
USER_EMAIL = "m@example.com"
USER_INITIALS = "CN"


def icon_value(name: str):
    """注册表里图标写的是名字（如 "House"），这里转成 IconName 枚举。"""
    return getattr(Icon, name) if name else Icon.None_


def create_user_photo() -> QPixmap:
    """createUserPhoto：渐变底色 + 两个白色半透明椭圆的头像图。"""
    size = 160
    photo = QPixmap(size, size)
    photo.fill(Qt.GlobalColor.transparent)
    painter = QPainter(photo)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    gradient = QLinearGradient(QPointF(0, 0), QPointF(size, size))
    gradient.setColorAt(0.0, QColor(0x60, 0xA5, 0xFA))
    gradient.setColorAt(1.0, QColor(0x1E, 0x3A, 0x8A))
    painter.fillRect(photo.rect(), gradient)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 255, 255, 200))
    painter.drawEllipse(QRectF(size * 0.32, size * 0.2, size * 0.36, size * 0.36))
    painter.drawEllipse(QRectF(size * 0.14, size * 0.62, size * 0.72, size * 0.6))
    painter.end()
    keep(photo)
    return photo


def create_user_avatar(parent) -> "Shad.ShadAvatar":
    avatar = Shad.ShadAvatar(USER_INITIALS, parent)
    avatar.setShape(Shad.ShadAvatarType.Shape.Rounded)
    avatar.setImage(create_user_photo())
    return avatar


def create_user_menu_header(parent) -> QWidget:
    """createUserMenuHeader：头像 + 用户名 / 邮箱两行。"""
    avatar_margin = 2
    header = QWidget(parent)
    layout = QHBoxLayout(header)
    layout.setContentsMargins(4 - avatar_margin, 6 - avatar_margin, 4 - avatar_margin, 6 - avatar_margin)
    layout.setSpacing(8 - avatar_margin)
    layout.addWidget(create_user_avatar(header))
    text_layout = QVBoxLayout()
    text_layout.setContentsMargins(0, 0, 0, 0)
    text_layout.setSpacing(0)
    text_layout.addWidget(Shad.ShadLabel(USER_NAME, header))
    email_label = Shad.ShadLabel(USER_EMAIL, header)
    email_font = email_label.font()
    email_font.setPixelSize(12)
    email_font.setWeight(QFont.Weight.Normal)
    email_label.setFont(email_font)
    text_layout.addWidget(email_label)
    layout.addLayout(text_layout, 1)
    keep(layout, text_layout)
    return header


#: 语言切换会重建主窗口，旧窗口交给 Qt 延迟销毁；这里保留窗口引用，避免 Python 侧提前回收
_LIVE_WINDOWS: list = []


class MainWindow(Shad.ShadWindow):
    """示例主窗口：标题栏开关 + 侧栏 + 面包屑 + 页面栈。"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        _LIVE_WINDOWS.append(self)
        self.setMinimumSize(MINIMUM_WIDTH, MINIMUM_HEIGHT)
        self.resize(1200, 820)
        add_stay_on_top_button(self)

        self._theme = Shad.ShadTheme.getInstance()
        self._toaster = None
        self._home_button = None
        self._home_route = None
        self._home_page = None
        self._sidebar_demo_page = None
        self._pages = []           # 已创建的页面（保持引用）
        self._page_indexes = {}    # 侧栏按钮 -> 页面栈索引
        self._index_pages = {}     # 页面栈索引 -> 页面
        self._page_categories = {}  # 页面栈索引 -> 所属分类按钮
        self._category_pages = {}  # 分类按钮 -> 子页面按钮列表
        self._category_labels = {}  # 分类按钮 -> 分类名
        self._category_icons = {}  # 分类按钮 -> 图标
        self._categories = []
        self._settings_dialog = None  # 已打开的设置对话框（切换语言后要重新打开）
        # 每次把 _settings_dialog 指向某个对话框（或主动断开）都递增；销毁回调据此
        # 判断自己是否仍是当前所有者，避免旧对话框的延迟信号清掉新对话框的引用。
        self._settings_dialog_generation = 0
        self.skipped_pages = []    # 尚未移植 / 导入失败的页面模块

        self._build_title_bar()
        self._build_layout()
        # 主窗口的 toaster，需在使用它的页面之前创建
        self._toaster = Shad.ShadToaster.forWindow(self)
        self._add_user_menu()
        self._build_pages()
        self._activate_home()

    # ---- 标题栏 ----
    def _build_title_bar(self) -> None:
        actions = QWidget(self)
        layout = QHBoxLayout(actions)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self._rtl_switch = Shad.ShadSwitch("RTL", actions)
        self._rtl_switch.setChecked(QGuiApplication.layoutDirection() == Qt.LayoutDirection.RightToLeft)
        self._rtl_switch.setToolTip("切换从右到左布局")
        self._rtl_switch.toggled.connect(
            lambda checked: QGuiApplication.setLayoutDirection(
                Qt.LayoutDirection.RightToLeft if checked else Qt.LayoutDirection.LeftToRight
            )
        )
        layout.addWidget(self._rtl_switch)

        self._follow_system_switch = Shad.ShadSwitch(actions)
        self._follow_system_switch.setChecked(self._theme.isFollowSystemTheme())
        self._follow_system_switch.setText("跟随系统")
        self._follow_system_switch.setToolTip("跟随系统深浅色")
        # 注意：不要把 C++ 单例对象（ShadTheme / ShadToaster）的方法直接连到信号上——
        # PySide 会尝试把该方法注入对象的动态元对象并打印
        # 「addMetaMethod: … No Wrapper found」，用 lambda 包一层则走普通 Python 槽。
        self._follow_system_switch.toggled.connect(
            lambda checked: self._theme.setFollowSystemTheme(checked)
        )
        self._theme.followSystemThemeChanged.connect(self._follow_system_switch.setChecked)
        layout.addWidget(self._follow_system_switch)

        keep(layout)
        self.setTitleBarWidget(Shad.ShadWindowType.RightArea, actions)

    # ---- 侧栏与内容区 ----
    def _build_layout(self) -> None:
        """创建公共导航壳，并把它的控件别名到示例窗口的旧属性。"""
        self._navigation = NavigationInterface(
            self,
            brand=APP_NAME,
            brand_icon=Icon.Component,
            brand_description="v" + APP_VERSION,
            home_label="首页",
        )
        nav = self._navigation
        self._sidebar_layout = nav.sidebar_layout
        self._sidebar = nav.sidebar
        self._brand_button = nav.brand_button
        self._breadcrumb = nav.breadcrumb
        self._page_stack = nav.page_stack
        nav.currentChanged.connect(self._on_navigation_changed)
        self.setCentralWidget(nav)
        self.setWindowTitle(WINDOW_TITLE)

    def _on_navigation_changed(self, _route: str) -> None:
        # 侧栏页自带的演示也响应 Ctrl+B，显示该页时关闭主窗口的快捷键
        page = self._navigation.current_page
        self._sidebar_layout.setShortcutEnabled(page is not self._sidebar_demo_page)

    # ---- 用户菜单 ----
    def _add_user_menu(self) -> None:
        user_button = Shad.ShadSidebarMenuButton(self._sidebar)
        user_button.setText(USER_NAME)
        user_button.setDescription(USER_EMAIL)
        user_button.setButtonSize(MenuButtonSize.Large)
        user_button.setAvatar(create_user_avatar(user_button))
        user_button.setActionIcon(Icon.ChevronsUpDown)
        user_button.setActionAlwaysVisible(True)
        # 只打开菜单，不改变选中页面
        user_button.setSelectable(False)
        self._sidebar.footerLayout().addWidget(user_button)
        self._user_button = user_button

        user_menu = Shad.ShadDropdownMenu(self)
        user_menu.setMatchAnchorWidth(True)
        user_menu.addWidget(create_user_menu_header(user_menu))
        user_menu.addSeparator()
        upgrade_action = user_menu.addItem("升级到 Pro", Icon.Sparkles)
        user_menu.addSeparator()
        account_action = user_menu.addItem("账户", Icon.BadgeCheck)
        billing_action = user_menu.addItem("账单", Icon.CreditCard)
        notification_action = user_menu.addItem("通知", Icon.Bell)
        settings_action = user_menu.addItem("设置", Icon.Settings)
        user_menu.addSeparator()
        logout_action = user_menu.addItem("退出登录", Icon.LogOut)
        self._user_menu = user_menu
        self._user_menu_actions = [
            upgrade_action,
            account_action,
            billing_action,
            notification_action,
            settings_action,
            logout_action,
        ]

        # triggered(bool) 会占掉第一个位置参数，这里包一层不吃 checked
        settings_action.triggered.connect(lambda _checked=False: self._open_settings())
        user_menu.itemTriggered.connect(
            lambda action: None if action is settings_action else self._toaster.add("已选择：" + action.text())
        )
        user_menu.aboutToHide.connect(lambda: user_button.setOpen(False))
        user_button.clicked.connect(self._open_user_menu)
        user_button.actionClicked.connect(self._open_user_menu)

    def _open_user_menu(self, *_args) -> None:
        self._user_button.setOpen(True)
        expanded = self._sidebar.isExpanded()
        side = Placement.Side.Top if expanded else Placement.Side.Right
        align = Placement.Align.Start if expanded else Placement.Align.End
        self._user_menu.popup(self._user_button, side, align)

    def _open_settings(self, geometry=None):
        if not isinstance(geometry, QRect):
            # 从信号（triggered(bool) 等）误传进来时忽略，用对话框自己的默认几何
            geometry = None
        try:
            from .pages.settings_dialog import SettingsDialog
        except Exception:  # 尚未移植时不阻塞使用
            traceback.print_exc()
            self._toaster.add("设置对话框尚未移植")
            return None
        dialog = SettingsDialog(self._sidebar, self._toaster, self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        if geometry is not None:
            # 切换语言后重新打开时保持原来的位置
            dialog.setGeometry(geometry)
        dialog.open()
        self._settings_dialog_generation += 1
        generation = self._settings_dialog_generation
        self._settings_dialog = dialog
        # 关闭即销毁（WA_DeleteOnClose）。销毁信号延迟到达，且语言切换时旧对话框销毁前
        # 已经打开了新对话框；只允许当前代的所有者清理引用。信号槽内对象可能仍报告
        # isValid()，所以这里不能依赖对象有效性判断，只看 generation。
        dialog.destroyed.connect(functools.partial(self._on_settings_dialog_destroyed, generation))
        return dialog

    def _on_settings_dialog_destroyed(self, generation: int, *_args) -> None:
        if generation == self._settings_dialog_generation:
            self._settings_dialog_generation += 1
            self._settings_dialog = None

    def _live_settings_dialog(self):
        """返回仍然存活的设置对话框；已被关闭销毁时返回 None。"""
        dialog = self._settings_dialog
        if dialog is None or not isValid(dialog):
            self._settings_dialog = None
            return None
        return dialog

    def reload_for_language(self) -> None:
        """语言切换后就地重建窗口内容（窗口本身不隐藏，避免整个程序闪一下）。

        i18n 的补丁只在“设置文字”的那一刻生效，所以必须把控件重新建一遍才会换成新语言
        （C++ 示例靠 ExampleI18n::bind 原地重设文字，不重建）。重建保留当前页面与窗口位置，
        设置对话框在原位置重新打开；页面内的临时状态（输入内容、勾选）会重置。
        """
        index = self._page_stack.currentIndex()
        dialog = self._live_settings_dialog()
        dialog_geometry = None
        if dialog is not None and dialog.isVisible():
            dialog_geometry = dialog.geometry()
        self._settings_dialog_generation += 1
        self._settings_dialog = None
        if dialog is not None:
            dialog.close()

        # 丢弃旧内容：旧页面、侧栏、面包屑都挂在旧中央控件下，换掉时一并销毁
        self._pages = []
        self._page_indexes = {}
        self._index_pages = {}
        self._page_categories = {}
        self._category_pages = {}
        self._category_labels = {}
        self._category_icons = {}
        self._categories = []
        self._home_button = None
        self._home_route = None
        self._home_page = None
        self._sidebar_demo_page = None
        self._user_button = None
        self._user_menu = None
        self.skipped_pages = []

        self._build_title_bar()
        self._build_layout()
        self._toaster = Shad.ShadToaster.forWindow(self)
        self._add_user_menu()
        self._build_pages()
        self._activate_home()
        self.activate_index(index)
        if dialog_geometry is not None:
            self._open_settings(dialog_geometry)

    # ---- 页面注册 ----
    def _create_page(self, spec):
        """按注册表创建页面；未移植（导入失败）的页面会被跳过并记录。"""
        try:
            module = importlib.import_module("example.pages." + spec.module)
            page_class = getattr(module, spec.cls)
        except Exception:
            self.skipped_pages.append(spec.module)
            return None
        try:
            parameters = inspect.signature(page_class.__init__).parameters
            if "toaster" in parameters:
                page = page_class(self._page_stack, toaster=self._toaster)
            else:
                page = page_class(self._page_stack)
        except Exception:
            traceback.print_exc()
            self.skipped_pages.append(spec.module)
            return None
        return page

    def _build_pages(self) -> None:
        """将示例注册表挂到公共导航；路由沿用页面模块名。"""
        nav = self._navigation
        nav.add_group("start")
        for spec in registry.START_GROUP.pages:
            page = self._create_page(spec)
            if page is None:
                continue
            route = spec.module
            nav.add_item(route, page.get_title(), page, icon=spec.icon, group="start")
            self._remember_page(route, page)
            if spec.module == "home_page":
                self._home_route = route
                self._home_button = nav.button(route)
                self._home_page = page

        nav.add_group("components", registry.COMPONENT_GROUP.label)
        for number, category_spec in enumerate(registry.COMPONENT_GROUP.categories):
            category_key = "category-%d" % number
            nav.add_category(
                category_key, category_spec.label, group="components", icon=category_spec.icon
            )
            category = nav.category_button(category_key)
            self._categories.append(category)
            self._category_labels[category] = category_spec.label
            self._category_icons[category] = category_spec.icon
            self._category_pages[category] = []
            for spec in category_spec.pages:
                page = self._create_page(spec)
                if page is None:
                    continue
                route = spec.module
                nav.add_item(route, page.get_title(), page, parent=category_key)
                self._remember_page(route, page, category)
                if spec.cls == "SidebarPage":
                    self._sidebar_demo_page = page

        self._build_home_category_items()

    def _remember_page(self, route, page, category=None) -> None:
        """填写示例侧兼容索引；页面顺序与 page_stack 索引一致。"""
        button = self._navigation.button(route)
        index = self._page_stack.indexOf(page)
        self._page_indexes[button] = index
        self._index_pages[index] = page
        self._pages.append(page)
        if category is not None:
            self._page_categories[index] = category
            self._category_pages[category].append(button)

    def _build_home_category_items(self) -> None:
        """首页组件卡：每个分类一张可点击的卡，点击展开该分类并进入第一个页面。"""
        if self._home_page is None:
            return
        for category in self._categories:
            buttons = self._category_pages.get(category, [])
            titles = [self._index_pages[self._page_indexes[button]].get_title() for button in buttons]
            item = self._home_page.add_category_item(
                icon_value(self._category_icons[category]), self._category_labels[category], titles
            )
            if not buttons:
                continue
            first_route = self._navigation.route_for_button(buttons[0])
            if first_route is None:
                continue

            def on_clicked(_checked=False, route=first_route):
                self._navigation.switch_to(route)

            item.clicked.connect(on_clicked)

    # ---- 导航 ----
    def _activate_home(self) -> None:
        """建页完成后把首页设为品牌按钮目标并激活。"""
        if self._home_route is None:
            return
        self._navigation.set_home(self._home_route)
        self._navigation.switch_to(self._home_route)

    def _show_page(self, button) -> None:
        """兼容旧内部调用：按侧栏按钮切换页面（公共路径请用 NavigationInterface）。"""
        route = self._navigation.route_for_button(button)
        if route is not None:
            self._navigation.switch_to(route)

    def activate_index(self, index: int) -> None:
        """按页面栈索引激活页面（截图与自动化用）。"""
        route = self._navigation.route_at(index)
        if route is not None:
            self._navigation.switch_to(route)

    def _go_home(self) -> None:
        if self._home_route is not None:
            self._navigation.switch_to(self._home_route)
