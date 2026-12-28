"""面包屑页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/BreadcrumbPage.cpp。"""

from PySide6.QtCore import Qt

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

NARROW_WIDTH = 320
Icon = Shad.ShadIconType.IconName
BASIC_PATH = ["首页", "组件", "面包屑"]


def apply_texts(breadcrumb, texts):
    """按序号设置面包屑已有各项的文字，空字符串的项（例如省略号）跳过。"""
    for index, text in enumerate(texts):
        if text and index < breadcrumb.count():
            breadcrumb.setItemText(index, text)


def create_docs_menu(parent, notify):
    menu = Shad.ShadDropdownMenu(parent)
    menu.addItem("文档")
    menu.addItem("主题")
    menu.addItem("GitHub")
    menu.itemTriggered.connect(lambda action: notify("打开菜单项", action.text()))
    keep(menu)
    return menu


class BreadcrumbPage(ExamplePage):
    def __init__(self, parent=None, toaster=None):
        super().__init__(
            "面包屑",
            "ShadBreadcrumb：显示当前页面在层级中的路径，支持下拉菜单与自动折叠。",
            parent,
        )
        self._toaster = toaster

        def notify(title, description=None):
            if self._toaster is not None:
                self._toaster.add(title, description or "")

        basic_card = self.add_section(
            "基础用法", "setPath：一次设置整条路径，末项为当前页"
        )
        basic_breadcrumb = Shad.ShadBreadcrumb(self)
        basic_breadcrumb.setPath(BASIC_PATH)
        self.add_item(basic_card, basic_breadcrumb)

        separator_card = self.add_section(
            "自定义分隔符", "setSeparatorIcon：替换默认的分隔符图标"
        )
        dot_breadcrumb = Shad.ShadBreadcrumb(self)
        dot_breadcrumb.setSeparatorIcon(Icon.Dot)
        dot_breadcrumb.setPath(BASIC_PATH)
        self.add_item(separator_card, dot_breadcrumb)

        dropdown_card = self.add_section(
            "下拉菜单", "addDropdown：点击层级项弹出下拉菜单"
        )
        dropdown_breadcrumb = Shad.ShadBreadcrumb(self)
        dropdown_breadcrumb.setSeparatorIcon(Icon.Dot)
        components_menu = create_docs_menu(self, notify)
        dropdown_breadcrumb.addLink("")
        dropdown_breadcrumb.addDropdown("", components_menu)
        dropdown_breadcrumb.addPage("")
        apply_texts(dropdown_breadcrumb, BASIC_PATH)
        self.add_item(dropdown_card, dropdown_breadcrumb)

        ellipsis_card = self.add_section(
            "省略号", "addEllipsis：省略中间层级，可点击弹出菜单"
        )
        menu_ellipsis_breadcrumb = Shad.ShadBreadcrumb(self)
        ellipsis_menu = create_docs_menu(self, notify)
        menu_ellipsis_breadcrumb.addLink("")
        menu_ellipsis_breadcrumb.addEllipsis(ellipsis_menu)
        menu_ellipsis_breadcrumb.addLink("")
        menu_ellipsis_breadcrumb.addPage("")
        apply_texts(menu_ellipsis_breadcrumb, ["首页", "", "组件", "面包屑"])
        static_ellipsis_breadcrumb = Shad.ShadBreadcrumb(self)
        static_ellipsis_breadcrumb.addLink("")
        static_ellipsis_breadcrumb.addEllipsis()
        static_ellipsis_breadcrumb.addLink("")
        static_ellipsis_breadcrumb.addPage("")
        apply_texts(static_ellipsis_breadcrumb, ["首页", "", "组件", "面包屑"])
        self.add_item(ellipsis_card, menu_ellipsis_breadcrumb)
        self.add_item(ellipsis_card, static_ellipsis_breadcrumb)

        collapse_card = self.add_section(
            "自动折叠", "setMaximumVisibleItems(3)：中间层级收进省略号菜单"
        )
        collapse_breadcrumb = Shad.ShadBreadcrumb(self)
        collapse_breadcrumb.setMaximumVisibleItems(3)
        collapse_breadcrumb.setPath(["首页", "文档", "组件", "表单", "输入", "文本框"])
        collapse_breadcrumb.linkClicked.connect(
            lambda index: notify("跳转", collapse_breadcrumb.getItemText(index))
        )
        self.add_item(collapse_card, collapse_breadcrumb)

        long_text_card = self.add_section(
            "长文字", "setMaximumItemWidth：限制单项宽度，超出时省略"
        )
        long_breadcrumb = Shad.ShadBreadcrumb(self)
        long_breadcrumb.setFixedWidth(NARROW_WIDTH)
        long_breadcrumb.setMaximumItemWidth(120)
        long_breadcrumb.setPath(
            [
                "首页",
                "2026 年第三季度产品规划与路线图",
                "设计评审",
                "移动端导航栏交互方案（第二版）",
            ]
        )
        self.add_item(long_text_card, long_breadcrumb)

        navigate_card = self.add_section(
            "导航", "点击链接截掉后面的层级，按钮恢复完整路径"
        )
        full_path = [
            "首页",
            "项目",
            "ShadcnWidgetTools",
            "源代码",
            "ShadBreadcrumb.cpp",
        ]
        navigate_breadcrumb = Shad.ShadBreadcrumb(self)
        navigate_breadcrumb.setPath(full_path)

        def on_link_clicked(index):
            navigate_breadcrumb.setPath(full_path[: index + 1])
            notify("跳转", full_path[index])

        navigate_breadcrumb.linkClicked.connect(on_link_clicked)
        reset_button = Shad.ShadButton("恢复完整路径", Shad.ShadButtonType.Variant.Outline, self)
        reset_button.setButtonSize(Shad.ShadButtonType.Size.Small)
        reset_button.clicked.connect(lambda: navigate_breadcrumb.setPath(full_path))
        self.add_item(navigate_card, navigate_breadcrumb)
        self.add_item(navigate_card, reset_button)
