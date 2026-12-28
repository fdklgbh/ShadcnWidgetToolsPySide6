"""侧栏页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/SidebarPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep
from shadcn_pyside.pages.muted_item import MutedItem

Shad = load()

DEMO_HEIGHT = 560
HEADER_HEIGHT = 64
PLACEHOLDER_HEIGHT = 120
CONTENT_PADDING = 16
Icon = Shad.ShadIconType.IconName
Variants = Shad.ShadSidebarType.Variant
Collapsibles = Shad.ShadSidebarType.Collapsible
Sides = Shad.ShadSidebarType.Side
SingleMode = Shad.ShadToggleGroupType.SelectionMode.Single
ButtonSize = Shad.ShadSidebarMenuButtonType.Size

VARIANT_CHOICES = ("Sidebar", "Floating", "Inset")
COLLAPSIBLE_CHOICES = ("Offcanvas", "Icon", "None")
SIDE_CHOICES = ("起始侧", "结束侧")

VARIANT_VALUES = (Variants.Sidebar, Variants.Floating, Variants.Inset)
COLLAPSIBLE_VALUES = (Collapsibles.Offcanvas, Collapsibles.Icon, Collapsibles.NotCollapsible)
SIDE_VALUES = (Sides.Start, Sides.End)

NAV_ITEMS = (
    (Icon.SquareTerminal, "演练场", ("历史记录", "已收藏", "设置")),
    (Icon.Bot, "模型", ("Genesis", "Explorer", "Quantum")),
    (Icon.BookOpen, "文档", ("简介", "快速开始", "教程", "更新日志")),
    (Icon.Settings2, "设置", ("通用", "团队", "账单", "用量")),
)


def create_choice_group(items, parent):
    group = Shad.ShadToggleGroup(SingleMode, parent)
    group.setVariant(Shad.ShadToggleType.Variant.Outline)
    for item in items:
        group.addItem(item)
    group.setCurrentIndex(0)
    keep(group)
    return group


def create_choice_row(label, group, parent):
    row = QWidget(parent)
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(12)
    label_widget = Shad.ShadLabel(row)
    label_widget.setFixedWidth(72)
    label_widget.setText(label)
    group.setParent(row)
    layout.addWidget(label_widget)
    layout.addWidget(group)
    layout.addStretch(1)
    keep(layout, row)
    return row


def create_demo_sidebar(parent):
    sidebar = Shad.ShadSidebar(parent)
    team_button = Shad.ShadSidebarMenuButton(Icon.GalleryVerticalEnd, "Acme Inc", sidebar)
    team_button.setButtonSize(ButtonSize.Large)
    team_button.setDescription("企业版")
    team_button.setActionIcon(Icon.ChevronsUpDown)
    team_button.setActionAlwaysVisible(True)
    sidebar.headerLayout().addWidget(team_button)

    platform_group = sidebar.addGroup()
    platform_group.setLabel("平台")
    first_button = None
    first_sub_item = None
    for icon, title, sub_items in NAV_ITEMS:
        button = platform_group.addItem(icon, "")
        button.setText(title)
        for sub_item in sub_items:
            sub_button = button.addSubItem("")
            sub_button.setText(sub_item)
            if first_sub_item is None:
                first_sub_item = sub_button
        if first_button is None:
            first_button = button
    if first_button is not None:
        first_button.setSubMenuExpanded(True)
    if first_sub_item is not None:
        sidebar.setActiveButton(first_sub_item)

    project_group = sidebar.addGroup()
    project_group.setLabel("项目")
    project_group.setActionIcon(Icon.Plus)
    design_button = project_group.addItem(Icon.Frame, "")
    design_button.setBadgeText("24")
    design_button.setText("设计工程")
    sales_button = project_group.addItem(Icon.ChartPie, "")
    sales_button.setActionIcon(Icon.Ellipsis)
    sales_button.setText("销售与市场")
    travel_button = project_group.addItem(Icon.Map, "")
    travel_button.setActionIcon(Icon.Ellipsis)
    travel_button.setText("差旅")

    help_group = sidebar.addGroup()
    help_group.setLabel("帮助")
    help_group.setCollapsible(True)
    help_group.addItem(Icon.LifeBuoy, "").setText("支持")
    help_group.addItem(Icon.Send, "").setText("反馈")

    user_button = Shad.ShadSidebarMenuButton(Icon.User, "ShadcnWidgetTools", sidebar)
    user_button.setButtonSize(ButtonSize.Large)
    user_button.setDescription("m@example.com")
    sidebar.footerLayout().addWidget(user_button)
    keep(sidebar)
    return sidebar


def create_demo_content(sidebar, parent):
    content = QWidget(parent)
    layout = QVBoxLayout(content)
    layout.setContentsMargins(CONTENT_PADDING, 0, CONTENT_PADDING, CONTENT_PADDING)
    layout.setSpacing(CONTENT_PADDING)
    header = QWidget(content)
    header.setFixedHeight(HEADER_HEIGHT)
    header_layout = QHBoxLayout(header)
    header_layout.setContentsMargins(0, 0, 0, 0)
    header_layout.setSpacing(8)
    trigger = Shad.ShadSidebarTrigger(sidebar, header)
    trigger.setToolTip("切换侧栏（Ctrl+B / Cmd+B）")
    separator = Shad.ShadSeparator(Qt.Orientation.Vertical, header)
    separator.setFixedHeight(16)
    location_label = Shad.ShadLabel(header)
    header_layout.addWidget(trigger)
    header_layout.addWidget(separator)
    header_layout.addWidget(location_label)
    header_layout.addStretch(1)
    layout.addWidget(header)

    placeholder_row = QHBoxLayout()
    placeholder_row.setSpacing(CONTENT_PADDING)
    for _index in range(3):
        placeholder = MutedItem(content)
        placeholder.setFixedHeight(PLACEHOLDER_HEIGHT)
        placeholder_row.addWidget(placeholder, 1)
    layout.addLayout(placeholder_row)
    layout.addWidget(MutedItem(content), 1)
    keep(layout, header_layout, placeholder_row, content)
    return content, location_label


class SidebarPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "侧栏",
            "ShadSidebar / ShadSidebarLayout：可组合、可收起的侧栏，包含页头、分组、菜单与页脚。",
            parent,
        )

        demo_card = self.add_section(
            "迷你应用", "可切换侧栏的变体、收起方式与位置"
        )
        variant_group = create_choice_group(VARIANT_CHOICES, self)
        collapsible_group = create_choice_group(COLLAPSIBLE_CHOICES, self)
        side_group = create_choice_group(SIDE_CHOICES, self)
        demo_card.contentLayout().addWidget(
            create_choice_row("变体", variant_group, self)
        )
        demo_card.contentLayout().addWidget(
            create_choice_row("收起方式", collapsible_group, self)
        )
        demo_card.contentLayout().addWidget(
            create_choice_row("位置", side_group, self)
        )

        sidebar_layout = Shad.ShadSidebarLayout(self)
        sidebar_layout.setFixedHeight(DEMO_HEIGHT)
        sidebar = create_demo_sidebar(sidebar_layout)
        sidebar_layout.setSidebar(sidebar)
        content, location_label = create_demo_content(sidebar, sidebar_layout)
        sidebar_layout.setContentWidget(content)
        demo_card.contentLayout().addWidget(sidebar_layout)
        state_label = Shad.ShadLabel(self)
        state_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        demo_card.contentLayout().addWidget(state_label)

        activated = {"button": None}

        def update_location_label():
            button = activated["button"]
            if button is None:
                location_label.setText("构建你的应用 / 历史记录")
            else:
                location_label.setText("构建你的应用 / %s" % button.text())

        def update_state_label(*_args):
            state_label.setText("展开" if sidebar.isExpanded() else "收起")

        def on_item_activated(button):
            activated["button"] = button
            update_location_label()

        sidebar.itemActivated.connect(on_item_activated)
        sidebar.expandedChanged.connect(update_state_label)
        update_location_label()
        update_state_label()

        def on_variant_changed(index):
            if index < 0:
                variant_group.setCurrentIndex(int(sidebar.getVariant()))
                return
            sidebar.setVariant(VARIANT_VALUES[index])

        def on_collapsible_changed(index):
            if index < 0:
                collapsible_group.setCurrentIndex(int(sidebar.getCollapsible()))
                return
            sidebar.setCollapsible(COLLAPSIBLE_VALUES[index])

        def on_side_changed(index):
            if index < 0:
                side_group.setCurrentIndex(int(sidebar.getSide()))
                return
            sidebar.setSide(SIDE_VALUES[index])

        variant_group.currentIndexChanged.connect(on_variant_changed)
        collapsible_group.currentIndexChanged.connect(on_collapsible_changed)
        side_group.currentIndexChanged.connect(on_side_changed)
