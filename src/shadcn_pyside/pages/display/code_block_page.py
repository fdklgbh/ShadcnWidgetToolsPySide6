"""代码块页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/CodeBlockPage.cpp。"""

from PySide6.QtCore import QTimer

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage, keep

Shad = load()

# 小尺寸示例并排显示
kSmallBlockWidth = 280 + 2 * FOCUS_RING_WIDTH
# max-h-72 与 max-h-64
kLogMaxHeight = 288
kCollapsedHeight = 256
# 流式输出每次追加的字符数与间隔
kStreamChunkSize = 6
kStreamIntervalMs = 40


def create_block(code, parent):
    block = Shad.ShadCodeBlock(code, parent)
    keep(block)
    return block


def create_action_button(icon, parent):
    """操作区中的图标按钮：Ghost 样式，icon-xs 尺寸。"""
    button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Ghost, parent)
    button.setButtonSize(Shad.ShadButtonType.Size.IconExtraSmall)
    button.setShadIcon(icon)
    keep(button)
    return button


class CodeBlockPage(ExamplePage):
    """ShadCodeBlock 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "代码块",
            "ShadCodeBlock：用于显示代码、终端输出、日志与 diff，支持语法高亮。",
            parent,
        )

        # 基础用法：只有代码区
        basic_card = self.add_section("基础用法", "setCode 设置代码，可拖动选择并复制")
        build_output = (
            "$ pnpm build\n"
            "> next build\n"
            "\n"
            "   Next.js 15.3.0\n"
            "   Creating an optimized production build ...\n"
            " ✓ Compiled successfully in 4.2s\n"
            " ✓ Generating static pages (12/12)\n"
        )
        self.add_stretch_item(basic_card, create_block(build_output, self))

        # 标题栏：标题、图标与复制按钮
        header_card = self.add_section("标题栏", "显示标题栏，结束侧带复制按钮")
        install_output = (
            "$ pnpm add @tanstack/react-query\n"
            "Packages: +2\n"
            "Progress: resolved 312, reused 310, downloaded 2, added 2, done\n"
            "\n"
            "dependencies:\n"
            "+ @tanstack/react-query 5.62.0\n"
        )
        header_block = create_block(install_output, self)
        header_block.setTitleIcon(Shad.ShadIconType.Terminal)
        header_block.setCopyButtonVisible(True)
        self.add_stretch_item(header_card, header_block)

        # 操作按钮：换行开关 + 复制
        actions_card = self.add_section(
            "操作按钮", "addActionWidget 添加操作按钮，这里用于切换自动换行"
        )
        lint_output = (
            "$ pnpm lint\n"
            "./components/data-table.tsx\n"
            "  42:7  Warning: React Hook useMemo has a missing dependency: 'columns'. "
            "Either include it or remove the dependency array.  react-hooks/exhaustive-deps\n"
            "  88:3  Warning: Unexpected console statement.  no-console\n"
            "\n"
            "✖ 2 problems (0 errors, 2 warnings)\n"
        )
        lint_block = create_block(lint_output, self)
        lint_block.setTitle("pnpm lint")
        lint_block.setTitleIcon(Shad.ShadIconType.Terminal)
        wrap_button = create_action_button(Shad.ShadIconType.WrapText, lint_block)
        lint_block.addActionWidget(wrap_button)
        lint_block.setCopyButtonVisible(True)

        def update_wrap_tool_tip():
            wrap_button.setToolTip("取消自动换行" if lint_block.isWordWrap() else "自动换行")

        def on_wrap_clicked():
            lint_block.setWordWrap(not lint_block.isWordWrap())

        def on_word_wrap_changed(wrap):
            wrap_button.setVariant(
                Shad.ShadButtonType.Variant.Secondary if wrap else Shad.ShadButtonType.Variant.Ghost
            )
            update_wrap_tool_tip()

        wrap_button.clicked.connect(on_wrap_clicked)
        lint_block.wordWrapChanged.connect(on_word_wrap_changed)
        update_wrap_tool_tip()
        self.add_stretch_item(actions_card, lint_block)

        # 悬浮操作：没有标题栏时，按钮悬浮在右上角
        floating_card = self.add_section(
            "悬浮操作", "无标题时操作按钮悬浮在右上角，悬停或聚焦时淡入"
        )
        floating_code = (
            "export function formatBytes(bytes: number) {\n"
            '  const units = ["B", "KB", "MB", "GB"]\n'
            "  const index = Math.floor(Math.log(bytes) / Math.log(1024))\n"
            "  return ${(bytes / 1024 ** index).toFixed(1)} ${units[index]}\n"
            "}\n"
        ).replace("$", "$")
        floating_block = create_block(floating_code, self)
        floating_block.setLanguage("ts")
        floating_block.setCopyButtonVisible(True)
        self.add_stretch_item(floating_card, floating_block)

        # 行号
        numbers_card = self.add_section("行号", "显示行号，行号不会被选中或复制")
        package_json = (
            "{\n"
            '  "name": "my-app",\n'
            '  "version": "0.1.0",\n'
            '  "private": true,\n'
            '  "scripts": {\n'
            '    "dev": "next dev --turbopack",\n'
            '    "build": "next build"\n'
            "  }\n"
            "}\n"
        )
        numbers_block = create_block(package_json, self)
        numbers_block.setTitle("package.json")
        numbers_block.setTitleIcon(Shad.ShadIconType.FileJson)
        numbers_block.setLanguage("json")
        numbers_block.setLineNumbersVisible(True)
        numbers_block.setCopyButtonVisible(True)
        self.add_stretch_item(numbers_card, numbers_block)

        # 起始行号
        start_line_card = self.add_section(
            "起始行号", "设置第一行的行号，用于展示文件中的一段代码"
        )
        dashboard_code = (
            "export default async function Page() {\n"
            "  const data = await getDashboardData()\n"
            "\n"
            "  return <Dashboard data={data} />\n"
            "}\n"
        )
        start_line_block = create_block(dashboard_code, self)
        start_line_block.setTitle("app/dashboard/page.tsx")
        start_line_block.setTitleIcon(Shad.ShadIconType.FileCode)
        start_line_block.setLanguage("tsx")
        start_line_block.setLineNumbersVisible(True)
        start_line_block.setStartLine(24)
        self.add_stretch_item(start_line_card, start_line_block)

        # 自动换行
        wrap_card = self.add_section("自动换行", "开启时按单词换行，关闭时超出宽度横向滚动")
        error_message = (
            "Error: Failed to collect page data for /dashboard/settings/notifications. "
            "The route handler threw an exception while reading "
            "NEXT_PUBLIC_NOTIFICATIONS_ENDPOINT from the environment.\n"
        )
        wrap_block = create_block(error_message, self)
        wrap_block.setWordWrap(True)
        scroll_block = create_block(error_message, self)
        self.add_stretch_item(wrap_card, wrap_block)
        self.add_stretch_item(wrap_card, scroll_block)

        # 高亮行
        highlight_card = self.add_section("高亮行", "用背景色标出需要强调的重点行")
        next_config = (
            'import type { NextConfig } from "next"\n'
            "\n"
            "const nextConfig: NextConfig = {\n"
            "  experimental: {\n"
            "    reactCompiler: true,\n"
            "  },\n"
            "}\n"
            "\n"
            "export default nextConfig\n"
        )
        highlight_block = create_block(next_config, self)
        highlight_block.setTitle("next.config.ts")
        highlight_block.setTitleIcon(Shad.ShadIconType.FileCode)
        highlight_block.setLanguage("ts")
        highlight_block.setLineNumbersVisible(True)
        highlight_block.setLineVariant(3, Shad.ShadCodeBlockType.LineVariant.HighlightedLine)
        highlight_block.setLineVariant(4, Shad.ShadCodeBlockType.LineVariant.HighlightedLine)
        self.add_stretch_item(highlight_card, highlight_block)

        # Diff：按每行的 +/- 前缀设置样式，显示时去掉前缀
        diff_card = self.add_section("Diff", "标记新增行与删除行，标记不会被复制")
        patch_lines = [
            " export function Greeting({ name }: { name: string }) {",
            "-  return <p>Hello, {name}</p>",
            '+  return <p className="text-sm text-muted-foreground">',
            "+    Hello, {name}!",
            "+  </p>",
            " }",
        ]
        diff_code = "\n".join(line[1:] for line in patch_lines)
        diff_block = create_block(diff_code, self)
        diff_block.setTitle("components/greeting.tsx")
        diff_block.setTitleIcon(Shad.ShadIconType.FileCode)
        diff_block.setLanguage("tsx")
        diff_block.setCopyButtonVisible(True)
        for index, line in enumerate(patch_lines):
            marker = line[0]
            if marker == "+":
                diff_block.setLineVariant(index, Shad.ShadCodeBlockType.LineVariant.AddedLine)
            elif marker == "-":
                diff_block.setLineVariant(index, Shad.ShadCodeBlockType.LineVariant.RemovedLine)
        self.add_stretch_item(diff_card, diff_block)

        # 限制高度：超出后纵向滚动，上下边缘渐隐
        height_card = self.add_section("限制高度", "限制内容高度，超出后纵向滚动")
        routes = ["/", "/dashboard", "/api/users", "/settings", "/api/auth/session"]
        log_lines = []
        for index in range(30):
            route = routes[index % len(routes)]
            log_lines.append(
                "[12:04:{:02d}] GET {} 200 in {}ms".format(
                    index * 2 % 60, route, 12 + index * 7 % 90
                )
            )
        height_block = create_block("\n".join(log_lines), self)
        height_block.setTitle("dev.log")
        height_block.setTitleIcon(Shad.ShadIconType.ScrollText)
        height_block.setMaximumContentHeight(kLogMaxHeight)
        self.add_stretch_item(height_card, height_block)

        # 展开更多：底栏按钮切换限高
        more_card = self.add_section("展开更多", "收起时限制高度，点击底栏按钮展开全部代码")
        chat_code = (
            '"use client"\n'
            "\n"
            'import { useChat } from "@ai-sdk/react"\n'
            "\n"
            "export function Chat() {\n"
            "  const { messages, input, handleInputChange, handleSubmit } = useChat()\n"
            "\n"
            "  return (\n"
            '    <div className="flex flex-col gap-4">\n'
            "      {messages.map((message) => (\n"
            '        <div key={message.id} className="whitespace-pre-wrap">\n'
            '          {message.role === "user" ? "User: " : "AI: "}\n'
            "          {message.content}\n"
            "        </div>\n"
            "      ))}\n"
            "      <form onSubmit={handleSubmit}>\n"
            "        <input\n"
            "          value={input}\n"
            '          placeholder="Say something..."\n'
            "          onChange={handleInputChange}\n"
            "        />\n"
            "      </form>\n"
            "    </div>\n"
            "  )\n"
            "}\n"
        )
        more_block = create_block(chat_code, self)
        more_block.setTitle("components/chat.tsx")
        more_block.setTitleIcon(Shad.ShadIconType.FileCode)
        more_block.setLanguage("tsx")
        more_block.setCopyButtonVisible(True)
        more_block.setMaximumContentHeight(kCollapsedHeight)
        more_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Ghost, more_block)
        more_button.setButtonSize(Shad.ShadButtonType.Size.Small)
        more_button.setShadIcon(Shad.ShadIconType.ChevronDown)
        more_block.footerLayout().addStretch(1)
        more_block.footerLayout().addWidget(more_button)
        more_block.footerLayout().addStretch(1)

        def update_more_button():
            more_button.setText("收起" if more_block.getMaximumContentHeight() == 0 else "展开")

        def on_more_clicked():
            is_expanded = more_block.getMaximumContentHeight() == 0
            more_block.setMaximumContentHeight(kCollapsedHeight if is_expanded else 0)
            update_more_button()
            more_button.setShadIcon(
                Shad.ShadIconType.ChevronDown if is_expanded else Shad.ShadIconType.ChevronUp
            )

        more_button.clicked.connect(on_more_clicked)
        update_more_button()
        keep(more_button)
        self.add_stretch_item(more_card, more_block)

        # 小尺寸
        size_card = self.add_section("小尺寸", "更紧凑的小尺寸，适合嵌在工具调用记录中")
        version_block = Shad.ShadCodeBlock("$ node --version\nv22.11.0\n", self)
        version_block.setCodeBlockSize(Shad.ShadCodeBlockType.Size.Small)
        version_block.setFixedWidth(kSmallBlockWidth)
        dev_block = Shad.ShadCodeBlock(
            "$ pnpm dev\n  ▲ Next.js 15.3.0\n  - Local: http://localhost:3000\n ✓ Ready in 1.2s\n", self
        )
        dev_block.setCodeBlockSize(Shad.ShadCodeBlockType.Size.Small)
        dev_block.setTitleIcon(Shad.ShadIconType.Terminal)
        dev_block.setCopyButtonVisible(True)
        dev_block.setFixedWidth(kSmallBlockWidth)
        keep(version_block, dev_block)
        self.add_row(size_card, [version_block, dev_block])

        # 错误样式
        destructive_card = self.add_section("错误样式", "标题与代码为危险色，用于错误输出与堆栈")
        stack_trace = (
            "TypeError: Cannot read properties of undefined (reading 'map')\n"
            "    at UserList (components/user-list.tsx:14:22)\n"
            "    at renderWithHooks (react-dom.development.js:16305:18)\n"
            "    at mountIndeterminateComponent (react-dom.development.js:20069:13)\n"
        )
        destructive_block = create_block(stack_trace, self)
        destructive_block.setVariant(Shad.ShadCodeBlockType.Variant.Destructive)
        destructive_block.setTitleIcon(Shad.ShadIconType.CircleAlert)
        destructive_block.setCopyButtonVisible(True)
        self.add_stretch_item(destructive_card, destructive_block)

        # 语法高亮
        syntax_card = self.add_section("语法高亮", "setLanguage 开启语法高亮，配色随主题切换")
        weather_json = (
            "{\n"
            '  "location": "San Francisco, CA",\n'
            '  "temperature": 18.5,\n'
            '  "unit": "celsius",\n'
            '  "conditions": ["cloudy", "windy"],\n'
            '  "precipitation": null,\n'
            '  "isDaytime": true\n'
            "}\n"
        )
        syntax_block = create_block(weather_json, self)
        syntax_block.setTitle("getWeather")
        syntax_block.setTitleIcon(Shad.ShadIconType.Braces)
        syntax_block.setLanguage("json")
        syntax_block.setCopyButtonVisible(True)
        self.add_stretch_item(syntax_card, syntax_block)

        # 多语言：支持的语言高亮，其他语言按纯文本显示
        languages_card = self.add_section("多语言", "内置多种语言，未内置的语言按纯文本显示")
        language_demos = [
            (
                "globals.css",
                "css",
                "/* 卡片 */\n"
                ".card {\n"
                "  border-radius: var(--radius);\n"
                "  padding: 1.5rem;\n"
                "  color: #0a0a0a;\n"
                "}\n"
                "\n"
                ".card:hover {\n"
                "  box-shadow: 0 1px 2px rgb(0 0 0 / 0.05) !important;\n"
                "}\n",
            ),
            (
                "forecast.py",
                "python",
                "from dataclasses import dataclass\n"
                "\n"
                "@dataclass\n"
                "class Forecast:\n"
                "    city: str\n"
                "    high: float\n"
                "\n"
                "def warmest(items: list[Forecast]) -> str:\n"
                '    """返回最高温度的城市"""\n'
                "    best = max(items, key=lambda item: item.high)\n"
                '    return f"{best.city}: {best.high:.1f}°C"  # 保留一位小数\n',
            ),
            (
                "main.cpp",
                "cpp",
                "#include <QApplication>\n"
                "\n"
                "int main(int argc, char* argv[])\n"
                "{\n"
                "    QApplication app(argc, argv);\n"
                "    // 显示一个代码块\n"
                '    ShadCodeBlock block(QStringLiteral("Hello"));\n'
                '    block.setLanguage(QStringLiteral("cpp"));\n'
                "    block.show();\n"
                "    return app.exec();\n"
                "}\n",
            ),
            (
                "notes.txt",
                "txt",
                "这是一段纯文本，不会被高亮。\nUnlisted languages render as plain text.\n",
            ),
        ]
        for title, language, code in language_demos:
            block = create_block(code, self)
            block.setTitle(title)
            block.setTitleIcon(Shad.ShadIconType.FileCode)
            block.setLanguage(language)
            block.setCopyButtonVisible(True)
            self.add_stretch_item(languages_card, block)

        # 终端输出：解析 ANSI 颜色转义码
        ansi_card = self.add_section("终端输出", "解析终端颜色转义码，复制时去掉转义码")
        test_output = (
            "$ pnpm test\n"
            "\x1b[32m✓\x1b[39m src/format.test.ts \x1b[2m(4 tests)\x1b[22m\n"
            "\x1b[32m✓\x1b[39m src/parse.test.ts \x1b[2m(7 tests)\x1b[22m\n"
            "\x1b[31m✗\x1b[39m src/stream.test.ts \x1b[2m(3 tests | 1 failed)\x1b[22m\n"
            "\n"
            "\x1b[31mAssertionError: expected 'hello' to be 'hello world'\x1b[39m\n"
            "\n"
            "Tests  \x1b[31m1 failed\x1b[39m | \x1b[32m13 passed\x1b[39m (14)\n"
        )
        ansi_block = create_block(test_output, self)
        ansi_block.setTitleIcon(Shad.ShadIconType.Terminal)
        ansi_block.setLanguage("ansi")
        ansi_block.setWordWrap(True)
        ansi_block.setCopyButtonVisible(True)
        self.add_stretch_item(ansi_card, ansi_block)

        # 流式输出：定时追加代码，只重新解析新增的行
        stream_card = self.add_section(
            "流式输出", "appendCode 逐段追加代码，点击重播按钮重新开始"
        )
        debounce_code = (
            'import { useEffect, useState } from "react"\n'
            "\n"
            "export function useDebounce<T>(value: T, delay = 300) {\n"
            "  const [debounced, setDebounced] = useState(value)\n"
            "\n"
            "  useEffect(() => {\n"
            "    const timer = setTimeout(() => setDebounced(value), delay)\n"
            "    return () => clearTimeout(timer)\n"
            "  }, [value, delay])\n"
            "\n"
            "  return debounced\n"
            "}\n"
        )
        stream_block = create_block("", self)
        stream_block.setTitle("hooks/use-debounce.ts")
        stream_block.setTitleIcon(Shad.ShadIconType.FileCode)
        stream_block.setLanguage("ts")
        replay_button = create_action_button(Shad.ShadIconType.RotateCcw, stream_block)
        stream_block.addActionWidget(replay_button)
        stream_block.setCopyButtonVisible(True)
        stream_timer = QTimer(stream_block)
        stream_timer.setInterval(kStreamIntervalMs)
        stream_position = [0]

        def on_stream_timeout():
            if stream_position[0] >= len(debounce_code):
                stream_timer.stop()
                return
            stream_block.appendCode(
                debounce_code[stream_position[0] : stream_position[0] + kStreamChunkSize]
            )
            stream_position[0] += kStreamChunkSize

        def on_replay_clicked():
            stream_position[0] = 0
            stream_block.setCode("")
            stream_timer.start()

        stream_timer.timeout.connect(on_stream_timeout)
        replay_button.clicked.connect(on_replay_clicked)
        stream_timer.start()
        keep(stream_timer)
        self.add_stretch_item(stream_card, stream_block)

        header_block.setTitle("终端")
        dev_block.setTitle("终端")
        destructive_block.setTitle("未处理的运行时错误")
        ansi_block.setTitle("终端")
        replay_button.setToolTip("重播")
