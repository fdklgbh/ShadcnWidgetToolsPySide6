"""命令面板页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/CommandPage.cpp。"""

from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

Icon = Shad.ShadIconType.IconName
Variant = Shad.ShadButtonType.Variant
COMMAND_WIDTH = 450


def _create_status_label(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


def _fill_command(command, status):
    shortcut = Shad.ShadKbdGroup.shortcutText
    suggestion_group = command.addGroup("建议")
    calendar_action = command.addItem("日历", Icon.CalendarDays)
    command.setItemKeywords(calendar_action, ["calendar", "rili"])
    emoji_action = command.addItem("搜索表情", Icon.Smile)
    command.setItemKeywords(emoji_action, ["emoji"])
    calculator_action = command.addItem("计算器", Icon.Calculator)
    calculator_action.setEnabled(False)
    command.addSeparator()
    settings_group = command.addGroup("设置")
    profile_action = command.addItem(
        "个人资料", Icon.User, shortcut(QKeySequence("Ctrl+P"))
    )
    billing_action = command.addItem("账单", Icon.CreditCard, shortcut(QKeySequence("Ctrl+B")))
    settings_action = command.addItem("设置", Icon.Settings, shortcut(QKeySequence("Ctrl+S")))

    last_action = {"action": None}

    def update_status():
        action = last_action["action"]
        status.setText("最近点击: 无" if action is None else "最近点击: %s" % action.text())

    def on_triggered(action):
        last_action["action"] = action
        update_status()

    command.itemTriggered.connect(on_triggered)
    update_status()
    keep(suggestion_group, calendar_action, emoji_action, calculator_action, settings_group,
         profile_action, billing_action, settings_action)
    return command


class CommandPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("命令面板", "ShadCommand：搜索并执行命令。", parent)

        basic_card = self.add_section("基础用法", "分组、图标与快捷键")
        basic_status = _create_status_label(self)
        command = Shad.ShadCommand(self)
        command.setMinimumWidth(COMMAND_WIDTH)
        _fill_command(command, basic_status)
        self.add_item(basic_card, command)
        self.add_item(basic_card, basic_status)

        dialog_card = self.add_section("对话框", "全局快捷键打开，点击外部关闭")
        dialog_status = _create_status_label(self)
        Shad.ShadCommandDialog.setDefaultShortcut(QKeySequence("Ctrl+K"))
        dialog = Shad.ShadCommandDialog(self)
        _fill_command(dialog.command(), dialog_status)
        open_button = Shad.ShadButton("", Variant.Outline, self)
        open_button.setText("打开命令面板")
        open_button.clicked.connect(dialog.open)
        resizable_switch = Shad.ShadSwitch(self)
        resizable_switch.setText("可调整尺寸")
        resizable_switch.toggled.connect(dialog.setResizable)
        self.add_row(dialog_card, [open_button, resizable_switch, dialog_status])
        shortcut_edit = Shad.ShadKeySequenceEdit(dialog.getShortcut(), self)
        shortcut_edit.keySequenceChanged.connect(dialog.setShortcut)
        shortcut_label = Shad.ShadLabel(self)
        shortcut_label.setText("快捷键")
        self.add_row(dialog_card, [shortcut_label, shortcut_edit])
        keep(dialog, shortcut_edit)
