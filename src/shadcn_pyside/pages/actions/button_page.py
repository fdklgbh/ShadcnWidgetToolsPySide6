"""按钮页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ButtonPage.cpp。"""

from PySide6.QtCore import Qt, QTimer

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage

Shad = load()

ButtonType = Shad.ShadButtonType
IconType = Shad.ShadIconType


def text_button(text, variant, parent=None):
    """对应 createTextButton：文字按钮，文字由调用方写死。"""
    button = Shad.ShadButton("", variant, parent)
    button.setText(text)
    return button


def icon_button(icon, tool_tip, size, parent=None):
    """对应 createIconButton：图标按钮，提示同时写入 tooltip 与无障碍名。"""
    button = Shad.ShadButton("", ButtonType.Outline, parent)
    button.setButtonSize(size)
    button.setShadIcon(icon)
    button.setToolTip(tool_tip)
    button.setAccessibleName(tool_tip)
    return button


def add_menu_item(menu, text, icon):
    """对应 addMenuItem：下拉菜单里的带图标菜单项。"""
    return menu.addItem(text, icon)


class ButtonPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "按钮",
            "ShadButton / ShadButtonGroup：多种变体与尺寸的按钮，以及把相关控件拼接成组的按钮组。",
            parent,
        )

        variant_card = self.add_section("变体", "默认、危险、描边、次要、幽灵与链接六种变体")
        self.add_row(
            variant_card,
            [
                text_button("默认", ButtonType.Default),
                text_button("删除", ButtonType.Destructive),
                text_button("描边", ButtonType.Outline),
                text_button("次要", ButtonType.Secondary),
                text_button("幽灵", ButtonType.Ghost),
                text_button("链接", ButtonType.Link),
            ],
        )

        size_card = self.add_section("尺寸", "四种文字按钮尺寸与四种方形图标按钮尺寸")
        size_widgets = []
        text_sizes = (
            (ButtonType.ExtraSmall, "超小"),
            (ButtonType.Small, "小"),
            (ButtonType.Medium, "默认"),
            (ButtonType.Large, "大"),
        )
        for size, name in text_sizes:
            button = text_button(name, ButtonType.Outline)
            button.setButtonSize(size)
            size_widgets.append(button)
        for size in (ButtonType.IconExtraSmall, ButtonType.IconSmall, ButtonType.Icon, ButtonType.IconLarge):
            button = Shad.ShadButton("", ButtonType.Outline)
            button.setButtonSize(size)
            button.setShadIcon(IconType.ArrowUpRight)
            button.setToolTip("图标按钮")
            size_widgets.append(button)
        self.add_row(size_card, size_widgets)

        icon_card = self.add_section("带图标", "图标位于文字左侧的按钮")
        branch_button = text_button("新建分支", ButtonType.Outline)
        branch_button.setButtonSize(ButtonType.Small)
        branch_button.setShadIcon(IconType.GitBranch)
        mail_button = text_button("邮箱登录", ButtonType.Default)
        mail_button.setShadIcon(IconType.Mail)
        delete_button = text_button("删除", ButtonType.Destructive)
        delete_button.setShadIcon(IconType.Trash2)
        send_button = text_button("发送", ButtonType.Secondary)
        send_button.setShadIcon(IconType.Send)
        self.add_row(icon_card, [branch_button, mail_button, delete_button, send_button])

        disabled_card = self.add_section("禁用", "禁用后半透明，不响应悬停与点击")
        loading_button = text_button("请稍候", ButtonType.Default)
        loading_button.setShadIcon(IconType.LoaderCircle)
        loading_button.setEnabled(False)
        disabled_outline = text_button("描边", ButtonType.Outline)
        disabled_outline.setEnabled(False)
        disabled_secondary = text_button("次要", ButtonType.Secondary)
        disabled_secondary.setEnabled(False)
        self.add_row(disabled_card, [loading_button, disabled_outline, disabled_secondary])

        state_card = self.add_section("加载状态", "setLoading(true)：显示加载图标，期间不响应点击")
        submit_button = text_button("提交", ButtonType.Default)
        save_button = text_button("保存草稿", ButtonType.Outline)
        save_button.setShadIcon(IconType.Save)
        refresh_button = Shad.ShadButton("", ButtonType.Outline)
        refresh_button.setButtonSize(ButtonType.Icon)
        refresh_button.setShadIcon(IconType.RefreshCw)
        refresh_button.setToolTip("刷新")
        for button in (submit_button, save_button, refresh_button):
            # 点击后进入加载状态，2 秒后恢复（对应 QTimer::singleShot）
            button.clicked.connect(lambda _=False, b=button: self._show_loading(b))
        self.add_row(state_card, [submit_button, save_button, refresh_button])

        self._add_button_group_sections()

    @staticmethod
    def _show_loading(button):
        button.setLoading(True)
        QTimer.singleShot(2000, button, lambda: button.setLoading(False))

    # ---- 对应 ButtonPage::addButtonGroupSections ----
    def _add_button_group_sections(self):
        # 按钮组：基础用法
        basic_card = self.add_section("按钮组：基础用法", "三个子分组嵌套在一个分组中，末尾带下拉菜单")
        toolbar = Shad.ShadButtonGroup()
        back_group = Shad.ShadButtonGroup(toolbar)
        back_group.addWidget(icon_button(IconType.ArrowLeft, "返回", ButtonType.Icon, back_group))
        action_group = Shad.ShadButtonGroup(toolbar)
        action_group.addWidget(text_button("归档", ButtonType.Outline, action_group))
        action_group.addWidget(text_button("举报", ButtonType.Outline, action_group))
        snooze_group = Shad.ShadButtonGroup(toolbar)
        snooze_group.addWidget(text_button("稍后提醒", ButtonType.Outline, snooze_group))
        more_button = icon_button(IconType.Ellipsis, "更多选项", ButtonType.Icon, snooze_group)
        snooze_group.addWidget(more_button)

        more_menu = Shad.ShadDropdownMenu()
        add_menu_item(more_menu, "标为已读", IconType.MailCheck)
        add_menu_item(more_menu, "归档", IconType.Archive)
        more_menu.addSeparator()
        add_menu_item(more_menu, "稍后提醒", IconType.Clock)
        add_menu_item(more_menu, "添加到日历", IconType.CalendarPlus)
        add_menu_item(more_menu, "添加到列表", IconType.ListFilter)
        more_menu.addSeparator()
        more_menu.setItemDestructive(add_menu_item(more_menu, "删除", IconType.Trash2), True)
        more_button.clicked.connect(
            lambda: more_menu.popup(more_button, Qt.AlignmentFlag.AlignRight)
        )
        toolbar.addWidget(back_group)
        toolbar.addWidget(action_group)
        toolbar.addWidget(snooze_group)
        self.add_item(basic_card, toolbar)

        # 按钮组：方向
        orientation_card = self.add_section(
            "按钮组：方向", "setOrientation(Qt::Vertical)：纵向排列，上下拼接"
        )
        vertical_group = Shad.ShadButtonGroup(Qt.Orientation.Vertical)
        vertical_group.addWidget(icon_button(IconType.Plus, "增加", ButtonType.Icon, vertical_group))
        vertical_group.addWidget(icon_button(IconType.Minus, "减少", ButtonType.Icon, vertical_group))
        self.add_item(orientation_card, vertical_group)

        # 按钮组：尺寸
        size_group_card = self.add_section(
            "按钮组：尺寸", "按钮组不改变子组件的尺寸，组内使用相同尺寸的按钮"
        )
        size_demos = (
            (ButtonType.Small, ButtonType.IconSmall, "小号"),
            (ButtonType.Medium, ButtonType.Icon, "默认"),
            (ButtonType.Large, ButtonType.IconLarge, "大号"),
        )
        for text_size, icon_size, name in size_demos:
            group = Shad.ShadButtonGroup()
            for text in (name, "按钮", "组"):
                button = text_button(text, ButtonType.Outline, group)
                button.setButtonSize(text_size)
                group.addWidget(button)
            group.addWidget(icon_button(IconType.Plus, "添加", icon_size, group))
            self.add_item(size_group_card, group)

        # 按钮组：分隔线
        separator_card = self.add_section(
            "按钮组：分隔线", "addSeparator：在无边框按钮之间加分隔线"
        )
        clipboard_group = Shad.ShadButtonGroup()
        for text in ("复制", "粘贴"):
            if clipboard_group.count() > 0:
                clipboard_group.addSeparator()
            button = text_button(text, ButtonType.Secondary, clipboard_group)
            button.setButtonSize(ButtonType.Small)
            clipboard_group.addWidget(button)
        self.add_item(separator_card, clipboard_group)

        # 按钮组：拆分按钮
        split_card = self.add_section(
            "按钮组：拆分按钮", "主操作按钮与附加操作的图标按钮，中间用分隔线隔开"
        )
        split_group = Shad.ShadButtonGroup()
        split_group.addWidget(text_button("按钮", ButtonType.Secondary, split_group))
        split_group.addSeparator()
        split_icon_button = icon_button(IconType.Plus, "添加", ButtonType.Icon, split_group)
        split_icon_button.setVariant(ButtonType.Secondary)
        split_group.addWidget(split_icon_button)
        self.add_item(split_card, split_group)

        # 按钮组：输入框
        input_card = self.add_section(
            "按钮组：输入框", "输入框与按钮拼接，输入框占据多余宽度"
        )
        search_group = Shad.ShadButtonGroup()
        search_input = Shad.ShadInput(search_group)
        search_input.setPlaceholderText("搜索...")
        search_group.addWidget(search_input)
        search_group.addWidget(icon_button(IconType.Search, "搜索", ButtonType.Icon, search_group))
        search_group.setMinimumWidth(320)
        self.add_item(input_card, search_group)

        # 按钮组：下拉菜单
        dropdown_card = self.add_section(
            "按钮组：下拉菜单", "主按钮加下拉箭头按钮，点击弹出菜单"
        )
        follow_group = Shad.ShadButtonGroup()
        follow_button = text_button("关注", ButtonType.Outline, follow_group)
        follow_menu_button = icon_button(
            IconType.ChevronDown, "更多操作", ButtonType.Icon, follow_group
        )
        follow_group.addWidget(follow_button)
        follow_group.addWidget(follow_menu_button)
        follow_menu = Shad.ShadDropdownMenu()
        add_menu_item(follow_menu, "静音会话", IconType.VolumeOff)
        add_menu_item(follow_menu, "标为已读", IconType.Check)
        add_menu_item(follow_menu, "举报会话", IconType.TriangleAlert)
        add_menu_item(follow_menu, "屏蔽用户", IconType.UserRoundX)
        add_menu_item(follow_menu, "分享会话", IconType.Share)
        add_menu_item(follow_menu, "复制会话", IconType.Copy)
        follow_menu.addSeparator()
        follow_menu.setItemDestructive(add_menu_item(follow_menu, "删除会话", IconType.Trash2), True)
        # 菜单锚定整个按钮组，与其结束侧对齐（对应 align="end"）
        follow_menu_button.clicked.connect(
            lambda: follow_menu.popup(follow_group, Qt.AlignmentFlag.AlignRight)
        )
        self.add_item(dropdown_card, follow_group)

        # 按钮组：下拉选择
        select_card = self.add_section(
            "按钮组：下拉选择", "币种下拉框与金额输入框拼接，后跟发送按钮"
        )
        payment_group = Shad.ShadButtonGroup()
        amount_group = Shad.ShadButtonGroup(payment_group)
        currency_combo = Shad.ShadComboBox(amount_group)
        currency_combo.addItems(["$", "€", "£"])
        currency_combo.setToolTip("币种")
        amount_input = Shad.ShadInput(amount_group)
        amount_input.setPlaceholderText("10.00")
        amount_group.addWidget(currency_combo)
        amount_group.addWidget(amount_input)
        send_group = Shad.ShadButtonGroup(payment_group)
        send_group.addWidget(icon_button(IconType.ArrowRight, "发送", ButtonType.Icon, send_group))
        payment_group.addWidget(amount_group)
        payment_group.addWidget(send_group)
        self.add_item(select_card, payment_group)

        # 按钮组：文本
        text_card = self.add_section(
            "按钮组：文本", "addText：在按钮组中添加文字块，可带图标"
        )
        url_group = Shad.ShadButtonGroup()
        url_group.addText("https://", IconType.Globe)
        url_input = Shad.ShadInput(url_group)
        url_input.setPlaceholderText("example.com")
        url_group.addWidget(url_input)
        url_group.setMinimumWidth(360)
        self.add_item(text_card, url_group)

        # 按钮组：浮层（对应 button-group-popover）
        popover_card = self.add_section(
            "按钮组：浮层", "下拉箭头按钮弹出带多行输入框的浮层"
        )
        copilot_group = Shad.ShadButtonGroup()
        copilot_button = Shad.ShadButton("Copilot", ButtonType.Outline, copilot_group)
        copilot_button.setShadIcon(IconType.Bot)
        copilot_menu_button = icon_button(
            IconType.ChevronDown, "打开浮层", ButtonType.Icon, copilot_group
        )
        copilot_group.addWidget(copilot_button)
        copilot_group.addWidget(copilot_menu_button)

        copilot_popover = Shad.ShadPopover()
        copilot_popover.setTitle("使用 Copilot 开始新任务")
        copilot_popover.setDescription("用自然语言描述你的任务。")
        task_textarea = Shad.ShadTextarea(copilot_popover)
        task_textarea.setPlaceholderText("我需要……")
        task_hint = Shad.ShadLabel(copilot_popover)
        task_hint.setText("Copilot 会创建一个拉取请求供你审阅。")
        task_hint.setColorRole(Shad.ShadThemeType.MutedForeground)
        task_hint.setWordWrap(True)
        task_hint.setContentsMargins(FOCUS_RING_WIDTH, 0, FOCUS_RING_WIDTH, 0)
        popover_content = copilot_popover.contentLayout()
        popover_content.setSpacing(8 - FOCUS_RING_WIDTH)
        popover_content.addWidget(task_textarea)
        popover_content.addWidget(task_hint)
        copilot_menu_button.clicked.connect(
            lambda: copilot_popover.toggle(
                copilot_group, Shad.ShadPlacementType.Bottom, Shad.ShadPlacementType.Align.End
            )
        )
        self.add_item(popover_card, copilot_group)

        # 按钮组：输入组与提示（对应 button-group-input-group）
        input_group_card = self.add_section(
            "按钮组：输入组与提示", "输入组放进按钮组，语音按钮带悬停提示"
        )
        message_toolbar = Shad.ShadButtonGroup()
        # 先把按钮组挂进卡片，再往里创建由 C++ 工厂方法返回的按钮，否则这些按钮的
        # Python 包装体会失效，见 PORTING.md 第 3 节。
        self.add_item(input_group_card, message_toolbar)
        plus_group = Shad.ShadButtonGroup(message_toolbar)
        plus_group.addWidget(icon_button(IconType.Plus, "添加附件", ButtonType.Icon, plus_group))
        message_group = Shad.ShadButtonGroup(message_toolbar)
        message_input_group = Shad.ShadInputGroup(message_group)
        message_input_group.setMinimumWidth(320)
        voice_button = message_input_group.addButton(
            Shad.ShadInputGroupType.InlineEnd, "", IconType.AudioLines, ButtonType.IconExtraSmall
        )

        def update_message_placeholder():
            """占位文字按当前是否处于语音模式（按钮为 secondary 背景）生成。"""
            is_voice_enabled = voice_button.getVariant() == ButtonType.Secondary
            message_input_group.getInput().setPlaceholderText(
                "录制并发送语音..." if is_voice_enabled else "发送消息..."
            )

        voice_button.setToolTip("语音模式")
        update_message_placeholder()

        def toggle_voice_mode():
            # 语音模式下禁用文字输入，按钮以 secondary 背景表示已开启（对应 data-[active=true]）
            is_voice_enabled = voice_button.getVariant() != ButtonType.Secondary
            voice_button.setVariant(ButtonType.Secondary if is_voice_enabled else ButtonType.Ghost)
            message_input_group.getInput().setEnabled(not is_voice_enabled)
            update_message_placeholder()

        voice_button.clicked.connect(toggle_voice_mode)
        message_group.addWidget(message_input_group)
        message_toolbar.addWidget(plus_group)
        message_toolbar.addWidget(message_group)
