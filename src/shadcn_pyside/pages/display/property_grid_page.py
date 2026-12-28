"""属性面板页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/PropertyGridPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QDoubleSpinBox

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import WIDE_FIELD_WIDTH, ExamplePage, keep

Shad = load()

Color = Shad.ShadThemeType.ThemeColor

kGridHeight = 420
kReadOnlyGridHeight = 180


def alignment_options():
    return ["左对齐", "居中", "右对齐"]


def value_text(value):
    """对应 C++ 的 valueText：颜色显示为 #RRGGBB，其余按 QVariant::toString 的规则。"""
    type_id = getattr(value, "typeId", None)
    if isinstance(value, QColor):
        return value.name(QColor.NameFormat.HexRgb).upper()
    if isinstance(value, bool):
        return "true" if value else "false"
    if callable(type_id):
        # 未自动解包的 QVariant
        return value.toString() if hasattr(value, "toString") else str(value)
    return str(value)


def change_text(change):
    if not change:
        return "最近修改: 无"
    return "最近修改: {}".format(change)


class PropertyGridPage(ExamplePage):
    """ShadPropertyGrid 示例页。"""

    def __init__(self, parent=None):
        super().__init__("属性面板", "ShadPropertyGrid：分组编辑键值属性。", parent)

        self._build_basic()
        self._build_read_only()

    # ---- 基础用法 ----
    def _build_basic(self):
        card = self.add_section("基础用法", "拖动分界线调整列宽")
        grid = Shad.ShadPropertyGrid(self)
        grid.setFixedSize(WIDE_FIELD_WIDTH, kGridHeight)
        keep(grid)

        appearance = "appearance"
        behavior = "behavior"
        grid.addProperty("title", "", "Shadcn", appearance)
        grid.addProperty("width", "", 320, appearance)
        grid.setPropertyRange("width", 0, 2000)
        grid.addProperty("opacity", "", 0.8, appearance)
        grid.setPropertyRange("opacity", 0.0, 1.0)
        opacity_editor = grid.getEditor("opacity")
        if isinstance(opacity_editor, QDoubleSpinBox):
            opacity_editor.setSingleStep(0.1)
        grid.addProperty("visible", "", True, appearance)
        grid.addProperty("background", "", QColor("#18181B"), appearance)
        grid.addEnumProperty("alignment", "", alignment_options(), 0, appearance)
        grid.addProperty("enabled", "", True, behavior)
        grid.addProperty("version", "", "1.0.0", behavior)
        grid.setPropertyReadOnly("version", True)
        volume_slider = Shad.ShadSlider(Qt.Orientation.Horizontal)
        volume_slider.setRange(0, 100)
        volume_slider.setValue(50)
        grid.addWidgetProperty("volume", "", volume_slider, behavior)
        keep(volume_slider)

        # C++ 里这些文字由 ExampleI18n 绑定刷新，Python 版直接写死
        grid.setGroupTitle(appearance, "外观")
        grid.setGroupTitle(behavior, "行为")
        grid.setPropertyLabel("title", "标题")
        grid.setPropertyDescription("title", "显示在顶部的文字。")
        grid.setPropertyLabel("width", "宽度")
        grid.setPropertyDescription("width", "单位为像素，范围 0 到 2000。")
        grid.setPropertyLabel("opacity", "透明度")
        grid.setPropertyDescription("opacity", "0 为全透明，1 为不透明。")
        grid.setPropertyLabel("visible", "可见")
        grid.setPropertyLabel("background", "背景色")
        grid.setPropertyDescription("background", "点击打开取色对话框。")
        grid.setPropertyLabel("alignment", "对齐方式")
        grid.setEnumOptions("alignment", alignment_options())
        grid.setPropertyLabel("enabled", "启用")
        grid.setPropertyLabel("version", "版本")
        grid.setPropertyDescription("version", "只读属性。")
        grid.setPropertyLabel("volume", "音量")
        grid.setPropertyDescription("volume", "自定义编辑器。")

        change_label = Shad.ShadLabel(self)
        change_label.setColorRole(Color.MutedForeground)
        keep(change_label)
        state = {"last": ""}
        change_label.setText(change_text(state["last"]))

        def on_value_changed(key, value):
            state["last"] = "{} = {}".format(key, value_text(value))
            change_label.setText(change_text(state["last"]))

        def on_volume_changed(value):
            state["last"] = "volume = {}".format(value)
            change_label.setText(change_text(state["last"]))

        grid.valueChanged.connect(on_value_changed)
        volume_slider.valueChanged.connect(on_volume_changed)

        self.add_item(card, grid)
        self.add_item(card, change_label)

    # ---- 只读 ----
    def _build_read_only(self):
        card = self.add_section("只读", "不分组，隐藏说明区")
        grid = Shad.ShadPropertyGrid(self)
        grid.setFixedSize(WIDE_FIELD_WIDTH, kReadOnlyGridHeight)
        grid.setDescriptionVisible(False)
        keep(grid)

        grid.addProperty("name", "", "report.pdf")
        grid.addProperty("size", "", 2048)
        grid.addProperty("shared", "", False)
        grid.addProperty("color", "", QColor("#3B82F6"))
        for key in grid.getKeys():
            grid.setPropertyReadOnly(key, True)
        grid.setPropertyLabel("name", "文件名")
        grid.setPropertyLabel("size", "大小 (KB)")
        grid.setPropertyLabel("shared", "已共享")
        grid.setPropertyLabel("color", "标签颜色")

        read_only_switch = Shad.ShadSwitch(self)
        read_only_switch.setChecked(True)
        read_only_switch.setText("只读")
        keep(read_only_switch)

        def set_read_only(checked):
            for key in grid.getKeys():
                grid.setPropertyReadOnly(key, checked)

        read_only_switch.toggled.connect(set_read_only)

        self.add_item(card, read_only_switch)
        self.add_item(card, grid)

