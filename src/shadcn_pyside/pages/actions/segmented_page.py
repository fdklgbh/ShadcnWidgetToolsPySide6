"""分段控制器页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/SegmentedPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

SegmentedType = Shad.ShadSegmentedType
IconType = Shad.ShadIconType


class SegmentedPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "分段控制器",
            "ShadSegmented：在多个互斥选项之间切换的分段控制器，选中块带滑动动画。",
            parent,
        )

        basic_card = self.add_section("基础用法", "点击或使用左右方向键切换选项")
        period_segmented = Shad.ShadSegmented(self)
        period_segmented.addItem("")
        period_segmented.addItem("")
        period_segmented.addItem("")
        period_segmented.addItem("")
        period_segmented.setItemText(0, "日")
        period_segmented.setItemText(1, "周")
        period_segmented.setItemText(2, "月")
        period_segmented.setItemText(3, "年")
        period_label = Shad.ShadLabel(self)
        period_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_period_label():
            period_label.setText(
                "当前选择: %s" % period_segmented.getItemText(period_segmented.getCurrentIndex())
            )

        update_period_label()
        period_segmented.currentIndexChanged.connect(update_period_label)
        self.add_item(basic_card, period_segmented)
        self.add_item(basic_card, period_label)

        icon_card = self.add_section("图标", "图标加文字，或仅图标并设置提示")
        view_segmented = Shad.ShadSegmented(self)
        view_segmented.addItem(IconType.List)
        view_segmented.addItem(IconType.LayoutGrid)
        view_segmented.addItem(IconType.Kanban)
        view_segmented.setItemText(0, "列表")
        view_segmented.setItemText(1, "网格")
        view_segmented.setItemText(2, "看板")

        icon_only_segmented = Shad.ShadSegmented(self)
        icon_only_segmented.addItem(IconType.List)
        icon_only_segmented.addItem(IconType.LayoutGrid)
        icon_only_segmented.addItem(IconType.Kanban)
        icon_only_segmented.setItemToolTip(0, "列表")
        icon_only_segmented.setItemToolTip(1, "网格")
        icon_only_segmented.setItemToolTip(2, "看板")
        self.add_row(icon_card, [view_segmented, icon_only_segmented])

        size_card = self.add_section("尺寸", "Small、Default、Large 三种尺寸")
        size_widgets = []
        for size in (SegmentedType.Small, SegmentedType.Default, SegmentedType.Large):
            segmented = Shad.ShadSegmented(self)
            segmented.setSegmentedSize(size)
            segmented.addItem("")
            segmented.addItem("")
            segmented.addItem("")
            segmented.setItemText(0, "日")
            segmented.setItemText(1, "周")
            segmented.setItemText(2, "月")
            size_widgets.append(segmented)
        self.add_row(size_card, size_widgets)

        block_card = self.add_section(
            "撑满宽度与禁用项", "setBlock(true) 各项等宽撑满；可禁用单项或整体"
        )
        block_segmented = Shad.ShadSegmented(self)
        block_segmented.setBlock(True)
        block_segmented.addItem("")
        block_segmented.addItem("")
        block_segmented.addItem("")
        block_segmented.setItemText(0, "概览")
        block_segmented.setItemText(1, "分析")
        block_segmented.setItemText(2, "报告")

        part_disabled_segmented = Shad.ShadSegmented(self)
        part_disabled_segmented.addItem("")
        part_disabled_segmented.addItem("")
        part_disabled_segmented.addItem("")
        part_disabled_segmented.setItemEnabled(1, False)
        part_disabled_segmented.setItemText(0, "日")
        part_disabled_segmented.setItemText(1, "周")
        part_disabled_segmented.setItemText(2, "月")

        disabled_segmented = Shad.ShadSegmented(self)
        disabled_segmented.addItem("")
        disabled_segmented.addItem("")
        disabled_segmented.addItem("")
        disabled_segmented.setEnabled(False)
        disabled_segmented.setItemText(0, "日")
        disabled_segmented.setItemText(1, "周")
        disabled_segmented.setItemText(2, "月")
        self.add_stretch_item(block_card, block_segmented)
        self.add_row(block_card, [part_disabled_segmented, disabled_segmented])
