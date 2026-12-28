"""气泡确认页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/PopconfirmPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()


def _create_result_label(popconfirms, parent):
    """结果标签：把一组气泡确认的 confirmed / cancelled 汇总成一行文字。"""
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    state = {"text": "结果: 无"}

    def apply():
        label.setText(state["text"])

    def on_confirmed():
        state["text"] = "结果: 已确认"
        apply()

    def on_cancelled():
        state["text"] = "结果: 已取消"
        apply()

    for popconfirm in popconfirms:
        popconfirm.confirmed.connect(on_confirmed)
        popconfirm.cancelled.connect(on_cancelled)
    apply()
    return label


class PopconfirmPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("气泡确认", "ShadPopconfirm：在操作旁弹出的轻量确认。", parent)
        placement = Shad.ShadPlacementType
        variant = Shad.ShadButtonType.Variant

        # 基础用法：危险操作前确认
        basic_card = self.add_section("基础用法", "危险操作前确认")
        delete_button = Shad.ShadButton("", variant.Destructive, self)
        delete_button.setText("删除")
        delete_confirm = Shad.ShadPopconfirm(self)
        delete_confirm.setDestructive(True)
        delete_confirm.attach(delete_button)
        delete_confirm.setTitle("删除这条记录？")
        delete_confirm.setDescription("删除后无法恢复。")
        delete_confirm.confirmButton().setText("删除")
        self.add_row(basic_card, [delete_button])
        self.add_item(basic_card, _create_result_label([delete_confirm], self))

        # 方向：在按钮四周弹出
        side_card = self.add_section("方向", "在按钮四周弹出")
        side_options = [
            ("上方", placement.Top),
            ("下方", placement.Bottom),
            ("左侧", placement.Left),
            ("右侧", placement.Right),
        ]
        side_buttons = []
        side_popconfirms = []
        for text, side in side_options:
            button = Shad.ShadButton("", variant.Outline, self)
            button.setText(text)
            popconfirm = Shad.ShadPopconfirm(self)
            popconfirm.attach(button, side)
            popconfirm.setTitle("确认执行此操作？")
            side_buttons.append(button)
            side_popconfirms.append(popconfirm)
        self.add_row(side_card, side_buttons)
        self.add_item(side_card, _create_result_label(side_popconfirms, self))

        # 自定义：图标与按钮文字
        custom_card = self.add_section("自定义", "图标与按钮文字")
        publish_button = Shad.ShadButton("", variant.Default, self)
        publish_button.setText("发布")
        publish_confirm = Shad.ShadPopconfirm(self)
        publish_confirm.setShadIcon(Shad.ShadIconType.CircleQuestionMark)
        publish_confirm.attach(publish_button, placement.Bottom, placement.Start)
        publish_confirm.setTitle("发布到正式环境？")
        publish_confirm.setDescription("所有用户都会看到新版本。")
        publish_confirm.confirmButton().setText("发布")
        publish_confirm.cancelButton().setText("再想想")

        archive_button = Shad.ShadButton("", variant.Secondary, self)
        archive_button.setText("归档")
        archive_confirm = Shad.ShadPopconfirm(self)
        # C++ 用 setShadIcon(ShadIconType::None) 显式清空图标，绑定里没有 None 取值，保持默认（无图标）
        archive_confirm.attach(archive_button, placement.Bottom, placement.Start)
        archive_confirm.setTitle("归档这个项目？")
        self.add_row(custom_card, [publish_button, archive_button])
        self.add_item(
            custom_card, _create_result_label([publish_confirm, archive_confirm], self)
        )
