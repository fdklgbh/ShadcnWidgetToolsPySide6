"""空状态页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/EmptyPage.cpp。"""

from PySide6.QtGui import QStandardItemModel
from PySide6.QtWidgets import QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage, keep

Shad = load()

Icon = Shad.ShadIconType.IconName
Variant = Shad.ShadButtonType.Variant
ButtonSize = Shad.ShadButtonType.Size
BUTTON_GAP = 8 - 2 * FOCUS_RING_WIDTH


def _create_button_row(buttons, parent):
    row = QWidget(parent)
    row.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(BUTTON_GAP)
    for button in buttons:
        layout.addWidget(button)
    keep(layout)
    return row


def _create_button(variant, icon, size):
    button = Shad.ShadButton("", variant)
    button.setShadIcon(icon)
    button.setButtonSize(size)
    return button


class EmptyPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "空状态",
            "ShadEmpty：没有数据时显示的占位内容，包含媒体、标题、描述与操作区。",
            parent,
        )

        basic_card = self.add_section("基础用法", "Icon 媒体样式，操作区放置按钮")
        basic_empty = Shad.ShadEmpty(self)
        basic_empty.setShadIcon(Icon.FolderCode)
        create_project_button = _create_button(Variant.Default, Icon.None_, ButtonSize.Medium)
        import_project_button = _create_button(Variant.Outline, Icon.None_, ButtonSize.Medium)
        basic_empty.contentLayout().addWidget(
            _create_button_row([create_project_button, import_project_button], basic_empty)
        )
        learn_more_button = _create_button(Variant.Link, Icon.ArrowUpRight, ButtonSize.Small)
        basic_empty.contentLayout().addWidget(learn_more_button)
        self.add_stretch_item(basic_card, basic_empty)

        default_card = self.add_section("媒体样式", "setMediaVariant(Default)：只显示图标，没有底色")
        default_empty = Shad.ShadEmpty(self)
        default_empty.setMediaVariant(Shad.ShadEmptyType.Default)
        default_empty.setShadIcon(Icon.Inbox)
        self.add_stretch_item(default_card, default_empty)

        avatar_card = self.add_section("头像媒体", "setMediaWidget：用头像组等任意组件替换图标")
        avatar_empty = Shad.ShadEmpty(self)
        avatar_group = Shad.ShadAvatarGroup()
        avatar_group.setAvatarSize(Shad.ShadAvatarType.Large)
        for fallback in ("CN", "LR", "ER"):
            avatar_group.addAvatar(Shad.ShadAvatar(fallback, avatar_group))
        avatar_empty.setMediaWidget(avatar_group)
        invite_button = _create_button(Variant.Default, Icon.Plus, ButtonSize.Small)
        avatar_empty.contentLayout().addWidget(invite_button)
        self.add_stretch_item(avatar_card, avatar_empty)

        border_card = self.add_section("虚线边框", "setBorderVisible：显示虚线边框，用于标出空白区域")
        border_empty = Shad.ShadEmpty(self)
        border_empty.setShadIcon(Icon.CloudOff)
        border_empty.setBorderVisible(True)
        upload_button = _create_button(Variant.Outline, Icon.None_, ButtonSize.Small)
        border_empty.contentLayout().addWidget(upload_button)
        self.add_stretch_item(border_card, border_empty)

        link_card = self.add_section(
            "描述中的链接", "描述支持 <a> 链接，悬停时变色，点击时发出 linkActivated"
        )
        link_empty = Shad.ShadEmpty(self)
        link_empty.setShadIcon(Icon.SearchX)
        self.add_stretch_item(link_card, link_empty)
        link_result_label = Shad.ShadLabel(self)
        link_result_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        self.add_item(link_card, link_result_label)
        link_state = {"link": ""}

        def update_link_result():
            link = link_state["link"]
            link_result_label.setText(
                "尚未点击链接" if not link else "点击了链接：%s" % link
            )

        def on_link_activated(link):
            link_state["link"] = link
            update_link_result()

        link_empty.linkActivated.connect(on_link_activated)

        table_card = self.add_section("表格中的空数据", "表格没有数据行时，在表头下方显示空状态")
        table_container = QWidget(self)
        table_layout = QVBoxLayout(table_container)
        table_layout.setContentsMargins(0, 0, 0, 0)
        table_layout.setSpacing(0)
        invoice_model = QStandardItemModel(0, 4, table_container)
        invoice_table = Shad.ShadTable(table_container)
        invoice_table.setModel(invoice_model)
        table_layout.addWidget(invoice_table)
        table_empty = Shad.ShadEmpty(table_container)
        table_empty.setMediaVariant(Shad.ShadEmptyType.Default)
        table_empty.setShadIcon(Icon.FileX)
        table_layout.addWidget(table_empty)
        keep(table_layout)
        self.add_stretch_item(table_card, table_container)

        basic_empty.setTitle("暂无项目")
        basic_empty.setDescription("你还没有创建任何项目。创建第一个项目即可开始使用。")
        create_project_button.setText("创建项目")
        import_project_button.setText("导入项目")
        learn_more_button.setText("了解更多")
        default_empty.setTitle("暂无消息")
        default_empty.setDescription("收到的新消息会显示在这里。")
        avatar_empty.setTitle("暂无团队成员")
        avatar_empty.setDescription("邀请团队成员一起协作这个项目。")
        invite_button.setText("邀请成员")
        border_empty.setTitle("云存储为空")
        border_empty.setDescription("上传文件到云存储后，即可在任何设备上访问。")
        upload_button.setText("上传文件")
        link_empty.setTitle("未找到结果")
        link_empty.setDescription(
            '没有符合条件的结果。试试调整筛选条件，或<a href="#help">查看帮助</a>。'
        )
        invoice_model.setHorizontalHeaderLabels(["发票", "状态", "付款方式", "金额"])
        table_empty.setTitle("暂无发票")
        table_empty.setDescription("创建发票后会显示在这里。")
        update_link_result()
