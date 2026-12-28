"""停靠布局页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/DockPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, add_stay_on_top_button, keep

Shad = load()

VIEW_HEIGHT = 420
PAGE_PADDING = 16
PAGE_GAP = 8
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 700
TOOLBAR_GAP = 4
Icon = Shad.ShadIconType.IconName
DockArea = Shad.ShadDockType.DockArea


def create_content(title, content, parent=None):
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


def create_panel(panel_id, icon, title, content):
    panel = Shad.ShadDockPanel(panel_id, icon, title, create_content(title, content))
    keep(panel)
    return panel


def add_document(manager, document_id, icon, title, content):
    panel = create_panel(document_id, icon, title, content)
    panel.closed.connect(panel.deleteLater)
    manager.addDocument(panel)


def create_dock_manager(parent):
    manager = Shad.ShadDockManager(parent)
    explorer = create_panel("explorer", Icon.Folder, "资源管理器", "项目文件与目录结构。")
    search = create_panel("search", Icon.Search, "搜索", "在整个项目中查找文本。")
    properties_panel = create_panel("properties", Icon.SlidersHorizontal, "属性", "不可关闭，也不能浮动。")
    properties_panel.setPanelFlags(
        Shad.ShadDockType.PanelFlag.PanelNotClosable
        | Shad.ShadDockType.PanelFlag.PanelNotFloatable
    )
    output = create_panel("output", Icon.SquareTerminal, "输出", "构建与运行日志。")
    problems = create_panel("problems", Icon.TriangleAlert, "问题", "编译错误与警告。")
    manager.addPanel(explorer, DockArea.LeftArea)
    manager.tabifyPanel(search, explorer)
    manager.addPanel(properties_panel, DockArea.RightArea)
    manager.addPanel(output, DockArea.BottomArea)
    manager.tabifyPanel(problems, output)
    add_document(manager, "readme", Icon.FileText, "README.md", "项目说明：构建方式、组件列表与许可证。")
    add_document(manager, "main-window", Icon.FileCode, "MainWindow.cpp", "示例程序的主窗口。")
    add_document(manager, "presets", Icon.FileJson, "CMakePresets.json", "各平台的构建预设。")
    keep(manager)
    return manager


def create_toolbar_button(text, parent):
    button = Shad.ShadButton(text, Shad.ShadButtonType.Variant.Ghost, parent)
    return button


class DockPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "停靠布局",
            "ShadDockManager：可拖动停靠、合并与浮动的多面板布局。",
            parent,
        )
        self._window = None

        basic_card = self.add_section(
            "基础用法", "拖动标签或面板标题到指引上停靠，在别处松开变为浮动窗口"
        )
        basic_manager = create_dock_manager(self)
        basic_manager.setFixedHeight(VIEW_HEIGHT)
        self.add_stretch_item(basic_card, basic_manager)

        window_card = self.add_section(
            "独立窗口", "保存与恢复布局，从视图菜单显示或关闭面板"
        )
        window_button = Shad.ShadButton("打开窗口", Shad.ShadButtonType.Variant.Outline, self)
        window_button.clicked.connect(self._present_window)
        self.add_item(window_card, window_button)

    def _present_window(self):
        if self._window is None:
            self._window = self._create_dock_window()
            self._window.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self._window.show()
        self._window.raise_()

    def _create_dock_window(self):
        window = Shad.ShadWidget()
        add_stay_on_top_button(window)
        window.setWindowTitle("停靠布局")
        window.resize(WINDOW_WIDTH, WINDOW_HEIGHT)
        manager = create_dock_manager(window)
        default_layout = manager.saveState()
        layout = QVBoxLayout(window)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(manager)
        keep(layout)

        toolbar = QWidget(window)
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(0, 0, 0, 0)
        toolbar_layout.setSpacing(TOOLBAR_GAP)

        view_button = create_toolbar_button("视图", toolbar)
        view_menu = Shad.ShadDropdownMenu(view_button)
        for panel in manager.panels():
            if panel.isDocument():
                continue
            item = view_menu.addCheckableItem(panel.getTitle(), panel.isOpen())
            view_action = panel.toggleViewAction()

            def on_item_toggled(checked, action=view_action):
                if action.isChecked() != checked:
                    action.trigger()

            def on_action_toggled(checked, entry=item):
                entry.setChecked(checked)

            item.toggled.connect(on_item_toggled)
            view_action.toggled.connect(on_action_toggled)
        view_button.clicked.connect(lambda: view_menu.popup(view_button))

        counter = {"next": 1}

        def on_new_document():
            number = counter["next"]
            add_document(
                manager,
                "untitled-%d" % number,
                Icon.FileText,
                "未命名 %d" % number,
                "新建的空白文档。",
            )
            counter["next"] = number + 1

        new_button = create_toolbar_button("新建文档", toolbar)
        new_button.clicked.connect(on_new_document)

        state = {"saved": None}
        save_button = create_toolbar_button("保存布局", toolbar)
        save_button.clicked.connect(lambda: state.__setitem__("saved", manager.saveState()))
        restore_button = create_toolbar_button("恢复布局", toolbar)
        restore_button.clicked.connect(
            lambda: manager.restoreState(state["saved"]) if state["saved"] else None
        )
        default_button = create_toolbar_button("默认布局", toolbar)
        default_button.clicked.connect(lambda: manager.restoreState(default_layout))

        for button in (view_button, new_button, save_button, restore_button, default_button):
            toolbar_layout.addWidget(button)
        keep(toolbar_layout, toolbar)
        window.setTitleBarWidget(Shad.ShadWindowType.TitleBarArea.RightArea, toolbar)
        return window
