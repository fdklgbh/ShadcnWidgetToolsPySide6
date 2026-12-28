"""颜色选择器页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ColorPickerPage.cpp。"""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, add_stay_on_top_button

Shad = load()

# 颜色块边长
CHIP_SIZE = 24


class ColorChip(QWidget):
    """显示颜色的小方块：rounded-md，1px border（对应 C++ 的 ColorChip）。"""

    def __init__(self, color, parent=None):
        super().__init__(parent)
        self._color = QColor(color)
        self.setFixedSize(CHIP_SIZE, CHIP_SIZE)
        # 对应 C++ 的 connect(shadTheme, &ShadTheme::themeChanged, this, ...update())；
        # self.update 是 QObject 方法，控件销毁后连接自动断开
        Shad.ShadTheme.getInstance().themeChanged.connect(self.update)

    def setColor(self, color):
        self._color = QColor(color)
        self.update()

    def getColor(self):
        return self._color

    def paintEvent(self, event):
        theme = Shad.ShadTheme.getInstance()
        radius = theme.getRadius(Shad.ShadThemeType.Medium)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(theme.getColor(Shad.ShadThemeType.Border))
        painter.setBrush(self._color)
        painter.drawRoundedRect(
            QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), radius, radius
        )


def _create_muted_text(text, parent):
    """对应 createMutedText：muted 色的说明文字。"""
    label = Shad.ShadLabel(parent)
    label.setText(text)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


def _describe_color(color):
    """例如 "#3B82F6 · rgb(59, 130, 246)"。"""
    return "%s · rgb(%d, %d, %d)" % (
        color.name(QColor.NameFormat.HexRgb).upper(),
        color.red(),
        color.green(),
        color.blue(),
    )


def _tailwind_colors():
    """Tailwind 色板的 500 色阶与几种中性色，两行各 12 个。"""
    values = [
        0xEF4444, 0xF97316, 0xF59E0B, 0xEAB308, 0x84CC16, 0x22C55E,
        0x10B981, 0x14B8A6, 0x06B6D4, 0x0EA5E9, 0x3B82F6, 0x6366F1,
        0x8B5CF6, 0xA855F7, 0xD946EF, 0xEC4899, 0xF43F5E, 0x64748B,
        0x6B7280, 0x71717A, 0x737373, 0x78716C, 0x0A0A0A, 0xFAFAFA,
    ]
    return [QColor((value >> 16) & 0xFF, (value >> 8) & 0xFF, value & 0xFF) for value in values]


class ColorPickerPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "颜色选择器",
            "ShadColorPicker / ShadColorDialog：取色面板与颜色对话框，支持屏幕取色。",
            parent,
        )

        # 屏幕取色：作用于本页的面板与对话框
        screen_picking_card = self.add_section("屏幕取色", "隐藏本程序窗口，取窗口背后的颜色")
        hide_windows_switch = Shad.ShadSwitch(self)
        hide_windows_switch.setText("取色时隐藏")
        self.add_item(screen_picking_card, hide_windows_switch)

        # 内嵌面板
        inline_card = self.add_section("内嵌面板", "直接放进页面使用，吸管可从屏幕取色")
        inline_picker = Shad.ShadColorPicker(self)
        inline_picker.setColor(QColor(0x3B, 0x82, 0xF6))
        inline_value = _create_muted_text("", self)
        # 记录最近一次屏幕取色是否取消
        picking_state = {"canceled": False}

        def update_inline_value():
            if picking_state["canceled"]:
                inline_value.setText("已取消屏幕取色")
            else:
                inline_value.setText(_describe_color(inline_picker.getColor()))

        def on_inline_color_changed():
            picking_state["canceled"] = False
            update_inline_value()

        def on_screen_picking_finished(picked):
            picking_state["canceled"] = not picked
            update_inline_value()

        inline_picker.colorChanged.connect(on_inline_color_changed)
        inline_picker.screenPickingFinished.connect(on_screen_picking_finished)
        update_inline_value()
        self.add_item(inline_card, inline_picker)
        self.add_item(inline_card, inline_value)

        # 对话框
        dialog_card = self.add_section("对话框", "在对话框中选色，可恢复原始颜色")
        dialog_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        dialog_button.setText("选择主题色")
        theme_color = QColor(0xF9, 0x73, 0x16)
        dialog_chip = ColorChip(theme_color, self)
        dialog_value = _create_muted_text(_describe_color(theme_color), self)

        def open_color_dialog():
            color_dialog = Shad.ShadColorDialog(dialog_chip.getColor(), self)
            color_dialog.setTitle("选择主题色")
            color_dialog.colorPicker().setOwnWindowsVisibleWhilePicking(
                not hide_windows_switch.isChecked()
            )
            add_stay_on_top_button(color_dialog)

            def on_color_selected(color):
                dialog_chip.setColor(color)
                dialog_value.setText(_describe_color(color))

            color_dialog.colorSelected.connect(on_color_selected)
            color_dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            color_dialog.open()

        dialog_button.clicked.connect(open_color_dialog)
        self.add_row(dialog_card, [dialog_button, dialog_chip, dialog_value])

        # 静态函数
        static_card = self.add_section(
            "静态函数", "ShadColorDialog::getColor：阻塞打开并返回所选颜色"
        )
        static_button = Shad.ShadButton("getColor", Shad.ShadButtonType.Variant.Outline, self)
        static_chip = ColorChip(QColor(0x22, 0xC5, 0x5E), self)
        static_value = _create_muted_text("尚未选择", self)

        def pick_with_static():
            color = Shad.ShadColorDialog.getColor(
                QColor(0x22, 0xC5, 0x5E), self, "选择标签颜色"
            )
            if not color.isValid():
                static_value.setText("已取消")
            else:
                static_chip.setColor(color)
                static_value.setText(_describe_color(color))

        static_button.clicked.connect(pick_with_static)
        self.add_row(static_card, [static_button, static_chip, static_value])

        # 自定义预设
        preset_card = self.add_section(
            "自定义预设", "替换基本颜色，切换 HSV 模式，预填自定义颜色"
        )
        preset_picker = Shad.ShadColorPicker(self)
        preset_picker.setPresetColors(_tailwind_colors())
        preset_picker.setMode(Shad.ShadColorPickerType.Mode.Hsv)
        preset_picker.setCustomColors(
            [QColor(0x0A, 0x0A, 0x0A), QColor(0x73, 0x73, 0x73), QColor(0xE5, 0xE5, 0xE5)]
        )
        preset_picker.setColor(QColor(0x8B, 0x5C, 0xF6))
        self.add_item(preset_card, preset_picker)

        # RTL
        rtl_card = self.add_section("RTL", "从右到左布局下面板与色块网格镜像")
        rtl_picker = Shad.ShadColorPicker(self)
        rtl_picker.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        rtl_picker.setColor(QColor(0x14, 0xB8, 0xA6))
        self.add_item(rtl_card, rtl_picker)

        def on_hide_windows_toggled(is_hidden):
            for picker in (inline_picker, preset_picker, rtl_picker):
                picker.setOwnWindowsVisibleWhilePicking(not is_hidden)

        hide_windows_switch.toggled.connect(on_hide_windows_toggled)
