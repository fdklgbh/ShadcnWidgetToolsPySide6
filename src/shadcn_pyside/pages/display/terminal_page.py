"""终端页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TerminalPage.cpp。"""

from PySide6.QtGui import QColor

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

kTerminalHeight = 320
kGradientSteps = 64
kCubeSize = 36

ESC = b"\x1b"


def create_outline_button(parent):
    button = Shad.ShadButton(parent)
    button.setVariant(Shad.ShadButtonType.Outline)
    return button


def sgr(parameters):
    return ESC + b"[" + parameters.encode() + b"m"


def prompt():
    return sgr("32") + b"> " + sgr("0")


def heading(text):
    return sgr("1") + text.encode("utf-8") + sgr("0") + b"\r\n"


def styled(parameters, text):
    return sgr(parameters) + text.encode("utf-8") + sgr("0") + b"  "


def is_wide_code_point(code_point):
    """演示用的简化宽度判断：CJK、全角与 emoji 占两格。"""
    return (
        (0x1100 <= code_point <= 0x115F)
        or (0x2E80 <= code_point <= 0xA4CF)
        or (0xAC00 <= code_point <= 0xD7A3)
        or (0xF900 <= code_point <= 0xFAFF)
        or (0xFF00 <= code_point <= 0xFF60)
        or (0xFFE0 <= code_point <= 0xFFE6)
        or code_point >= 0x1F300
    )


def demo_content():
    reset = sgr("0")
    output = b""
    output += heading("16 色")
    for index in range(8):
        output += sgr(str(40 + index)) + b"    "
    output += reset + b"\r\n"
    for index in range(8):
        output += sgr(str(100 + index)) + b"    "
    output += reset + b"\r\n"
    for index in range(8):
        output += sgr(str(30 + index)) + b" Aa "
    output += reset + b"\r\n"
    for index in range(8):
        output += sgr(str(90 + index)) + b" Aa "
    output += reset + b"\r\n\r\n"

    output += heading("256 色")
    for row in range(6):
        for column in range(kCubeSize):
            output += sgr("48;5;" + str(16 + row * kCubeSize + column)) + b" "
        output += reset + b"\r\n"
    for index in range(232, 256):
        output += sgr("48;5;" + str(index)) + b"  "
    output += reset + b"\r\n\r\n"

    output += heading("真彩色渐变")
    for index in range(kGradientSteps):
        color = QColor.fromHsv(index * 359 // (kGradientSteps - 1), 200, 240)
        output += (
            sgr("48;2;{};{};{}".format(color.red(), color.green(), color.blue())) + b" "
        )
    output += reset + b"\r\n\r\n"

    output += heading("文字样式")
    output += styled("1", "粗体")
    output += styled("2", "暗淡")
    output += styled("3", "斜体")
    output += styled("4", "下划线")
    output += styled("7", "反显")
    output += styled("9", "删除线")
    output += styled("1;3;4;38;5;208", "组合样式")
    output += b"\r\n\r\n"

    output += "在下方输入文字，回车换行，退格删除；输入经 dataInput 交给页面回显".encode("utf-8")
    output += b"\r\n"
    output += prompt()
    return output


class TerminalPage(ExamplePage):
    """ShadTerminal 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "终端",
            "ShadTerminal：xterm 兼容的终端模拟器，支持 256 色与真彩色、回滚缓冲、选择复制和输入法，"
            "可以启动本地 shell，也可以接入自定义数据源。",
            parent,
        )

        shell_card = self.add_section(
            "本地 shell",
            "startShell 在伪终端中启动系统 shell，stopShell 结束进程；macOS 用 Cmd+C / Cmd+V 复制粘贴，"
            "其他平台用 Ctrl+Shift+C / Ctrl+Shift+V",
        )
        shell_terminal = Shad.ShadTerminal(self)
        shell_terminal.setFixedHeight(kTerminalHeight)
        is_supported = Shad.ShadTerminal.isShellSupported()

        start_button = Shad.ShadButton(self)
        start_button.setText("启动")
        stop_button = create_outline_button(self)
        stop_button.setText("停止")
        clear_button = create_outline_button(self)
        clear_button.setText("清空")

        def update_buttons():
            start_button.setEnabled(is_supported and not shell_terminal.isShellRunning())
            stop_button.setEnabled(shell_terminal.isShellRunning())

        update_buttons()

        def on_start():
            if shell_terminal.startShell():
                shell_terminal.setFocus()
            else:
                shell_terminal.write(sgr("31") + "启动 shell 失败".encode("utf-8") + sgr("0") + b"\r\n")
            update_buttons()

        def on_stop():
            shell_terminal.stopShell()
            update_buttons()

        def on_shell_finished(exit_code):
            shell_terminal.write(
                b"\r\n"
                + sgr("2")
                + "进程已退出，退出码 {}".format(exit_code).encode("utf-8")
                + sgr("0")
                + b"\r\n"
            )
            update_buttons()

        start_button.clicked.connect(on_start)
        stop_button.clicked.connect(on_stop)
        clear_button.clicked.connect(shell_terminal.clear)
        shell_terminal.shellFinished.connect(on_shell_finished)

        title_label = Shad.ShadLabel(self)
        title_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_title_label():
            title = shell_terminal.getTitle()
            title_label.setText("标题：{}".format(title if title else "无"))

        update_title_label()
        title_label_connected = True
        shell_terminal.titleChanged.connect(update_title_label)

        size_label = Shad.ShadLabel(self)
        size_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_size_label():
            size_label.setText(
                "尺寸：{} 列 x {} 行".format(shell_terminal.columns(), shell_terminal.rows())
            )

        update_size_label()
        shell_terminal.sizeChanged.connect(update_size_label)

        self.add_row(shell_card, [start_button, stop_button, clear_button])
        if not is_supported:
            unsupported_label = Shad.ShadLabel(self)
            unsupported_label.setColorRole(Shad.ShadThemeType.MutedForeground)
            unsupported_label.setWordWrap(True)
            unsupported_label.setText(
                "当前平台不支持启动本地 shell，可以参考下方示例接入自定义数据源"
            )
            self.add_stretch_item(shell_card, unsupported_label)
        self.add_stretch_item(shell_card, shell_terminal)
        self.add_row(shell_card, [title_label, size_label])

        source_card = self.add_section(
            "外部数据源",
            "不启动 shell，用 write() 输出内容，通过 dataInput 接收键盘输入，可以接入串口、SSH 等自定义数据源",
        )
        demo_terminal = Shad.ShadTerminal(self)
        demo_terminal.setFixedHeight(kTerminalHeight)
        demo_terminal.write(demo_content())

        line_buffer = []

        def on_data_input(data):
            raw = bytes(data)
            if raw.startswith(ESC):
                return
            echo = b""
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = raw.decode("utf-8", "ignore")
            for char in text:
                code_point = ord(char)
                if code_point == 0x0D:
                    echo += b"\r\n"
                    if line_buffer:
                        line = "".join(chr(value) for value in line_buffer)
                        echo += (
                            sgr("2")
                            + "收到一行：{}".format(line).encode("utf-8")
                            + sgr("0")
                            + b"\r\n"
                        )
                        line_buffer.clear()
                    echo += prompt()
                elif code_point in (0x7F, 0x08):
                    if line_buffer:
                        wide = is_wide_code_point(line_buffer.pop())
                        echo += b"\b\b  \b\b" if wide else b"\b \b"
                elif code_point >= 0x20:
                    line_buffer.append(code_point)
                    echo += char.encode("utf-8")
            if echo:
                demo_terminal.write(echo)

        demo_terminal.dataInput.connect(on_data_input)

        replay_button = create_outline_button(self)
        replay_button.setText("重新输出")

        def on_replay():
            line_buffer.clear()
            demo_terminal.write(ESC + b"[H" + ESC + b"[2J" + ESC + b"[3J" + demo_content())
            demo_terminal.setFocus()

        replay_button.clicked.connect(on_replay)

        cursor_segmented = Shad.ShadSegmented(self)
        cursor_segmented.addItem("")
        cursor_segmented.addItem("")
        cursor_segmented.addItem("")
        cursor_segmented.setItemText(0, "方块")
        cursor_segmented.setItemText(1, "下划线")
        cursor_segmented.setItemText(2, "竖线")

        shapes = [
            Shad.ShadTerminalType.CursorShape.Block,
            Shad.ShadTerminalType.CursorShape.Underline,
            Shad.ShadTerminalType.CursorShape.Bar,
        ]

        def on_cursor_changed(index):
            if index < 0 or index > 2:
                return
            shell_terminal.setCursorShape(shapes[index])
            demo_terminal.setCursorShape(shapes[index])
            demo_terminal.setFocus()

        cursor_segmented.currentIndexChanged.connect(on_cursor_changed)

        blink_switch = Shad.ShadSwitch(self)
        blink_switch.setChecked(True)
        blink_switch.setText("光标闪烁")

        def on_blink_toggled(checked):
            shell_terminal.setCursorBlink(checked)
            demo_terminal.setCursorBlink(checked)
            demo_terminal.setFocus()

        blink_switch.toggled.connect(on_blink_toggled)

        self.add_row(source_card, [replay_button, cursor_segmented, blink_switch])
        self.add_stretch_item(source_card, demo_terminal)

        keep(
            shell_terminal,
            start_button,
            stop_button,
            clear_button,
            title_label,
            size_label,
            demo_terminal,
            replay_button,
            cursor_segmented,
            blink_switch,
        )
