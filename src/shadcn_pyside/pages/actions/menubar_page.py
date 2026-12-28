"""菜单栏页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/MenubarPage.cpp。"""

from PySide6.QtGui import QActionGroup, QKeySequence

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

IconType = Shad.ShadIconType


def shortcut_text(sequence):
    """对应文件内的 shortcut()：按平台生成快捷键提示。"""
    return Shad.ShadKbdGroup.shortcutText(QKeySequence(sequence))


def add_shortcut_item(menu, sequence):
    """对应 addShortcutItem：系统菜单栏只显示 QAction::shortcut。"""
    action = menu.addItem("", IconType.None_, shortcut_text(sequence))
    action.setShortcut(QKeySequence(sequence))
    return action


class _StatusTracker:
    """对应 updateStatusText / trackTriggered：记录最近点击的菜单项文字。

    注意：菜单项的 QAction 由 C++ 创建，页面把这些菜单挂进 ShadCard 之后，之前取到的
    Python 包装体会被 shiboken 判为失效（C++ 对象本身还活着），回调里再访问就会抛
    RuntimeError: Internal C++ object (QAction) already deleted。
    所以这里只在连接时取一次文字，回调里不再碰 QAction。
    """

    def __init__(self, label):
        self.label = label
        self.text = ""
        self.update()

    def update(self):
        if self.text:
            self.label.setText("最近点击: %s" % self.text)
        else:
            self.label.setText("最近点击: 无")

    def track(self, *actions):
        """连接 QAction::triggered，系统菜单栏中点击同样生效。"""
        for action in actions:
            text = action.text()
            action.triggered.connect(lambda _checked=False, t=text: self._on_triggered(t))

    def _on_triggered(self, text):
        self.text = text
        self.update()


class MenubarPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("菜单栏", "ShadMenubar：常驻的菜单栏。", parent)

        # ---- 基础用法 ----
        basic_card = self.add_section("基础用法", "子菜单、复选与单选")
        menubar = Shad.ShadMenubar(self)
        basic_status = Shad.ShadLabel(self)
        basic_status.setColorRole(Shad.ShadThemeType.MutedForeground)
        tracker = _StatusTracker(basic_status)

        # 文件
        file_menu = menubar.addMenu("")
        new_tab_action = add_shortcut_item(file_menu, "Ctrl+T")
        new_window_action = add_shortcut_item(file_menu, "Ctrl+N")
        incognito_action = file_menu.addItem("")
        incognito_action.setEnabled(False)
        file_menu.addSeparator()
        share_menu = file_menu.addMenu("")
        email_action = share_menu.addItem("")
        messages_action = share_menu.addItem("")
        notes_action = share_menu.addItem("")
        file_menu.addSeparator()
        print_action = add_shortcut_item(file_menu, "Ctrl+P")

        new_tab_action.setText("新建标签页")
        new_window_action.setText("新建窗口")
        incognito_action.setText("新建无痕窗口")
        share_menu.menuAction().setText("分享")
        email_action.setText("邮件链接")
        messages_action.setText("消息")
        notes_action.setText("备忘录")
        print_action.setText("打印…")
        tracker.track(
            new_tab_action,
            new_window_action,
            incognito_action,
            share_menu.menuAction(),
            print_action,
        )
        tracker.track(email_action, messages_action, notes_action)

        # 编辑
        edit_menu = menubar.addMenu("")
        undo_action = add_shortcut_item(edit_menu, "Ctrl+Z")
        redo_action = add_shortcut_item(edit_menu, "Ctrl+Shift+Z")
        edit_menu.addSeparator()
        find_menu = edit_menu.addMenu("")
        search_web_action = find_menu.addItem("")
        find_menu.addSeparator()
        find_action = find_menu.addItem("")
        find_next_action = find_menu.addItem("")
        find_previous_action = find_menu.addItem("")
        edit_menu.addSeparator()
        cut_action = edit_menu.addItem("")
        copy_action = edit_menu.addItem("")
        paste_action = edit_menu.addItem("")

        undo_action.setText("撤销")
        redo_action.setText("重做")
        find_menu.menuAction().setText("查找")
        search_web_action.setText("搜索网页")
        find_action.setText("查找…")
        find_next_action.setText("查找下一个")
        find_previous_action.setText("查找上一个")
        cut_action.setText("剪切")
        copy_action.setText("复制")
        paste_action.setText("粘贴")
        tracker.track(
            undo_action,
            redo_action,
            find_menu.menuAction(),
            cut_action,
            copy_action,
            paste_action,
        )
        tracker.track(
            search_web_action,
            find_action,
            find_next_action,
            find_previous_action,
        )

        # 视图
        view_menu = menubar.addMenu("")
        bookmarks_action = view_menu.addCheckableItem("")
        full_url_action = view_menu.addCheckableItem("", True)
        view_menu.addSeparator()
        reload_action = add_shortcut_item(view_menu, "Ctrl+R")
        view_menu.setItemInset(reload_action, True)
        force_reload_action = add_shortcut_item(view_menu, "Ctrl+Shift+R")
        force_reload_action.setEnabled(False)
        view_menu.setItemInset(force_reload_action, True)
        view_menu.addSeparator()
        fullscreen_action = view_menu.addItem("")
        view_menu.setItemInset(fullscreen_action, True)
        view_menu.addSeparator()
        sidebar_action = view_menu.addItem("")
        view_menu.setItemInset(sidebar_action, True)

        bookmarks_action.setText("始终显示书签栏")
        full_url_action.setText("始终显示完整网址")
        reload_action.setText("重新加载")
        force_reload_action.setText("强制重新加载")
        fullscreen_action.setText("切换全屏")
        sidebar_action.setText("隐藏侧栏")
        tracker.track(
            bookmarks_action,
            full_url_action,
            reload_action,
            force_reload_action,
            fullscreen_action,
            sidebar_action,
        )

        # 账户
        profile_menu = menubar.addMenu("")
        profile_group = QActionGroup(profile_menu)
        first_profile_action = profile_menu.addRadioItem("", profile_group)
        second_profile_action = profile_menu.addRadioItem("", profile_group, True)
        third_profile_action = profile_menu.addRadioItem("", profile_group)
        profile_menu.addSeparator()
        edit_profile_action = profile_menu.addItem("")
        profile_menu.setItemInset(edit_profile_action, True)
        profile_menu.addSeparator()
        add_profile_action = profile_menu.addItem("")
        profile_menu.setItemInset(add_profile_action, True)

        first_profile_action.setText("张三")
        second_profile_action.setText("李四")
        third_profile_action.setText("王五")
        edit_profile_action.setText("编辑…")
        add_profile_action.setText("添加账户…")
        tracker.track(
            first_profile_action,
            second_profile_action,
            third_profile_action,
            edit_profile_action,
            add_profile_action,
        )

        menubar.setMenuTitle(file_menu, "文件")
        menubar.setMenuTitle(edit_menu, "编辑")
        menubar.setMenuTitle(view_menu, "视图")
        menubar.setMenuTitle(profile_menu, "账户")
        self.add_row(basic_card, [menubar, basic_status])
        # macOS 才有的“显示在 macOS 菜单栏”开关不属于本移植范围（Windows 平台）

        # ---- 图标 ----
        icon_card = self.add_section("图标", "带图标与危险操作")
        icon_menubar = Shad.ShadMenubar(self)
        project_menu = icon_menubar.addMenu("")
        new_file_action = project_menu.addItem("新建文件", IconType.File, shortcut_text("Ctrl+N"))
        new_folder_action = project_menu.addItem(
            "新建文件夹", IconType.Folder, shortcut_text("Ctrl+Shift+N")
        )
        project_menu.addSeparator()
        save_action = project_menu.addItem("保存", IconType.Save, shortcut_text("Ctrl+S"))
        project_menu.addSeparator()
        delete_action = project_menu.addItem("删除", IconType.Trash2)
        project_menu.setItemDestructive(delete_action, True)

        more_menu = icon_menubar.addMenu("")
        settings_label_index = more_menu.addLabel("设置")
        preferences_action = more_menu.addItem("偏好设置", IconType.Settings)
        help_action = more_menu.addItem("帮助", IconType.LifeBuoy)
        icon_menubar.setMenuTitle(project_menu, "项目")
        icon_menubar.setMenuTitle(more_menu, "更多")
        self.add_row(icon_card, [icon_menubar])
