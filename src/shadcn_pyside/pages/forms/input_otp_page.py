"""验证码输入页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/InputOtpPage.cpp。"""

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage, hbox, vbox

Shad = load()

# 表单卡片 max-w-md
FORM_CARD_WIDTH = 448
# 表单中的大号格子：h-16 w-12 text-xl
LARGE_SLOT_WIDTH = 48
LARGE_SLOT_HEIGHT = 64
LARGE_SLOT_TEXT_SIZE = 20

Toast = Shad.ShadToastType.Type
ButtonVariant = Shad.ShadButtonType.Variant
ButtonSize = Shad.ShadButtonType.Size


def _create_field(label_text, field, parent, description="", is_error=False):
    """标签 + 控件（靠左）+ 可选说明的竖排容器。"""
    container = QWidget(parent)
    # gap-3 扣除验证码输入上下 3px 焦点环边距
    layout = vbox(spacing=12 - FOCUS_RING_WIDTH, margins=(0, 0, 0, 0))
    container.setLayout(layout)
    label = Shad.ShadLabel(container)
    label.setText(label_text)
    label.setBuddy(field)
    label.setContentsMargins(FOCUS_RING_WIDTH, 0, FOCUS_RING_WIDTH, 0)
    layout.addWidget(label)
    layout.addWidget(field, 0, Qt.AlignmentFlag.AlignLeft)
    if description:
        description_label = Shad.ShadLabel(container)
        description_label.setColorRole(
            Shad.ShadThemeType.Destructive if is_error else Shad.ShadThemeType.MutedForeground
        )
        description_label.setContentsMargins(
            FOCUS_RING_WIDTH, 0, FOCUS_RING_WIDTH, 0
        )
        description_label.setText(description)
        layout.addWidget(description_label)
    return container


class InputOtpPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "验证码输入",
            "ShadInputOtp：一排相连的格子，每格一个字符，用于输入一次性验证码。",
            parent,
        )

        def notify(title, description, toast_type=Toast.Default):
            # C++ 版由外部注入 ShadToaster；Python 版按宿主窗口取单例
            Shad.ShadToaster.forWindow(self).add(title, description, toast_type)

        # 基础用法：两组各 3 格
        basic_card = self.add_section("基础用法", "默认两组各 3 格，输入后自动跳到下一格")
        self.add_row(basic_card, [_create_field("验证码", Shad.ShadInputOtp(self), self)])

        # 仅数字：一组 6 格
        digits_card = self.add_section("仅数字", "只接受数字，一组 6 格")
        digits_otp = Shad.ShadInputOtp(self)
        digits_otp.setGroups([6])
        digits_otp.setPattern(Shad.ShadInputOtp.onlyDigits())
        self.add_row(digits_card, [_create_field("仅数字", digits_otp, self)])

        # 分隔符：三组各 2 格，受控值
        separator_card = self.add_section("分隔符", "分为三组，组之间显示分隔符，带初始值")
        separator_otp = Shad.ShadInputOtp(self)
        separator_otp.setGroups([2, 2, 2])
        separator_otp.setValue("123456")
        value_label = Shad.ShadLabel(self)
        value_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_value_label():
            value = separator_otp.getValue()
            value_label.setText("当前值：空" if not value else "当前值：" + value)

        separator_otp.valueChanged.connect(update_value_label)
        update_value_label()
        self.add_row(
            separator_card,
            [_create_field("分隔符", separator_otp, self), value_label],
        )

        # 字母与数字
        alphanumeric_card = self.add_section(
            "字母与数字", "接受字母与数字，字母自动转为大写"
        )
        alphanumeric_otp = Shad.ShadInputOtp(self)
        alphanumeric_otp.setPattern(Shad.ShadInputOtp.onlyDigitsAndChars())
        self.add_row(
            alphanumeric_card,
            [_create_field("字母与数字", alphanumeric_otp, self, "可以输入字母和数字。")],
        )

        # 禁用
        disabled_card = self.add_section("禁用", "禁用时整体半透明，鼠标显示禁止图标")
        disabled_otp = Shad.ShadInputOtp(self)
        disabled_otp.setValue("123456")
        disabled_otp.setEnabled(False)
        self.add_row(disabled_card, [_create_field("禁用", disabled_otp, self)])

        # 4 位 PIN
        pin_card = self.add_section("4 位 PIN", "4 格仅数字，填满后发出 completed 信号")
        pin_otp = Shad.ShadInputOtp(self)
        pin_otp.setGroups([4])
        pin_otp.setPattern(Shad.ShadInputOtp.onlyDigits())
        pin_otp.completed.connect(
            lambda value: notify("PIN 已输入", "输入的 PIN 为 " + value, Toast.Success)
        )
        self.add_row(
            pin_card,
            [_create_field("4 位 PIN", pin_otp, self, "常用于 PIN 码。")],
        )

        # 错误态
        invalid_card = self.add_section(
            "错误态", "setInvalid(true)：显示错误色，修改内容后取消"
        )
        invalid_otp = Shad.ShadInputOtp(self)
        invalid_otp.setGroups([2, 2, 2])
        invalid_otp.setValue("000000")
        invalid_otp.setInvalid(True)
        invalid_otp.valueChanged.connect(lambda: invalid_otp.setInvalid(False))
        self.add_row(
            invalid_card,
            [_create_field("错误态", invalid_otp, self, "验证码错误，请重试。", True)],
        )

        # 表单：验证登录
        form_section = self.add_section(
            "表单", "使用大号格子的登录验证卡片，验证时检查是否填满"
        )
        form_card = Shad.ShadCard(self)
        form_card.setFixedWidth(FORM_CARD_WIDTH)
        form_card.setTitle("验证登录")
        form_card.setDescription("请输入发送到 m@example.com 的验证码。")

        label_row = QWidget(form_card)
        label_row_layout = hbox(margins=(0, 0, 0, 0))
        label_row.setLayout(label_row_layout)
        code_label = Shad.ShadLabel(label_row)
        code_label.setContentsMargins(FOCUS_RING_WIDTH, 0, 0, 0)
        code_label.setText("验证码")
        resend_button = Shad.ShadButton("", ButtonVariant.Outline, label_row)
        resend_button.setButtonSize(ButtonSize.ExtraSmall)
        resend_button.setShadIcon(Shad.ShadIconType.IconName.RefreshCw)
        resend_button.setText("重新发送")
        label_row_layout.addWidget(code_label)
        label_row_layout.addStretch(1)
        label_row_layout.addWidget(resend_button)

        form_otp = Shad.ShadInputOtp(form_card)
        form_otp.setSlotSize(QSize(LARGE_SLOT_WIDTH, LARGE_SLOT_HEIGHT))
        form_otp.setSlotTextPixelSize(LARGE_SLOT_TEXT_SIZE)
        code_label.setBuddy(form_otp)

        access_label = Shad.ShadLabel(form_card)
        access_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        access_label.setContentsMargins(FOCUS_RING_WIDTH, 0, 0, 0)
        access_label.setText("无法访问这个邮箱？")

        content_layout = form_card.contentLayout()
        content_layout.setSpacing(12 - FOCUS_RING_WIDTH)
        content_layout.addWidget(label_row)
        content_layout.addWidget(form_otp, 0, Qt.AlignmentFlag.AlignLeft)
        content_layout.addWidget(access_label)

        footer_layout = form_card.footerLayout()
        footer_column = QWidget(form_card)
        footer_column_layout = vbox(spacing=8, margins=(0, 0, 0, 0))
        footer_column.setLayout(footer_column_layout)
        verify_button = Shad.ShadButton(footer_column)
        verify_button.setText("验证")
        support_label = Shad.ShadLabel(footer_column)
        support_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        support_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        support_label.setText("登录遇到问题？请联系客服。")
        footer_column_layout.addWidget(verify_button)
        footer_column_layout.addWidget(support_label)
        footer_layout.addWidget(footer_column)

        def on_resend():
            form_otp.clear()
            form_otp.setInvalid(False)
            notify("验证码已重新发送", "请查看 m@example.com 的收件箱。")

        def on_verify():
            if len(form_otp.getValue()) < form_otp.getMaxLength():
                form_otp.setInvalid(True)
                notify("验证码不完整", "请输入 6 位验证码。", Toast.Error)
                return
            form_otp.setInvalid(False)
            notify(
                "验证成功",
                "验证码 " + form_otp.getValue() + " 已通过验证。",
                Toast.Success,
            )

        resend_button.clicked.connect(on_resend)
        verify_button.clicked.connect(on_verify)
        form_otp.valueChanged.connect(lambda: form_otp.setInvalid(False))
        self.add_item(form_section, form_card)
