"""手风琴页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/AccordionPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

Variant = Shad.ShadAccordionType.Variant

ACCORDION_WIDTH = 512
CARD_WIDTH = 384

FAQ_ITEMS = (
    ("shipping", "多久能发货？", "下单后 1 到 2 个工作日发货。"),
    ("returns", "可以退货吗？", "收货 30 天内可申请退货。"),
    ("support", "怎么联系客服？", "工作日 9:00 到 18:00 在线。"),
)


def create_accordion(parent):
    accordion = Shad.ShadAccordion(parent)
    accordion.setMaximumWidth(ACCORDION_WIDTH)
    return accordion


def add_item(accordion, value, title, text):
    content = accordion.addItem(value, "", "")
    accordion.setItemTitle(value, title)
    content.setText(text)
    return content


def add_faq_items(accordion):
    for value, title, text in FAQ_ITEMS:
        add_item(accordion, value, title, text)


class AccordionPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("手风琴", "ShadAccordion：可折叠的内容列表。", parent)

        basic_card = self.add_section("基础用法", "同时只展开一项")
        basic = create_accordion(self)
        add_faq_items(basic)
        basic.setExpandedItems(["shipping"])
        self.add_stretch_item(basic_card, basic)

        multiple_card = self.add_section("多选", "setMultiple(true)")
        multiple = create_accordion(self)
        multiple.setMultiple(True)
        add_item(multiple, "notifications", "通知", "选择要接收的通知。")
        add_item(multiple, "privacy", "隐私", "控制谁能看到你的资料。")
        add_item(multiple, "billing", "账单", "管理付款方式。")
        multiple.setExpandedItems(["notifications"])
        self.add_stretch_item(multiple_card, multiple)

        disabled_card = self.add_section("禁用项", "setItemDisabled")
        disabled = create_accordion(self)
        add_faq_items(disabled)
        disabled.setItemDisabled("returns", True)
        self.add_stretch_item(disabled_card, disabled)

        bordered_card = self.add_section("带边框", "ShadAccordionType::Bordered")
        bordered = create_accordion(self)
        bordered.setVariant(Variant.Bordered)
        add_faq_items(bordered)
        bordered.setExpandedItems(["returns"])
        self.add_stretch_item(bordered_card, bordered)

        card_section = self.add_section("卡片中使用", "放进 ShadCard")
        plan_card = Shad.ShadCard(self)
        plan_card.setTitle("订阅与账单")
        plan_card.setDescription("常见问题")
        plan_card.setMaximumWidth(CARD_WIDTH)
        plan_accordion = Shad.ShadAccordion(plan_card)
        add_item(plan_accordion, "plans", "有哪些套餐？", "免费版、专业版和团队版。")
        add_item(plan_accordion, "upgrade", "如何升级？", "在设置中更换套餐。")
        add_item(plan_accordion, "cancel", "可以随时取消吗？", "可以，到期后不再续费。")
        plan_accordion.setExpandedItems(["plans"])
        plan_card.contentLayout().addWidget(plan_accordion)
        self.add_stretch_item(card_section, plan_card)

        control_card = self.add_section("外部控制", "setExpandedItems")
        controlled = create_accordion(self)
        controlled.setMultiple(True)
        add_faq_items(controlled)
        expand_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        expand_button.clicked.connect(
            lambda *_: controlled.setExpandedItems(controlled.getItems())
        )
        collapse_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        collapse_button.clicked.connect(lambda *_: controlled.setExpandedItems([]))
        expand_button.setText("全部展开")
        collapse_button.setText("全部收起")
        self.add_row(control_card, [expand_button, collapse_button])
        self.add_stretch_item(control_card, controlled)

