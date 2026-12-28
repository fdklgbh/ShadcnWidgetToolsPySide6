"""列表项页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ItemPage.cpp。

已知差异：
- C++ 用 ExampleI18n::bind 在切换语言时刷新文字，Python 版按 PORTING.md 约定直接写死中文，
  因此「可点击」区块的 clickResult 只在点击时更新，没有切换语言后重新生成的能力。
- C++ 的匿名命名空间助手函数（createMutedText / createGroup / appendItem /
  createActionButton / createImage / createVariantGroup）改成模块级私有函数，逻辑与数值一致。
"""

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

Icon = Shad.ShadIconType.IconName
Variant = Shad.ShadItemType.Variant
Size = Shad.ShadItemType.Size
ButtonVariant = Shad.ShadButtonType.Variant
ButtonSize = Shad.ShadButtonType.Size

# 生成图片的边长，媒体区按屏幕缩放比例从中缩小
IMAGE_SIZE = 80


def create_muted_text(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


def create_group(parent):
    return Shad.ShadItemGroup(parent)


def append_item(group, variant, size, title, description=None):
    """添加到分组末尾的列表项；description 为 None 时不显示描述。"""
    item = Shad.ShadItem(group)
    item.setVariant(variant)
    item.setSize(size)
    item.setTitle(title)
    item.setDescription(description or "")
    group.addItem(item)
    return item


def create_action_button(text, variant, parent):
    """操作区按钮，对应示例中的 size="sm"。"""
    button = Shad.ShadButton("", variant, parent)
    button.setButtonSize(ButtonSize.Small)
    button.setText(text)
    return button


def create_image(from_color, to_color):
    """示例用的图片：没有使用网络图片，按两种颜色生成渐变。"""
    image = QPixmap(IMAGE_SIZE, IMAGE_SIZE)
    image.fill(QColor(0, 0, 0, 0))
    painter = QPainter(image)
    gradient = QLinearGradient(QPointF(0, 0), QPointF(IMAGE_SIZE, IMAGE_SIZE))
    gradient.setColorAt(0.0, from_color)
    gradient.setColorAt(1.0, to_color)
    painter.fillRect(image.rect(), gradient)
    painter.end()
    return image


def create_variant_group(variant, parent):
    """一种样式的常见组合：仅标题、标题 + 描述、标题 + 描述 + 按钮、
    图标 + 标题 + 描述 + 按钮、多个操作。"""
    group = create_group(parent)
    append_item(group, variant, Size.Medium, "仅标题")
    append_item(group, variant, Size.Medium, "标题 + 描述", "描述文字用于补充更多上下文信息。")
    button_item = append_item(
        group, variant, Size.Medium, "标题 + 描述 + 按钮", "这一项包含标题、描述和一个操作按钮。"
    )
    button_item_action = Shad.ShadButton("", ButtonVariant.Outline, button_item)
    button_item_action.setText("操作")
    button_item.addActionWidget(button_item_action)
    media_item = append_item(
        group,
        variant,
        Size.Medium,
        "图标 + 标题 + 描述 + 按钮",
        "完整的列表项：媒体、标题、描述和操作按钮。描述最多显示两行，超出部分在第二行末尾省略。",
    )
    media_item.setMediaIcon(Icon.Inbox)
    media_item.addActionWidget(create_action_button("操作", ButtonVariant.Default, media_item))
    actions_item = append_item(group, variant, Size.Medium, "多个操作", "操作区可以放多个按钮。")
    actions_item.addActionWidget(create_action_button("取消", ButtonVariant.Outline, actions_item))
    actions_item.addActionWidget(create_action_button("确认", ButtonVariant.Default, actions_item))
    return group


class ItemPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "列表项",
            "ShadItem / ShadItemGroup：由媒体区、标题与描述、操作区组成的列表项，可分组排列。",
            parent,
        )

        # 三种样式
        default_card = self.add_section("默认样式", "没有边框与背景，带图标与操作按钮")
        self.add_stretch_item(default_card, create_variant_group(Variant.Default, self))

        outline_card = self.add_section("描边样式", "Outline 变体，带边框")
        self.add_stretch_item(outline_card, create_variant_group(Variant.Outline, self))

        muted_card = self.add_section("柔和样式", "Muted 变体，带柔和背景")
        self.add_stretch_item(muted_card, create_variant_group(Variant.Muted, self))

        # 三种尺寸
        size_card = self.add_section("尺寸", "三种尺寸，内边距与间距逐级缩小")
        size_group = create_group(self)
        sizes = (
            (Size.Medium, "默认尺寸"),
            (Size.Small, "小尺寸"),
            (Size.ExtraSmall, "超小尺寸"),
        )
        for size, title in sizes:
            item = append_item(size_group, Variant.Outline, size, title, "图标、标题、描述和操作按钮。")
            item.setMediaIcon(Icon.Inbox)
            item.addActionWidget(create_action_button("操作", ButtonVariant.Outline, item))
        self.add_stretch_item(size_card, size_group)

        # 图片媒体
        image_card = self.add_section("图片媒体", "媒体区显示圆角正方形图片")
        image_group = create_group(self)
        project_item = append_item(
            image_group, Variant.Outline, Size.Medium, "项目面板", "项目设置与配置概览。"
        )
        project_item.setMediaPixmap(create_image(QColor(0x60, 0xA5, 0xFA), QColor(0x1E, 0x3A, 0x8A)))
        document_item = append_item(
            image_group, Variant.Outline, Size.Small, "文档", "显示元数据的文档。"
        )
        document_item.setMediaPixmap(create_image(QColor(0xF9, 0xA8, 0xD4), QColor(0x9D, 0x17, 0x4D)))
        document_item.addActionWidget(create_action_button("查看", ButtonVariant.Outline, document_item))
        file_item = append_item(
            image_group, Variant.Outline, Size.ExtraSmall, "附件", "包含图片、标题、描述和下载按钮。"
        )
        file_item.setMediaPixmap(create_image(QColor(0x86, 0xEF, 0xAC), QColor(0x16, 0x65, 0x34)))
        file_item.addActionWidget(create_action_button("下载", ButtonVariant.Default, file_item))
        self.add_stretch_item(image_card, image_group)

        # 头像媒体
        avatar_card = self.add_section("头像媒体", "媒体区放入任意组件，例如头像或头像组")
        avatar_group = create_group(self)
        member_item = append_item(
            avatar_group, Variant.Outline, Size.Medium, "陈娜", "设计负责人，2 小时前活跃"
        )
        member_item.setMediaWidget(Shad.ShadAvatar("CN", member_item))
        member_item.addActionWidget(create_action_button("发消息", ButtonVariant.Outline, member_item))
        team_item = append_item(
            avatar_group, Variant.Outline, Size.Medium, "还没有团队成员", "邀请团队成员一起协作这个项目。"
        )
        avatars = Shad.ShadAvatarGroup(team_item)
        for fallback in ("CN", "LR", "ER"):
            avatars.addAvatar(Shad.ShadAvatar(fallback, avatars))
        team_item.setMediaWidget(avatars)
        team_item.addActionWidget(create_action_button("邀请", ButtonVariant.Default, team_item))
        self.add_stretch_item(avatar_card, avatar_group)

        # 可点击
        clickable_card = self.add_section(
            "可点击", "setClickable(true)：作为链接使用，单击发出 clicked"
        )
        clickable_group = create_group(self)
        click_result = create_muted_text(self)
        title_link = append_item(clickable_group, Variant.Default, Size.Medium, "仅标题")
        description_link = append_item(
            clickable_group,
            Variant.Default,
            Size.Medium,
            "标题 + 描述",
            "可点击的列表项，包含标题和描述。",
        )
        media_link = append_item(
            clickable_group, Variant.Default, Size.Medium, "图标 + 标题 + 描述", "完整的可点击列表项。"
        )
        media_link.setMediaIcon(Icon.Inbox)
        action_link = append_item(
            clickable_group, Variant.Default, Size.Medium, "带操作", "可点击的列表项也可以有操作按钮。"
        )
        share_button = create_action_button("分享", ButtonVariant.Outline, action_link)
        action_link.addActionWidget(share_button)
        click_result.setText("点击任意一行")

        def bind_click(item):
            """对应 C++ 里先绑定后刷新的 clickText：点击后按该项标题重写结果文字。"""

            def on_clicked(*_args):
                click_result.setText("点击了：%s" % item.getTitle())

            item.setClickable(True)
            item.clicked.connect(on_clicked)

        for item in (title_link, description_link, media_link, action_link):
            bind_click(item)

        def on_share_clicked(*_args):
            click_result.setText("点击了：分享按钮")

        share_button.clicked.connect(on_share_clicked)
        self.add_stretch_item(clickable_card, clickable_group)
        self.add_item(clickable_card, click_result)

        # 分组与分隔线
        separator_card = self.add_section("分组与分隔线", "纵向排列多个列表项，并插入分隔线")
        mail_group = create_group(self)
        mailboxes = (
            (Icon.Inbox, "收件箱", "查看所有收到的消息。"),
            (Icon.Send, "已发送", "查看所有已发送的消息。"),
            (Icon.FileText, "草稿", "查看所有草稿。"),
            (Icon.Archive, "归档", "查看已归档的消息。"),
        )
        for index, (icon, title, description) in enumerate(mailboxes):
            if index > 0:
                mail_group.addSeparator()
            item = append_item(mail_group, Variant.Outline, Size.Medium, title, description)
            item.setMediaIcon(icon)
        self.add_stretch_item(separator_card, mail_group)

        # 页眉与页脚
        edge_card = self.add_section("页眉与页脚", "在主行上方或下方添加文字或任意组件")
        edge_group = create_group(self)
        header_item = append_item(
            edge_group,
            Variant.Default,
            Size.Medium,
            "组件库",
            "一套可复用的界面组件，用于构建风格一致的界面。",
        )
        header_item.setHeaderText("设计系统")
        footer_item = append_item(
            edge_group, Variant.Outline, Size.Medium, "第四季度报告", "第四季度的收入、支出与增长指标概览。"
        )
        footer_item.setFooterText("2 小时前更新")
        both_item = append_item(
            edge_group, Variant.Muted, Size.Medium, "网站改版", "按现代设计原则全面改版公司网站，提升用户体验。"
        )
        both_item.setHeaderText("团队项目")
        both_item.setFooterText("5 分钟前更新")
        self.add_stretch_item(edge_card, edge_group)

        # RTL
        rtl_card = self.add_section("RTL", "从右到左布局时媒体区与操作区左右对调")
        rtl_group = create_group(self)
        rtl_group.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        rtl_item = append_item(
            rtl_group, Variant.Outline, Size.Medium, "收件箱", "查看所有收到的消息。"
        )
        rtl_item.setMediaIcon(Icon.Inbox)
        rtl_item.addActionWidget(create_action_button("打开", ButtonVariant.Outline, rtl_item))
        rtl_link = append_item(
            rtl_group, Variant.Muted, Size.Small, "可点击的列表项", "悬停与焦点环同样适用。"
        )
        rtl_link.setClickable(True)
        self.add_stretch_item(rtl_card, rtl_group)
