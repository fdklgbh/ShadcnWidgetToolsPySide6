"""二维码页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/QrCodePage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FIELD_WIDTH, FOCUS_RING_WIDTH, ExamplePage, hbox, keep, vbox

Shad = load()

GroupType = Shad.ShadToggleGroupType
ToggleType = Shad.ShadToggleType
Level = Shad.ShadQrCodeType.ErrorCorrection
Color = Shad.ShadThemeType.ThemeColor

# 输入框与二维码之间的间距
kRowGap = 24
# 尺寸示例
kSmallSize = 96
kLargeSize = 224
# 内容过长示例使用的重复次数，High 等级下超出版本 40 的容量
kLongTextRepeat = 200
# 页面中二维码的默认内容
kDefaultText = "ShadcnWidgetTools"


def muted_text(text, parent):
    label = Shad.ShadLabel(text, parent)
    label.setColorRole(Color.MutedForeground)
    return label


def describe(qr_code):
    """当前版本与格子数，例如 "版本 3 · 29 × 29 格"。"""
    if not qr_code.isValid():
        return "没有有效的二维码"
    return "版本 {} · {} × {} 格".format(
        qr_code.getVersion(), qr_code.getModuleCount(), qr_code.getModuleCount()
    )


class QrCodePage(ExamplePage):
    """ShadQrCode 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "二维码",
            "ShadQrCode：根据输入文本自动生成二维码，不依赖第三方库。",
            parent,
        )

        self._build_basic()
        self._build_level()
        self._build_style()
        self._build_error()

    def _input_row(self, input_field, qr_code):
        """输入框在左、二维码在右的一行，返回容器。"""
        row = QWidget(self)
        layout = hbox(spacing=kRowGap - FOCUS_RING_WIDTH, margins=(0, 0, 0, 0))
        input_field.setFixedWidth(FIELD_WIDTH)
        layout.addWidget(input_field, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(qr_code, 0, Qt.AlignmentFlag.AlignTop)
        layout.addStretch(1)
        row.setLayout(layout)
        return keep(row)

    # 输入文本实时生成
    def _build_basic(self):
        card = self.add_section("基础用法", "修改文本后立即重新编码，支持中文")
        basic_input = Shad.ShadInput(self)
        # 只刷新占位文字，输入内容由用户编辑，不重新设置
        basic_input.setPlaceholderText("输入要编码的文本")
        basic_input.setText(kDefaultText)
        basic_qr_code = Shad.ShadQrCode(basic_input.text(), self)
        basic_input.textChanged.connect(basic_qr_code.setText)
        self.add_item(card, self._input_row(basic_input, basic_qr_code))

    # 纠错等级：等级越高，同样的内容需要的版本越大
    def _build_level(self):
        card = self.add_section("纠错等级", "四档纠错等级，等级越高格子越多")
        column = QWidget(self)
        layout = vbox(spacing=16 - FOCUS_RING_WIDTH, margins=(0, 0, 0, 0))
        column.setLayout(layout)

        level_group = Shad.ShadToggleGroup(GroupType.Single, column)
        level_group.setVariant(ToggleType.Outline)
        for name in ("L · 7%", "M · 15%", "Q · 25%", "H · 30%"):
            level_group.addItem(name)

        # 输入框修改内容后二维码与版本信息同步更新，便于对比不同内容长度下各等级的版本
        level_input = Shad.ShadInput(column)
        level_input.setFixedWidth(FIELD_WIDTH)
        level_input.setPlaceholderText("输入要编码的文本")
        level_input.setText(kDefaultText)
        level_qr_code = Shad.ShadQrCode(level_input.text(), column)
        level_qr_code.setQrSize(kLargeSize)
        level_info = muted_text("", column)

        def update_level_info(*_args):
            level_info.setText(describe(level_qr_code))

        def on_text_changed(text):
            level_qr_code.setText(text)
            update_level_info()

        level_input.textChanged.connect(on_text_changed)
        level_group.setCurrentIndex(int(level_qr_code.getErrorCorrectionLevel()))

        def on_level_changed(index):
            # 单选模式再次点击已选项会取消选中，这里保持始终有一个等级被选中
            if index < 0:
                level_group.setCurrentIndex(int(level_qr_code.getErrorCorrectionLevel()))
                return
            level_qr_code.setErrorCorrectionLevel(Level(index))
            update_level_info()

        level_group.currentIndexChanged.connect(on_level_changed)
        update_level_info()

        for widget in (level_group, level_input, level_qr_code, level_info):
            layout.addWidget(widget, 0, Qt.AlignmentFlag.AlignLeft)
        self.add_item(card, column)

    # 尺寸、颜色与静区
    def _build_style(self):
        card = self.add_section("尺寸与颜色", "设置边长、配色与四周留白")
        small_qr_code = Shad.ShadQrCode(kDefaultText, self)
        small_qr_code.setQrSize(kSmallSize)
        color_qr_code = Shad.ShadQrCode(kDefaultText, self)
        color_qr_code.setForegroundColor(QColor(29, 78, 216))
        color_qr_code.setBackgroundColor(QColor(239, 246, 255))
        compact_qr_code = Shad.ShadQrCode(kDefaultText, self)
        compact_qr_code.setQuietZone(1)
        self.add_row(card, [small_qr_code, color_qr_code, compact_qr_code])

    # 内容过长：显示错误状态并发出 encodingFailed
    def _build_error(self):
        card = self.add_section("内容过长", "内容超出容量时显示错误状态")
        error_qr_code = Shad.ShadQrCode(self)
        error_qr_code.setErrorCorrectionLevel(Level.High)
        error_info = muted_text("", self)
        # 记录是否已失败与失败原因；原因由组件在编码时生成
        state = {"has_failed": False, "reason": ""}

        def update_error_info():
            if state["has_failed"]:
                error_info.setText("编码失败：{}".format(state["reason"]))
            else:
                error_info.setText("尚未编码")

        def on_encoding_failed(reason):
            state["has_failed"] = True
            state["reason"] = reason
            update_error_info()

        error_qr_code.encodingFailed.connect(on_encoding_failed)
        update_error_info()
        error_qr_code.setText((kDefaultText + " ") * kLongTextRepeat)
        self.add_row(card, [error_qr_code, error_info])

