"""步骤条页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/StepsPage.cpp。"""

from PySide6.QtCore import Qt

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

STEPS_WIDTH = 560
VERTICAL_STEPS_WIDTH = 360
Status = Shad.ShadStepsType.Status
Icon = Shad.ShadIconType.IconName


def create_steps(texts, parent):
    """texts: [(标题, 描述或 None), ...]"""
    steps = Shad.ShadSteps(parent)
    for _ in texts:
        steps.addStep("")
    for index, (title, description) in enumerate(texts):
        steps.setStepTitle(index, title)
        steps.setStepDescription(index, description or "")
    return steps


SIGN_UP_STEPS_NO_DESCRIPTION = (("账号信息", None), ("个人资料", None), ("完成", None))
SIGN_UP_STEPS = (("账号信息", "填写邮箱与密码"), ("个人资料", "完善姓名与头像"), ("完成", "开始使用"))
PAYMENT_STEPS = (("提交订单", "已确认商品与地址"), ("支付", "支付失败，请重试"), ("发货", None))
SETTING_STEPS = (("基本设置", None), ("权限", None), ("通知", None), ("高级", None))
ORDER_STEPS = (("购物车", None), ("支付", None), ("配送", None), ("签收", None))


class StepsPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "步骤条",
            "ShadSteps：显示多步骤流程的进度，用于向导与分步表单。",
            parent,
        )

        basic_card = self.add_section(
            "基础用法", "addStep 添加步骤，next / previous 前进或后退；当前之前的步骤显示为已完成"
        )
        basic_steps = create_steps(SIGN_UP_STEPS_NO_DESCRIPTION, self)
        basic_steps.setMaximumWidth(STEPS_WIDTH)
        previous_button = Shad.ShadButton("上一步", Shad.ShadButtonType.Variant.Outline, self)
        next_button = Shad.ShadButton("下一步", Shad.ShadButtonType.Variant.Default, self)

        def update_buttons(*_args):
            is_last = basic_steps.getCurrentIndex() == basic_steps.count() - 1
            is_finished = is_last and basic_steps.getStatus() == Status.Finish
            previous_button.setEnabled(basic_steps.getCurrentIndex() > 0)
            next_button.setEnabled(not is_finished)
            next_button.setText("完成" if is_last else "下一步")
            previous_button.setText("上一步")

        def on_previous(*_args):
            basic_steps.setStatus(Status.Process)
            basic_steps.previous()

        def on_next(*_args):
            if basic_steps.getCurrentIndex() == basic_steps.count() - 1:
                basic_steps.setStatus(Status.Finish)
                update_buttons()
                return
            basic_steps.next()

        previous_button.clicked.connect(on_previous)
        next_button.clicked.connect(on_next)
        basic_steps.currentIndexChanged.connect(update_buttons)
        update_buttons()
        self.add_stretch_item(basic_card, basic_steps)
        self.add_row(basic_card, [previous_button, next_button])

        vertical_card = self.add_section(
            "纵向与描述", "setOrientation(Qt::Vertical)：纵向排列，标题与描述自动换行"
        )
        vertical_steps = create_steps(SIGN_UP_STEPS, self)
        vertical_steps.setOrientation(Qt.Orientation.Vertical)
        vertical_steps.setMaximumWidth(VERTICAL_STEPS_WIDTH)
        vertical_steps.setCurrentIndex(1)
        self.add_stretch_item(vertical_card, vertical_steps)

        error_card = self.add_section(
            "出错状态", "setStatus(Error)：当前步骤显示为出错，指示器为 X"
        )
        error_steps = create_steps(PAYMENT_STEPS, self)
        error_steps.setMaximumWidth(STEPS_WIDTH)
        error_steps.setCurrentIndex(1)
        error_steps.setStatus(Status.Error)
        self.add_stretch_item(error_card, error_steps)

        clickable_card = self.add_section(
            "可点击",
            "setClickable(true)：点击步骤或用方向键与回车切换；setStepDisabled 禁用的步骤不能切换",
        )
        clickable_steps = create_steps(SETTING_STEPS, self)
        clickable_steps.setMaximumWidth(STEPS_WIDTH)
        clickable_steps.setClickable(True)
        clickable_steps.setStepDisabled(3, True)
        clickable_label = Shad.ShadLabel(self)
        clickable_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_clickable(*_args):
            clickable_label.setText(
                "当前步骤: %s" % clickable_steps.getStepTitle(clickable_steps.getCurrentIndex())
            )

        clickable_steps.currentIndexChanged.connect(update_clickable)
        update_clickable()
        self.add_stretch_item(clickable_card, clickable_steps)
        self.add_item(clickable_card, clickable_label)

        icon_card = self.add_section("自定义图标", "setStepIcon 用图标代替序号")
        icon_steps = create_steps(ORDER_STEPS, self)
        icon_steps.setMaximumWidth(STEPS_WIDTH)
        icon_steps.setStepIcon(0, Icon.ShoppingCart)
        icon_steps.setStepIcon(1, Icon.CreditCard)
        icon_steps.setStepIcon(2, Icon.Truck)
        icon_steps.setStepIcon(3, Icon.PackageCheck)
        icon_steps.setCurrentIndex(2)
        self.add_stretch_item(icon_card, icon_steps)
