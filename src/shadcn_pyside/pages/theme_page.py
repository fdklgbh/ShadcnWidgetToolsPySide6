"""主题页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ThemePage.cpp。"""

from PySide6.QtWidgets import QGridLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.color_swatch import ColorSwatch
from shadcn_pyside.pages.example import ExamplePage

Shad = load()
T = Shad.ShadThemeType

# 名称顺序与 ShadThemeType.BaseColor 一致
BASE_COLOR_NAMES = ("neutral", "zinc", "slate", "stone", "gray")
# 当前 token 网格每行色块数
TOKEN_COLUMNS = 5
# 基色对比卡里展示的 token
COMPARE_TOKENS = (
    T.ThemeColor.Background,
    T.ThemeColor.Foreground,
    T.ThemeColor.Primary,
    T.ThemeColor.Secondary,
    T.ThemeColor.MutedForeground,
    T.ThemeColor.Accent,
    T.ThemeColor.Border,
    T.ThemeColor.Ring,
)


class ThemePage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "主题",
            "ShadTheme：管理颜色 token、基色、明暗模式与圆角，通常在启动时选定基色。",
            parent,
        )
        theme = Shad.ShadTheme.getInstance()

        # ---- 基色 ----
        base_color_card = self.add_section("基色", "切换基色后所有组件立即重绘")
        base_color_group = Shad.ShadToggleGroup(Shad.ShadToggleGroupType.SelectionMode.Single, self)
        base_color_group.setVariant(Shad.ShadToggleType.Variant.Outline)
        for name in BASE_COLOR_NAMES:
            base_color_group.addItem(name)
        base_color_group.setCurrentIndex(int(theme.getBaseColor()))

        def on_index_changed(index):
            # 不允许取消选中：再次点击当前基色时恢复选中
            if index < 0:
                base_color_group.setCurrentIndex(int(theme.getBaseColor()))
                return
            theme.setBaseColor(T.BaseColor(index))

        base_color_group.currentIndexChanged.connect(on_index_changed)

        # 主题单例的信号不要连匿名 lambda：PySide6 在解释器收尾阶段销毁这类
        # 「只被连接持有的临时可调用对象」时会访问违例（退出时 0xC0000005）。
        # 用绑定方法并保住 Python 引用即可，见 PORTING.md。
        self._base_color_group = base_color_group

        def on_base_color_changed(base_color, group=base_color_group):
            group.setCurrentIndex(int(base_color))

        self._on_base_color_changed = on_base_color_changed
        theme.baseColorChanged.connect(on_base_color_changed)
        self.add_item(base_color_card, base_color_group)

        # ---- 颜色 token ----
        token_card = self.add_section("颜色 token", "当前基色与明暗模式下的全部颜色")
        token_grid = QWidget(self)
        token_layout = QGridLayout(token_grid)
        token_layout.setContentsMargins(0, 0, 0, 0)
        token_layout.setHorizontalSpacing(16)
        token_layout.setVerticalSpacing(12)
        for index in range(int(T.ThemeColor.ColorCount)):
            swatch = ColorSwatch(T.ThemeColor(index), False, token_grid)
            token_layout.addWidget(swatch, index // TOKEN_COLUMNS, index % TOKEN_COLUMNS)
        self.add_item(token_card, token_grid)

        # ---- 基色对比 ----
        compare_card = self.add_section("基色对比", "对比五种基色的主要 token，悬停查看色值")
        compare_grid = QWidget(self)
        compare_layout = QGridLayout(compare_grid)
        compare_layout.setContentsMargins(0, 0, 0, 0)
        compare_layout.setHorizontalSpacing(8)
        compare_layout.setVerticalSpacing(8)
        for row, name in enumerate(BASE_COLOR_NAMES):
            name_label = Shad.ShadLabel(name, compare_grid)
            name_label.setFixedWidth(64)
            compare_layout.addWidget(name_label, row, 0)
            for column, token in enumerate(COMPARE_TOKENS):
                swatch = ColorSwatch(token, True, compare_grid)
                swatch.set_preset_base_color(T.BaseColor(row))
                compare_layout.addWidget(swatch, row, column + 1)
        self.add_item(compare_card, compare_grid)
