"""表格页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TablePage.cpp。"""

from PySide6.QtCore import QPointF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPixmap, QStandardItem, QStandardItemModel

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

Variant = Shad.ShadButtonType.Variant
ButtonSize = Shad.ShadButtonType.Size
Icon = Shad.ShadIconType
ImageShape = Shad.ShadTableType.ImageShape


def create_item(text, alignment=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter):
    item = QStandardItem(text)
    item.setTextAlignment(alignment)
    return item


def create_image(from_color, to_color, size):
    """示例图片：按两种颜色生成对角渐变；宽高不同，用于演示按比例裁剪。"""
    image = QPixmap(size)
    painter = QPainter(image)
    gradient = QLinearGradient(QPointF(0, 0), QPointF(size.width(), size.height()))
    gradient.setColorAt(0.0, from_color)
    gradient.setColorAt(1.0, to_color)
    painter.fillRect(image.rect(), gradient)
    painter.end()
    return image


def create_image_item(text, image, description=""):
    """图片列单元格：DecorationRole 为图片，可选 DescriptionRole 为第二行说明。"""
    item = create_item(text)
    if image is not None and not image.isNull():
        item.setData(image, int(Qt.ItemDataRole.DecorationRole))
    if description:
        item.setData(description, Shad.ShadTable.DescriptionRole)
    return item


INVOICES = (
    ("INV001", "Paid", "Credit Card", "$250.00"),
    ("INV002", "Pending", "PayPal", "$150.00"),
    ("INV003", "Unpaid", "Bank Transfer", "$350.00"),
    ("INV004", "Paid", "Credit Card", "$450.00"),
    ("INV005", "Paid", "PayPal", "$550.00"),
    ("INV006", "Pending", "Bank Transfer", "$200.00"),
    ("INV007", "Unpaid", "Credit Card", "$300.00"),
)


def create_invoice_model(parent):
    model = QStandardItemModel(0, 4, parent)
    model.setHorizontalHeaderLabels(["Invoice", "Status", "Method", "Amount"])
    # 表头与单元格的 text-right 都通过 TextAlignmentRole 指定
    model.setHeaderData(
        3,
        Qt.Orientation.Horizontal,
        int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
        int(Qt.ItemDataRole.TextAlignmentRole),
    )
    medium_font = QFont()
    medium_font.setWeight(QFont.Weight.Medium)
    for invoice, status, method, amount in INVOICES:
        invoice_item = create_item(invoice)
        invoice_item.setFont(medium_font)
        model.appendRow(
            [
                invoice_item,
                create_item(status),
                create_item(method),
                create_item(amount, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
            ]
        )
    return model


PRODUCTS = (("Wireless Mouse", "$29.99"), ("Mechanical Keyboard", "$129.99"), ("USB-C Hub", "$49.99"))


class TablePage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "表格",
            "ShadTable：接受任意 QAbstractItemModel 的表格组件，对齐与字重由模型决定。",
            parent,
        )

        invoice_model = create_invoice_model(self)

        basic_card = self.add_section(
            "基础用法", "拖动表头边缘调整列宽，双击恢复；带表尾合计"
        )
        invoice_table = Shad.ShadTable(self)
        invoice_table.setModel(invoice_model)
        invoice_table.setColumnFixedWidth(0, 100)
        invoice_table.setFooterText(
            0,
            "Total",
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            3,
        )
        invoice_table.setFooterText(
            3,
            "$2,250.00",
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
        )
        invoice_table.setCaption("A list of your recent invoices.")
        basic_card.contentLayout().addWidget(invoice_table)

        select_card = self.add_section(
            "选中与复制",
            "setTextSelectable(true) 后可以拖动选中单元格，按 Ctrl+C 或用右键菜单复制；"
            "同一行的单元格用制表符分隔，可以直接粘贴到表格软件中",
        )
        select_table = Shad.ShadTable(self)
        select_table.setModel(invoice_model)
        select_table.setColumnFixedWidth(0, 100)
        select_table.setTextSelectable(True)
        copy_button = Shad.ShadButton(self)
        copy_button.setVariant(Variant.Outline)
        copy_button.setButtonSize(ButtonSize.Small)
        copy_button.setText("复制选中内容")
        copy_button.clicked.connect(select_table.copySelection)
        self.add_row(select_card, [copy_button])
        select_card.contentLayout().addWidget(select_table)

        action_card = self.add_section(
            "行操作", "setActionColumn：指定行操作列，点击可弹出菜单"
        )
        product_model = QStandardItemModel(0, 3, self)
        product_model.setHorizontalHeaderLabels(["Product", "Price", "Actions"])
        product_model.setHeaderData(
            2,
            Qt.Orientation.Horizontal,
            int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
            int(Qt.ItemDataRole.TextAlignmentRole),
        )
        medium_font = QFont()
        medium_font.setWeight(QFont.Weight.Medium)
        for product, price in PRODUCTS:
            product_item = create_item(product)
            product_item.setFont(medium_font)
            # 行操作列的按钮跟随该列的 TextAlignmentRole 靠右
            product_model.appendRow(
                [
                    product_item,
                    create_item(price),
                    create_item("", Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                ]
            )
        product_table = Shad.ShadTable(self)
        product_table.setModel(product_model)
        product_table.setActionColumn(2)
        product_menu = Shad.ShadDropdownMenu(self)
        edit_action = product_menu.addItem("编辑", Icon.Pencil)
        copy_action = product_menu.addItem("复制", Icon.Copy)
        product_menu.addSeparator()
        delete_action = product_menu.addItem("删除", Icon.Trash2)
        product_menu.setItemDestructive(delete_action, True)
        product_label = Shad.ShadLabel(self)
        product_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        # 记录弹出菜单时对应的商品名，菜单项触发时显示
        state = {"product": "", "action": None}

        def update_product_label(*_args):
            action = state["action"]
            if action is not None:
                product_label.setText("最近操作: %s %s" % (action.text(), state["product"]))
            else:
                product_label.setText("最近操作: 无")

        def on_action_requested(row, button_rect):
            state["product"] = product_model.item(row, 0).text()
            product_menu.popup(button_rect, Qt.AlignmentFlag.AlignRight)

        def on_item_triggered(action):
            state["action"] = action
            update_product_label()

        product_table.actionRequested.connect(on_action_requested)
        product_menu.itemTriggered.connect(on_item_triggered)
        update_product_label()
        action_card.contentLayout().addWidget(product_table)
        self.add_item(action_card, product_label)

        # 图片列：同一表格中 40px 圆角缩略图与 24px 圆形头像，行高按最大的图片自动计算
        image_card = self.add_section("图片列", "setColumnImage：每列单独设置图片尺寸与形状")
        goods_model = QStandardItemModel(0, 4, self)
        goods_model.setHeaderData(
            3,
            Qt.Orientation.Horizontal,
            int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
            int(Qt.ItemDataRole.TextAlignmentRole),
        )
        photo_size = QSize(240, 160)
        avatar_size = QSize(96, 96)
        goods = (
            (
                "无线鼠标",
                "SKU-1024",
                create_image(QColor(0x60, 0xA5, 0xFA), QColor(0x1E, 0x3A, 0x8A), photo_size),
                "数码旗舰店",
                create_image(QColor(0xF9, 0xA8, 0xD4), QColor(0x9D, 0x17, 0x4D), avatar_size),
                "128",
                "¥129.00",
            ),
            (
                "机械键盘",
                "SKU-2048",
                create_image(QColor(0x86, 0xEF, 0xAC), QColor(0x16, 0x65, 0x34), photo_size),
                "外设专营店",
                create_image(QColor(0xFD, 0xBA, 0x74), QColor(0x9A, 0x34, 0x12), avatar_size),
                "56",
                "¥499.00",
            ),
            (
                "USB-C 扩展坞",
                "SKU-4096",
                QPixmap(),
                "数码旗舰店",
                create_image(QColor(0xF9, 0xA8, 0xD4), QColor(0x9D, 0x17, 0x4D), avatar_size),
                "0",
                "¥259.00",
            ),
        )
        for name, sku, image, seller, avatar, stock, price in goods:
            # 第三个商品没有图片，显示占位块
            name_item = create_image_item(name, image, sku)
            seller_item = create_image_item(seller, avatar)
            goods_model.appendRow(
                [
                    name_item,
                    seller_item,
                    create_item(stock),
                    create_item(price, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                ]
            )
        goods_model.setHorizontalHeaderLabels(["商品", "卖家", "库存", "价格"])
        goods_table = Shad.ShadTable(self)
        goods_table.setModel(goods_model)
        goods_table.setColumnImage(0, QSize(40, 40), ImageShape.Rounded)
        goods_table.setColumnImage(1, QSize(24, 24), ImageShape.Circle)
        image_card.contentLayout().addWidget(goods_table)

