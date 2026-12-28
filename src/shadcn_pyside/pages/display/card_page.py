"""卡片页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/CardPage.cpp。"""

from PySide6.QtWidgets import QSizePolicy

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage, vbox, add_layout

Shad = load()


class CardPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("卡片", "ShadCard：由标题区、内容区与底部区组成的卡片容器。", parent)
        demo_card = self.add_section("登录卡片", "包含标题、操作、内容与底部四个部分")

        login_card = Shad.ShadCard()
        login_card.setFixedWidth(400)
        sign_up_button = Shad.ShadButton("注册", Shad.ShadButtonType.Link)
        login_card.setHeaderAction(sign_up_button)

        content_layout = login_card.contentLayout()
        # 字段之间 gap-6，标签与输入框之间 gap-2，均扣除输入框 3px 焦点环边距
        content_layout.setSpacing(24 - 2 * FOCUS_RING_WIDTH)

        email_label = Shad.ShadLabel()
        email_label.setText("邮箱")
        email_label.setContentsMargins(FOCUS_RING_WIDTH, 0, FOCUS_RING_WIDTH, 0)
        email_input = Shad.ShadInput()
        email_input.setPlaceholderText("m@example.com")
        email_label.setBuddy(email_input)

        password_label = Shad.ShadLabel()
        password_label.setText("密码")
        password_label.setContentsMargins(FOCUS_RING_WIDTH, 0, FOCUS_RING_WIDTH, 0)
        password_input = Shad.ShadInput()
        password_input.setTrailingAction(Shad.ShadInputType.PasswordToggleAction)
        password_label.setBuddy(password_input)

        add_layout(content_layout, vbox([email_label, email_input], spacing=8 - FOCUS_RING_WIDTH))
        add_layout(content_layout, vbox([password_label, password_input], spacing=8 - FOCUS_RING_WIDTH))

        footer_layout = login_card.footerLayout()
        footer_layout.setSpacing(8 - 2 * FOCUS_RING_WIDTH)
        login_button = Shad.ShadButton("登录", Shad.ShadButtonType.Default)
        login_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        google_button = Shad.ShadButton("使用 Google 登录", Shad.ShadButtonType.Outline)
        google_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        footer_layout.addWidget(login_button)
        footer_layout.addWidget(google_button)

        login_card.setTitle("登录你的账号")
        login_card.setDescription("在下方输入邮箱以登录账号")

        self.add_item(demo_card, login_card)
