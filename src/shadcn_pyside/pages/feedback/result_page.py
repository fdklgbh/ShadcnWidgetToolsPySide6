"""结果页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ResultPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

STATUS_COUNT = 7
SPINNER_SIZE = 40

Status = Shad.ShadResultType.Status
Variant = Shad.ShadButtonType.Variant
Icon = Shad.ShadIconType.IconName

STATUS_TITLES = {
    Status.Success: "操作成功",
    Status.Error: "操作失败",
    Status.Warning: "导入完成，部分记录被跳过",
    Status.Info: "申请已提交",
    Status.Forbidden: "没有访问权限",
    Status.NotFound: "页面不存在",
    Status.ServerError: "服务器出错",
}

STATUS_DESCRIPTIONS = {
    Status.Success: "更改已保存并立即生效",
    Status.Error: "请检查网络连接后重试",
    Status.Warning: "共 120 条，其中 3 条因格式不正确没有导入",
    Status.Info: "审核结果会通过邮件通知你",
    Status.Forbidden: "你的账户无权查看此页面，请联系管理员",
    Status.NotFound: "你访问的页面已被移动或删除",
    Status.ServerError: "服务暂时不可用，请稍后再试",
}


def _add_result_button(result, variant, text):
    button = result.addButton("", variant)
    button.setText(text)
    return button


def _add_detail_label(result, text):
    label = Shad.ShadLabel(result)
    label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
    label.setColorRole(Shad.ShadThemeType.Destructive)
    label.setText(text)
    result.addContentWidget(label)
    return label


class ResultPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "结果",
            "ShadResult：操作结束后用一整块区域说明结果，由状态图标、标题、说明与操作按钮组成。",
            parent,
        )

        basic_card = self.add_section(
            "基础用法",
            "ShadResult(status, title, description) 创建，addButton 在底部添加操作按钮",
        )
        basic_result = Shad.ShadResult(self)
        basic_result.setStatus(Status.Success)
        basic_result.setTitle("提交成功")
        basic_result.setDescription("订单号 2026111800123，预计 1 到 2 个工作日内完成审核")
        _add_result_button(basic_result, Variant.Default, "返回列表")
        _add_result_button(basic_result, Variant.Outline, "查看详情")
        self.add_stretch_item(basic_card, basic_result)

        status_card = self.add_section(
            "状态",
            "setStatus 切换状态，图标与颜色随之变化；Forbidden、NotFound、ServerError 对应 403、404、500",
        )
        status_segmented = Shad.ShadSegmented(self)
        for _index in range(STATUS_COUNT):
            status_segmented.addItem("")
        for status, text in (
            (Status.Success, "成功"),
            (Status.Error, "失败"),
            (Status.Warning, "警告"),
            (Status.Info, "信息"),
            (Status.Forbidden, "403"),
            (Status.NotFound, "404"),
            (Status.ServerError, "500"),
        ):
            status_segmented.setItemText(status, text)
        status_result = Shad.ShadResult(self)

        def update_status_result(*_args):
            status = Status(status_segmented.getCurrentIndex())
            status_result.setStatus(status)
            status_result.setTitle(STATUS_TITLES[status])
            status_result.setDescription(STATUS_DESCRIPTIONS[status])

        status_segmented.currentIndexChanged.connect(update_status_result)
        update_status_result()
        self.add_item(status_card, status_segmented)
        self.add_stretch_item(status_card, status_result)

        content_card = self.add_section(
            "自定义内容", "addContentWidget 在说明与按钮之间加入任意组件，例如错误明细"
        )
        error_result = Shad.ShadResult(self)
        error_result.setStatus(Status.Error)
        error_result.setTitle("提交失败")
        error_result.setDescription("请修正下面的问题后重新提交")
        _add_detail_label(error_result, "账户已被冻结，暂时不能发起付款")
        _add_detail_label(error_result, "收款银行卡信息不完整")
        _add_result_button(error_result, Variant.Default, "重新提交")
        self.add_stretch_item(content_card, error_result)

        icon_card = self.add_section(
            "自定义图标", "setShadIcon 用任意 Lucide 图标替换状态图标，颜色仍然跟随状态"
        )
        icon_result = Shad.ShadResult(self)
        icon_result.setStatus(Status.Success)
        icon_result.setShadIcon(Icon.Rocket)
        icon_result.setTitle("版本已发布")
        icon_result.setDescription("用户会在下次启动时收到更新")
        self.add_stretch_item(icon_card, icon_result)

        custom_card = self.add_section(
            "自定义状态",
            "setColor 设置状态色，与 setShadIcon 组合可以表达任意状态；setMediaWidget 用任意组件取代图标",
        )
        pending_result = Shad.ShadResult(self)
        pending_result.setShadIcon(Icon.Hourglass)
        pending_result.setColor(QColor(0x8B, 0x5C, 0xF6))
        pending_result.setTitle("等待审核")
        pending_result.setDescription("前面还有 3 个申请，预计等待 10 分钟")
        processing_result = Shad.ShadResult(self)
        spinner = Shad.ShadSpinner(processing_result)
        spinner.setSpinnerSize(SPINNER_SIZE)
        processing_result.setMediaWidget(spinner)
        processing_result.setTitle("正在处理")
        processing_result.setDescription("处理完成前请不要关闭窗口")
        self.add_stretch_item(custom_card, pending_result)
        self.add_stretch_item(custom_card, processing_result)
