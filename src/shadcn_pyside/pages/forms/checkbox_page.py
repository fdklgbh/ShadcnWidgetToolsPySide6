"""复选框页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/CheckboxPage.cpp。"""

from PySide6.QtCore import Qt

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()


class CheckboxPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "复选框",
            "ShadCheckbox：点击文字也可切换的复选框，支持三态与错误态。",
            parent,
        )

        # 基础用法：未选中与选中
        basic_card = self.add_section("基础用法", "未选中与选中")
        terms_checkbox = Shad.ShadCheckbox(self)
        terms_checkbox.setText("接受服务条款")
        checked_checkbox = Shad.ShadCheckbox(self)
        checked_checkbox.setText("开启通知")
        checked_checkbox.setChecked(True)
        self.add_item(basic_card, terms_checkbox)
        self.add_item(basic_card, checked_checkbox)

        # 状态：禁用、半选与错误态
        state_card = self.add_section("状态", "禁用、半选与错误态")
        disabled_checkbox = Shad.ShadCheckbox(self)
        disabled_checkbox.setText("禁用")
        disabled_checkbox.setEnabled(False)
        disabled_checked_checkbox = Shad.ShadCheckbox(self)
        disabled_checked_checkbox.setText("禁用且选中")
        disabled_checked_checkbox.setChecked(True)
        disabled_checked_checkbox.setEnabled(False)
        partial_checkbox = Shad.ShadCheckbox(self)
        partial_checkbox.setText("半选")
        partial_checkbox.setTristate(True)
        partial_checkbox.setCheckState(Qt.CheckState.PartiallyChecked)
        invalid_checkbox = Shad.ShadCheckbox(self)
        invalid_checkbox.setText("错误")
        invalid_checkbox.setInvalid(True)
        self.add_item(state_card, disabled_checkbox)
        self.add_item(state_card, disabled_checked_checkbox)
        self.add_item(state_card, partial_checkbox)
        self.add_item(state_card, invalid_checkbox)
