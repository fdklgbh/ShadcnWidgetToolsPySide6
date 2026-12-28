"""单选组页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/RadioGroupPage.cpp。"""

from PySide6.QtCore import Qt

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()


class RadioGroupPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "单选组",
            "ShadRadioGroup：单选组，支持纵向与横向排列，方向键可在选项间切换。",
            parent,
        )

        # 纵向排列
        vertical_card = self.add_section("纵向排列", "默认纵向排列")
        density_group = Shad.ShadRadioGroup(self)
        density_group.addItems(["", "", ""])
        density_group.itemAt(0).setText("默认")
        density_group.itemAt(1).setText("舒适")
        density_group.itemAt(2).setText("紧凑")
        density_group.setCurrentIndex(1)
        selected_label = Shad.ShadLabel(self)
        selected_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_selected_text():
            index = density_group.getCurrentIndex()
            item_text = density_group.itemAt(index).text() if index >= 0 else "无"
            selected_label.setText("当前选中: " + item_text)

        density_group.currentIndexChanged.connect(update_selected_text)
        update_selected_text()
        self.add_item(vertical_card, density_group)
        self.add_item(vertical_card, selected_label)

        # 横向排列，第三项禁用
        horizontal_card = self.add_section("横向排列", "横向排列，第三项禁用")
        plan_group = Shad.ShadRadioGroup(Qt.Orientation.Horizontal, self)
        plan_group.addItems(["", "", ""])
        plan_group.itemAt(0).setText("入门版")
        plan_group.itemAt(1).setText("专业版")
        plan_group.itemAt(2).setText("企业版")
        plan_group.setCurrentIndex(0)
        plan_group.itemAt(2).setEnabled(False)
        self.add_item(horizontal_card, plan_group)
