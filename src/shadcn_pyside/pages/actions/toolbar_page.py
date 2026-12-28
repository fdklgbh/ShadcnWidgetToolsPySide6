"""工具栏页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ToolbarPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QActionGroup

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

IconType = Shad.ShadIconType
ToolbarType = Shad.ShadToolbarType


def create_status_label(parent, actions):
    """对应 createStatusLabel：显示最近点击的菜单项文字。"""
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    # 回调里只处理文字：QAction 由 C++ 工厂方法创建，所在容器挂进卡片后它的
    # Python 包装体可能被判失效，访问会抛 RuntimeError: Internal C++ object
    # already deleted，见 PORTING.md 第 3 节。
    state = {"text": None}

    def update_text():
        text = state["text"]
        if text is not None:
            label.setText("最近点击: %s" % text)
        else:
            label.setText("最近点击: 无")

    for action in actions:
        text = action.text()
        action.triggered.connect(lambda _checked=False, t=text: on_triggered(t))
    update_text()

    def on_triggered(text):
        state["text"] = text
        update_text()

    return label


def add_checkable_action(toolbar, icon):
    """对应 addCheckableAction：工具栏里的勾选按钮。"""
    action = toolbar.addAction(icon, "")
    action.setCheckable(True)
    return action


class ToolbarPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("工具栏", "ShadToolbar：放置常用操作的工具栏。", parent)
        # ---- 基础用法 ----
        basic_card = self.add_section("基础用法", "按钮、勾选、下拉菜单与分隔线")
        basic_toolbar = Shad.ShadToolbar(self)
        basic_toolbar.setBordered(True)
        undo_action = basic_toolbar.addAction(IconType.Undo2, "撤销")
        redo_action = basic_toolbar.addAction(IconType.Redo2, "重做")
        basic_toolbar.addSeparator()
        bold_action = add_checkable_action(basic_toolbar, IconType.Bold)
        bold_action.setText("加粗")
        italic_action = add_checkable_action(basic_toolbar, IconType.Italic)
        italic_action.setText("斜体")
        underline_action = add_checkable_action(basic_toolbar, IconType.Underline)
        underline_action.setText("下划线")
        basic_toolbar.addSeparator()
        align_menu = basic_toolbar.addMenu(IconType.AlignLeft, "对齐")
        align_group = QActionGroup(align_menu)
        align_left_action = align_menu.addRadioItem("左对齐", align_group, True)
        align_center_action = align_menu.addRadioItem("居中", align_group)
        align_right_action = align_menu.addRadioItem("右对齐", align_group)
        basic_toolbar.addStretch()
        save_action = basic_toolbar.addAction(IconType.Save, "保存")
        # 先取文字再挂进卡片：工具栏挂进卡片后，其 QAction 的 Python 包装体
        # 会被判失效，见 PORTING.md 第 3 节。
        basic_status = create_status_label(self, [
            undo_action,
            redo_action,
            bold_action,
            italic_action,
            underline_action,
            align_left_action,
            align_center_action,
            align_right_action,
            save_action,
        ])
        self.add_stretch_item(basic_card, basic_toolbar)
        self.add_item(basic_card, basic_status)
        # ---- 显示文字 ----
        text_card = self.add_section("显示文字", "图标旁显示文字")
        text_toolbar = Shad.ShadToolbar(self)
        text_toolbar.setButtonStyle(ToolbarType.TextBesideIcon)
        text_toolbar.setBordered(True)
        new_action = text_toolbar.addAction(IconType.FilePlus, "新建")
        open_action = text_toolbar.addAction(IconType.FolderOpen, "打开")
        save_file_action = text_toolbar.addAction(IconType.Save, "保存")
        text_toolbar.addSeparator()
        share_menu = text_toolbar.addMenu(IconType.Share2, "分享")
        mail_action = share_menu.addItem("邮件", IconType.Mail)
        link_action = share_menu.addItem("复制链接", IconType.Link)
        # 先取文字再挂进卡片：工具栏挂进卡片后，其 QAction 的 Python 包装体
        # 会被判失效，见 PORTING.md 第 3 节。
        text_status = create_status_label(self, [new_action, open_action, save_file_action, mail_action, link_action])
        self.add_item(text_card, text_toolbar)
        self.add_item(text_card, text_status)

        # ---- 纵向 ----
        vertical_card = self.add_section("纵向", "纵向排列，勾选项可以互斥")
        tools_toolbar = Shad.ShadToolbar(Qt.Orientation.Vertical, self)
        tools_toolbar.setBordered(True)
        tool_group = QActionGroup(tools_toolbar)
        tool_actions = []
        tool_items = [
            ("选择", IconType.MousePointer2),
            ("平移", IconType.Hand),
            ("画笔", IconType.Pencil),
            ("橡皮擦", IconType.Eraser),
            ("文字", IconType.Type),
        ]
        for tool_text, tool_icon in tool_items:
            tool_action = add_checkable_action(tools_toolbar, tool_icon)
            tool_action.setText(tool_text)
            tool_group.addAction(tool_action)
            tool_actions.append(tool_action)
        tool_actions[0].setChecked(True)
        tools_toolbar.addSeparator()
        zoom_in_action = tools_toolbar.addAction(IconType.ZoomIn, "放大")
        zoom_out_action = tools_toolbar.addAction(IconType.ZoomOut, "缩小")

        edit_toolbar = Shad.ShadToolbar(Qt.Orientation.Vertical, self)
        edit_toolbar.setButtonStyle(ToolbarType.TextBesideIcon)
        edit_toolbar.setBordered(True)
        copy_action = edit_toolbar.addAction(IconType.Copy, "复制")
        cut_action = edit_toolbar.addAction(IconType.Scissors, "剪切")
        paste_action = edit_toolbar.addAction(IconType.ClipboardPaste, "粘贴")
        edit_toolbar.addSeparator()
        delete_action = edit_toolbar.addAction(IconType.Trash2, "删除")
        # 先取文字再挂进卡片：工具栏挂进卡片后，其 QAction 的 Python 包装体
        # 会被判失效，见 PORTING.md 第 3 节。
        vertical_status = create_status_label(
            self,
            tool_actions
            + [
                zoom_in_action,
                zoom_out_action,
                copy_action,
                cut_action,
                paste_action,
                delete_action,
            ],
        )
        self.add_row(vertical_card, [tools_toolbar, edit_toolbar])
        self.add_item(vertical_card, vertical_status)
        # ---- 溢出 ----
        overflow_card = self.add_section(
            "溢出", "宽度不够时收进更多菜单，拖动滑块调整宽度"
        )
        overflow_toolbar = Shad.ShadToolbar(self)
        overflow_toolbar.setBordered(True)
        overflow_undo_action = overflow_toolbar.addAction(IconType.Undo2, "撤销")
        overflow_redo_action = overflow_toolbar.addAction(IconType.Redo2, "重做")
        overflow_toolbar.addSeparator()
        overflow_bold_action = add_checkable_action(overflow_toolbar, IconType.Bold)
        overflow_bold_action.setText("加粗")
        overflow_italic_action = add_checkable_action(overflow_toolbar, IconType.Italic)
        overflow_italic_action.setText("斜体")
        overflow_underline_action = add_checkable_action(overflow_toolbar, IconType.Underline)
        overflow_underline_action.setText("下划线")
        overflow_toolbar.addSeparator()
        overflow_copy_action = overflow_toolbar.addAction(IconType.Copy, "复制")
        overflow_cut_action = overflow_toolbar.addAction(IconType.Scissors, "剪切")
        overflow_paste_action = overflow_toolbar.addAction(IconType.ClipboardPaste, "粘贴")
        overflow_toolbar.addSeparator()
        overflow_search_action = overflow_toolbar.addAction(IconType.Search, "搜索")
        overflow_print_action = overflow_toolbar.addAction(IconType.Printer, "打印")
        overflow_settings_action = overflow_toolbar.addAction(IconType.Settings, "设置")
        overflow_initial_width = 240
        overflow_toolbar.setFixedWidth(overflow_initial_width)
        width_slider = Shad.ShadSlider(Qt.Orientation.Horizontal, self)
        width_slider.setRange(120, 520)
        width_slider.setValue(overflow_initial_width)
        width_slider.setFixedWidth(200)
        width_slider.valueChanged.connect(lambda value: overflow_toolbar.setFixedWidth(value))
        overflow_status = create_status_label(
            self,
            [
                overflow_undo_action,
                overflow_redo_action,
                overflow_bold_action,
                overflow_italic_action,
                overflow_underline_action,
                overflow_copy_action,
                overflow_cut_action,
                overflow_paste_action,
                overflow_search_action,
                overflow_print_action,
                overflow_settings_action,
            ],
        )
        self.add_item(overflow_card, width_slider)
        self.add_item(overflow_card, overflow_toolbar)
        self.add_item(overflow_card, overflow_status)
