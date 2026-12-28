"""浮层页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/PopoverPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage, hbox

Shad = load()

# popover-demo 的 w-80
FORM_POPOVER_WIDTH = 320
# 表单标签列宽，对应 grid-cols-3 的一列
FORM_LABEL_WIDTH = 80


def _create_hint_popover(title, description, parent):
    """演示方向与对齐时浮层里的说明文字（对应 createHintPopover，contentWidth 240）。"""
    popover = Shad.ShadPopover(parent)
    popover.setTitle(title)
    popover.setDescription(description)
    popover.setContentWidth(240)
    return popover


def _create_outline_button(text, parent):
    """带文字的 outline 按钮（对应 createOutlineButton）。"""
    button = Shad.ShadButton("", Shad.ShadButtonType.Outline, parent)
    button.setText(text)
    return button


class PopoverPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "浮层",
            "ShadPopover：在锚点旁弹出的浮动卡片，可以放任意组件。",
            parent,
        )
        placement = Shad.ShadPlacementType

        # popover-demo：尺寸表单
        basic_card = self.add_section("基础用法", "带标题与描述的表单浮层")
        open_button = _create_outline_button("打开浮层", self)
        form_popover = Shad.ShadPopover(self)
        form_popover.setTitle("尺寸")
        form_popover.setDescription("设置图层的尺寸。")
        form_popover.setContentWidth(FORM_POPOVER_WIDTH)
        fields = [
            ("宽度", "100%"),
            ("最大宽度", "300px"),
            ("高度", "25px"),
            ("最大高度", "none"),
        ]
        # 字段之间 gap-2，扣除输入框上下的焦点环边距
        form_popover.contentLayout().setSpacing(8 - 2 * FOCUS_RING_WIDTH)
        for label_text, value in fields:
            row_layout = hbox([], spacing=16 - FOCUS_RING_WIDTH)
            label = Shad.ShadLabel(form_popover)
            label.setText(label_text)
            label.setFixedWidth(FORM_LABEL_WIDTH)
            field_input = Shad.ShadInput(form_popover)
            field_input.setText(value)
            label.setBuddy(field_input)
            row_layout.addWidget(label)
            row_layout.addWidget(field_input, 1)
            form_popover.contentLayout().addLayout(row_layout)
        open_button.clicked.connect(lambda _checked=False: form_popover.toggle(open_button))
        self.add_item(basic_card, open_button)

        # popover-alignments：四个方向
        side_card = self.add_section("方向", "从四个方向弹出，空间不足时翻到对侧")
        side_demos = [
            ("上方", placement.Top),
            ("下方", placement.Bottom),
            ("左侧", placement.Left),
            ("右侧", placement.Right),
        ]
        side_buttons = []
        for name, side in side_demos:
            button = _create_outline_button(name, self)
            popover = _create_hint_popover(
                "显示在" + name, "与按钮间距 4px，居中对齐。", self
            )
            button.clicked.connect(
                lambda _checked=False, p=popover, b=button, s=side: p.toggle(
                    b, s, placement.Center
                )
            )
            side_buttons.append(button)
        self.add_row(side_card, side_buttons)

        # 三种对齐
        align_card = self.add_section("对齐", "起始、居中、结束三种对齐方式")
        align_demos = [
            ("起始对齐", placement.Start),
            ("居中对齐", placement.Center),
            ("结束对齐", placement.End),
        ]
        align_buttons = []
        for name, align in align_demos:
            button = _create_outline_button(name, self)
            popover = _create_hint_popover(
                name, "浮层宽 240，按钮较窄时可以看出对齐方式。", self
            )
            button.clicked.connect(
                lambda _checked=False, p=popover, b=button, a=align: p.toggle(
                    b, placement.Bottom, a
                )
            )
            align_buttons.append(button)
        self.add_row(align_card, align_buttons)
