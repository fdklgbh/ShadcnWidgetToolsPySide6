"""输入框页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/InputPage.cpp。"""

from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, FIELD_WIDTH, WIDE_FIELD_WIDTH, ExamplePage, vbox

Shad = load()

# gap-3 扣除输入框上方 3px 焦点环边距
FIELD_GAP = 12 - FOCUS_RING_WIDTH


def _create_field(label_text, field):
    """标签 + 控件的竖排容器，标签缩进焦点环宽度以对齐控件可视边缘。"""
    container = QWidget()
    layout = vbox(spacing=FIELD_GAP, margins=(0, 0, 0, 0))
    container.setLayout(layout)
    label = Shad.ShadLabel(container)
    label.setText(label_text)
    label.setBuddy(field)
    # contentsMargins 不随布局方向镜像，左右对称设置
    label.setContentsMargins(FOCUS_RING_WIDTH, 0, FOCUS_RING_WIDTH, 0)
    layout.addWidget(label)
    layout.addWidget(field)
    if field.minimumWidth() == 0:
        field.setFixedWidth(FIELD_WIDTH)
    return container


class InputPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "输入框",
            "ShadInput / ShadTextarea / ShadLabel：单行、多行输入框与标签，获得焦点时显示焦点环，支持错误态。",
            parent,
        )

        input_card = self.add_section("基础用法", "单行输入框")
        email_input = Shad.ShadInput(self)
        email_input.setPlaceholderText("邮箱")
        email_input.setFixedWidth(FIELD_WIDTH)
        self.add_row(input_card, [email_input])

        label_card = self.add_section("搭配标签", "点击标签会把焦点交给关联的输入框")
        labeled_input = Shad.ShadInput(self)
        labeled_input.setPlaceholderText("m@example.com")
        password_input = Shad.ShadInput(self)
        # 尾部按钮切换密码显示，同时把 echoMode 设为 Password
        password_input.setTrailingAction(Shad.ShadInputType.TrailingAction.PasswordToggleAction)
        password_input.setPlaceholderText("请输入密码")
        self.add_row(
            label_card,
            [_create_field("邮箱", labeled_input), _create_field("密码", password_input)],
        )

        decoration_card = self.add_section(
            "图标与尾部按钮", "前置图标，以及清空或切换密码显示的尾部按钮"
        )
        search_input = Shad.ShadInput(self)
        search_input.setPlaceholderText("搜索组件")
        search_input.setLeadingIcon(Shad.ShadIconType.IconName.Search)
        search_input.setTrailingAction(Shad.ShadInputType.TrailingAction.ClearAction)
        secret_input = Shad.ShadInput(self)
        secret_input.setPlaceholderText("请输入密码")
        secret_input.setLeadingIcon(Shad.ShadIconType.IconName.Lock)
        secret_input.setTrailingAction(Shad.ShadInputType.TrailingAction.PasswordToggleAction)
        self.add_row(
            decoration_card,
            [_create_field("搜索", search_input), _create_field("密码", secret_input)],
        )

        state_card = self.add_section("状态", "禁用与错误态，禁用时关联的标签也变为半透明")
        disabled_input = Shad.ShadInput(self)
        disabled_input.setPlaceholderText("已禁用")
        disabled_input.setEnabled(False)
        invalid_input = Shad.ShadInput(self)
        # 输入内容可由用户修改，只在创建时设置一次
        invalid_input.setText("不是有效的邮箱地址")
        invalid_input.setInvalid(True)
        self.add_row(
            state_card,
            [_create_field("禁用", disabled_input), _create_field("错误", invalid_input)],
        )

        textarea_card = self.add_section(
            "多行输入", "高度随内容增长，超出最大高度后出现滚动条"
        )
        message_textarea = Shad.ShadTextarea(self)
        message_textarea.setPlaceholderText(
            "在这里输入你的留言，换行或输入长文本时高度会自动增长。"
        )
        message_textarea.setFixedWidth(WIDE_FIELD_WIDTH)
        message_textarea.setMaximumAutoHeight(160)
        disabled_textarea = Shad.ShadTextarea(self)
        disabled_textarea.setPlaceholderText("已禁用")
        disabled_textarea.setEnabled(False)
        disabled_textarea.setFixedWidth(FIELD_WIDTH)
        # 自动增高的文本框纵向排列，避免同一行内其他组件跟着上下移动
        self.add_item(textarea_card, _create_field("留言", message_textarea))
        self.add_item(textarea_card, _create_field("禁用", disabled_textarea))
