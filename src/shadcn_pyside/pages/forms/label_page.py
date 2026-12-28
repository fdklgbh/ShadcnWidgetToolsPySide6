"""标签页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/LabelPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, FIELD_WIDTH, ExamplePage, hbox, vbox

Shad = load()

# gap-2 扣除标签上/左侧的焦点环边距
LABEL_GAP = 8 - FOCUS_RING_WIDTH


def _create_stacked_field(text, control, parent):
    """标签在控件上方：gap-2，标签缩进焦点环宽度以对齐控件边缘。"""
    field = QWidget(parent)
    layout = vbox(spacing=LABEL_GAP, margins=(0, 0, 0, 0))
    field.setLayout(layout)
    label = Shad.ShadLabel(field)
    label.setText(text)
    label.setContentsMargins(FOCUS_RING_WIDTH, 0, FOCUS_RING_WIDTH, 0)
    label.setBuddy(control)
    layout.addWidget(label)
    layout.addWidget(control)
    return field


def _create_inline_field(control, text, parent):
    """标签在控件后面：gap-2，扣除焦点环边距。"""
    field = QWidget(parent)
    layout = hbox(spacing=LABEL_GAP, margins=(0, 0, 0, 0))
    field.setLayout(layout)
    label = Shad.ShadLabel(field)
    label.setText(text)
    label.setBuddy(control)
    layout.addWidget(control)
    layout.addWidget(label)
    return field


def _create_input(placeholder, parent):
    """固定宽度 320 的输入框。"""
    widget = Shad.ShadInput(parent)
    widget.setFixedWidth(FIELD_WIDTH)
    widget.setPlaceholderText(placeholder)
    return widget


class LabelPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("标签", "ShadLabel：与控件关联的文字标签。", parent)

        input_card = self.add_section("关联输入框", "点击标签聚焦输入框")
        self.add_item(
            input_card,
            _create_stacked_field("邮箱", _create_input("m@example.com", self), self),
        )

        toggle_card = self.add_section("关联复选框与开关", "点击标签切换状态")
        self.add_row(
            toggle_card,
            [
                _create_inline_field(Shad.ShadCheckbox(self), "接受服务条款", self),
                _create_inline_field(Shad.ShadSwitch(self), "飞行模式", self),
            ],
        )

        disabled_card = self.add_section("禁用", "控件禁用时标签变淡")
        disable_switch = Shad.ShadSwitch("禁用下方控件", self)
        disable_switch.setChecked(True)
        disabled_input = _create_input("请输入用户名", self)
        disabled_checkbox = Shad.ShadCheckbox(self)
        for control in (disabled_input, disabled_checkbox):
            control.setEnabled(False)
            disable_switch.toggled.connect(
                lambda is_disabled, widget=control: widget.setEnabled(not is_disabled)
            )
        self.add_item(disabled_card, disable_switch)
        self.add_item(disabled_card, _create_stacked_field("用户名", disabled_input, self))
        self.add_item(disabled_card, _create_inline_field(disabled_checkbox, "记住我", self))

        color_card = self.add_section("颜色", "setColorRole 指定文字颜色")
        colors = Shad.ShadThemeType
        color_labels = []
        for color_role, text in (
            (colors.Foreground, "Foreground"),
            (colors.MutedForeground, "MutedForeground"),
            (colors.Primary, "Primary"),
            (colors.Destructive, "Destructive"),
        ):
            label = Shad.ShadLabel(text, self)
            label.setColorRole(color_role)
            color_labels.append(label)
        self.add_row(color_card, color_labels)

        rtl_card = self.add_section("RTL", "从右到左布局整体镜像")
        rtl_area = QWidget(self)
        rtl_area.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        rtl_layout = vbox(spacing=12, margins=(0, 0, 0, 0))
        rtl_area.setLayout(rtl_layout)
        # AlignLeading 在从右到左布局中靠右；阿拉伯语示例文字不翻译
        rtl_layout.addWidget(
            _create_stacked_field(
                "البريد الإلكتروني", _create_input("m@example.com", rtl_area), rtl_area
            ),
            0,
            Qt.AlignmentFlag.AlignLeading,
        )
        rtl_layout.addWidget(
            _create_inline_field(
                Shad.ShadCheckbox(rtl_area), "قبول الشروط والأحكام", rtl_area
            ),
            0,
            Qt.AlignmentFlag.AlignLeading,
        )
        self.add_stretch_item(rtl_card, rtl_area)
