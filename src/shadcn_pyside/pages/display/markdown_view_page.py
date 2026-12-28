"""Markdown 页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/MarkdownViewPage.cpp。"""

from PySide6.QtCore import QTimer

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

kStreamChunkSize = 4
kStreamIntervalMs = 30
kFollowThreshold = 4

BT = "@BT@"


def _bt(text):
    return text.replace(BT, chr(96))


def render_sample():
    return _bt(
        "# 欢迎使用 ShadMarkdownView\n"
        "\n"
        "这是一段包含 **粗体**、*斜体* 和 @BT@行内代码@BT@ 的段落，还有一个[链接](https://www.qt.io)。\n"
        "\n"
        "## 列表\n"
        "\n"
        "- 无序列表第一项\n"
        "- 无序列表第二项\n"
        "\n"
        "1. 有序列表第一项\n"
        "2. 有序列表第二项\n"
        "\n"
        "- [x] 已完成的任务\n"
        "- [ ] 未完成的任务\n"
        "\n"
        "### 引用\n"
        "\n"
        "> 引用块使用次要文字颜色，左侧带有竖线。\n"
        "\n"
        "## 表格\n"
        "\n"
        "| 组件 | 说明 | 状态 |\n"
        "| --- | --- | --- |\n"
        "| ShadCodeBlock | 代码块 | 可用 |\n"
        "| ShadMarkdownView | Markdown 渲染 | 可用 |\n"
        "\n"
        "## 代码\n"
        "\n"
        "@BT@@BT@@BT@cpp\n"
        "#include <QApplication>\n"
        "\n"
        "int main(int argc, char* argv[])\n"
        "{\n"
        "    QApplication app(argc, argv);\n"
        "    return app.exec();\n"
        "}\n"
        "@BT@@BT@@BT@\n"
        "\n"
        "@BT@@BT@@BT@bash\n"
        "cmake -S . -B build\n"
        "cmake --build build\n"
        "@BT@@BT@@BT@\n"
        "\n"
        "---\n"
        "\n"
        "文末的水平线之上是各种元素的示例。\n"
    )


def stream_sample():
    return _bt(
        "## 流式输出\n"
        "\n"
        "下面的内容逐字追加，**代码块**也会随之增长：\n"
        "\n"
        "@BT@@BT@@BT@python\n"
        "def fibonacci(count):\n"
        "    values = [0, 1]\n"
        "    while len(values) < count:\n"
        "        values.append(values[-1] + values[-2])\n"
        "    return values[:count]\n"
        "@BT@@BT@@BT@\n"
        "\n"
        "- 代码块闭合后继续输出文字\n"
        "- 只有最后一段会被重新构建\n"
        "\n"
        "输出结束。\n"
    )


class MarkdownViewPage(ExamplePage):
    """ShadMarkdownView 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "Markdown",
            "ShadMarkdownView：渲染 Markdown 文本，代码块使用 ShadCodeBlock，支持流式追加。",
            parent,
        )

        render_card = self.add_section(
            "渲染", "setMarkdown 渲染标题、列表、引用、表格、代码块与水平线"
        )
        render_view = Shad.ShadMarkdownView(self)
        render_view.setMarkdown(render_sample())
        self.add_stretch_item(render_card, render_view)

        stream_card = self.add_section(
            "流式输出", "appendMarkdown 逐段追加文字，模拟 AI 逐字输出"
        )
        stream_view = Shad.ShadMarkdownView(self)
        start_button = Shad.ShadButton("", Shad.ShadButtonType.Default, self)
        start_button.setText("开始")
        reset_button = Shad.ShadButton("", Shad.ShadButtonType.Outline, self)
        reset_button.setText("重置")

        state = {"text": "", "position": 0, "is_following": False}
        stream_timer = QTimer(self)
        stream_timer.setInterval(kStreamIntervalMs)

        def on_timeout():
            if state["position"] >= len(state["text"]):
                stream_timer.stop()
                return
            stream_view.appendMarkdown(
                state["text"][state["position"] : state["position"] + kStreamChunkSize]
            )
            state["position"] += kStreamChunkSize

        def on_start():
            state["text"] = stream_sample()
            state["position"] = 0
            state["is_following"] = True
            stream_view.clear()
            stream_timer.start()

        def on_reset():
            stream_timer.stop()
            state["position"] = 0
            stream_view.clear()

        stream_timer.timeout.connect(on_timeout)
        start_button.clicked.connect(on_start)
        reset_button.clicked.connect(on_reset)

        page_scroll_bar = self.verticalScrollBar()

        def on_value_changed(value):
            if stream_timer.isActive():
                state["is_following"] = value >= page_scroll_bar.maximum() - kFollowThreshold

        def on_range_changed(minimum, maximum):
            if stream_timer.isActive() and state["is_following"]:
                page_scroll_bar.setValue(maximum)

        page_scroll_bar.valueChanged.connect(on_value_changed)
        page_scroll_bar.rangeChanged.connect(on_range_changed)

        self.add_row(stream_card, [start_button, reset_button])
        self.add_stretch_item(stream_card, stream_view)

        keep(render_view, stream_view, start_button, reset_button, stream_timer)
