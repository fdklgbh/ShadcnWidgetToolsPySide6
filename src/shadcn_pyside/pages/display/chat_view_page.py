"""聊天页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ChatViewPage.cpp。"""

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, hbox

Shad = load()

kChatViewHeight = 360
kInputSpacing = 8
kThinkingDelayMs = 600
kStreamIntervalMs = 40
kStreamChunkSize = 3


def setup_avatar(bubble):
    """对应 setupAvatar：User 用 CN，其它用 AI。"""
    bubble.avatar().setFallbackText("CN" if bubble.getRole() == Shad.ShadChatType.Role.User else "AI")


def create_bubble(role, parent):
    bubble = Shad.ShadChatBubble(parent)
    bubble.setRole(role)
    setup_avatar(bubble)
    return bubble


def reply_markdown(prompt):
    return (
        "收到你的消息：**" + prompt + "**\n\n"
        "这是一条模拟的流式回复，每隔几十毫秒追加一段文字：\n\n"
        "1. 先加入 Pending 状态的空气泡，显示加载指示\n"
        "2. 再用 `appendText` 逐段追加 Markdown 文字\n"
        "3. 全部追加完后把状态设为 Normal\n\n"
        "停在底部时列表自动跟随新内容，向上滚动后暂停跟随。"
    )


def stream_reply(chat_view, prompt):
    """对应 streamReply：Pending 空气泡 + 定时器逐段追加 Markdown。"""
    reply = chat_view.addMessage(Shad.ShadChatType.Role.Assistant, "", Shad.ShadChatType.Format.Markdown)
    setup_avatar(reply)
    reply.setStatus(Shad.ShadChatType.Status.Pending)
    timer = QTimer(reply)
    timer.setInterval(kStreamIntervalMs)
    text = reply_markdown(prompt)
    state = {"offset": 0}

    def on_timeout():
        offset = state["offset"]
        reply.appendText(text[offset : offset + kStreamChunkSize])
        offset += kStreamChunkSize
        state["offset"] = offset
        if offset >= len(text):
            timer.stop()
            timer.deleteLater()
            reply.setStatus(Shad.ShadChatType.Status.Normal)

    timer.timeout.connect(on_timeout)
    QTimer.singleShot(kThinkingDelayMs, timer.start)


class ChatViewPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "聊天",
            "ShadChatBubble 与 ShadChatView：聊天消息气泡与可自动跟随的消息列表。",
            parent,
        )

        # 气泡
        bubble_card = self.add_section(
            "气泡",
            "User 靠结束侧，Assistant 靠起始侧，System 为居中的弱化小字；可显示名称与时间、加载中、发送失败与 Markdown 内容",
        )
        system_bubble = create_bubble(Shad.ShadChatType.Role.System, self)
        system_bubble.setText("今天 10:24")
        user_bubble = create_bubble(Shad.ShadChatType.Role.User, self)
        user_bubble.setTimeText("10:24")
        user_bubble.setName("我")
        user_bubble.setText("你好，能帮我写一个 Qt 定时器的例子吗？")
        assistant_bubble = create_bubble(Shad.ShadChatType.Role.Assistant, self)
        assistant_bubble.setTimeText("10:25")
        assistant_bubble.setName("助手")
        assistant_bubble.setText("当然可以，先说明思路，再给出完整代码。")
        pending_bubble = create_bubble(Shad.ShadChatType.Role.Assistant, self)
        pending_bubble.setStatus(Shad.ShadChatType.Status.Pending)
        failed_bubble = create_bubble(Shad.ShadChatType.Role.User, self)
        failed_bubble.setStatus(Shad.ShadChatType.Status.Failed)
        failed_bubble.setText("这条消息没有发送成功")
        markdown_bubble = create_bubble(Shad.ShadChatType.Role.Assistant, self)
        markdown_bubble.setFormat(Shad.ShadChatType.Format.Markdown)
        markdown_bubble.setText(
            "支持 **Markdown**：\n\n"
            "- 列表与 `行内代码`\n"
            "- [链接](https://ui.shadcn.com)\n\n"
            "```cpp\n"
            "QTimer::singleShot(1000, [] { qDebug() << \"done\"; });\n"
            "```"
        )
        for bubble in [
            system_bubble,
            user_bubble,
            assistant_bubble,
            pending_bubble,
            failed_bubble,
            markdown_bubble,
        ]:
            self.add_stretch_item(bubble_card, bubble)

        # 消息列表
        chat_card = self.add_section(
            "消息列表",
            "停在底部时自动跟随新内容，向上滚动后暂停跟随；发送后模拟一条流式 Markdown 回复",
        )
        chat_view = Shad.ShadChatView(self)
        chat_view.setFixedHeight(kChatViewHeight)
        chat_view.setEmptyText("发送一条消息开始对话")
        chat_view.addMessage(Shad.ShadChatType.Role.System, "对话已开始")
        setup_avatar(chat_view.addMessage(Shad.ShadChatType.Role.User, "ShadChatView 适合用来做什么？"))
        setup_avatar(
            chat_view.addMessage(
                Shad.ShadChatType.Role.Assistant,
                "适合展示**聊天记录**和 **AI 对话**：\n\n"
                "- 消息之间自动留出间距\n"
                "- 停在底部时新内容自动跟随\n"
                "- 回复可以用 Markdown 流式输出",
                Shad.ShadChatType.Format.Markdown,
            )
        )

        message_input = Shad.ShadInput(self)
        message_input.setPlaceholderText("输入消息，按回车发送")
        send_button = Shad.ShadButton(self)
        send_button.setText("发送")
        input_row = QWidget(self)
        input_layout = hbox(spacing=kInputSpacing, margins=(0, 0, 0, 0))
        input_layout.addWidget(message_input, 1)
        input_layout.addWidget(send_button)
        input_row.setLayout(input_layout)

        def send_message():
            text = message_input.text().strip()
            if not text:
                return
            message_input.clear()
            setup_avatar(chat_view.addMessage(Shad.ShadChatType.Role.User, text))
            stream_reply(chat_view, text)

        send_button.clicked.connect(send_message)
        message_input.returnPressed.connect(send_message)

        clear_button = Shad.ShadButton(self)
        clear_button.setVariant(Shad.ShadButtonType.Outline)
        clear_button.setText("清空")
        clear_button.clicked.connect(chat_view.clear)
        count_label = Shad.ShadLabel(self)
        count_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_count_label():
            count_label.setText("共 %d 条消息" % chat_view.count())

        update_count_label()
        chat_view.countChanged.connect(update_count_label)

        self.add_stretch_item(chat_card, chat_view)
        self.add_stretch_item(chat_card, input_row)
        self.add_row(chat_card, [clear_button, count_label])
