"""签名板页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/SignaturePadPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import QLabel

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FIELD_WIDTH, ExamplePage

Shad = load()


class SignaturePadPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "签名板",
            "ShadSignaturePad：手写签名板，线宽随速度变化，支持数位板压感、撤销、清空与导出图片。",
            parent,
        )

        # 基础用法
        basic_card = self.add_section(
            "基础用法", "用鼠标或数位板签名，聚焦后 Ctrl+Z 撤销，Delete 清空"
        )
        pad = Shad.ShadSignaturePad(self)
        pad.setFixedHeight(220)
        self.add_stretch_item(basic_card, pad)

        undo_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        undo_button.setText("撤销")
        clear_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        clear_button.setText("清空")
        export_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Default, self)
        export_button.setText("导出")
        export_button.setEnabled(False)
        self.add_row(basic_card, [undo_button, clear_button, export_button])

        self._preview_label = preview_label = QLabel(self)
        preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_label.hide()
        self._theme = Shad.ShadTheme.getInstance()

        self._update_preview_style()
        # 连接到本页的绑定方法（QObject 接收者）：页面随语言切换销毁后连接自动断开，
        # 不能把闭包挂到全局主题单例上，否则过期回调会访问已删除的 QLabel。
        self._theme.themeChanged.connect(self._update_preview_style)
        self.add_item(basic_card, preview_label)

        undo_button.clicked.connect(pad.undo)
        clear_button.clicked.connect(pad.clear)

        def update_export_enabled():
            export_button.setEnabled(not pad.isEmpty())

        pad.changed.connect(update_export_enabled)

        def export_image():
            image = pad.toImage()
            if image.isNull():
                preview_label.hide()
                return
            preview_label.setPixmap(QPixmap.fromImage(image))
            preview_label.show()

        export_button.clicked.connect(export_image)

        # 笔迹样式
        style_card = self.add_section("笔迹样式", "切换笔迹颜色，拖动滑块调整最大线宽")
        style_pad = Shad.ShadSignaturePad(self)
        style_pad.setFixedHeight(160)
        self.add_stretch_item(style_card, style_pad)

        color_group = Shad.ShadToggleGroup(
            Shad.ShadToggleGroupType.SelectionMode.Single, self
        )
        default_item = color_group.addItem("")
        blue_item = color_group.addItem("")
        red_item = color_group.addItem("")
        default_item.setText("默认")
        blue_item.setText("蓝色")
        red_item.setText("红色")
        color_group.setVariant(Shad.ShadToggleType.Variant.Outline)
        color_group.setCurrentIndex(0)

        def on_color_changed(index):
            if index == 1:
                style_pad.setPenColor(QColor("#2563eb"))
            elif index == 2:
                style_pad.setPenColor(QColor("#dc2626"))
            else:
                style_pad.setPenColor(QColor())

        color_group.currentIndexChanged.connect(on_color_changed)
        self.add_item(style_card, color_group)

        width_slider = Shad.ShadSlider(Qt.Orientation.Horizontal, self)
        width_slider.setRange(2, 8)
        width_slider.setValue(4)
        width_slider.setFixedWidth(FIELD_WIDTH)
        style_pad.setMaxPenWidth(width_slider.value())
        width_label = Shad.ShadLabel(self)
        width_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_width_label():
            width_label.setText("最大线宽: %d" % width_slider.value())

        width_slider.valueChanged.connect(update_width_label)
        width_slider.valueChanged.connect(style_pad.setMaxPenWidth)
        update_width_label()
        self.add_item(style_card, width_slider)
        self.add_item(style_card, width_label)

        # 只读与禁用
        state_card = self.add_section("只读与禁用", "只读和禁用的签名板都不响应输入")
        read_only_pad = Shad.ShadSignaturePad(self)
        read_only_pad.setFixedHeight(120)
        read_only_pad.setReadOnly(True)
        read_only_pad.setPlaceholderText("只读")
        disabled_pad = Shad.ShadSignaturePad(self)
        disabled_pad.setFixedHeight(120)
        disabled_pad.setEnabled(False)
        self.add_stretch_item(state_card, read_only_pad)
        self.add_stretch_item(state_card, disabled_pad)

    def _update_preview_style(self):
        """对应 C++ 的 updatePreviewStyle：边框色取自当前主题。"""
        self._preview_label.setStyleSheet(
            "QLabel { border: 1px solid %s; border-radius: 6px; padding: 8px; }"
            % self._theme.getColor(Shad.ShadThemeType.Border).name()
        )
