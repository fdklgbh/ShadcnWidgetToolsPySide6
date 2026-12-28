"""警告对话框页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/AlertDialogPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

# 打开中的临时对话框保活
_OPEN_DIALOGS = []


def _open_transient_dialog(dialog):
    """对应 ExampleLayout::openTransientDialog：关闭后销毁。"""
    _OPEN_DIALOGS.append(dialog)
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    dialog.open()


def _create_muted_text(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


def _create_alert_dialog(title, description, parent):
    dialog = Shad.ShadAlertDialog(parent)
    dialog.setTitle(title)
    dialog.setDescription(description)
    return dialog


def _create_basic_dialog(parent):
    return _create_alert_dialog(
        "确定要继续吗？",
        "此操作无法撤销，你的账户将被永久删除，数据也会从我们的服务器上移除。",
        parent,
    )


def _create_small_dialog(parent):
    dialog = _create_alert_dialog(
        "允许配件连接？", "是否允许 USB 配件连接到这台设备？", parent
    )
    dialog.setSize(Shad.ShadAlertDialogType.Size.Small)
    dialog.cancelButton().setText("不允许")
    dialog.actionButton().setText("允许")
    return dialog


def _create_media_dialog(parent):
    dialog = _create_alert_dialog(
        "确定要继续吗？",
        "你的账户将被永久删除，数据也会从我们的服务器上移除。",
        parent,
    )
    dialog.setMediaIcon(Shad.ShadIconType.Bluetooth)
    return dialog


def _create_small_media_dialog(parent):
    dialog = _create_small_dialog(parent)
    dialog.setMediaIcon(Shad.ShadIconType.Bluetooth)
    return dialog


def _create_delete_dialog(parent):
    """危险操作，exec 返回后由调用方删除。"""
    variant = Shad.ShadButtonType.Variant
    dialog = _create_alert_dialog(
        "删除聊天？",
        "这会永久删除这段聊天记录，聊天中保存的记忆可以在设置中删除。",
        parent,
    )
    dialog.setSize(Shad.ShadAlertDialogType.Size.Small)
    dialog.setMediaIcon(Shad.ShadIconType.Trash2)
    dialog.setMediaVariant(Shad.ShadAlertDialogType.MediaVariant.Destructive)
    dialog.cancelButton().setVariant(variant.Ghost)
    dialog.actionButton().setText("删除")
    dialog.actionButton().setVariant(variant.Destructive)
    return dialog


def _create_host_dialog(parent):
    """在对话框中打开。"""
    dialog = Shad.ShadDialog(parent)
    dialog.setTitle("警告对话框示例")
    dialog.setDescription("点击下面的按钮打开警告对话框。")
    open_button = Shad.ShadButton(dialog)
    open_button.setText("打开警告对话框")
    dialog.footerLayout().addWidget(open_button)

    def on_open():
        nested_dialog = _create_basic_dialog(dialog)
        nested_dialog.setSize(Shad.ShadAlertDialogType.Size.Small)
        _open_transient_dialog(nested_dialog)

    open_button.clicked.connect(lambda _checked=False: on_open())
    return dialog


class AlertDialogPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "警告对话框",
            "ShadAlertDialog：打断用户并要求回应的模态对话框，内置取消与确认按钮。",
            parent,
        )
        variant = Shad.ShadButtonType.Variant
        accepted = QDialog.DialogCode.Accepted

        # 基础用法
        basic_card = self.add_section(
            "基础用法", "标题与描述，页脚带取消与继续按钮"
        )
        basic_button = Shad.ShadButton("", variant.Outline, self)
        basic_button.setText("默认")
        basic_button.clicked.connect(
            lambda _checked=False: _open_transient_dialog(_create_basic_dialog(self))
        )
        self.add_item(basic_card, basic_button)

        # 小尺寸
        small_card = self.add_section(
            "小尺寸", "setSize(Small)：更窄，内容居中，按钮等宽并排"
        )
        small_button = Shad.ShadButton("", variant.Outline, self)
        small_button.setText("小尺寸")
        small_button.clicked.connect(
            lambda _checked=False: _open_transient_dialog(_create_small_dialog(self))
        )
        self.add_item(small_card, small_button)

        # 带媒体
        media_card = self.add_section(
            "带媒体", "setMediaIcon：在标题区显示媒体图标"
        )
        media_button = Shad.ShadButton("", variant.Outline, self)
        media_button.setText("默认（媒体）")
        media_button.clicked.connect(
            lambda _checked=False: _open_transient_dialog(_create_media_dialog(self))
        )
        self.add_item(media_card, media_button)

        # 小尺寸带媒体
        small_media_card = self.add_section(
            "小尺寸带媒体", "小尺寸下媒体区、标题与描述上下排列并居中"
        )
        small_media_button = Shad.ShadButton("", variant.Outline, self)
        small_media_button.setText("小尺寸（媒体）")
        small_media_button.clicked.connect(
            lambda _checked=False: _open_transient_dialog(
                _create_small_media_dialog(self)
            )
        )
        self.add_item(small_media_card, small_media_button)

        # 危险操作
        destructive_card = self.add_section(
            "危险操作", "媒体区与确认按钮使用危险配色"
        )
        delete_button = Shad.ShadButton("", variant.Destructive, self)
        delete_button.setText("删除聊天")
        delete_result = _create_muted_text(self)
        delete_state = {"value": "initial"}

        def update_delete_result():
            if delete_state["value"] == "accepted":
                delete_result.setText("已删除聊天")
            elif delete_state["value"] == "rejected":
                delete_result.setText("已取消")
            else:
                delete_result.setText("聊天仍然保留")

        update_delete_result()

        def run_delete_dialog():
            dialog = _create_delete_dialog(self)
            is_accepted = dialog.exec() == accepted
            dialog.deleteLater()
            delete_state["value"] = "accepted" if is_accepted else "rejected"
            update_delete_result()

        delete_button.clicked.connect(lambda _checked=False: run_delete_dialog())
        self.add_row(destructive_card, [delete_button, delete_result])

        # 在对话框中打开
        nested_card = self.add_section(
            "在对话框中打开", "在另一个对话框之上打开警告对话框"
        )
        nested_button = Shad.ShadButton("", variant.Outline, self)
        nested_button.setText("打开对话框")
        nested_button.clicked.connect(
            lambda _checked=False: _open_transient_dialog(_create_host_dialog(self))
        )
        self.add_item(nested_card, nested_button)

        # 静态函数
        static_card = self.add_section(
            "静态函数", "ShadAlertDialog::confirm：一行代码打开并返回确认结果"
        )
        logout_button = Shad.ShadButton("", variant.Outline, self)
        logout_button.setText("退出登录")
        logout_result = _create_muted_text(self)
        logout_state = {"value": "initial"}

        def update_logout_result():
            if logout_state["value"] == "accepted":
                logout_result.setText("confirm 返回 true：已退出登录")
            elif logout_state["value"] == "rejected":
                logout_result.setText("confirm 返回 false：已取消")
            else:
                logout_result.setText("仍然保持登录")

        update_logout_result()

        def run_confirm():
            is_confirmed = Shad.ShadAlertDialog.confirm(
                self, "退出登录？", "退出后需要重新输入账号和密码。", "退出"
            )
            logout_state["value"] = "accepted" if is_confirmed else "rejected"
            update_logout_result()

        logout_button.clicked.connect(lambda _checked=False: run_confirm())
        self.add_row(static_card, [logout_button, logout_result])
