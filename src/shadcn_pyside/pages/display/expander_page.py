"""抽屉面板页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ExpanderPage.cpp。

已知差异：
- C++ 用 ExampleI18n::bind 在切换语言时刷新文字，这里按移植约定直接写死中文。
"""

from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, hbox

Shad = load()

Icon = Shad.ShadIconType.IconName


def create_icon_label(icon, parent):
    """对应 createIconLabel：ShadIcon::glyph + ShadIcon::font(16)。"""
    label = Shad.ShadLabel(Shad.ShadIcon.glyph(icon), parent)
    label.setFont(Shad.ShadIcon.font(16))
    return label


def create_text_label(text, parent):
    label = Shad.ShadLabel(parent)
    label.setText(text)
    return label


def create_setting_row(title, control, parent):
    """一行设置：左侧标题铺满，右侧控件。"""
    row = QWidget(parent)
    layout = hbox(margins=(0, 0, 0, 0))
    layout.addWidget(create_text_label(title, row), 1)
    layout.addWidget(control)
    row.setLayout(layout)
    return row


class ExpanderPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("抽屉面板", "ShadExpander：标题行展开内容行。", parent)

        basic_card = self.add_section("基础用法", "点击标题行展开")
        expander = Shad.ShadExpander(self)
        expander.headerLayout().addWidget(create_icon_label(Icon.MessageSquareShare, expander))
        expander.headerLayout().addWidget(create_text_label("抽屉面板", expander), 1)
        for index in range(1, 4):
            checkbox = Shad.ShadCheckbox(expander)
            checkbox.setText("测试窗口%d" % index)
            expander.addItem(checkbox)
        self.add_stretch_item(basic_card, expander)

        settings_card = self.add_section("设置分组", "每行放一项设置")
        settings_expander = Shad.ShadExpander(self)
        settings_expander.headerLayout().addWidget(create_icon_label(Icon.Settings2, settings_expander))
        settings_expander.headerLayout().addWidget(create_text_label("编辑器", settings_expander), 1)
        auto_save_switch = Shad.ShadSwitch(settings_expander)
        settings_expander.addItem(create_setting_row("自动保存", auto_save_switch, settings_expander))
        line_number_switch = Shad.ShadSwitch(settings_expander)
        settings_expander.addItem(create_setting_row("显示行号", line_number_switch, settings_expander))
        tab_size_combo_box = Shad.ShadComboBox(settings_expander)
        tab_size_combo_box.addItems(["", "", ""])
        tab_size_combo_box.setItemText(0, "2 个空格")
        tab_size_combo_box.setItemText(1, "4 个空格")
        tab_size_combo_box.setItemText(2, "制表符")
        settings_expander.addItem(create_setting_row("缩进", tab_size_combo_box, settings_expander))
        self.add_stretch_item(settings_card, settings_expander)

