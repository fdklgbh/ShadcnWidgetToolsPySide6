"""标签页页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TabsPage.cpp。"""

from PySide6.QtCore import Qt

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

VERTICAL_CONTENT_WIDTH = 320
Icon = Shad.ShadIconType.IconName
Variant = Shad.ShadTabsType.Variant

PANELS = (
    ("概览", "查看关键指标与最近的项目动态，跟踪所有进行中项目的进度。", "你有 12 个进行中的项目与 3 个待处理的任务。"),
    ("分析", "跟踪性能与用户参与度，观察趋势并发现增长机会。", "页面浏览量比上月增长 25%。"),
    ("报告", "生成并下载详细报告，导出多种格式的数据用于分析。", "有 5 份报告已生成，可以导出。"),
    ("设置", "管理账户偏好与选项，按需定制使用体验。", "配置通知、安全与主题。"),
)

SETTINGS_PANELS = (
    ("账户", "修改账户信息，保存后生效。", "用户名、头像与个人简介。"),
    ("密码", "修改密码，保存后需要重新登录。", "建议使用 12 位以上的密码。"),
    ("通知", "选择接收通知的方式。", "邮件、推送与站内消息。"),
)


def create_panel(title, description, content, parent):
    card = Shad.ShadCard(parent)
    label = Shad.ShadLabel(card)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    label.setWordWrap(True)
    label.setText(content)
    card.setTitle(title)
    card.setDescription(description)
    card.contentLayout().addWidget(label)
    keep(card, label)
    return card


def create_muted_text(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


class TabsPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "标签页", "ShadTabs：标签页组件，一组分层的内容每次只显示其中一个。", parent
        )

        basic_card = self.add_section(
            "基础用法", "添加标签与页面，只显示当前标签的页面"
        )
        basic_tabs = Shad.ShadTabs(self)
        for title, description, content in PANELS:
            basic_tabs.addTab("", create_panel(title, description, content, basic_tabs))
        for index, (title, _description, _content) in enumerate(PANELS):
            basic_tabs.setTabText(index, title)
        self.add_stretch_item(basic_card, basic_tabs)

        line_card = self.add_section(
            "线条样式", "setVariant(Line)：背景透明，选中项显示指示线"
        )
        line_tabs = Shad.ShadTabs(self)
        line_tabs.setVariant(Variant.Line)
        for index, text in enumerate(("概览", "分析", "报告")):
            line_tabs.addTab("")
            line_tabs.setTabText(index, text)
        vertical_line_tabs = Shad.ShadTabs(self)
        vertical_line_tabs.setVariant(Variant.Line)
        vertical_line_tabs.setOrientation(Qt.Orientation.Vertical)
        for index, text in enumerate(("账户", "密码", "通知")):
            vertical_line_tabs.addTab("")
            vertical_line_tabs.setTabText(index, text)
        self.add_item(line_card, line_tabs)
        self.add_item(line_card, vertical_line_tabs)

        vertical_card = self.add_section(
            "纵向", "setOrientation(Qt::Vertical)：标签纵向排列在起始侧"
        )
        vertical_tabs = Shad.ShadTabs(self)
        vertical_tabs.setOrientation(Qt.Orientation.Vertical)
        for index, (title, description, content) in enumerate(SETTINGS_PANELS):
            card = create_panel(title, description, content, vertical_tabs)
            card.setFixedWidth(VERTICAL_CONTENT_WIDTH)
            vertical_tabs.addTab("", card)
            vertical_tabs.setTabText(index, title)
        self.add_item(vertical_card, vertical_tabs)

        disabled_card = self.add_section(
            "禁用", "禁用的标签半透明，不能点击，键盘导航时跳过"
        )
        disabled_tabs = Shad.ShadTabs(self)
        for index, text in enumerate(("首页", "已禁用", "设置")):
            disabled_tabs.addTab("")
            disabled_tabs.setTabText(index, text)
        disabled_tabs.setTabEnabled(1, False)
        self.add_item(disabled_card, disabled_tabs)

        icons_card = self.add_section("图标", "在标签文字前显示图标")
        icon_tabs = Shad.ShadTabs(self)
        icon_tabs.addTab(Icon.AppWindow, "预览")
        icon_tabs.addTab(Icon.Code, "代码")
        icon_line_tabs = Shad.ShadTabs(self)
        icon_line_tabs.setVariant(Variant.Line)
        icon_line_tabs.addTab(Icon.AppWindow, "预览")
        icon_line_tabs.addTab(Icon.Code, "代码")
        self.add_row(icons_card, [icon_tabs, icon_line_tabs])

        keyboard_card = self.add_section(
            "键盘切换", "用方向键在标签间移动，可设置为移动时直接切换"
        )
        for caption, activate_on_focus in (
            ("回车或空格切换", False),
            ("方向键直接切换", True),
        ):
            keyboard_tabs = Shad.ShadTabs(self)
            keyboard_tabs.setActivateOnFocus(activate_on_focus)
            for text in ("日", "周", "月", "年"):
                keyboard_tabs.addTab("")
                keyboard_tabs.setTabText(keyboard_tabs.count() - 1, text)
            state_label = create_muted_text(self)

            def update_state(*_args, tabs=keyboard_tabs, label=state_label, text=caption):
                label.setText(
                    "%s：当前为 %s" % (text, tabs.tabText(tabs.currentIndex()))
                )

            keyboard_tabs.currentChanged.connect(update_state)
            update_state()
            self.add_row(keyboard_card, [keyboard_tabs, state_label])
