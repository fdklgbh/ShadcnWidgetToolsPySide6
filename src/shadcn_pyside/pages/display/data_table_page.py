"""数据表格页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/DataTablePage.cpp。"""

from PySide6.QtCore import QLocale, QSize, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPixmap, QStandardItem, QStandardItemModel

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

Outline = Shad.ShadButtonType.Variant.Outline
ButtonSize = Shad.ShadButtonType.Size
Icon = Shad.ShadIconType
ImageShape = Shad.ShadTableType.ImageShape

# 源模型的列
StatusColumn = 0
EmailColumn = 1
AmountColumn = 2

# 排序使用 Qt::UserRole：邮箱按小写排序，金额按数值排序
kSortRole = int(Qt.ItemDataRole.UserRole)
# 付款 ID 不显示，保存在第一列的 Qt::UserRole + 1 中
kPaymentIdRole = int(Qt.ItemDataRole.UserRole) + 1
# 生成头像的边长，表格中按 32px 缩放
kAvatarImageSize = 96

PAYMENTS = (
    ("m5gr84i9", 316, "success", "ken99@example.com"),
    ("3u1reuv4", 242, "success", "Abe45@example.com"),
    ("derv1ws0", 837, "processing", "Monserrat44@example.com"),
    ("5kma53ae", 874, "success", "Silas22@example.com"),
    ("bhqecj4p", 721, "failed", "carmella@example.com"),
    ("p9xk2l7d", 129, "pending", "olivia.martin@example.com"),
    ("a7ty3mq1", 560, "success", "jackson.lee@example.com"),
    ("c2nv8bz5", 45, "failed", "isabella.nguyen@example.com"),
    ("q8we4rt6", 999, "processing", "william.kim@example.com"),
    ("z1lo9pm3", 380, "success", "sofia.davis@example.com"),
    ("h6jk2nb8", 215, "pending", "liam.johnson@example.com"),
    ("t4ys7vc0", 672, "success", "emma.brown@example.com"),
    ("e3ui5op2", 88, "failed", "noah.wilson@example.com"),
    ("r7df1gh4", 431, "processing", "ava.taylor@example.com"),
    ("y5bn3mk9", 750, "success", "lucas.anderson@example.com"),
    ("u2cx6za1", 199, "pending", "mia.thomas@example.com"),
    ("i9qw8er3", 523, "success", "ethan.moore@example.com"),
    ("o4as2df6", 64, "failed", "amelia.jackson@example.com"),
    ("k8gh5jl2", 915, "success", "logan.white@example.com"),
    ("n1vb7cx4", 307, "processing", "harper.harris@example.com"),
    ("w6er9ty1", 482, "success", "elijah.clark@example.com"),
    ("s3df8gh5", 156, "pending", "evelyn.lewis@example.com"),
)

MEMBERS = (
    ("陈娜", "chen.na@example.com", "设计", QColor(0x3B, 0x82, 0xF6)),
    ("李瑞", "li.rui@example.com", "前端", QColor(0xEC, 0x48, 0x99)),
    ("王悦", "wang.yue@example.com", "后端", QColor(0x22, 0xC5, 0x5E)),
    ("张一", "zhang.yi@example.com", "产品", QColor(0xF9, 0x73, 0x16)),
    ("刘洋", "liu.yang@example.com", "测试", QColor(0x8B, 0x5C, 0xF6)),
    ("赵敏", "zhao.min@example.com", "运营", QColor(0x14, 0xB8, 0xA6)),
    ("孙磊", "", "实习", QColor()),
)


def create_avatar(name, color):
    """示例头像：纯色背景上写姓名的第一个字。"""
    avatar = QPixmap(kAvatarImageSize, kAvatarImageSize)
    avatar.fill(color)
    painter = QPainter(avatar)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    font = QFont(painter.font())
    font.setPixelSize(kAvatarImageSize // 2)
    font.setWeight(QFont.Weight.Medium)
    painter.setFont(font)
    painter.setPen(QColor(Qt.GlobalColor.white))
    painter.drawText(avatar.rect(), int(Qt.AlignmentFlag.AlignCenter), name[:1])
    painter.end()
    return avatar


def create_payment_model(parent):
    model = QStandardItemModel(0, 3, parent)
    model.setHorizontalHeaderLabels(["Status", "Email", "Amount"])
    # 金额列表头与单元格右对齐（text-right）
    model.setHeaderData(
        AmountColumn,
        Qt.Orientation.Horizontal,
        int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
        int(Qt.ItemDataRole.TextAlignmentRole),
    )
    us_locale = QLocale(QLocale.Language.English, QLocale.Country.UnitedStates)
    medium_font = QFont()
    medium_font.setWeight(QFont.Weight.Medium)
    for payment_id, amount, status, email in PAYMENTS:
        # 状态首字母大写（对应 capitalize）
        status_text = status[:1].upper() + status[1:]
        status_item = QStandardItem(status_text)
        status_item.setData(status, kSortRole)
        status_item.setData(payment_id, kPaymentIdRole)
        email_item = QStandardItem(email)
        email_item.setData(email.lower(), kSortRole)
        # 金额按 en-US 货币格式显示，右对齐并加粗（text-right font-medium）
        amount_item = QStandardItem(us_locale.toCurrencyString(amount, "$"))
        amount_item.setData(amount, kSortRole)
        amount_item.setTextAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        amount_item.setFont(medium_font)
        model.appendRow([status_item, email_item, amount_item])
    return model


def create_member_model(parent):
    model = QStandardItemModel(0, 2, parent)
    model.setHorizontalHeaderLabels(["成员", "角色"])
    for name, email, role, color in MEMBERS:
        member_item = QStandardItem()
        if email:
            member_item.setData(email, Shad.ShadTable.DescriptionRole)
        role_item = QStandardItem()
        model.appendRow([member_item, role_item])
    # 按源模型行号原地更新姓名、角色与头像，排序、筛选、分页与选中状态保留
    for row, (name, email, role, color) in enumerate(MEMBERS):
        member_item = model.item(row, 0)
        member_item.setText(name)
        member_item.setData(name, kSortRole)
        # 最后一位成员没有头像，显示占位块
        if color.isValid():
            member_item.setData(create_avatar(name, color), int(Qt.ItemDataRole.DecorationRole))
        role_item = model.item(row, 1)
        role_item.setText(role)
        role_item.setData(role, kSortRole)
    return model


class DataTablePage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "数据表格",
            "ShadDataTable：基于 ShadTable 的数据表格，支持筛选、排序、行选择与分页。",
            parent,
        )

        payment_model = create_payment_model(self)

        table_card = self.add_section(
            "付款记录",
            "支持筛选、排序、列显示、行选择、分页、调整列宽与选中单元格复制",
        )
        data_table = Shad.ShadDataTable(self)
        data_table.setSourceModel(payment_model)
        data_table.setTextSelectable(True)
        data_table.setFilterColumn(EmailColumn)
        data_table.setFilterPlaceholderText("Filter emails...")
        data_table.setSortRole(kSortRole)
        data_table.setColumnSortable(EmailColumn, True)
        data_table.setColumnSortable(AmountColumn, True)
        data_table.setColumnHideable(StatusColumn, True)
        data_table.setColumnHideable(EmailColumn, True)
        data_table.setColumnHideable(AmountColumn, True)
        data_table.setSelectionEnabled(True)

        # 最近一次行操作，切换语言时据此重新生成提示文字
        action_label = Shad.ShadLabel(self)
        action_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        last_action = {"action": "none", "detail": ""}

        def update_action_label():
            action = last_action["action"]
            detail = last_action["detail"]
            if action == "copy_id":
                action_label.setText("最近操作: 已复制付款 ID %s" % detail)
            elif action == "view_customer":
                action_label.setText("最近操作: 查看客户 %s" % detail)
            elif action == "view_details":
                action_label.setText("最近操作: 查看付款详情 %s" % detail)
            else:
                action_label.setText("最近操作: 无")

        def record_row_action(action):
            row = data_table.getActionRow()
            if row < 0:
                return
            if action == "copy_id":
                payment_id = payment_model.item(row, StatusColumn).data(kPaymentIdRole)
                QGuiApplication.clipboard().setText(payment_id)
                last_action["detail"] = payment_id
            else:
                last_action["detail"] = payment_model.item(row, EmailColumn).text()
            last_action["action"] = action
            update_action_label()

        # 行操作菜单，对应示例中的 Actions / Copy payment ID / View customer / View payment details
        action_menu = Shad.ShadDropdownMenu(self)
        action_menu.addLabel("操作")
        copy_action = action_menu.addItem("复制付款 ID")
        action_menu.addSeparator()
        customer_action = action_menu.addItem("查看客户")
        details_action = action_menu.addItem("查看付款详情")
        copy_action.triggered.connect(lambda: record_row_action("copy_id"))
        customer_action.triggered.connect(lambda: record_row_action("view_customer"))
        details_action.triggered.connect(lambda: record_row_action("view_details"))
        data_table.setRowActionMenu(action_menu)
        update_action_label()

        # 拖动过的列恢复为自动宽度
        reset_width_button = Shad.ShadButton("", Outline, self)
        reset_width_button.setText("重置列宽")
        reset_width_button.setButtonSize(ButtonSize.Small)
        reset_width_button.setShadIcon(Icon.RotateCcw)
        reset_width_button.clicked.connect(data_table.resetColumnWidths)

        table_card.contentLayout().addWidget(data_table)
        self.add_row(table_card, [reset_width_button, action_label])

        # 头像列：32px 圆形头像 + 姓名，第二行为邮箱
        member_model = create_member_model(self)
        avatar_card = self.add_section(
            "头像列", "setColumnImage 设为圆形头像，DescriptionRole 显示第二行"
        )
        member_table = Shad.ShadDataTable(self)
        member_table.setSourceModel(member_model)
        member_table.setFilterColumn(0)
        member_table.setFilterPlaceholderText("筛选成员...")
        member_table.setSortRole(kSortRole)
        member_table.setColumnSortable(0, True)
        member_table.setColumnImage(0, QSize(32, 32), ImageShape.Circle)
        member_table.setPageSize(5)
        avatar_card.contentLayout().addWidget(member_table)

