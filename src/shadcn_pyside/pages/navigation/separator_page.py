"""分隔线页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/SeparatorPage.cpp。"""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QFont, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()


class BorderedFrame(QWidget):
    """演示面板组外框，对应 rounded-lg border。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._theme = Shad.ShadTheme.getInstance()
        self._theme.themeChanged.connect(self.update)

    def paintEvent(self, event):
        radius = self._theme.getRadius(Shad.ShadThemeType.Large)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(QPen(self._theme.getColor(Shad.ShadThemeType.Border), 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.drawRoundedRect(rect, radius - 0.5, radius - 0.5)


def create_panel(text, parent):
    """演示面板：内容居中显示一段文字。"""
    panel = QWidget(parent)
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(24, 24, 24, 24)
    label = Shad.ShadLabel(text, panel)
    font = label.font()
    font.setWeight(QFont.Weight.DemiBold)
    label.setFont(font)
    layout.addWidget(label, 0, Qt.AlignmentFlag.AlignCenter)
    keep(layout)
    return panel


def create_frame(resizable, parent):
    """外框内放置面板组，外框 1px 边框不被面板覆盖。"""
    frame = BorderedFrame(parent)
    frame.setFixedSize(448, 200)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(1, 1, 1, 1)
    layout.addWidget(resizable)
    keep(layout, resizable)
    return frame


class SeparatorPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "分隔线",
            "ShadSeparator / ShadResizable：静态分隔线，以及可拖动调整相邻面板大小的分隔线。",
            parent,
        )

        demo_card = self.add_section("静态分隔线", "水平与垂直两种分隔线")
        demo_widget = QWidget(self)
        demo_widget.setFixedWidth(360)
        demo_layout = QVBoxLayout(demo_widget)
        demo_layout.setContentsMargins(0, 0, 0, 0)
        demo_layout.setSpacing(4)
        title_label = Shad.ShadLabel("基础组件", demo_widget)
        description_label = Shad.ShadLabel("一个开源的 UI 组件库。", demo_widget)
        description_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        description_font = description_label.font()
        description_font.setWeight(QFont.Weight.Normal)
        description_label.setFont(description_font)
        demo_layout.addWidget(title_label)
        demo_layout.addWidget(description_label)
        demo_layout.addSpacing(12)
        demo_layout.addWidget(Shad.ShadSeparator(Qt.Orientation.Horizontal, demo_widget))
        demo_layout.addSpacing(12)

        link_layout = QHBoxLayout()
        link_layout.setContentsMargins(0, 0, 0, 0)
        link_layout.setSpacing(16)
        for index, text in enumerate(("博客", "文档", "源码")):
            if index > 0:
                vertical_separator = Shad.ShadSeparator(Qt.Orientation.Vertical, demo_widget)
                vertical_separator.setFixedHeight(20)
                link_layout.addWidget(vertical_separator)
            link_label = Shad.ShadLabel(text, demo_widget)
            link_font = link_label.font()
            link_font.setWeight(QFont.Weight.Normal)
            link_label.setFont(link_font)
            link_layout.addWidget(link_label)
        link_layout.addStretch(1)
        demo_layout.addLayout(link_layout)
        keep(demo_layout, link_layout)
        self.add_item(demo_card, demo_widget)

        resizable_card = self.add_section(
            "可拖动分隔线", "拖动分隔线调整面板大小，支持嵌套面板组"
        )
        right_group = Shad.ShadResizable(Qt.Orientation.Vertical)
        right_group.addWidget(create_panel("二", right_group))
        right_group.addWidget(create_panel("三", right_group))
        right_group.setSizes([60, 140])
        nested_group = Shad.ShadResizable(Qt.Orientation.Horizontal)
        nested_group.addWidget(create_panel("一", nested_group))
        nested_group.addWidget(right_group)
        nested_group.setSizes([223, 223])
        self.add_item(resizable_card, create_frame(nested_group, self))

        grip_card = self.add_section("带抓手", "setGripVisible(true)：在分隔线中间显示抓手")
        grip_group = Shad.ShadResizable(Qt.Orientation.Horizontal)
        grip_group.setGripVisible(True)
        grip_group.addWidget(create_panel("侧边栏", grip_group))
        grip_group.addWidget(create_panel("内容", grip_group))
        grip_group.setSizes([150, 286])
        self.add_item(grip_card, create_frame(grip_group, self))
