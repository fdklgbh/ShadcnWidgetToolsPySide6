"""输入对话框页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/InputDialogPage.cpp。"""

from PySide6.QtWidgets import QDialog, QLineEdit

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, add_stay_on_top_button

Shad = load()

# exec_input_dialog 的返回值：页面已销毁
PAGE_DESTROYED = -1


def _create_muted_text(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


def _create_input_dialog(title, description, label_text, parent):
    """标题、说明与输入框标签。"""
    dialog = Shad.ShadInputDialog(parent)
    dialog.setTitle(title)
    dialog.setDescription(description)
    dialog.setLabelText(label_text)
    add_stay_on_top_button(dialog)
    return dialog


def _exec_input_dialog(dialog, on_accepted):
    """exec 打开输入对话框，确定时先用 on_accepted 读取输入值再删除。"""
    result = dialog.exec()
    if result == QDialog.DialogCode.Accepted:
        on_accepted(dialog)
    dialog.deleteLater()
    return int(result)


class InputDialogPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "输入对话框",
            "ShadInputDialog：在对话框中输入一个值，支持文本、密码、多行文本与数值。",
            parent,
        )
        variant = Shad.ShadButtonType.Variant
        mode = Shad.ShadInputDialogType.InputMode
        accepted = QDialog.DialogCode.Accepted

        # 单行文本：文件名为空表示尚未修改，使用默认文件名
        text_card = self.add_section(
            "单行文本", "输入单行文本，确定后取回输入值"
        )
        rename_button = Shad.ShadButton("", variant.Outline, self)
        rename_button.setText("重命名")
        rename_result = _create_muted_text(self)
        rename_state = {"value": "", "outcome": "none"}

        def update_rename_result():
            if rename_state["outcome"] == "none":
                rename_result.setText("尚未修改")
            elif rename_state["outcome"] == "accepted":
                rename_result.setText("新文件名：" + rename_state["value"])
            else:
                rename_result.setText("已取消")

        update_rename_result()

        def run_rename():
            dialog = _create_input_dialog(
                "重命名文件", "输入新的文件名，完成后点击确定。", "文件名", self
            )
            dialog.setTextValue(
                rename_state["value"] if rename_state["value"] else "季度报告.docx"
            )

            def on_accepted(value_dialog):
                rename_state["value"] = value_dialog.getTextValue()

            result = _exec_input_dialog(dialog, on_accepted)
            rename_state["outcome"] = "accepted" if result == accepted else "canceled"
            update_rename_result()

        rename_button.clicked.connect(lambda _checked=False: run_rename())
        self.add_row(text_card, [rename_button, rename_result])

        # 密码
        password_card = self.add_section(
            "密码", "隐藏输入内容，尾部按钮切换显示"
        )
        password_button = Shad.ShadButton("", variant.Outline, self)
        password_button.setText("验证身份")
        password_result = _create_muted_text(self)
        password_state = {"value": 0, "outcome": "none"}

        def update_password_result():
            if password_state["outcome"] == "none":
                password_result.setText("尚未验证")
            elif password_state["outcome"] == "accepted":
                password_result.setText("已输入 %d 个字符" % password_state["value"])
            else:
                password_result.setText("已取消")

        update_password_result()

        def run_password():
            dialog = _create_input_dialog(
                "需要验证", "输入当前账户的密码以继续。", "密码", self
            )
            dialog.setTextEchoMode(QLineEdit.EchoMode.Password)
            dialog.setPlaceholderText("输入密码")
            dialog.setOkButtonText("验证")

            def on_accepted(value_dialog):
                password_state["value"] = len(value_dialog.getTextValue())

            result = _exec_input_dialog(dialog, on_accepted)
            password_state["outcome"] = "accepted" if result == accepted else "canceled"
            update_password_result()

        password_button.clicked.connect(lambda _checked=False: run_password())
        self.add_row(password_card, [password_button, password_result])

        # 多行文本
        multi_line_card = self.add_section(
            "多行文本", "使用多行输入框，内容超出时滚动"
        )
        note_button = Shad.ShadButton("", variant.Outline, self)
        note_button.setText("添加备注")
        note_result = _create_muted_text(self)
        note_state = {"value": "", "outcome": "none"}

        def update_note_result():
            if note_state["outcome"] == "none":
                note_result.setText("暂无备注")
            elif note_state["outcome"] == "accepted":
                note_result.setText("已保存 %d 个字符" % len(note_state["value"]))
            else:
                note_result.setText("已取消")

        update_note_result()

        def run_note():
            dialog = _create_input_dialog(
                "添加备注", "备注会显示在订单详情中。", "备注", self
            )
            dialog.setInputMode(mode.MultiLineTextInput)
            dialog.setPlaceholderText("写下需要商家注意的事项")
            dialog.setOkButtonText("保存")
            dialog.setTextValue(note_state["value"])

            def on_accepted(value_dialog):
                note_state["value"] = value_dialog.getTextValue()

            result = _exec_input_dialog(dialog, on_accepted)
            note_state["outcome"] = "accepted" if result == accepted else "canceled"
            update_note_result()

        note_button.clicked.connect(lambda _checked=False: run_note())
        self.add_row(multi_line_card, [note_button, note_result])

        # 整数：未操作时显示初始数量
        int_card = self.add_section("整数", "整数输入框，可设置范围和步长")
        quantity_button = Shad.ShadButton("", variant.Outline, self)
        quantity_button.setText("修改数量")
        quantity_result = _create_muted_text(self)
        quantity_state = {"value": 1, "outcome": "none"}

        def update_quantity_result():
            if quantity_state["outcome"] == "canceled":
                quantity_result.setText("已取消")
            else:
                quantity_result.setText("数量：%d" % quantity_state["value"])

        update_quantity_result()

        def run_quantity():
            dialog = _create_input_dialog(
                "购买数量", "每单最多购买 10 件。", "数量", self
            )
            dialog.setInputMode(mode.IntInput)
            dialog.setIntRange(1, 10)
            dialog.setIntValue(quantity_state["value"])

            def on_accepted(value_dialog):
                quantity_state["value"] = value_dialog.getIntValue()

            result = _exec_input_dialog(dialog, on_accepted)
            quantity_state["outcome"] = "accepted" if result == accepted else "canceled"
            update_quantity_result()

        quantity_button.clicked.connect(lambda _checked=False: run_quantity())
        self.add_row(int_card, [quantity_button, quantity_result])

        # 小数：未操作时显示初始价格
        double_card = self.add_section(
            "小数", "小数输入框，可设置范围、小数位数和步长"
        )
        price_button = Shad.ShadButton("", variant.Outline, self)
        price_button.setText("调整价格")
        price_result = _create_muted_text(self)
        price_state = {"value": 19.9, "outcome": "none"}

        def update_price_result():
            if price_state["outcome"] == "canceled":
                price_result.setText("已取消")
            else:
                price_result.setText("价格：%.2f 元" % price_state["value"])

        update_price_result()

        def run_price():
            dialog = _create_input_dialog(
                "调整价格",
                "价格保留两位小数，加减按钮每次调整 0.5 元。",
                "价格（元）",
                self,
            )
            dialog.setInputMode(mode.DoubleInput)
            dialog.setDoubleDecimals(2)
            dialog.setDoubleRange(0.0, 9999.99)
            dialog.setDoubleStep(0.5)
            dialog.setDoubleValue(price_state["value"])

            def on_accepted(value_dialog):
                price_state["value"] = value_dialog.getDoubleValue()

            result = _exec_input_dialog(dialog, on_accepted)
            price_state["outcome"] = "accepted" if result == accepted else "canceled"
            update_price_result()

        price_button.clicked.connect(lambda _checked=False: run_price())
        self.add_row(double_card, [price_button, price_result])
