"""切换按钮页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TogglePage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

ToggleType = Shad.ShadToggleType
GroupType = Shad.ShadToggleGroupType
IconType = Shad.ShadIconType


class TogglePage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "切换按钮",
            "ShadToggle / ShadToggleGroup：可选中的双态按钮，以及支持单选与多选的按钮组。",
            parent,
        )

        variant_card = self.add_section("变体", "Default 与 Outline 两种外观")
        bold_toggle = Shad.ShadToggle(IconType.Bold, self)
        bold_toggle.setToolTip("加粗")
        italic_toggle = Shad.ShadToggle(IconType.Italic, self)
        italic_toggle.setVariant(ToggleType.Outline)
        italic_toggle.setToolTip("斜体")
        underline_toggle = Shad.ShadToggle(self)
        underline_toggle.setShadIcon(IconType.Underline)
        underline_toggle.setChecked(True)
        underline_toggle.setText("下划线")
        self.add_row(variant_card, [bold_toggle, italic_toggle, underline_toggle])

        size_card = self.add_section("尺寸", "Small、Medium、Large 三种尺寸")
        size_widgets = []
        for size in (ToggleType.Small, ToggleType.Medium, ToggleType.Large):
            toggle = Shad.ShadToggle(IconType.Italic, self)
            toggle.setVariant(ToggleType.Outline)
            toggle.setToggleSize(size)
            toggle.setToolTip("斜体")
            size_widgets.append(toggle)
        self.add_row(size_card, size_widgets)

        disabled_card = self.add_section("禁用", "禁用后整体半透明")
        disabled_toggle = Shad.ShadToggle(IconType.Underline, self)
        disabled_toggle.setEnabled(False)
        disabled_checked_toggle = Shad.ShadToggle(IconType.Bold, self)
        disabled_checked_toggle.setChecked(True)
        disabled_checked_toggle.setEnabled(False)
        self.add_row(disabled_card, [disabled_toggle, disabled_checked_toggle])

        # 按钮组：单选
        single_card = self.add_section("按钮组：单选", "最多选中一项，再次点击可取消选中")
        align_group = Shad.ShadToggleGroup(GroupType.Single, self)
        align_group.setVariant(ToggleType.Outline)
        align_group.addItem(IconType.TextAlignStart)
        align_group.addItem(IconType.TextAlignCenter)
        align_group.addItem(IconType.TextAlignEnd)
        align_group.setCurrentIndex(0)
        align_group.itemAt(0).setToolTip("左对齐")
        align_group.itemAt(1).setToolTip("居中")
        align_group.itemAt(2).setToolTip("右对齐")

        period_group = Shad.ShadToggleGroup(GroupType.Single, self)
        period_group.addItem("")
        period_group.addItem("")
        period_group.addItem("")
        period_group.setCurrentIndex(1)
        period_group.itemAt(0).setText("日")
        period_group.itemAt(1).setText("周")
        period_group.itemAt(2).setText("月")

        period_label = Shad.ShadLabel(self)
        period_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        # 用户还没有改变选择时显示初始文字，之后按当前选中项生成
        is_period_changed = {"value": False}

        def update_period_label():
            if not is_period_changed["value"]:
                period_label.setText("当前选中: 周")
                return
            index = period_group.getCurrentIndex()
            if index >= 0:
                period_label.setText("当前选中: %s" % period_group.itemAt(index).text())
            else:
                period_label.setText("当前选中: 无")

        update_period_label()

        def on_period_changed():
            is_period_changed["value"] = True
            update_period_label()

        period_group.currentIndexChanged.connect(on_period_changed)
        self.add_row(single_card, [align_group, period_group, period_label])

        # 按钮组：多选
        multiple_card = self.add_section("按钮组：多选", "可以同时选中多项")
        format_group = Shad.ShadToggleGroup(GroupType.Multiple, self)
        format_group.setVariant(ToggleType.Outline)
        format_group.addItem(IconType.Bold)
        format_group.addItem(IconType.Italic)
        format_group.addItem(IconType.Underline)
        format_group.setItemChecked(0, True)
        format_group.setItemChecked(2, True)
        format_group.itemAt(0).setText("加粗")
        format_group.itemAt(1).setText("斜体")
        format_group.itemAt(2).setText("下划线")

        small_group = Shad.ShadToggleGroup(GroupType.Multiple, self)
        small_group.setToggleSize(ToggleType.Small)
        small_group.addItem(IconType.Bold)
        small_group.addItem(IconType.Italic)
        small_group.addItem(IconType.Underline)
        small_group.itemAt(0).setToolTip("加粗")
        small_group.itemAt(1).setToolTip("斜体")
        small_group.itemAt(2).setToolTip("下划线")
        self.add_row(multiple_card, [format_group, small_group])
