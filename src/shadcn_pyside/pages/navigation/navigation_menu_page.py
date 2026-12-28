"""导航菜单页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/NavigationMenuPage.cpp。"""

from PySide6.QtWidgets import QGridLayout, QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

GUIDE_WIDTH = 320
COMPONENT_WIDTH = 500
GAP = 8

GUIDE_LINKS = (
    ("介绍", "基于 Qt Widgets 的可复用组件，风格对齐 shadcn/ui。"),
    ("安装", "用 CMake 引入组件库并链接到你的程序。"),
    ("主题", "五种基色与亮暗模式，可单独修改任意颜色。"),
)

COMPONENT_LINKS = (
    ("警告对话框", "打断用户并等待确认的模态对话框。"),
    ("悬停卡片", "悬停在链接上时预览更多内容。"),
    ("进度条", "显示任务的完成进度。"),
    ("滚动区域", "带自定义滚动条的滚动容器。"),
    ("标签页", "分层显示内容，每次只显示一个面板。"),
    ("提示", "悬停或聚焦时显示相关信息的小浮层。"),
)


def create_link(title, description, status, parent):
    link = Shad.ShadNavigationMenuLink(parent)
    link.setTitle(title)
    link.setDescription(description)

    def on_clicked():
        status.setText("最近点击: %s" % title)

    link.clicked.connect(on_clicked)
    keep(link)
    return link


def create_guide_content(status, parent):
    content = QWidget(parent)
    content.setFixedWidth(GUIDE_WIDTH)
    layout = QVBoxLayout(content)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(GAP)
    for title, description in GUIDE_LINKS:
        layout.addWidget(create_link(title, description, status, content))
    keep(layout, content)
    return content


def create_component_content(status, parent):
    content = QWidget(parent)
    content.setFixedWidth(COMPONENT_WIDTH)
    layout = QGridLayout(content)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(GAP)
    for index, (title, description) in enumerate(COMPONENT_LINKS):
        layout.addWidget(
            create_link(title, description, status, content), index // 2, index % 2
        )
    keep(layout, content)
    return content


class NavigationMenuPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("导航菜单", "ShadNavigationMenu：导航菜单。", parent)

        basic_card = self.add_section("基础用法", "两组内容与一个链接")
        status = Shad.ShadLabel(self)
        status.setColorRole(Shad.ShadThemeType.MutedForeground)
        status.setText("最近点击: 无")

        navigation_menu = Shad.ShadNavigationMenu(self)
        guide_content = create_guide_content(status, navigation_menu)
        component_content = create_component_content(status, navigation_menu)
        navigation_menu.addMenu("", guide_content)
        navigation_menu.addMenu("", component_content)
        navigation_menu.setMenuTitle(guide_content, "入门")
        navigation_menu.setMenuTitle(component_content, "组件")
        docs_action = navigation_menu.addLink("文档")
        docs_action.triggered.connect(lambda: status.setText("最近点击: 文档"))
        self.add_item(basic_card, navigation_menu)
        self.add_item(basic_card, status)
