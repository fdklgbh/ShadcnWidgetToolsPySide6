"""标记页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/MarkerPage.cpp。"""

from PySide6.QtCore import QUrl

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

Icon = Shad.ShadIconType.IconName
Color = Shad.ShadThemeType.ThemeColor
MarkerVariant = Shad.ShadMarkerType.Variant

kStatusIconSize = 16


def create_marker(parent, icon, text, variant=MarkerVariant.Default):
    marker = Shad.ShadMarker(parent)
    marker.setIcon(icon)
    marker.setVariant(variant)
    marker.setText(text)
    keep(marker)
    return marker


def create_status_marker(parent, text):
    marker = create_marker(parent, Icon.None_, text)
    spinner = Shad.ShadSpinner()
    spinner.setSpinnerSize(kStatusIconSize)
    spinner.setColorRole(Color.MutedForeground)
    marker.setIconWidget(spinner)
    keep(spinner)
    return marker


class MarkerPage(ExamplePage):
    """ShadMarker 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "标记",
            "ShadMarker：对话中的行内标记，用于状态、提示、带边框的行和带文字的分隔线。",
            parent,
        )

        self._build_variant()
        self._build_status()
        self._build_shimmer()
        self._build_separator()
        self._build_border()
        self._build_icon()
        self._build_action()

    # ---- 变体 ----
    def _build_variant(self):
        card = self.add_section(
            "变体",
            "Default 为行内提示，Separator 为居中文字加两侧分隔线，Border 在行下方加边框",
        )
        self.add_stretch_item(card, create_marker(self, Icon.None_, "对话已开始"))
        self.add_stretch_item(
            card, create_marker(self, Icon.None_, "今天", MarkerVariant.Separator)
        )
        self.add_stretch_item(
            card,
            create_marker(self, Icon.None_, "已切换到 release-candidate 分支", MarkerVariant.Border),
        )

    # ---- 状态 ----
    def _build_status(self):
        card = self.add_section(
            "状态",
            "图标位置放入 ShadSpinner；文字变化时会通知辅助功能",
        )
        self.add_stretch_item(card, create_status_marker(self, "正在压缩对话"))
        self.add_stretch_item(card, create_status_marker(self, "正在运行测试"))

    # ---- 扫光 ----
    def _build_shimmer(self):
        card = self.add_section(
            "扫光",
            "setShimmer(true)：文字带扫光动画，表示正在进行",
        )
        thinking_marker = create_marker(self, Icon.Sparkles, "思考中...")
        thinking_marker.setShimmer(True)
        reading_marker = create_marker(self, Icon.FileSearch, "正在读取 4 个文件")
        reading_marker.setShimmer(True)
        self.add_stretch_item(card, thinking_marker)
        self.add_stretch_item(card, reading_marker)

    # ---- 分隔线 ----
    def _build_separator(self):
        card = self.add_section(
            "分隔线",
            "Separator 变体：文字居中，两侧为分隔线",
        )
        self.add_stretch_item(
            card, create_marker(self, Icon.None_, "今天", MarkerVariant.Separator)
        )
        self.add_stretch_item(
            card, create_marker(self, Icon.None_, "用时 42 秒", MarkerVariant.Separator)
        )
        self.add_stretch_item(
            card, create_marker(self, Icon.None_, "对话已压缩", MarkerVariant.Separator)
        )

    # ---- 带边框 ----
    def _build_border(self):
        card = self.add_section("带边框", "Border 变体：在行下方加一条边框")
        self.add_stretch_item(
            card,
            create_marker(self, Icon.None_, "已切换到 release-candidate 分支", MarkerVariant.Border),
        )
        self.add_stretch_item(
            card,
            create_marker(self, Icon.None_, "已查看 8 个相关文件", MarkerVariant.Border),
        )
        self.add_stretch_item(
            card,
            create_marker(self, Icon.None_, "已打开实现说明", MarkerVariant.Border),
        )

    # ---- 带图标 ----
    def _build_icon(self):
        card = self.add_section("带图标", "图标位于文字起始侧，文字较长时自动换行")
        self.add_stretch_item(card, create_marker(self, Icon.GitBranch, "已切换到新分支"))
        self.add_stretch_item(card, create_marker(self, Icon.FolderSearch, "已查看 4 个文件"))
        self.add_stretch_item(card, create_marker(self, Icon.Check, "同步完成"))
        self.add_stretch_item(
            card,
            create_marker(
                self,
                Icon.Info,
                "已将 12 个文件中的旧接口替换为新接口，并更新了相关的单元测试与文档说明，所有检查均已通过，可以合并到主分支。",
            ),
        )

    # ---- 链接与按钮 ----
    def _build_action(self):
        card = self.add_section(
            "链接与按钮",
            "setUrl 显示为链接，点击后用浏览器打开；setClickable 后整行可点击并发出 clicked 信号",
        )
        link_marker = create_marker(self, Icon.ExternalLink, "查看拉取请求")
        link_marker.setUrl(QUrl("https://github.com/RainbowCandyX/ShadcnWidgetTools/pulls"))
        revert_marker = create_marker(self, Icon.RotateCcw, "撤销这次修改")
        revert_marker.setClickable(True)

        click_label = Shad.ShadLabel(self)
        click_label.setColorRole(Color.MutedForeground)
        keep(click_label)
        state = {"count": 0}

        def update_click_label():
            click_label.setText("点击次数: {}".format(state["count"]))

        def on_clicked():
            state["count"] += 1
            update_click_label()

        update_click_label()
        revert_marker.clicked.connect(on_clicked)

        self.add_stretch_item(card, link_marker)
        self.add_stretch_item(card, revert_marker)
        self.add_item(card, click_label)

