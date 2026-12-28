"""描述列表页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/DescriptionsPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

Icon = Shad.ShadIconType.IconName
Color = Shad.ShadThemeType.ThemeColor
ItemLayout = Shad.ShadDescriptionsType.Layout
DescriptionsSize = Shad.ShadDescriptionsType.Size
BadgeVariant = Shad.ShadBadgeType.Variant
ButtonVariant = Shad.ShadButtonType.Variant
ButtonSize = Shad.ShadButtonType.Size
ToggleVariant = Shad.ShadToggleType.Variant
ToggleSize = Shad.ShadToggleType.Size
ToggleSelection = Shad.ShadToggleGroupType.SelectionMode

# 尺寸与列数示例的默认值
kDefaultSizeIndex = 1
kDefaultColumnCount = 3
kMaxColumnCount = 4


def add_text_item(descriptions, label, text, span=1):
    """对应 C++ 的 addTextItem：添加一项文字。"""
    return descriptions.addItem(label, text, span)


def add_widget_item(descriptions, label, content, span=1):
    """对应 C++ 的 addWidgetItem：添加一项组件。"""
    return descriptions.addItem(label, content, span)


def create_caption(text, parent):
    label = Shad.ShadLabel(parent)
    label.setText(text)
    keep(label)
    return label


def create_toggle_group(texts, parent):
    group = Shad.ShadToggleGroup(ToggleSelection.Single, parent)
    group.setVariant(ToggleVariant.Outline)
    group.setToggleSize(ToggleSize.Small)
    for text in texts:
        group.addItem(text)
    keep(group)
    return group


class DescriptionsPage(ExamplePage):
    """ShadDescriptions 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "描述列表",
            "ShadDescriptions：键值对按列网格排列，支持跨列、带边框与纵向排列，内容可以是文字或任意组件。",
            parent,
        )

        self._build_basic()
        self._build_bordered()
        self._build_vertical()
        self._build_size()

    # ---- 基础用法 ----
    def _build_basic(self):
        card = self.add_section(
            "基础用法",
            "3 列排列，标题行结束侧放置操作按钮；最后一项跨 2 列",
        )
        descriptions = Shad.ShadDescriptions(self)
        edit_button = Shad.ShadButton(self)
        edit_button.setVariant(ButtonVariant.Outline)
        edit_button.setButtonSize(ButtonSize.Small)
        edit_button.setShadIcon(Icon.Pencil)
        edit_button.setText("编辑")
        keep(descriptions, edit_button)

        descriptions.setTitle("用户信息")
        descriptions.setExtra(edit_button)
        add_text_item(descriptions, "姓名", "陈怡君")
        add_text_item(descriptions, "手机号码", "0912-345-678")
        add_text_item(descriptions, "居住地", "台北市")
        add_text_item(descriptions, "电子邮件", "yijun.chen@example.com")
        add_text_item(descriptions, "地址", "台北市大安区忠孝东路四段 100 号 8 楼", 2)
        self.add_stretch_item(card, descriptions)

    # ---- 带边框 ----
    def _build_bordered(self):
        card = self.add_section(
            "带边框",
            "setBordered(true)：标签格带底色，单元格之间有分隔线；状态使用 ShadBadge，收货地址与备注跨 3 列",
        )
        descriptions = Shad.ShadDescriptions(self)
        descriptions.setBordered(True)
        descriptions.setTitle("订单详情")
        keep(descriptions)

        add_text_item(descriptions, "订单编号", "SO-20261031-0042")
        status_badge = Shad.ShadBadge(self)
        status_badge.setVariant(BadgeVariant.Default)
        status_badge.setText("已付款")
        keep(status_badge)
        add_widget_item(descriptions, "状态", status_badge)
        add_text_item(descriptions, "创建时间", "2026-10-31 14:32")
        add_text_item(descriptions, "付款方式", "信用卡")
        add_text_item(descriptions, "金额", "NT$ 3,280")
        add_text_item(descriptions, "配送方式", "宅配")
        add_text_item(
            descriptions, "收货地址", "台北市大安区忠孝东路四段 100 号 8 楼\n陈怡君 0912-345-678", 3
        )
        add_text_item(descriptions, "备注", "请于平日晚上六点后送达，送达前请先来电。", 3)
        self.add_stretch_item(card, descriptions)

    # ---- 纵向排列 ----
    def _build_vertical(self):
        card = self.add_section(
            "纵向排列",
            "setItemLayout(Vertical)：标签在上、内容在下；带边框时标签行与内容行交替",
        )
        server_descriptions = Shad.ShadDescriptions(self)
        server_descriptions.setItemLayout(ItemLayout.Vertical)
        server_descriptions.setBordered(True)
        server_descriptions.setTitle("服务器信息")
        keep(server_descriptions)

        add_text_item(server_descriptions, "主机名称", "web-01")
        add_text_item(server_descriptions, "IP 地址", "10.0.12.34")
        add_text_item(server_descriptions, "机房", "台北")
        add_text_item(server_descriptions, "处理器", "8 核")
        add_text_item(server_descriptions, "内存", "32 GB")
        add_text_item(server_descriptions, "磁盘", "512 GB SSD")
        self.add_stretch_item(card, server_descriptions)

        plain_descriptions = Shad.ShadDescriptions(self)
        plain_descriptions.setItemLayout(ItemLayout.Vertical)
        keep(plain_descriptions)

        add_text_item(plain_descriptions, "项目名称", "官网改版")
        add_text_item(plain_descriptions, "负责人", "林志豪")
        add_text_item(plain_descriptions, "截止日期", "2026-12-15")
        self.add_stretch_item(card, plain_descriptions)

    # ---- 尺寸与列数 ----
    def _build_size(self):
        card = self.add_section(
            "尺寸与列数",
            "setDescriptionsSize 切换 Small 与 Medium，setColumnCount 设置 1 到 4 列",
        )
        size_group = create_toggle_group(["Small", "Medium"], self)
        column_group = create_toggle_group(
            [str(column) for column in range(1, kMaxColumnCount + 1)], self
        )
        self.add_row(
            card,
            [
                create_caption("尺寸", self),
                size_group,
                create_caption("列数", self),
                column_group,
            ],
        )

        product_descriptions = Shad.ShadDescriptions(self)
        product_descriptions.setBordered(True)
        keep(product_descriptions)
        add_text_item(product_descriptions, "商品名称", "机械键盘")
        add_text_item(product_descriptions, "型号", "K-87")
        add_text_item(product_descriptions, "颜色", "黑色")
        add_text_item(product_descriptions, "库存", "128")
        add_text_item(product_descriptions, "价格", "NT$ 2,490")
        add_text_item(product_descriptions, "产地", "新北市")
        self.add_stretch_item(card, product_descriptions)

        size_group.setCurrentIndex(kDefaultSizeIndex)
        column_group.setCurrentIndex(kDefaultColumnCount - 1)

        def set_size(index):
            # 再次点击已选项会取消选中，保持始终有一项被选中
            if index < 0:
                size_group.setCurrentIndex(
                    0 if product_descriptions.getDescriptionsSize() == DescriptionsSize.Small else 1
                )
                return
            product_descriptions.setDescriptionsSize(
                DescriptionsSize.Small if index == 0 else DescriptionsSize.Medium
            )

        def set_column_count(index):
            if index < 0:
                column_group.setCurrentIndex(product_descriptions.getColumnCount() - 1)
                return
            product_descriptions.setColumnCount(index + 1)

        size_group.currentIndexChanged.connect(set_size)
        column_group.currentIndexChanged.connect(set_column_count)

