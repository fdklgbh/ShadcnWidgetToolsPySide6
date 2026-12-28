"""开关页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/SwitchPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()


class SwitchPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "开关",
            "ShadSwitch：在打开与关闭之间切换的开关，滑块带过渡动画。",
            parent,
        )

        # 基础用法：右侧文字可选，点击文字同样可以切换
        basic_card = self.add_section("基础用法", "右侧文字可选，点击文字同样可以切换")
        airplane_switch = Shad.ShadSwitch(self)
        airplane_switch.setText("飞行模式")
        status_label = Shad.ShadLabel(self)
        status_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_status():
            status_label.setText("当前状态: 打开" if airplane_switch.isChecked() else "当前状态: 关闭")

        airplane_switch.toggled.connect(update_status)
        update_status()
        checked_switch = Shad.ShadSwitch(self)
        checked_switch.setText("无线网络")
        checked_switch.setChecked(True)
        self.add_item(basic_card, airplane_switch)
        self.add_item(basic_card, status_label)
        self.add_item(basic_card, checked_switch)

        # 禁用
        disabled_card = self.add_section("禁用", "禁用后整体半透明")
        disabled_switch = Shad.ShadSwitch(self)
        disabled_switch.setText("禁用")
        disabled_switch.setEnabled(False)
        disabled_checked_switch = Shad.ShadSwitch(self)
        disabled_checked_switch.setText("禁用且打开")
        disabled_checked_switch.setChecked(True)
        disabled_checked_switch.setEnabled(False)
        self.add_item(disabled_card, disabled_switch)
        self.add_item(disabled_card, disabled_checked_switch)
