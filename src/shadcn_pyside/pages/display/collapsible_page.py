"""折叠面板页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/CollapsiblePage.cpp。

已知差异：
- C++ 用 ExampleI18n::bind 在切换语言时刷新文字，这里按移植约定直接写死中文。
- ShadCollapsible 的 headerLayout()/contentLayout() 返回的是 C++ 侧创建的 QVBoxLayout，
  直接 addWidget 即可；Python 侧新建的行布局（QHBoxLayout）用 hbox() 保活。
"""

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, hbox

Shad = load()

COLLAPSIBLE_WIDTH = 350

TriggerIcon = Shad.ShadIconType.IconName
ItemVariant = Shad.ShadItemType.Variant
ButtonVariant = Shad.ShadButtonType.Variant
ButtonSize = Shad.ShadButtonType.Size


def create_repository_item(name, parent):
    item = Shad.ShadItem(name, "", parent)
    item.setVariant(ItemVariant.Outline)
    return item


def add_title_row(collapsible, title):
    """标题 + 触发按钮，对应 addTitleRow；返回触发按钮。"""
    row = QWidget(collapsible)
    label = Shad.ShadLabel(row)
    font = label.font()
    font.setPixelSize(14)
    font.setWeight(QFont.Weight.DemiBold)
    label.setFont(font)
    label.setText(title)

    trigger = Shad.ShadButton("", ButtonVariant.Ghost, row)
    trigger.setButtonSize(ButtonSize.IconSmall)
    trigger.setShadIcon(TriggerIcon.ChevronsUpDown)
    trigger.setToolTip("展开或收起")

    layout = hbox(margins=(0, 0, 0, 0))
    layout.addWidget(label, 1)
    layout.addWidget(trigger)
    row.setLayout(layout)

    collapsible.headerLayout().addWidget(row)
    collapsible.setTrigger(trigger)
    return trigger


def create_repository_collapsible(parent):
    collapsible = Shad.ShadCollapsible(parent)
    collapsible.setMaximumWidth(COLLAPSIBLE_WIDTH)
    add_title_row(collapsible, "@peduarte 收藏了 3 个仓库")
    collapsible.headerLayout().addWidget(create_repository_item("@radix-ui/primitives", collapsible))
    collapsible.contentLayout().addWidget(create_repository_item("@radix-ui/colors", collapsible))
    collapsible.contentLayout().addWidget(create_repository_item("@stitches/react", collapsible))
    return collapsible


class CollapsiblePage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("折叠面板", "ShadCollapsible：可展开收起的内容区。", parent)

        basic_card = self.add_section("基础用法", "点击按钮展开")
        self.add_stretch_item(basic_card, create_repository_collapsible(self))

        open_card = self.add_section("默认展开", "setOpen(true)")
        open_collapsible = create_repository_collapsible(self)
        open_collapsible.setOpen(True)
        self.add_stretch_item(open_card, open_collapsible)

        form_card = self.add_section("放置表单", "内容区可以放任意组件")
        form_collapsible = Shad.ShadCollapsible(self)
        form_collapsible.setMaximumWidth(COLLAPSIBLE_WIDTH)
        add_title_row(form_collapsible, "高级设置")
        auto_save_switch = Shad.ShadSwitch(form_collapsible)
        auto_save_switch.setText("自动保存")
        line_number_switch = Shad.ShadSwitch(form_collapsible)
        line_number_switch.setText("显示行号")
        name_input = Shad.ShadInput(form_collapsible)
        name_input.setPlaceholderText("项目名称")
        form_collapsible.contentLayout().addWidget(auto_save_switch)
        form_collapsible.contentLayout().addWidget(line_number_switch)
        form_collapsible.contentLayout().addWidget(name_input)
        self.add_stretch_item(form_card, form_collapsible)

