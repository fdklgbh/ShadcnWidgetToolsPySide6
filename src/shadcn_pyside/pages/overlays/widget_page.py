"""独立窗口页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/WidgetPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QDialog

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import (
    FOCUS_RING_WIDTH,
    ExamplePage,
    add_stay_on_top_button,
    hbox,
    vbox,
)

Shad = load()

# 窗口内容的内边距与间距
BODY_PADDING = 24
BODY_GAP = 16
# 固定尺寸示例的窗口尺寸
FIXED_WIDTH = 360
FIXED_HEIGHT = 220
# 标题栏示例的窗口尺寸
COMPACT_WIDTH = 420
COMPACT_HEIGHT = 260
# 关闭确认框的宽度
CONFIRM_DIALOG_WIDTH = 320


def _create_body(window, window_title, heading, description):
    """窗口内容：标题、说明与纵向布局；返回已设置到窗口上的布局。"""
    layout = vbox([], spacing=BODY_GAP, margins=(BODY_PADDING,) * 4)
    heading_label = Shad.ShadLabel(window)
    heading_font = heading_label.font()
    heading_font.setPixelSize(16)
    heading_font.setWeight(QFont.Weight.DemiBold)
    heading_label.setFont(heading_font)
    heading_label.setText(heading)
    description_label = Shad.ShadLabel(window)
    description_label.setColorRole(Shad.ShadThemeType.MutedForeground)
    description_label.setWordWrap(True)
    description_label.setText(description)
    layout.addWidget(heading_label)
    layout.addWidget(description_label)
    window.setWindowTitle(window_title)
    window.setLayout(layout)
    return layout


def _create_window():
    """不设父组件的示例窗口，与主窗口平级。"""
    window = Shad.ShadWidget()
    # 示例程序中的窗口都显示置顶按钮（在 setButtonFlags 之后调用，见调用点）
    # 关闭主窗口时不被这些窗口阻止退出
    window.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
    return window


def _create_basic_window():
    """基础用法：直接 setLayout。"""
    variant = Shad.ShadButtonType.Variant
    window = _create_window()
    layout = _create_body(
        window,
        "通知设置",
        "通知",
        "选择你希望收到的通知类型，修改会立即生效。",
    )
    # 开关之间扣除上下的焦点环边距
    email_switch = Shad.ShadSwitch(window)
    email_switch.setText("邮件通知")
    email_switch.setChecked(True)
    push_switch = Shad.ShadSwitch(window)
    push_switch.setText("推送通知")
    weekly_switch = Shad.ShadSwitch(window)
    weekly_switch.setText("每周摘要")
    weekly_switch.setChecked(True)
    switch_layout = vbox(
        [email_switch, push_switch, weekly_switch],
        spacing=12 - 2 * FOCUS_RING_WIDTH,
        margins=(0, 0, 0, 0),
    )
    layout.addLayout(switch_layout)
    layout.addStretch(1)
    center_button = Shad.ShadButton("", variant.Outline, window)
    center_button.setText("移到中央")
    done_button = Shad.ShadButton(window)
    done_button.setText("完成")
    footer = hbox([], spacing=8 - 2 * FOCUS_RING_WIDTH, margins=(0, 0, 0, 0))
    footer.addWidget(center_button)
    footer.addStretch(1)
    footer.addWidget(done_button)
    layout.addLayout(footer)
    center_button.clicked.connect(lambda _checked=False: window.moveToCenter())
    done_button.clicked.connect(lambda _checked=False: window.close())
    return window


def _create_title_bar_window():
    """标题栏按钮与自定义组件。"""
    variant = Shad.ShadButtonType.Variant
    window = _create_window()
    window.resize(COMPACT_WIDTH, COMPACT_HEIGHT)
    window.setButtonFlags(
        Shad.ShadWindowType.ButtonFlag.MinimizeButton
        | Shad.ShadWindowType.ButtonFlag.CloseButton
    )
    add_stay_on_top_button(window)
    badge = Shad.ShadBadge("Pro", Shad.ShadBadgeType.Secondary, window)
    window.setTitleBarWidget(Shad.ShadWindowType.TitleBarArea.LeftArea, badge)
    settings_button = Shad.ShadButton(window)
    settings_button.setVariant(variant.Ghost)
    settings_button.setButtonSize(Shad.ShadButtonType.Size.IconSmall)
    settings_button.setShadIcon(Shad.ShadIconType.Settings)
    settings_button.setToolTip("设置")
    window.setTitleBarWidget(
        Shad.ShadWindowType.TitleBarArea.RightArea, settings_button
    )
    layout = _create_body(
        window,
        "云同步",
        "云同步",
        "这个窗口没有最大化按钮，双击标题栏不会最大化；"
        "标题后的徽章与右侧的设置按钮通过 setTitleBarWidget 放入。",
    )
    layout.addStretch(1)
    return window


def _create_fixed_window():
    """固定尺寸。"""
    window = _create_window()
    window.setButtonFlags(Shad.ShadWindowType.ButtonFlag.CloseButton)
    add_stay_on_top_button(window)
    window.setFixedSize(FIXED_WIDTH, FIXED_HEIGHT)
    layout = _create_body(
        window, "固定尺寸", "固定尺寸", "这个窗口的尺寸固定为 360 × 220。"
    )
    layout.addStretch(1)
    return window


def _create_stay_on_top_window():
    """置顶：开关与标题栏图钉按钮同步。"""
    window = _create_window()
    window.resize(COMPACT_WIDTH, COMPACT_HEIGHT)
    layout = _create_body(
        window,
        "便签",
        "便签",
        "打开下方开关或点击标题栏的图钉按钮后，这个窗口会保持在其他窗口之上。",
    )
    stay_on_top_switch = Shad.ShadSwitch(window)
    stay_on_top_switch.setText("保持在最上层")
    layout.addWidget(
        stay_on_top_switch, 0, Qt.AlignmentFlag.AlignLeft
    )
    layout.addStretch(1)
    stay_on_top_switch.toggled.connect(window.setStayOnTop)
    # 标题栏置顶按钮反向同步开关
    window.stayOnTopChanged.connect(stay_on_top_switch.setChecked)
    return window


def _create_discard_dialog(parent):
    """放弃修改的确认框，exec 返回后由调用方删除。"""
    variant = Shad.ShadButtonType.Variant
    dialog = Shad.ShadDialog(parent)
    add_stay_on_top_button(dialog)
    keep_button = Shad.ShadButton("", variant.Outline, dialog)
    keep_button.setText("继续编辑")
    discard_button = Shad.ShadButton("", variant.Destructive, dialog)
    discard_button.setText("放弃并关闭")
    dialog.footerLayout().addWidget(keep_button)
    dialog.footerLayout().addWidget(discard_button)
    keep_button.clicked.connect(lambda _checked=False: dialog.reject())
    discard_button.clicked.connect(lambda _checked=False: dialog.accept())
    dialog.setTitle("放弃修改？")
    dialog.setDescription("草稿还没有保存，关闭后修改会丢失。")
    # 较窄宽度，对应 AlertDialog 的 size="sm"
    dialog.resize(CONFIRM_DIALOG_WIDTH, dialog.height())
    return dialog


def _create_editor_window():
    """拦截关闭按钮：确认后再关闭。"""
    window = _create_window()
    window.resize(COMPACT_WIDTH, COMPACT_HEIGHT)
    window.setDefaultCloseEnabled(False)
    layout = _create_body(
        window,
        "未保存的草稿",
        "草稿",
        "点击标题栏的关闭按钮或按 Alt+F4 时会先询问是否放弃修改。",
    )
    layout.addStretch(1)

    def on_close_requested():
        dialog = _create_discard_dialog(window)
        is_accepted = dialog.exec() == QDialog.DialogCode.Accepted
        dialog.deleteLater()
        if is_accepted:
            window.close()

    window.closeRequested.connect(on_close_requested)
    return window


class WidgetPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "独立窗口",
            "ShadWidget：外观与 ShadWindow 相同的独立窗口，标题栏不占用布局，可以直接 setLayout。",
            parent,
        )
        variant = Shad.ShadButtonType.Variant
        # 页面上的示例窗口与页面同寿命
        self._windows = {}

        def present_transient_window(key, create):
            """对应 ExampleLayout::presentTransientWindow：已开着则提到最前，否则新建并居中。"""
            window = self._windows.get(key)
            if window is None:
                window = create()
                window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
                window.moveToCenter()
                self._windows[key] = window
            window.setVisible(True)
            window.raise_()
            window.activateWindow()

        basic_card = self.add_section(
            "基础用法", "直接 setLayout，内容从标题栏下方开始"
        )
        basic_button = Shad.ShadButton("", variant.Outline, self)
        basic_button.setText("打开窗口")
        basic_button.clicked.connect(
            lambda _checked=False: present_transient_window(
                "basic", _create_basic_window
            )
        )
        self.add_item(basic_card, basic_button)

        title_bar_card = self.add_section(
            "标题栏按钮与自定义组件", "精简窗口按钮，并在标题栏放入自定义组件"
        )
        title_bar_button = Shad.ShadButton("", variant.Outline, self)
        title_bar_button.setText("打开窗口")
        title_bar_button.clicked.connect(
            lambda _checked=False: present_transient_window(
                "titleBar", _create_title_bar_window
            )
        )
        self.add_item(title_bar_card, title_bar_button)

        # 按钮位置示例只在 macOS 上提供（C++ 用 #ifdef Q_OS_MACOS 包裹）

        fixed_card = self.add_section(
            "固定尺寸", "固定尺寸后不能拖动缩放，也不能双击最大化"
        )
        fixed_button = Shad.ShadButton("", variant.Outline, self)
        fixed_button.setText("打开窗口")
        fixed_button.clicked.connect(
            lambda _checked=False: present_transient_window(
                "fixed", _create_fixed_window
            )
        )
        self.add_item(fixed_card, fixed_button)

        stay_on_top_card = self.add_section(
            "置顶", "保持在其他窗口之上，标题栏可显示置顶按钮"
        )
        stay_on_top_button = Shad.ShadButton("", variant.Outline, self)
        stay_on_top_button.setText("打开窗口")
        stay_on_top_button.clicked.connect(
            lambda _checked=False: present_transient_window(
                "stayOnTop", _create_stay_on_top_window
            )
        )
        self.add_item(stay_on_top_card, stay_on_top_button)

        close_card = self.add_section(
            "拦截关闭按钮", "关闭请求只发出 closeRequested，确认后再关闭"
        )
        close_button = Shad.ShadButton("", variant.Outline, self)
        close_button.setText("打开窗口")
        close_button.clicked.connect(
            lambda _checked=False: present_transient_window(
                "editor", _create_editor_window
            )
        )
        self.add_item(close_card, close_button)
