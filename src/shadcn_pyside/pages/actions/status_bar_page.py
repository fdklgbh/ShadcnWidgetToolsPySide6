"""状态栏页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/StatusBarPage.cpp。"""

from PySide6.QtCore import QRectF
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QPainter, QPen
from PySide6.QtWidgets import QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

Icon = Shad.ShadIconType.IconName
Variant = Shad.ShadButtonType.Variant
BadgeVariant = Shad.ShadBadgeType.Variant

FRAME_HEIGHT = 120
PROGRESS_WIDTH = 96
SPINNER_SIZE = 12
MESSAGE_TIMEOUT = 3000


class StatusBarFrame(QWidget):
    """带圆角边框的状态栏容器（对应 C++ StatusBarFrame）。"""

    def __init__(self, status_bar, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)
        layout.addStretch(1)
        layout.addWidget(status_bar)
        self.setMinimumHeight(FRAME_HEIGHT)
        keep(layout)
        Shad.ShadTheme.getInstance().themeChanged.connect(self.update)

    def paintEvent(self, event):
        theme = Shad.ShadTheme.getInstance()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(theme.getColor(Shad.ShadThemeType.Border), 1.0))
        painter.setBrush(QBrush(Qt.BrushStyle.NoBrush))
        radius = theme.getRadius(Shad.ShadThemeType.Large)
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
        painter.end()


def _create_badge(variant, parent):
    badge = Shad.ShadBadge(parent)
    badge.setVariant(variant)
    return badge


def _create_button(parent):
    button = Shad.ShadButton("", Variant.Outline, parent)
    button.setButtonSize(Shad.ShadButtonType.Size.Small)
    return button


class StatusBarPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("状态栏", "ShadStatusBar：窗口底部的状态信息。", parent)

        basic_card = self.add_section("基础用法", "开始侧显示状态，结束侧显示常驻信息")
        basic_bar = Shad.ShadStatusBar(self)
        ready_label = basic_bar.addText("就绪")
        position_label = basic_bar.addText("第 12 行，第 4 列")
        network_badge = _create_badge(BadgeVariant.Secondary, basic_bar)
        network_badge.setShadIcon(Icon.Wifi)
        network_badge.setText("已连接")
        basic_bar.addPermanentWidget(network_badge)
        encoding_badge = _create_badge(BadgeVariant.Outline, basic_bar)
        encoding_badge.setText("UTF-8")
        basic_bar.addPermanentWidget(encoding_badge)
        keep(ready_label, position_label, network_badge, encoding_badge)
        self.add_stretch_item(basic_card, StatusBarFrame(basic_bar, self))
        separator_switch = Shad.ShadSwitch(self)
        separator_switch.setChecked(True)
        separator_switch.setText("显示分隔线")
        separator_switch.toggled.connect(basic_bar.setSeparatorVisible)
        self.add_row(basic_card, [separator_switch])

        message_card = self.add_section("临时消息", "消息显示期间隐藏开始侧内容")
        message_bar = Shad.ShadStatusBar(self)
        file_count_label = message_bar.addText("共 3 个文件")
        line_ending_badge = _create_badge(BadgeVariant.Outline, message_bar)
        line_ending_badge.setText("LF")
        message_bar.addPermanentWidget(line_ending_badge)
        keep(file_count_label, line_ending_badge)
        self.add_stretch_item(message_card, StatusBarFrame(message_bar, self))
        timed_button = _create_button(self)
        timed_button.setText("显示 3 秒")
        sticky_button = _create_button(self)
        sticky_button.setText("一直显示")
        clear_button = _create_button(self)
        clear_button.setText("清除")
        timed_button.clicked.connect(lambda: message_bar.showMessage("已保存", MESSAGE_TIMEOUT))
        sticky_button.clicked.connect(lambda: message_bar.showMessage("正在同步…"))
        clear_button.clicked.connect(message_bar.clearMessage)
        self.add_row(message_card, [timed_button, sticky_button, clear_button])

        progress_card = self.add_section("进度", "结束侧放置进度与加载状态")
        progress_bar = Shad.ShadStatusBar(self)
        index_label = progress_bar.addText("正在索引…")
        spinner = Shad.ShadSpinner(progress_bar)
        spinner.setSpinnerSize(SPINNER_SIZE)
        spinner.setColorRole(Shad.ShadThemeType.MutedForeground)
        progress_bar.addPermanentWidget(spinner)
        progress = Shad.ShadProgress(progress_bar)
        progress.setFixedWidth(PROGRESS_WIDTH)
        progress.setValue(60)
        progress_bar.addPermanentWidget(progress)
        keep(index_label, spinner, progress)
        self.add_stretch_item(progress_card, StatusBarFrame(progress_bar, self))
