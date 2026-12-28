"""对话框页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/DialogPage.cpp。"""

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QDialog, QSizePolicy, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import (
    FOCUS_RING_WIDTH,
    ExamplePage,
    add_stay_on_top_button,
    vbox,
)

Shad = load()

# dialog-demo 的 sm:max-w-sm
FORM_DIALOG_WIDTH = 384
# 可滚动内容 max-h-[50vh]：打开时的高度，缩小对话框时最低保留的高度
SCROLL_HEIGHT = 320
MIN_SCROLL_HEIGHT = 120
# 固定尺寸示例的窗口尺寸
FIXED_DIALOG_WIDTH = 400
FIXED_DIALOG_HEIGHT = 260
# 段落数量与段落间距 mb-4
PARAGRAPH_COUNT = 10
PARAGRAPH_GAP = 16
# FieldGroup gap-7 与 Field gap-3
FIELD_GROUP_GAP = 28
FIELD_GAP = 12

PARAGRAPH_TEXT = (
    "第 %d 段：这是一段用于演示滚动的示例文字。对话框内容超过可用高度时，"
    "内容区单独滚动，标题区保持在顶部可见。把 ShadScrollArea 放进 contentLayout 并限制高度即可得到这种效果，"
    "页脚位于内容区之外，同样不会随内容滚动。"
)

# 打开中的临时对话框保活（C++ 由 QWidget 父子关系 + WA_DeleteOnClose 管理）
_OPEN_DIALOGS = []


def _create_dialog(parent):
    """新建 ShadDialog 并显示置顶按钮：C++ 每个示例对话框都调 addStayOnTopButton。"""
    dialog = Shad.ShadDialog(parent)
    add_stay_on_top_button(dialog)
    return dialog


def _open_transient_dialog(dialog):
    """对应 ExampleLayout::openTransientDialog：关闭后销毁。"""
    _OPEN_DIALOGS.append(dialog)
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    dialog.open()


def _create_button(text, variant, parent):
    button = Shad.ShadButton("", variant, parent)
    button.setText(text)
    return button


def _create_muted_text(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


def _create_field_label(text, parent):
    """表单字段标签：左右各留焦点环边距，与输入框可视边缘对齐。"""
    label = Shad.ShadLabel(parent)
    label.setContentsMargins(FOCUS_RING_WIDTH, 0, FOCUS_RING_WIDTH, 0)
    label.setText(text)
    return label


def _create_field(label_text, value, parent):
    """Field：标签在上、输入框在下，间距扣除输入框上方的焦点环边距。"""
    field_label = _create_field_label(label_text, parent)
    field_input = Shad.ShadInput(parent)
    field_input.setText(value)
    field_label.setBuddy(field_input)
    return vbox(
        [field_label, field_input],
        spacing=FIELD_GAP - FOCUS_RING_WIDTH,
        margins=(0, 0, 0, 0),
    )


class _ScrollContentArea(Shad.ShadScrollArea):
    """打开时高度为 SCROLL_HEIGHT 的滚动区域，放大对话框时随之变高。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding
        )
        self.setMinimumHeight(MIN_SCROLL_HEIGHT)

    def sizeHint(self):
        return QSize(super().sizeHint().width(), SCROLL_HEIGHT)


def _create_scroll_content(parent):
    """滚动区域，内容为多段自动换行的文字。"""
    area = _ScrollContentArea(parent)
    content = QWidget(area)
    paragraphs = []
    for index in range(PARAGRAPH_COUNT):
        paragraph = Shad.ShadLabel(content)
        paragraph.setText(PARAGRAPH_TEXT % (index + 1))
        paragraph.setWordWrap(True)
        paragraphs.append(paragraph)
    content.setLayout(vbox(paragraphs, spacing=PARAGRAPH_GAP, margins=(0, 0, 0, 0)))
    area.setWidget(content)
    return area


class _FeedbackDialog(Shad.ShadDialog):
    """继承 ShadDialog：在构造函数里填充内容，外观与其他对话框一致。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        add_stay_on_top_button(self)
        variant = Shad.ShadButtonType.Variant
        self.contentLayout().setSpacing(16 - 2 * FOCUS_RING_WIDTH)
        self._text_area = Shad.ShadTextarea(self)
        # 不随内容自动增高，放大对话框时多行输入框跟着变高，占据多出的空间
        self._text_area.setAutoResize(False)
        self._contact_checkbox = Shad.ShadCheckbox(self)
        self.contentLayout().addWidget(self._text_area)
        self.contentLayout().addWidget(self._contact_checkbox)
        cancel_button = Shad.ShadButton("", variant.Outline, self)
        self.footerLayout().addWidget(cancel_button)
        self._send_button = Shad.ShadButton(self)
        self._send_button.setEnabled(False)
        self.footerLayout().addWidget(self._send_button)

        self.setTitle("发送反馈")
        self.setDescription("告诉我们你遇到的问题或建议，我们会尽快回复。")
        self._text_area.setPlaceholderText("请输入你的反馈")
        self._contact_checkbox.setText("允许通过邮件联系我")
        cancel_button.setText("取消")
        self._send_button.setText("发送")

        cancel_button.clicked.connect(lambda _checked=False: self.reject())
        self._send_button.clicked.connect(lambda _checked=False: self.accept())
        self._text_area.textChanged.connect(self._update_send_enabled)

    def _update_send_enabled(self):
        self._send_button.setEnabled(bool(self._text_area.toPlainText().strip()))

    def get_feedback(self):
        return self._text_area.toPlainText().strip()

    def is_contact_allowed(self):
        return self._contact_checkbox.isChecked()


def _create_profile_dialog(parent):
    """dialog-demo：编辑资料表单。"""
    variant = Shad.ShadButtonType.Variant
    dialog = _create_dialog(parent)
    dialog.setTitle("编辑资料")
    dialog.setDescription("在这里修改你的个人资料，完成后点击保存。")
    dialog.resize(FORM_DIALOG_WIDTH, dialog.height())
    # 字段间距 gap-7，扣除焦点环边距
    dialog.contentLayout().setSpacing(FIELD_GROUP_GAP - FOCUS_RING_WIDTH)
    name_field = _create_field("名称", "Pedro Duarte", dialog)
    user_field = _create_field("用户名", "@peduarte", dialog)
    dialog.contentLayout().addLayout(name_field)
    dialog.contentLayout().addLayout(user_field)
    cancel_button = _create_button("取消", variant.Outline, dialog)
    save_button = _create_button("保存修改", variant.Default, dialog)
    save_button.setDefault(True)
    dialog.footerLayout().addWidget(cancel_button)
    dialog.footerLayout().addWidget(save_button)
    cancel_button.clicked.connect(lambda _checked=False: dialog.reject())
    save_button.clicked.connect(lambda _checked=False: dialog.accept())
    return dialog


def _create_share_dialog(parent):
    """dialog-close-button：页脚关闭按钮靠起始侧排列。"""
    variant = Shad.ShadButtonType.Variant
    dialog = _create_dialog(parent)
    dialog.setTitle("分享链接")
    dialog.setDescription("拿到这个链接的人都可以查看。")
    link_input = Shad.ShadInput(dialog)
    link_input.setText("https://github.com/RainbowCandyX/ShadcnWidgetTools")
    link_input.setReadOnly(True)
    dialog.contentLayout().addWidget(link_input)
    close_button = _create_button("关闭", variant.Default, dialog)
    dialog.footerLayout().setAlignment(Qt.AlignmentFlag.AlignLeft)
    dialog.footerLayout().addWidget(close_button)
    close_button.clicked.connect(lambda _checked=False: dialog.reject())
    return dialog


def _create_all_buttons_dialog(parent):
    """可最大化的对话框：标题栏显示最小化、最大化、置顶与关闭按钮。"""
    dialog = Shad.ShadDialog(parent)
    dialog.setButtonFlags(Shad.ShadWindowType.ButtonFlag.AllButtons)
    add_stay_on_top_button(dialog)
    dialog.setTitle("可最大化的对话框")
    dialog.setDescription(
        "标题栏显示最小化、最大化与关闭按钮，双击标题栏切换最大化，拖动边缘可以缩放。"
    )
    dialog.setWindowTitle("窗口标题")
    return dialog


def _create_no_buttons_dialog(parent):
    """无关闭按钮：标题栏不显示任何按钮，按 Esc 关闭。"""
    dialog = Shad.ShadDialog(parent)
    dialog.setButtonFlags(Shad.ShadWindowType.ButtonFlag.NoButton)
    dialog.setTitle("无关闭按钮")
    dialog.setDescription("这个对话框的标题栏没有关闭按钮，按 Esc 关闭。")
    return dialog


def _create_fixed_dialog(parent):
    """固定尺寸。"""
    dialog = _create_dialog(parent)
    dialog.setTitle("固定尺寸")
    dialog.setDescription("这个对话框的尺寸固定为 400 × 260，边缘不能拖动缩放。")
    dialog.setFixedSize(FIXED_DIALOG_WIDTH, FIXED_DIALOG_HEIGHT)
    close_button = _create_button("关闭", Shad.ShadButtonType.Variant.Outline, dialog)
    dialog.footerLayout().addWidget(close_button)
    close_button.clicked.connect(lambda _checked=False: dialog.reject())
    return dialog


def _create_sticky_dialog(parent):
    """dialog-sticky-footer：内容滚动时页脚保持可见。"""
    dialog = _create_dialog(parent)
    dialog.setTitle("粘性页脚")
    dialog.setDescription("这个对话框的页脚在内容滚动时保持可见。")
    dialog.contentLayout().addWidget(_create_scroll_content(dialog))
    close_button = _create_button("关闭", Shad.ShadButtonType.Variant.Outline, dialog)
    dialog.footerLayout().addWidget(close_button)
    close_button.clicked.connect(lambda _checked=False: dialog.reject())
    return dialog


def _create_scroll_dialog(parent):
    """dialog-scrollable-content：标题区固定，内容滚动。"""
    dialog = _create_dialog(parent)
    dialog.setTitle("可滚动内容")
    dialog.setDescription("这是一个内容可以滚动的对话框。")
    dialog.contentLayout().addWidget(_create_scroll_content(dialog))
    return dialog


def _create_confirm_dialog(parent):
    """删除确认框，exec 返回后由调用方删除。"""
    variant = Shad.ShadButtonType.Variant
    dialog = _create_dialog(parent)
    dialog.setTitle("删除这个项目？")
    dialog.setDescription("删除后无法恢复，项目中的所有文件都会被移除。")
    cancel_button = _create_button("取消", variant.Outline, dialog)
    delete_button = _create_button("删除", variant.Destructive, dialog)
    dialog.footerLayout().addWidget(cancel_button)
    dialog.footerLayout().addWidget(delete_button)
    cancel_button.clicked.connect(lambda _checked=False: dialog.reject())
    delete_button.clicked.connect(lambda _checked=False: dialog.accept())
    return dialog


def _create_standalone_dialog():
    """没有父窗口：不绘制遮罩。"""
    variant = Shad.ShadButtonType.Variant
    dialog = _create_dialog(None)
    dialog.setTitle("独立对话框")
    dialog.setDescription("这个对话框没有父窗口，因此没有遮罩，按 Esc 或点击按钮关闭。")
    center_button = _create_button("移到中央", variant.Outline, dialog)
    ok_button = _create_button("知道了", variant.Default, dialog)
    dialog.footerLayout().addWidget(center_button)
    dialog.footerLayout().addWidget(ok_button)
    center_button.clicked.connect(lambda _checked=False: dialog.moveToCenter())
    ok_button.clicked.connect(lambda _checked=False: dialog.accept())
    return dialog


class DialogPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "对话框",
            "ShadDialog：与 ShadWindow 风格一致的独立对话框窗口，模态打开时显示遮罩。",
            parent,
        )
        variant = Shad.ShadButtonType.Variant
        accepted = QDialog.DialogCode.Accepted
        self._standalone_dialog = None

        # 基础用法
        basic_card = self.add_section("基础用法", "设置标题与说明，放入表单和按钮后打开")
        profile_button = _create_button("打开对话框", variant.Outline, self)
        profile_button.clicked.connect(
            lambda _checked=False: _open_transient_dialog(_create_profile_dialog(self))
        )
        self.add_item(basic_card, profile_button)

        # 自定义关闭按钮
        close_card = self.add_section(
            "自定义关闭按钮", "页脚放关闭按钮，并靠起始侧排列"
        )
        share_button = _create_button("分享", variant.Outline, self)
        share_button.clicked.connect(
            lambda _checked=False: _open_transient_dialog(_create_share_dialog(self))
        )
        self.add_item(close_card, share_button)

        # 标题栏按钮
        button_flags_card = self.add_section(
            "标题栏按钮", "setButtonFlags 设置标题栏的窗口按钮，默认只有关闭按钮"
        )
        all_buttons_button = _create_button("显示全部按钮", variant.Outline, self)
        all_buttons_button.clicked.connect(
            lambda _checked=False: _open_transient_dialog(
                _create_all_buttons_dialog(self)
            )
        )
        no_buttons_button = _create_button("隐藏全部按钮", variant.Outline, self)
        no_buttons_button.clicked.connect(
            lambda _checked=False: _open_transient_dialog(
                _create_no_buttons_dialog(self)
            )
        )
        self.add_row(button_flags_card, [all_buttons_button, no_buttons_button])

        # 固定尺寸
        fixed_card = self.add_section("固定尺寸", "固定尺寸后窗口不能缩放")
        fixed_button = _create_button("固定尺寸", variant.Outline, self)
        fixed_button.clicked.connect(
            lambda _checked=False: _open_transient_dialog(_create_fixed_dialog(self))
        )
        self.add_item(fixed_card, fixed_button)

        # 粘性页脚
        sticky_card = self.add_section("粘性页脚", "内容区可滚动，页脚始终可见")
        sticky_button = _create_button("粘性页脚", variant.Outline, self)
        sticky_button.clicked.connect(
            lambda _checked=False: _open_transient_dialog(_create_sticky_dialog(self))
        )
        self.add_item(sticky_card, sticky_button)

        # 可滚动内容
        scroll_card = self.add_section(
            "可滚动内容", "内容较长时只滚动内容区，标题区保持在顶部"
        )
        scroll_button = _create_button("可滚动内容", variant.Outline, self)
        scroll_button.clicked.connect(
            lambda _checked=False: _open_transient_dialog(_create_scroll_dialog(self))
        )
        self.add_item(scroll_card, scroll_button)

        # 继承 ShadDialog 定制自己的对话框
        subclass_card = self.add_section(
            "继承 ShadDialog", "在子类中填充内容，窗口风格保持统一"
        )
        feedback_button = _create_button("发送反馈", variant.Outline, self)
        feedback_result = _create_muted_text(self)
        # 最近一次发送的反馈；size 小于 0 表示尚未发送
        feedback_state = {"size": -1, "is_contact_allowed": False}

        def update_feedback_result():
            if feedback_state["size"] < 0:
                feedback_result.setText("尚未发送反馈")
                return
            if feedback_state["is_contact_allowed"]:
                feedback_result.setText(
                    "已发送 %d 个字的反馈，允许邮件联系" % feedback_state["size"]
                )
            else:
                feedback_result.setText(
                    "已发送 %d 个字的反馈" % feedback_state["size"]
                )

        update_feedback_result()

        def open_feedback_dialog():
            dialog = _FeedbackDialog(self)

            def on_accepted():
                feedback_state["size"] = len(dialog.get_feedback())
                feedback_state["is_contact_allowed"] = dialog.is_contact_allowed()
                update_feedback_result()

            dialog.accepted.connect(on_accepted)
            _open_transient_dialog(dialog)

        feedback_button.clicked.connect(lambda _checked=False: open_feedback_dialog())
        self.add_row(subclass_card, [feedback_button, feedback_result])

        # exec 返回值
        exec_card = self.add_section(
            "exec 返回值", "exec() 以模态打开并阻塞，返回 Accepted 或 Rejected"
        )
        delete_button = _create_button("删除项目", variant.Destructive, self)
        exec_result = _create_muted_text(self)
        # 最近一次 exec() 的返回值，小于 0 表示尚未操作
        last_exec_result = {"value": -1}

        def update_exec_result():
            if last_exec_result["value"] < 0:
                exec_result.setText("尚未操作")
                return
            if last_exec_result["value"] == accepted:
                exec_result.setText("exec() 返回 Accepted：已删除")
            else:
                exec_result.setText("exec() 返回 Rejected：已取消")

        update_exec_result()

        def run_confirm_dialog():
            dialog = _create_confirm_dialog(self)
            result = dialog.exec()
            dialog.deleteLater()
            last_exec_result["value"] = int(result)
            update_exec_result()

        delete_button.clicked.connect(lambda _checked=False: run_confirm_dialog())
        self.add_row(exec_card, [delete_button, exec_result])

        # 没有父窗口的对话框不挡住页面，再次点击只提到最前
        standalone_card = self.add_section(
            "无父窗口", "无父窗口时没有遮罩，窗口在屏幕居中"
        )
        standalone_button = _create_button("打开独立对话框", variant.Outline, self)

        def open_standalone_dialog():
            dialog = self._standalone_dialog
            if dialog is not None:
                dialog.raise_()
                dialog.activateWindow()
                return
            dialog = _create_standalone_dialog()
            self._standalone_dialog = dialog
            _open_transient_dialog(dialog)

        standalone_button.clicked.connect(
            lambda _checked=False: open_standalone_dialog()
        )
        self.add_item(standalone_card, standalone_button)
