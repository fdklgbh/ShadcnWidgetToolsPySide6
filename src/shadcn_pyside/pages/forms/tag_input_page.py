"""标签输入页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TagInputPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import WIDE_FIELD_WIDTH, ExamplePage

Shad = load()

MAX_TAGS = 3


def _create_tag_input(placeholder, parent):
    """固定宽度 WIDE_FIELD_WIDTH 的标签输入框。"""
    tag_input = Shad.ShadTagInput(parent)
    tag_input.setFixedWidth(WIDE_FIELD_WIDTH)
    tag_input.setPlaceholderText(placeholder)
    return tag_input


def _create_muted_label(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


class TagInputPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "标签输入",
            "ShadTagInput：输入文字后按回车生成标签，标签显示在输入框内，放不下时自动换行。",
            parent,
        )

        # 基础用法
        basic_card = self.add_section(
            "基础用法", "回车生成标签；输入为空时按 Backspace 选中最后一个标签，再按一次删除"
        )
        basic_input = _create_tag_input("输入标签后按回车", self)
        basic_input.setTags(["Qt", "C++", "Lua"])
        tags_label = _create_muted_label(self)

        def update_tags_label():
            if basic_input.count() == 0:
                tags_label.setText("当前标签: 无")
            else:
                tags_label.setText("当前标签: " + ", ".join(basic_input.getTags()))

        basic_input.tagsChanged.connect(update_tags_label)
        update_tags_label()
        self.add_item(basic_card, basic_input)
        self.add_item(basic_card, tags_label)

        # 分隔符
        separator_card = self.add_section(
            "分隔符",
            'setSeparators(",;")：输入逗号或分号即生成标签，粘贴多行文字时每行生成一个',
        )
        email_input = _create_tag_input("输入邮箱，用逗号或分号分隔", self)
        email_input.setSeparators(",;")
        self.add_item(separator_card, email_input)

        # 数量上限
        limit_card = self.add_section(
            "数量上限", "setMaxTags(3)：重复或超出上限的标签被拒绝，并发出 tagRejected"
        )
        limit_input = _create_tag_input("最多添加 " + str(MAX_TAGS) + " 个标签", self)
        limit_input.setMaxTags(MAX_TAGS)
        limit_label = _create_muted_label(self)
        # 最近一次被拒绝的标签，标签变化时清空
        rejected = {"tag": ""}

        def update_limit_label():
            if not rejected["tag"]:
                limit_label.setText(
                    "已添加 " + str(limit_input.count()) + " / " + str(MAX_TAGS)
                )
            else:
                limit_label.setText(
                    "已添加 "
                    + str(limit_input.count())
                    + " / "
                    + str(MAX_TAGS)
                    + "，已拒绝: "
                    + rejected["tag"]
                )

        def on_tags_changed():
            rejected["tag"] = ""
            update_limit_label()

        def on_tag_rejected(tag):
            rejected["tag"] = tag
            update_limit_label()

        limit_input.tagsChanged.connect(on_tags_changed)
        limit_input.tagRejected.connect(on_tag_rejected)
        update_limit_label()
        self.add_item(limit_card, limit_input)
        self.add_item(limit_card, limit_label)

        # 只读与禁用
        state_card = self.add_section(
            "只读与禁用",
            "setReadOnly(true) 不显示输入框与删除按钮；setEnabled(false) 整体置灰",
        )
        read_only_input = Shad.ShadTagInput(self)
        read_only_input.setFixedWidth(WIDE_FIELD_WIDTH)
        read_only_input.setTags(["macOS", "Windows", "Linux"])
        read_only_input.setReadOnly(True)
        disabled_input = Shad.ShadTagInput(self)
        disabled_input.setFixedWidth(WIDE_FIELD_WIDTH)
        disabled_input.setTags(["macOS", "Windows", "Linux"])
        disabled_input.setEnabled(False)
        self.add_item(state_card, read_only_input)
        self.add_item(state_card, disabled_input)

        # 错误态
        invalid_card = self.add_section(
            "错误态", "setInvalid(true)：边框与焦点环变为 destructive 色"
        )
        invalid_input = _create_tag_input("输入标签后按回车", self)
        invalid_input.setInvalid(True)
        self.add_item(invalid_card, invalid_input)
