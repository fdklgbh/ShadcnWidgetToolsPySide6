"""悬停提示页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TooltipPage.cpp。"""

from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, vbox

Shad = load()


class TooltipPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "悬停提示",
            "ShadTooltip：统一所有组件 toolTip 样式的悬停提示，悬停或聚焦时出现。",
            parent,
        )
        placement = Shad.ShadPlacementType
        side = placement.Side
        variant = Shad.ShadButtonType.Variant

        # 基础用法
        basic_card = self.add_section("基础用法", "直接使用 setToolTip，默认立即显示")
        hover_button = Shad.ShadButton("", variant.Outline, self)
        hover_button.setText("悬停")
        hover_button.setToolTip("添加到收藏")
        star_button = Shad.ShadButton("", variant.Outline, self)
        star_button.setButtonSize(Shad.ShadButtonType.Size.Icon)
        star_button.setShadIcon(Shad.ShadIconType.Star)
        star_button.setToolTip("收藏")
        long_button = Shad.ShadButton("", variant.Outline, self)
        long_button.setText("长文字")
        long_button.setToolTip(
            "提示文字超过 320px 时自动换行，适合放一两句简短的说明，不要放可以交互的内容。"
        )
        self.add_row(basic_card, [hover_button, star_button, long_button])

        # 方向
        side_card = self.add_section(
            "方向", "setSide：指定提示方向，空间不足时翻到对侧"
        )
        side_demos = [
            ("上方", "显示在上方", side.Top),
            ("下方", "显示在下方", side.Bottom),
            ("左侧", "显示在左侧", side.Left),
            ("右侧", "显示在右侧", side.Right),
        ]
        side_buttons = []
        for name, tooltip_text, value in side_demos:
            button = Shad.ShadButton("", variant.Outline, self)
            button.setText(name)
            button.setToolTip(tooltip_text)
            Shad.ShadTooltip.setSide(button, value)
            side_buttons.append(button)
        self.add_row(side_card, side_buttons)

        # kbd-tooltip：提示中带快捷键
        shortcut_card = self.add_section(
            "快捷键", "setShortcut：在提示文字后显示快捷键"
        )
        file_group = Shad.ShadButtonGroup(self)
        save_button = Shad.ShadButton("", variant.Outline, file_group)
        save_button.setText("保存")
        save_button.setToolTip("保存更改")
        Shad.ShadTooltip.setShortcut(save_button, QKeySequence("S"))
        print_button = Shad.ShadButton("", variant.Outline, file_group)
        print_button.setText("打印")
        print_button.setToolTip("打印文档")
        Shad.ShadTooltip.setShortcut(print_button, QKeySequence("Ctrl+P"))
        file_group.addWidget(save_button)
        file_group.addWidget(print_button)
        self.add_item(shortcut_card, file_group)

        # 键盘聚焦
        keyboard_card = self.add_section(
            "键盘聚焦", "键盘聚焦到按钮时同样显示提示"
        )
        keyboard_buttons = []
        for name in ["第一个", "第二个", "第三个"]:
            button = Shad.ShadButton("", variant.Outline, self)
            button.setText(name)
            button.setToolTip("通过键盘聚焦到" + name + "按钮")
            keyboard_buttons.append(button)
        self.add_row(keyboard_card, keyboard_buttons)

        # tooltip-disabled：禁用组件不响应悬停，在外层包一个容器并把提示设在容器上
        disabled_card = self.add_section(
            "禁用组件", "禁用组件外包一层容器，把提示设在容器上"
        )
        wrapper = QWidget(self)
        disabled_button = Shad.ShadButton("", variant.Outline, wrapper)
        disabled_button.setText("已禁用")
        disabled_button.setEnabled(False)
        wrapper.setLayout(vbox([disabled_button], margins=(0, 0, 0, 0)))
        wrapper.setToolTip("该操作当前不可用")
        self.add_item(disabled_card, wrapper)
