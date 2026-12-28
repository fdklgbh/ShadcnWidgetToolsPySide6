"""输入组页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/InputGroupPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage, vbox

Shad = load()

# 演示列宽 max-w-sm，加上焦点环边距
COLUMN_WIDTH = 384 + 2 * FOCUS_RING_WIDTH
# 多行输入示例的字数上限
MESSAGE_LIMIT = 280

Position = Shad.ShadInputGroupType.AddonPosition
Icon = Shad.ShadIconType.IconName
ButtonSize = Shad.ShadButtonType.Size
Variant = Shad.ShadButtonType.Variant


def _create_column(parent):
    """纵向排列多个输入组的容器，可视间距 gap-6。"""
    column = QWidget(parent)
    column.setFixedWidth(COLUMN_WIDTH)
    layout = vbox(spacing=24 - 2 * FOCUS_RING_WIDTH, margins=(0, 0, 0, 0))
    column.setLayout(layout)
    return column


def _create_input_group(placeholder, parent):
    """placeholder 为空字符串时不设置占位文字。"""
    group = Shad.ShadInputGroup(parent)
    if placeholder:
        group.getInput().setPlaceholderText(placeholder)
    parent.layout().addWidget(group)
    return group


class InputGroupPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "输入组",
            "ShadInputGroup：在输入框两侧或上下加入文字、图标、按钮等附加区的输入组。",
            parent,
        )

        def notify(title, description):
            # C++ 版由外部注入 ShadToaster；Python 版按宿主窗口取单例
            Shad.ShadToaster.forWindow(self).add(title, description)

        # 图标
        icon_card = self.add_section("图标", "在输入框起始侧或结束侧放置图标")
        icon_column = self._start_column(icon_card)
        _create_input_group("搜索...", icon_column).addIcon(Position.InlineStart, Icon.Search)
        mail_group = _create_input_group("输入邮箱", icon_column)
        mail_group.addIcon(Position.InlineStart, Icon.Mail)
        mail_info_icon = mail_group.addIcon(Position.InlineEnd, Icon.Info)
        mail_info_icon.setToolTip("我们不会公开你的邮箱")

        # 文字
        text_card = self.add_section("文字", "用作前缀、后缀与单位的文字")
        text_column = self._start_column(text_card)
        price_group = _create_input_group("0.00", text_column)
        price_group.addText(Position.InlineStart, "$")
        price_group.addText(Position.InlineEnd, "USD")
        site_group = _create_input_group("example", text_column)
        site_group.addText(Position.InlineStart, "https://")
        site_group.addText(Position.InlineEnd, ".com")
        user_group = _create_input_group("用户名", text_column)
        user_group.addText(Position.InlineEnd, "@company.com")

        # 按钮
        button_card = self.add_section("按钮", "在输入框内放置不同尺寸的按钮")
        button_column = self._start_column(button_card)
        link_group = _create_input_group("", button_column)
        link_group.getInput().setText("https://github.com/RainbowCandyX/ShadcnWidgetTools")
        link_group.getInput().setReadOnly(True)
        copy_button = link_group.addButton(Position.InlineEnd, "", Icon.Copy, ButtonSize.IconExtraSmall)
        copy_button.setToolTip("复制")
        copy_button.clicked.connect(lambda: notify("已复制", "链接已复制到剪贴板"))
        search_group = _create_input_group("输入关键词...", button_column)
        search_button = search_group.addButton(Position.InlineEnd, "")
        search_button.setText("搜索")
        search_button.clicked.connect(
            lambda: notify("搜索", search_group.getInput().text())
        )
        secure_group = _create_input_group("example.com", button_column)
        secure_group.addText(Position.InlineStart, "https://")
        info_button = secure_group.addButton(
            Position.InlineStart, "", Icon.Info, ButtonSize.IconExtraSmall
        )
        info_button.setToolTip("该连接是安全的")
        favorite_button = secure_group.addButton(
            Position.InlineEnd, "", Icon.Star, ButtonSize.IconExtraSmall
        )
        favorite_button.setToolTip("收藏")

        # 快捷键
        kbd_card = self.add_section("快捷键", "放入按键组，按快捷键聚焦搜索框")
        kbd_column = self._start_column(kbd_card)
        command_group = _create_input_group("搜索...", kbd_column)
        command_group.addIcon(Position.InlineStart, Icon.Search)
        command_keys = Shad.ShadKbdGroup(command_group)
        command_keys.setKeySequence(QKeySequence("Ctrl+K"))
        command_keys.setShortcutEnabled(True)

        def focus_search():
            command_input = command_group.getInput()
            command_input.setFocus(Qt.FocusReason.ShortcutFocusReason)
            command_input.selectAll()

        command_keys.activated.connect(focus_search)
        command_group.addWidget(Position.InlineEnd, command_keys)

        # 上下附加区
        block_card = self.add_section("上下附加区", "附加区在输入框上方或下方单独占一行")
        block_column = self._start_column(block_card)
        name_group = _create_input_group("张三", block_column)
        name_label = name_group.addText(Position.BlockStart, "")
        name_label.setText("全名")
        name_group.addStretch(Position.BlockStart)
        name_info_icon = name_group.addIcon(Position.BlockStart, Icon.Info)
        name_info_icon.setToolTip("将显示在你的个人资料中")
        file_group = _create_input_group('console.log("Hello");', block_column)
        file_group.addIcon(Position.BlockEnd, Icon.FileCode)
        file_group.addText(Position.BlockEnd, "script.js")
        file_group.addStretch(Position.BlockEnd)
        run_button = file_group.addButton(Position.BlockEnd, "", Icon.Play)
        run_button.setText("运行")
        run_button.clicked.connect(lambda: notify("运行", "script.js"))

        # 多行输入
        textarea_card = self.add_section(
            "多行输入", "高度随内容增长，底部显示字数与发送按钮"
        )
        textarea_column = self._start_column(textarea_card)
        message_group = Shad.ShadInputGroup(Shad.ShadInputGroupType.Control.PlainText, textarea_column)
        message_textarea = message_group.getTextarea()
        message_textarea.setMaximumAutoHeight(160)
        message_textarea.setPlaceholderText("向 AI 助手提问、搜索或生成内容...")
        counter_label = message_group.addText(Position.BlockEnd, "0/" + str(MESSAGE_LIMIT))
        message_group.addStretch(Position.BlockEnd)
        send_button = message_group.addButton(
            Position.BlockEnd, "", Icon.ArrowUp, ButtonSize.IconExtraSmall
        )
        send_button.setVariant(Variant.Default)
        send_button.setToolTip("发送")

        def on_message_changed():
            length = len(message_textarea.toPlainText())
            counter_label.setText(str(length) + "/" + str(MESSAGE_LIMIT))
            message_group.setInvalid(length > MESSAGE_LIMIT)

        def on_send_clicked():
            text = message_textarea.toPlainText()
            notify("已发送", text if text else "（空消息）")
            message_textarea.clear()

        message_textarea.textChanged.connect(on_message_changed)
        send_button.clicked.connect(on_send_clicked)
        textarea_column.layout().addWidget(message_group)

        # 加载状态
        loading_card = self.add_section("加载状态", "自动旋转的图标作为加载指示")
        loading_column = self._start_column(loading_card)
        searching_group = _create_input_group("正在搜索...", loading_column)
        searching_group.addIcon(Position.InlineEnd, Icon.LoaderCircle)
        searching_group.setEnabled(False)
        saving_group = _create_input_group("保存中...", loading_column)
        saving_group.addIcon(Position.InlineStart, Icon.LoaderCircle)
        auto_save_label = saving_group.addText(Position.InlineEnd, "")
        auto_save_label.setText("自动保存")

        # 下拉菜单
        dropdown_card = self.add_section("下拉菜单", "结束侧的按钮弹出下拉菜单")
        dropdown_column = self._start_column(dropdown_card)
        query_group = _create_input_group("输入搜索内容...", dropdown_column)
        scope_button = query_group.addButton(Position.InlineEnd, "", Icon.ChevronDown)
        scope_menu = Shad.ShadDropdownMenu(self)
        scope_actions = [scope_menu.addItem(""), scope_menu.addItem(""), scope_menu.addItem("")]
        for action, text in zip(scope_actions, ("全部", "文档", "代码")):
            action.setText(text)
        # 当前选中的范围序号，-1 表示尚未选择
        scope_index = {"value": -1}

        def update_scope_button():
            index = scope_index["value"]
            scope_button.setText("范围" if index < 0 else scope_actions[index].text())

        update_scope_button()
        scope_button.clicked.connect(
            lambda: scope_menu.popup(query_group, Qt.AlignmentFlag.AlignRight)
        )

        def on_scope_triggered(action):
            scope_index["value"] = scope_actions.index(action)
            update_scope_button()

        scope_menu.itemTriggered.connect(on_scope_triggered)

        # 错误态
        invalid_card = self.add_section("错误态", "setInvalid(true)：边框与焦点环显示错误色")
        invalid_column = self._start_column(invalid_card)
        invalid_group = _create_input_group("请输入有效的邮箱", invalid_column)
        invalid_group.addIcon(Position.InlineStart, Icon.Mail)
        invalid_group.getInput().setText("not-an-email")
        invalid_group.setInvalid(True)

    def _start_column(self, card):
        """创建列容器并立刻挂进卡片，再往里填充组件。

        PySide6 把「已经含有 C++ 工厂方法创建的子对象」的容器挂进 C++ 创建的布局时，
        会把这些子对象的 Python 包装体标记为失效，之后在回调里访问会抛
        RuntimeError: Internal C++ object (...) already deleted。
        先把容器挂进卡片、再创建子对象就不会触发，见 PORTING.md 第 3 节。
        """
        column = _create_column(self)
        self.add_item(card, column)
        return column
