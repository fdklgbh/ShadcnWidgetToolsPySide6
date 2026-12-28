"""富文本编辑器页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/RichTextEditorPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

EDITOR_HEIGHT = 280
OUTPUT_HEIGHT = 240


def _create_editor(parent):
    editor = Shad.ShadRichTextEditor(parent)
    editor.setFixedHeight(EDITOR_HEIGHT)
    return editor


def _create_outline_button(parent):
    button = Shad.ShadButton(parent)
    button.setVariant(Shad.ShadButtonType.Variant.Outline)
    return button


def _basic_html():
    return (
        "<h2>欢迎使用富文本编辑器</h2>"
        "<p>选中文字后用工具栏设置格式，例如<b>粗体</b>、<i>斜体</i>、"
        "<u>下划线</u>与<s>删除线</s>。</p>"
        "<ul><li>段落样式支持正文与三级标题</li>"
        "<li>支持无序列表、有序列表、引用与对齐</li></ul>"
        '<p>按住 Ctrl（macOS 为 Cmd）点击链接：'
        '<a href="https://ui.shadcn.com">shadcn/ui</a></p>'
    )


def _markdown_sample():
    return (
        "## Markdown 示例\n\n"
        "这段内容由 **setMarkdown** 载入，支持 *斜体*、~~删除线~~ 与 "
        "[链接](https://commonmark.org)。\n\n"
        "> 引用段落显示为弱化文字\n\n"
        "1. 第一项\n"
        "2. 第二项\n\n"
        "- 无序列表项\n"
        "- 另一项\n"
    )


class RichTextEditorPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "富文本编辑器",
            "ShadRichTextEditor：带格式工具栏的富文本编辑器，支持标题、列表、引用、对齐与链接，可导入导出 HTML 与 Markdown。",
            parent,
        )

        # 基础用法
        basic_card = self.add_section(
            "基础用法",
            "工具栏提供撤销重做、段落样式、文字格式、列表、引用、对齐、链接与清除格式，开关按钮随光标处的格式同步",
        )
        basic_editor = _create_editor(self)
        basic_editor.setHtml(_basic_html())
        basic_editor.setPlaceholderText("输入内容")
        link_label = Shad.ShadLabel(self)
        link_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        activated = {"url": ""}

        def update_link_label():
            if not activated["url"]:
                link_label.setText("尚未点击链接")
            else:
                link_label.setText("linkActivated：" + activated["url"])

        def on_link_activated(url):
            activated["url"] = url.toString()
            update_link_label()

        basic_editor.linkActivated.connect(on_link_activated)
        update_link_label()
        self.add_stretch_item(basic_card, basic_editor)
        self.add_item(basic_card, link_label)

        # 导入导出
        export_card = self.add_section(
            "导入导出", "toHtml 与 toMarkdown 导出当前内容，setMarkdown 载入 Markdown"
        )
        export_editor = _create_editor(self)
        export_editor.setPlaceholderText("输入内容后导出，或载入 Markdown 示例")
        html_button = _create_outline_button(self)
        html_button.setText("导出 HTML")
        markdown_button = _create_outline_button(self)
        markdown_button.setText("导出 Markdown")
        load_button = _create_outline_button(self)
        load_button.setText("载入 Markdown 示例")
        output_block = Shad.ShadCodeBlock(self)
        output_block.setWordWrap(True)
        output_block.setMaximumContentHeight(OUTPUT_HEIGHT)
        output_block.setCopyButtonVisible(True)
        output_block.hide()

        def on_html_clicked():
            output_block.setTitle("HTML")
            output_block.setCode(export_editor.toHtml())
            output_block.show()

        def on_markdown_clicked():
            output_block.setTitle("Markdown")
            output_block.setCode(export_editor.toMarkdown())
            output_block.show()

        html_button.clicked.connect(on_html_clicked)
        markdown_button.clicked.connect(on_markdown_clicked)
        load_button.clicked.connect(lambda: export_editor.setMarkdown(_markdown_sample()))
        self.add_stretch_item(export_card, export_editor)
        self.add_row(export_card, [html_button, markdown_button, load_button])
        self.add_stretch_item(export_card, output_block)

        # 只读与隐藏工具栏
        state_card = self.add_section(
            "只读与隐藏工具栏",
            "setReadOnly(true) 时工具栏禁用，内容只能选择与复制；setToolbarVisible(false) 隐藏工具栏",
        )
        state_editor = _create_editor(self)
        state_editor.setHtml(
            "<h3>只读与工具栏</h3>"
            "<p>切换下方的开关，查看只读状态与隐藏工具栏后的外观。</p>"
        )
        read_only_switch = Shad.ShadSwitch("只读", self)
        read_only_switch.toggled.connect(lambda checked: state_editor.setReadOnly(checked))
        toolbar_switch = Shad.ShadSwitch("显示工具栏", self)
        toolbar_switch.setChecked(True)
        toolbar_switch.toggled.connect(
            lambda checked: state_editor.setToolbarVisible(checked)
        )
        self.add_stretch_item(state_card, state_editor)
        self.add_row(state_card, [read_only_switch, toolbar_switch])
