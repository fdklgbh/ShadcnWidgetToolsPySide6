"""示例页基类：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ExampleBasePage.cpp。

页面 = ShadScrollArea + 标题（30px Bold）+ 说明（16px MutedForeground）+ 若干演示区块（ShadCard）。
C++ 版通过 ExampleI18n 在切换语言时刷新文字；Python 版不需要 i18n，文字直接写死。
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.flow_layout import FlowLayout

Shad = load()

# ExampleLayout.h 中的常量
FOCUS_RING_WIDTH = 3
FIELD_WIDTH = 320
WIDE_FIELD_WIDTH = 420

# 在 Python 里创建、又交给 C++ 布局接管的 QLayout，必须有 Python 引用存活，
# 否则包装器被回收时 C++ 对象一起销毁，外层布局持有悬空指针（会直接崩溃）。
_ALIVE = []


def add_stay_on_top_button(window):
    """对应 ExampleLayout::addStayOnTopButton：在窗口现有标题栏按钮之外显示置顶按钮。

    适用于 ShadWindow / ShadWidget / ShadDialog；必须在 setButtonFlags 之后调用。
    """
    window.setButtonFlags(window.getButtonFlags() | Shad.ShadWindowType.ButtonFlag.StayOnTopButton)
    return window


def open_transient_dialog(dialog):
    """对应 ExampleLayout::openTransientDialog：打开新建的对话框，关闭后销毁。"""
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    dialog.open()
    return dialog


def keep(*objects):
    """让 objects 在应用生命周期内保持存活；返回传入的第一个对象。"""
    _ALIVE.extend(objects)
    return objects[0] if len(objects) == 1 else objects


def vbox(items=(), spacing=None, margins=None):
    """新建 QVBoxLayout 并保持存活；items 里是控件或已建好的布局。"""
    layout = QVBoxLayout()
    if spacing is not None:
        layout.setSpacing(spacing)
    if margins is not None:
        layout.setContentsMargins(*margins)
    for item in items:
        if isinstance(item, int):
            layout.addSpacing(item)
        elif hasattr(item, "addWidget"):
            layout.addLayout(item)
        else:
            layout.addWidget(item)
    keep(layout)
    return layout


def hbox(items=(), spacing=None, margins=None):
    """新建 QHBoxLayout 并保持存活。"""
    layout = QHBoxLayout()
    if spacing is not None:
        layout.setSpacing(spacing)
    if margins is not None:
        layout.setContentsMargins(*margins)
    for item in items:
        if isinstance(item, int):
            layout.addSpacing(item)
        elif hasattr(item, "addWidget"):
            layout.addLayout(item)
        else:
            layout.addWidget(item)
    keep(layout)
    return layout


def add_layout(parent_layout, layout):
    """把布局塞进另一个布局，同时保证它不会被回收。"""
    parent_layout.addLayout(layout)
    keep(layout)
    return layout


def grid_widget(columns=2, spacing=12):
    """对应 HomePage.cpp 等处的 createGridLayout：0 margins、spacing 12、等宽列。"""
    grid = QWidget()
    layout = QGridLayout(grid)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(spacing)
    for column in range(columns):
        layout.setColumnStretch(column, 1)
    return grid


def add_to_grid(layout, widget, columns=2):
    """对应 addToGrid：按 count() 顺序逐行填充。"""
    index = layout.count()
    layout.addWidget(widget, index // columns, index % columns)


class ExamplePage(Shad.ShadScrollArea):
    """所有演示页的基类。"""

    def __init__(self, title, description, parent=None):
        super().__init__(parent)
        self._title = ""
        self._row_layouts = []
        content = QWidget(self)
        self._page_layout = QVBoxLayout(content)
        self._page_layout.setContentsMargins(32, 28, 32, 32)
        self._page_layout.setSpacing(16)

        self._title_label = Shad.ShadLabel(content)
        title_font = self._title_label.font()
        title_font.setPixelSize(30)
        title_font.setWeight(QFont.Weight.Bold)
        self._title_label.setFont(title_font)

        self._description_label = Shad.ShadLabel(content)
        self._description_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        description_font = self._description_label.font()
        description_font.setPixelSize(16)
        description_font.setWeight(QFont.Weight.Normal)
        self._description_label.setFont(description_font)
        self._description_label.setWordWrap(True)

        self._set_title(title)
        self._description_label.setText(description)

        self._page_layout.addWidget(self._title_label)
        self._page_layout.addWidget(self._description_label)
        self._page_layout.addSpacing(8)
        self._page_layout.addStretch(1)
        self.setWidget(content)

        self._description_layout = None

    # ---- 标题 ----
    def get_title(self):
        return self._title

    def _set_title(self, title):
        self._title = title
        self._title_label.setText(title)

    # ---- 区块 ----
    def add_section(self, title, description):
        """添加一个演示区块，演示内容放入返回卡片的 contentLayout()。"""
        card = Shad.ShadCard()
        card.setTitle(title)
        card.setDescription(description)
        card.contentLayout().setSpacing(12)
        # 末尾的 stretch 保持在最后
        self._page_layout.insertWidget(self._page_layout.count() - 1, card)
        return card

    def add_row(self, card, widgets):
        """在区块中添加一行左对齐排列的组件，宽度不够时自动换行（对应 ShadFlowLayout）。"""
        row_layout = FlowLayout()
        # 先挂进卡片内容区再添加组件：反过来做会让 PySide6 在布局尚未挂载时
        # 反复重入 heightForWidth，最终崩溃。
        card.contentLayout().addLayout(row_layout)
        self._row_layouts.append(row_layout)
        for widget in widgets:
            row_layout.addWidget(widget)
        return row_layout

    def add_item(self, card, widget):
        """在区块中纵向追加一个左对齐的组件。

        widget 内部若含有 C++ 工厂方法创建的子对象（ShadDropdownMenu.addItem 的
        QAction、ShadInputGroup.addButton 的按钮等），必须**先把容器挂进卡片、
        再往里创建子对象**，否则这些子对象在 Python 侧的包装体会失效，见
        PORTING.md 第 3 节。
        """
        card.contentLayout().addWidget(widget, 0, Qt.AlignmentFlag.AlignLeft)

    def add_stretch_item(self, card, widget):
        """在区块中纵向追加一个占满卡片宽度的组件，用于提示、代码块、列表项等整宽组件。"""
        card.contentLayout().addWidget(widget)

    def add_description_widget(self, widget):
        """在页面说明后追加组件（说明改为单行显示）。"""
        if self._description_layout is None:
            index = self._page_layout.indexOf(self._description_label)
            self._page_layout.removeWidget(self._description_label)
            # 换行的 QLabel 在横排布局中会被估窄，改为单行
            self._description_label.setWordWrap(False)
            self._description_layout = hbox([self._description_label], spacing=8)
            # 注意：hbox 里的整数参数是 addSpacing，撑开剩余宽度要用 addStretch
            self._description_layout.addStretch(1)
            self._page_layout.insertLayout(index, self._description_layout)
        self._description_layout.insertWidget(
            self._description_layout.count() - 1, widget, 0, Qt.AlignmentFlag.AlignVCenter
        )
