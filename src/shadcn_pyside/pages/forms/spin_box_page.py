"""数字输入框页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/SpinBoxPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage, vbox

Shad = load()

ButtonLayout = Shad.ShadSpinBoxType.ButtonLayout


def _create_field(label_text, field, parent):
    """标签在控件上方：gap-3 扣除焦点环边距，标签缩进以对齐控件边缘。"""
    container = QWidget(parent)
    layout = vbox(spacing=12 - FOCUS_RING_WIDTH, margins=(0, 0, 0, 0))
    container.setLayout(layout)
    label = Shad.ShadLabel(container)
    label.setText(label_text)
    label.setBuddy(field)
    label.setContentsMargins(FOCUS_RING_WIDTH, 0, FOCUS_RING_WIDTH, 0)
    layout.addWidget(label)
    layout.addWidget(field, 0, Qt.AlignmentFlag.AlignLeft)
    return container


class SpinBoxPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "数字输入框",
            "ShadSpinBox / ShadDoubleSpinBox：外观与输入框一致的数字输入框，提供四种按钮布局。",
            parent,
        )

        # 基础用法
        basic_card = self.add_section("基础用法", "取值范围 0 到 100，右键打开操作菜单")
        quantity_spin = Shad.ShadSpinBox(self)
        quantity_spin.setRange(0, 100)
        quantity_spin.setValue(12)
        self.add_row(basic_card, [_create_field("数量", quantity_spin, self)])

        # 按钮布局
        layout_card = self.add_section(
            "按钮布局", "setButtonLayout：四种增减按钮布局"
        )
        layout_demos = [
            ("Inline", ButtonLayout.Inline),
            ("Compact", ButtonLayout.Compact),
            ("Side", ButtonLayout.Side),
            ("PlusMinusSide", ButtonLayout.PlusMinusSide),
        ]
        layout_fields = []
        for name, button_layout in layout_demos:
            spin_box = Shad.ShadSpinBox(self)
            spin_box.setRange(0, 999)
            spin_box.setValue(50)
            spin_box.setButtonLayout(button_layout)
            layout_fields.append(_create_field(name, spin_box, self))
        self.add_row(layout_card, layout_fields)

        # 小数
        decimal_card = self.add_section(
            "小数", "ShadDoubleSpinBox：设置小数位数与步长"
        )
        weight_spin = Shad.ShadDoubleSpinBox(self)
        weight_spin.setRange(0.0, 200.0)
        weight_spin.setDecimals(2)
        weight_spin.setSingleStep(0.5)
        weight_spin.setValue(62.5)
        ratio_spin = Shad.ShadDoubleSpinBox(self)
        ratio_spin.setRange(0.0, 1.0)
        ratio_spin.setDecimals(3)
        ratio_spin.setSingleStep(0.005)
        ratio_spin.setValue(0.25)
        ratio_spin.setButtonLayout(ButtonLayout.Compact)
        self.add_row(
            decimal_card,
            [
                _create_field("体重（千克）", weight_spin, self),
                _create_field("比例", ratio_spin, self),
            ],
        )

        # 前后缀
        affix_card = self.add_section(
            "前后缀", "数值前后显示固定文字，最小值时显示替代文字"
        )
        price_spin = Shad.ShadDoubleSpinBox(self)
        price_spin.setPrefix("¥ ")
        price_spin.setRange(0.0, 99999.0)
        price_spin.setDecimals(2)
        price_spin.setValue(199.0)
        percent_spin = Shad.ShadSpinBox(self)
        percent_spin.setSuffix(" %")
        percent_spin.setRange(0, 100)
        percent_spin.setSingleStep(5)
        percent_spin.setValue(80)
        percent_spin.setButtonLayout(ButtonLayout.PlusMinusSide)
        limit_spin = Shad.ShadSpinBox(self)
        limit_spin.setRange(0, 10)
        # 只改替代文字与后缀，数值保持不变
        limit_spin.setSpecialValueText("不限")
        limit_spin.setSuffix(" 次")
        self.add_row(
            affix_card,
            [
                _create_field("价格", price_spin, self),
                _create_field("音量", percent_spin, self),
                _create_field("重试次数", limit_spin, self),
            ],
        )

        # 禁用与错误态
        state_card = self.add_section(
            "禁用与错误态", "禁用与错误态，到达边界时对应按钮半透明"
        )
        disabled_spin = Shad.ShadSpinBox(self)
        disabled_spin.setValue(5)
        disabled_spin.setEnabled(False)
        invalid_spin = Shad.ShadSpinBox(self)
        invalid_spin.setRange(0, 10)
        invalid_spin.setValue(10)
        invalid_spin.setInvalid(True)
        self.add_row(
            state_card,
            [
                _create_field("禁用", disabled_spin, self),
                _create_field("错误（已达最大值）", invalid_spin, self),
            ],
        )

        # 数值变化
        signal_card = self.add_section(
            "数值变化", "valueChanged：数值变化时更新下方文字"
        )
        signal_spin = Shad.ShadSpinBox(self)
        signal_spin.setRange(1, 12)
        signal_spin.setValue(3)
        signal_label = Shad.ShadLabel(self)
        signal_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        # 按当前数值生成文字，数值变化与切换语言时都调用
        def update_signal_label(*args):
            value = signal_spin.value()
            signal_label.setText(
                "订阅时长：{} 个月，合计 {} 元".format(value, value * 30)
            )

        signal_spin.valueChanged.connect(update_signal_label)
        self.add_row(
            signal_card,
            [_create_field("订阅时长", signal_spin, self), signal_label],
        )
        signal_spin.setSuffix(" 个月")
        update_signal_label()