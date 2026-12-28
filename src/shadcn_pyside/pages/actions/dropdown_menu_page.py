"""下拉菜单页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/DropdownMenuPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

ButtonType = Shad.ShadButtonType
IconType = Shad.ShadIconType


def shortcut_text(sequence):
    """对应 ShadKbdGroup::shortcutText：按平台生成快捷键提示。"""
    return Shad.ShadKbdGroup.shortcutText(QKeySequence(sequence))


class DropdownMenuPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "下拉菜单",
            "ShadDropdownMenu：菜单项用 QAction 表示的下拉菜单，支持复选项、分组与分隔线。",
            parent,
        )

        # ---- 基础用法 ----
        basic_card = self.add_section("基础用法", "点击按钮打开菜单，支持键盘操作")
        account_button = Shad.ShadButton("打开菜单", ButtonType.Outline, self)
        account_menu = Shad.ShadDropdownMenu(self)
        account_menu_label = account_menu.addLabel("我的账户")
        account_menu.addSeparator()
        # 快捷键提示按平台生成：macOS 为 ⇧⌘P，其他平台为 Ctrl+Shift+P
        profile_action = account_menu.addItem(
            "个人资料", IconType.User, shortcut_text("Ctrl+Shift+P")
        )
        billing_action = account_menu.addItem("账单", IconType.CreditCard, shortcut_text("Ctrl+B"))
        settings_action = account_menu.addItem("设置", IconType.Settings, shortcut_text("Ctrl+S"))
        shortcuts_action = account_menu.addItem(
            "键盘快捷键", IconType.Keyboard, shortcut_text("Ctrl+K")
        )
        account_menu.addSeparator()
        team_action = account_menu.addItem("团队", IconType.Users)
        invite_action = account_menu.addItem("邀请成员", IconType.UserPlus)
        account_menu.addSeparator()
        account_menu.addItem("GitHub", IconType.Github)
        support_action = account_menu.addItem("帮助与支持", IconType.LifeBuoy)
        api_action = account_menu.addItem("API", IconType.Cloud)
        api_action.setEnabled(False)
        account_menu.addSeparator()
        logout_action = account_menu.addItem(
            "退出登录", IconType.LogOut, shortcut_text("Ctrl+Shift+Q")
        )

        account_label = Shad.ShadLabel(self)
        account_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        # 最近点击的菜单项
        last_action = {"value": None}

        def update_account_label():
            action = last_action["value"]
            if action is not None:
                account_label.setText("最近点击: %s" % action.text())
            else:
                account_label.setText("最近点击: 无")

        def on_account_item_triggered(action):
            last_action["value"] = action
            update_account_label()

        update_account_label()
        account_button.clicked.connect(lambda: account_menu.popup(account_button))
        account_menu.itemTriggered.connect(on_account_item_triggered)
        self.add_row(basic_card, [account_button, account_label])

        # ---- 复选项 ----
        checkable_card = self.add_section("复选项", "点击复选项切换勾选，菜单保持打开")
        view_button = Shad.ShadButton("外观", ButtonType.Outline, self)
        view_button.setShadIcon(IconType.PanelTop)
        view_menu = Shad.ShadDropdownMenu(self)
        view_menu.addLabel("外观")
        view_menu.addSeparator()
        status_bar_action = view_menu.addCheckableItem("状态栏", True)
        activity_bar_action = view_menu.addCheckableItem("活动栏", False)
        activity_bar_action.setEnabled(False)
        panel_action = view_menu.addCheckableItem("面板", False)

        view_label = Shad.ShadLabel(self)
        view_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_view_label():
            view_label.setText(
                "状态栏: %s    面板: %s"
                % (
                    "显示" if status_bar_action.isChecked() else "隐藏",
                    "显示" if panel_action.isChecked() else "隐藏",
                )
            )

        update_view_label()
        status_bar_action.toggled.connect(lambda _checked: update_view_label())
        panel_action.toggled.connect(lambda _checked: update_view_label())
        view_button.clicked.connect(lambda: view_menu.popup(view_button))
        self.add_row(checkable_card, [view_button, view_label])

        # ---- 危险操作与右对齐 ----
        destructive_card = self.add_section("危险操作与右对齐", "危险操作样式，菜单与按钮右对齐弹出")
        more_button = Shad.ShadButton("", ButtonType.Outline, self)
        more_button.setButtonSize(ButtonType.Icon)
        more_button.setShadIcon(IconType.Ellipsis)
        more_menu = Shad.ShadDropdownMenu(self)
        edit_action = more_menu.addItem("编辑", IconType.Pencil)
        duplicate_action = more_menu.addItem("复制", IconType.Copy, shortcut_text("Ctrl+D"))
        more_menu.addSeparator()
        delete_action = more_menu.addItem("删除", IconType.Trash2)
        more_menu.setItemDestructive(delete_action, True)
        more_button.clicked.connect(
            lambda: more_menu.popup(more_button, Qt.AlignmentFlag.AlignRight)
        )
        self.add_row(destructive_card, [more_button])
