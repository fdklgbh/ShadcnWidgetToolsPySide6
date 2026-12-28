"""标签视图页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TabViewPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, add_stay_on_top_button, keep

Shad = load()

VIEW_HEIGHT = 240
PAGE_PADDING = 16
PAGE_GAP = 8
MANY_TAB_COUNT = 20
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 500
DETACHED_WIDTH = 640
DETACHED_HEIGHT = 400
Icon = Shad.ShadIconType.IconName

DOCUMENTS = (
    (Icon.FileText, "README.md", "项目说明：构建方式、组件列表与许可证。"),
    (Icon.FileCode, "MainWindow.cpp", "示例程序的主窗口，左侧侧栏按分类导航到各个演示页。"),
    (Icon.FileJson, "CMakePresets.json", "各平台的构建预设，使用 Ninja 生成器。"),
)


def create_page(title, content, parent):
    page = QWidget(parent)
    layout = QVBoxLayout(page)
    layout.setContentsMargins(PAGE_PADDING, PAGE_PADDING, PAGE_PADDING, PAGE_PADDING)
    layout.setSpacing(PAGE_GAP)
    heading = Shad.ShadLabel(page)
    heading_font = heading.font()
    heading_font.setPixelSize(16)
    heading_font.setWeight(QFont.Weight.DemiBold)
    heading.setFont(heading_font)
    heading.setText(title)
    description = Shad.ShadLabel(page)
    description.setColorRole(Shad.ShadThemeType.MutedForeground)
    description.setWordWrap(True)
    description.setText(content)
    layout.addWidget(heading)
    layout.addWidget(description)
    layout.addStretch(1)
    keep(layout, page)
    return page


def add_translated_tab(view, icon, title, content):
    return view.addTab(icon, title, create_page(title, content, view))


def create_document_view(parent):
    view = Shad.ShadTabView(parent)
    for icon, name, content in DOCUMENTS:
        view.addTab(icon, name, create_page(name, content, view))
    keep(view)
    return view


def connect_tab_actions(view):
    counter = {"next": 1}

    def on_new_tab(*_args):
        number = counter["next"]
        counter["next"] = number + 1
        index = add_translated_tab(view, Icon.Globe, "新标签页 %d" % number, "新建的空白页面。")
        view.setCurrentIndex(index)

    def on_close_tab(index):
        page = view.widget(index)
        view.removeTab(index)
        if page is not None:
            page.deleteLater()

    view.newTabRequested.connect(on_new_tab)
    view.tabCloseRequested.connect(on_close_tab)


class TabViewPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "标签视图", "ShadTabView：多标签视图，每个标签对应一个页面。", parent
        )
        self._title_bar_window = None

        basic_card = self.add_section(
            "基础用法", "新建、关闭标签，拖动调整顺序"
        )
        basic_view = create_document_view(self)
        basic_view.setFixedHeight(VIEW_HEIGHT)
        connect_tab_actions(basic_view)
        self.add_stretch_item(basic_card, basic_view)

        detach_card = self.add_section(
            "拆分与合并", "setDragGroup：拖出标签栏拆分为新窗口，拖到同组标签栏上合并"
        )
        detach_view = create_document_view(self)
        detach_view.setFixedHeight(VIEW_HEIGHT)
        connect_tab_actions(detach_view)
        detach_view.setDragGroup("tab-view-example")
        self.add_stretch_item(detach_card, detach_view)

        property_card = self.add_section(
            "单个标签属性", "setTabFlags：首页不可关闭、不可拖动，归档禁用"
        )
        property_view = create_document_view(self)
        property_view.setFixedHeight(VIEW_HEIGHT)
        home_index = property_view.insertTab(
            0, Icon.House, "首页", create_page("首页", "不可关闭，不可拖动。", property_view)
        )
        property_view.setTabFlags(
            home_index,
            Shad.ShadTabViewType.TabFlag.TabNotClosable
            | Shad.ShadTabViewType.TabFlag.TabNotMovable,
        )
        property_view.setCurrentIndex(home_index)
        archive_index = add_translated_tab(
            property_view, Icon.Archive, "归档", "禁用的标签不能选中。"
        )
        property_view.setTabFlag(archive_index, Shad.ShadTabViewType.TabFlag.TabDisabled)
        readme_page = property_view.widget(home_index + 1)
        if readme_page is not None:
            index = property_view.indexOf(readme_page)
            if index >= 0:
                property_view.setTabToolTip(index, "项目根目录 / README.md")
        connect_tab_actions(property_view)
        property_view.setDragGroup("tab-view-example")
        self.add_stretch_item(property_card, property_view)

        many_card = self.add_section("大量标签", "放不下时用滚轮横向滚动")
        many_view = Shad.ShadTabView(self)
        for number in range(1, MANY_TAB_COUNT + 1):
            add_translated_tab(
                many_view, Icon.Globe, "标签页 %d" % number, "第 %d 个页面。" % number
            )
        many_view.setFixedHeight(VIEW_HEIGHT)
        connect_tab_actions(many_view)
        keep(many_view)
        self.add_stretch_item(many_card, many_view)

        fixed_card = self.add_section("固定标签", "隐藏关闭与新建按钮")
        fixed_view = create_document_view(self)
        fixed_view.setFixedHeight(VIEW_HEIGHT)
        fixed_view.setTabsClosable(False)
        fixed_view.setAddButtonVisible(False)
        self.add_stretch_item(fixed_card, fixed_view)

        window_card = self.add_section(
            "标题栏中的标签", "把标签栏放进窗口标题栏"
        )
        window_button = Shad.ShadButton(
            "打开窗口", Shad.ShadButtonType.Variant.Outline, self
        )
        window_button.clicked.connect(self._present_title_bar_window)
        self.add_item(window_card, window_button)

    def _present_title_bar_window(self):
        if self._title_bar_window is None:
            view = self._create_tab_window(True)
            self._title_bar_window = view.window()
            self._title_bar_window.setAttribute(
                Qt.WidgetAttribute.WA_QuitOnClose, False
            )
        self._title_bar_window.show()
        self._title_bar_window.raise_()

    def _create_tab_window(self, has_documents):
        window = Shad.ShadWidget()
        add_stay_on_top_button(window)
        window.resize(WINDOW_WIDTH, WINDOW_HEIGHT)
        view = create_document_view(window) if has_documents else Shad.ShadTabView(window)
        if not has_documents:
            keep(view)
        connect_tab_actions(view)
        view.setDragGroup("tab-view-example")

        def on_close_requested():
            if view.count() == 0:
                window.close()

        view.tabCloseRequested.connect(on_close_requested)
        view.lastTabMovedOut.connect(window.close)
        layout = QVBoxLayout(window)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(view)
        keep(layout, window)
        window.setTitleBarWidget(Shad.ShadWindowType.TitleBarArea.LeftArea, view.tabBar())
        return view
