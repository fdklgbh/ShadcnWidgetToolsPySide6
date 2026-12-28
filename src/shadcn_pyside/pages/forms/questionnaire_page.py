"""问卷页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/QuestionnairePage.cpp。"""

from PySide6.QtCore import Qt

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

QUESTIONNAIRE_WIDTH = 448
MAX_MODULES = 2

# 题目名与选项值使用与语言无关的 id，结果文字中按 id 显示中文
DISPLAY_TEXTS = {
    "direction": "方向",
    "timeline": "时间线",
    "approval": "审批",
    "handoff": "交接",
    "report": "汇报",
    "progress": "进度",
    "decision": "决策",
    "risk": "风险",
    "nextStep": "下一步",
    "time": "时间",
    "now": "现在",
    "nextCycle": "下个周期",
    "backlog": "待办",
    "platform": "平台",
    "suggestion": "建议",
    "role": "角色",
    "engineering": "开发",
    "design": "设计",
    "product": "产品",
    "years": "年限",
    "rating": "评分",
    "good": "好",
    "okay": "一般",
    "poor": "差",
    "modules": "模块",
    "account": "账号",
    "payment": "支付",
    "notification": "通知",
    "reporting": "报表",
    "invoice": "发票",
    "need": "需要",
    "noNeed": "不需要",
    "invoiceTitle": "抬头",
    "note": "备注",
}


def _display_text(identifier):
    """输入框中的回答与没有显示文字的选项值原样显示。"""
    return DISPLAY_TEXTS.get(identifier, identifier)


def _create_questionnaire(parent):
    questionnaire = Shad.ShadQuestionnaire(parent)
    questionnaire.setMaximumWidth(QUESTIONNAIRE_WIDTH)
    return questionnaire


def _new_result():
    """最近一次提交的答案。"""
    return {"submitted": False, "names": [], "answers": {}}


def _update_result_text(label, result):
    if not result["submitted"]:
        label.setText("尚未提交")
        return
    parts = []
    for name in result["names"]:
        values = [_display_text(value) for value in result["answers"].get(name, [])]
        parts.append("%s：%s" % (_display_text(name), "、".join(values)))
    label.setText("已提交 " + "；".join(parts))


def _create_result_label(parent, result):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    label.setWordWrap(True)
    _update_result_text(label, result)
    return label


def _show_result(questionnaire, label, result):
    def on_submitted():
        result["submitted"] = True
        result["names"] = questionnaire.getItems()
        result["answers"] = questionnaire.getAllAnswers()
        _update_result_text(label, result)

    questionnaire.submitted.connect(on_submitted)


def _create_result_for(questionnaire, parent):
    result = _new_result()
    label = _create_result_label(parent, result)
    _show_result(questionnaire, label, result)
    return label


def _add_question(questionnaire, name, title, description=""):
    """添加题目，description 为空时不设置说明。"""
    questionnaire.addItem(name, title, description)


def _add_option(questionnaire, name, value, label, description=""):
    """添加选项，description 为空时不设置说明。"""
    questionnaire.addChoice(name, value, label, description)


def _add_project_items(questionnaire):
    """项目问卷的三道题。"""
    direction = "direction"
    report = "report"
    time = "time"
    _add_question(questionnaire, direction, "接下来先做什么？", "也可以写下其他想法。")
    questionnaire.setItemRequired(direction, True)
    _add_option(questionnaire, direction, "timeline", "工具调用时间线", "展示操作与结果。")
    _add_option(questionnaire, direction, "approval", "审批节点", "敏感操作前确认。")
    _add_option(questionnaire, direction, "handoff", "任务交接", "跟踪委派的工作。")
    questionnaire.setItemInput(direction, "其他想法…")

    _add_question(questionnaire, report, "汇报包含哪些内容？", "可多选。")
    questionnaire.setItemMultiple(report, True)
    _add_option(questionnaire, report, "progress", "进度")
    _add_option(questionnaire, report, "decision", "决策")
    _add_option(questionnaire, report, "risk", "风险")
    _add_option(questionnaire, report, "nextStep", "下一步")

    _add_question(questionnaire, time, "什么时候开始？")
    questionnaire.setItemRequired(time, True)
    _add_option(questionnaire, time, "now", "现在开始")
    _add_option(questionnaire, time, "nextCycle", "下个周期")
    _add_option(questionnaire, time, "backlog", "放进待办")


class QuestionnairePage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("问卷", "ShadQuestionnaire：多步问卷。", parent)

        # 基础用法：按字母键快速选择
        basic_card = self.add_section("基础用法", "按字母键快速选择")
        basic = _create_questionnaire(self)
        _add_project_items(basic)
        basic.setShortcuts(Shad.ShadQuestionnaireType.Shortcuts.Letters)
        basic.setSubmitText("保存计划")
        self.add_stretch_item(basic_card, basic)
        self.add_stretch_item(basic_card, _create_result_for(basic, self))

        # 多选
        multiple_card = self.add_section("多选", "setItemMultiple")
        multiple = _create_questionnaire(self)
        platform = "platform"
        _add_question(multiple, platform, "需要支持哪些平台？", "至少选一项。")
        multiple.setItemRequired(platform, True)
        multiple.setItemMultiple(platform, True)
        multiple.addChoice(platform, "windows", "Windows")
        multiple.addChoice(platform, "macos", "macOS")
        multiple.addChoice(platform, "linux", "Linux")
        self.add_stretch_item(multiple_card, multiple)
        self.add_stretch_item(multiple_card, _create_result_for(multiple, self))

        # 自由输入
        freeform_card = self.add_section("自由输入", "setItemInput")
        freeform = _create_questionnaire(self)
        suggestion = "suggestion"
        _add_question(freeform, suggestion, "还有什么建议？")
        freeform.setItemRequired(suggestion, True)
        freeform.setItemInput(suggestion, "写下你的建议…")
        self.add_stretch_item(freeform_card, freeform)
        self.add_stretch_item(freeform_card, _create_result_for(freeform, self))

        # 跳过：非必答题可跳过
        skip_card = self.add_section("跳过", "非必答题可跳过")
        skippable = _create_questionnaire(self)
        role = "role"
        years = "years"
        _add_question(skippable, role, "你的角色是？", "可以跳过。")
        _add_option(skippable, role, "engineering", "开发")
        _add_option(skippable, role, "design", "设计")
        _add_option(skippable, role, "product", "产品")
        _add_question(skippable, years, "工作几年了？")
        _add_option(skippable, years, "1", "1 年以内")
        _add_option(skippable, years, "3", "1 到 3 年")
        _add_option(skippable, years, "5", "3 年以上")
        self.add_stretch_item(skip_card, skippable)
        self.add_stretch_item(skip_card, _create_result_for(skippable, self))

        # 数字快捷键
        shortcut_card = self.add_section("数字快捷键", "按数字键选择")
        numbers = _create_questionnaire(self)
        numbers.setShortcuts(Shad.ShadQuestionnaireType.Shortcuts.Numbers)
        rating = "rating"
        _add_question(numbers, rating, "整体体验如何？")
        numbers.setItemRequired(rating, True)
        _add_option(numbers, rating, "good", "很好")
        _add_option(numbers, rating, "okay", "一般")
        _add_option(numbers, rating, "poor", "不太好")
        self.add_stretch_item(shortcut_card, numbers)
        self.add_stretch_item(shortcut_card, _create_result_for(numbers, self))

        # 自定义校验
        validation_card = self.add_section("自定义校验", "setItemError")
        validated = _create_questionnaire(self)
        modules = "modules"
        _add_question(validated, modules, "先启用哪些模块？", "最多选两项。")
        validated.setItemRequired(modules, True)
        validated.setItemMultiple(modules, True)
        _add_option(validated, modules, "account", "账号")
        _add_option(validated, modules, "payment", "支付")
        _add_option(validated, modules, "notification", "通知")
        _add_option(validated, modules, "reporting", "报表")

        def update_module_error():
            """按当前答案设置错误信息。"""
            is_too_many = len(validated.getAnswers(modules)) > MAX_MODULES
            validated.setItemError(modules, "最多选两项。" if is_too_many else "")

        def on_answers_changed(name):
            if name == modules:
                update_module_error()

        validated.answersChanged.connect(on_answers_changed)
        update_module_error()
        self.add_stretch_item(validation_card, validated)
        self.add_stretch_item(validation_card, _create_result_for(validated, self))

        # 外部控制：切换、恢复与重置
        control_card = self.add_section("外部控制", "切换、恢复与重置")
        controlled = _create_questionnaire(self)
        _add_project_items(controlled)
        jump_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        jump_button.setText("最后一题")
        restore_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        restore_button.setText("恢复答案")
        reset_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        reset_button.setText("重置")
        jump_button.clicked.connect(lambda: controlled.setCurrentItem("time"))

        def restore_answers():
            controlled.setAnswers("direction", ["approval"])
            controlled.setAnswers("report", ["progress", "risk"])
            controlled.setCurrentItem("time")

        restore_button.clicked.connect(restore_answers)
        reset_button.clicked.connect(controlled.reset)
        self.add_row(control_card, [jump_button, restore_button, reset_button])
        self.add_stretch_item(control_card, controlled)

        # 条件题目
        condition_card = self.add_section("条件题目", "setItemDisabled")
        conditional = _create_questionnaire(self)
        invoice = "invoice"
        invoice_title = "invoiceTitle"
        note = "note"
        no_invoice = "noNeed"
        _add_question(conditional, invoice, "需要发票吗？")
        conditional.setItemRequired(invoice, True)
        _add_option(conditional, invoice, "need", "需要")
        _add_option(conditional, invoice, no_invoice, "不需要")
        _add_question(conditional, invoice_title, "发票抬头")
        conditional.setItemRequired(invoice_title, True)
        _add_question(conditional, note, "订单备注")
        conditional.setItemInput(invoice_title, "公司名称")
        conditional.setItemInput(note, "选填")

        def on_conditional_answers_changed(name):
            if name == invoice:
                conditional.setItemDisabled(
                    invoice_title, list(conditional.getAnswers(name)) == [no_invoice]
                )

        conditional.answersChanged.connect(on_conditional_answers_changed)
        self.add_stretch_item(condition_card, conditional)
        self.add_stretch_item(condition_card, _create_result_for(conditional, self))

        # 自定义进度：用进度条显示进度
        progress_card = self.add_section("自定义进度", "用进度条显示进度")
        progressed = _create_questionnaire(self)
        progressed.setProgressVisible(False)
        _add_project_items(progressed)
        progress = Shad.ShadProgress(self)
        progress.setMaximumWidth(QUESTIONNAIRE_WIDTH)

        def update_progress():
            count = progressed.getItemCount()
            progress.setValue(
                (progressed.getCurrentIndex() + 1) * 100 // count if count > 0 else 0
            )

        progressed.currentItemChanged.connect(update_progress)
        update_progress()
        self.add_stretch_item(progress_card, progress)
        self.add_stretch_item(progress_card, progressed)

        # 对话框：提交后关闭
        dialog_card = self.add_section("对话框", "提交后关闭")
        dialog_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        dialog_button.setText("开始问卷")
        dialog_result = _create_result_label(self, _new_result())

        def open_dialog():
            dialog = Shad.ShadDialog("", "", self)
            dialog.setTitle("项目问卷")
            questionnaire = Shad.ShadQuestionnaire(dialog)
            _add_project_items(questionnaire)
            dialog.contentLayout().addWidget(questionnaire)
            result = _new_result()
            _show_result(questionnaire, dialog_result, result)
            questionnaire.submitted.connect(dialog.accept)
            # ExampleLayout::openTransientDialog：关闭后销毁
            dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            dialog.open()

        dialog_button.clicked.connect(open_dialog)
        self.add_item(dialog_card, dialog_button)
        self.add_stretch_item(dialog_card, dialog_result)
