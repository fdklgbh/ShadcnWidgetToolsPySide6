"""按键页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/KbdPage.cpp。"""

from PySide6.QtCore import QKeyCombination, Qt
from PySide6.QtGui import QAction, QKeySequence

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FIELD_WIDTH, FOCUS_RING_WIDTH, ExamplePage, keep

Shad = load()

Variant = Shad.ShadButtonType.Variant
Icon = Shad.ShadIconType.IconName
Position = Shad.ShadInputGroupType.AddonPosition
Color = Shad.ShadThemeType.ThemeColor

kControl = Qt.KeyboardModifier.ControlModifier
kAlt = Qt.KeyboardModifier.AltModifier
kShift = Qt.KeyboardModifier.ShiftModifier
kMeta = Qt.KeyboardModifier.MetaModifier
kNone = Qt.KeyboardModifier.NoModifier


def muted_text(text, parent):
    """句子中的普通文字：text-sm text-muted-foreground。"""
    label = Shad.ShadLabel(text, parent)
    label.setColorRole(Color.MutedForeground)
    return label


def sequence(modifiers, key):
    """按修饰键 + 主键生成 QKeySequence（对应 C++ 的 QKeySequence(Qt::CTRL | Qt::Key_X)）。"""
    return QKeySequence(QKeyCombination(modifiers, key))


def sequence_group(value, parent):
    """按 QKeySequence 生成的按键组合。"""
    group = Shad.ShadKbdGroup(parent)
    group.setKeySequence(value)
    return group


class KbdPage(ExamplePage):
    """ShadKbd / ShadKbdGroup 示例页。"""

    def __init__(self, parent=None, toaster=None):
        super().__init__(
            "按键",
            "ShadKbd / ShadKbdGroup：显示键盘按键或快捷键，并可绑定为真正的快捷键。",
            parent,
        )
        self._toaster = toaster

        self._build_basic()
        self._build_sequence()
        self._build_sentence()
        self._build_tooltip()
        self._build_action()
        self._build_record()
        self._build_input_group()

    def _notify(self, title, description):
        if self._toaster is not None:
            self._toaster.add(title, description)

    # kbd-demo
    def _build_basic(self):
        card = self.add_section(
            "基础用法",
            "按键名称按平台显示，按键之间可插入普通文字",
        )
        # 四个修饰键按平台显示：macOS 为 ⌃ ⌥ ⇧ ⌘，其他平台为 Ctrl Alt Shift Win / Meta
        modifier_keys = Shad.ShadKbdGroup.keyTexts(
            QKeyCombination(kControl | kAlt | kShift | kMeta, Qt.Key(0))
        )
        modifier_group = Shad.ShadKbdGroup(modifier_keys, self)

        # 按键之间插入 "+"：macOS 的习惯写法不带加号（平台条件编译，Windows 下保留）
        combo_group = Shad.ShadKbdGroup(self)
        combo_keys = Shad.ShadKbdGroup.keyTexts(sequence(kControl, Qt.Key.Key_B))
        for index, key in enumerate(combo_keys):
            if index > 0:
                combo_group.addText("+")
            combo_group.addKey(key)
        self.add_row(card, [modifier_group, combo_group])

    def _build_sequence(self):
        card = self.add_section("按键序列", "setKeySequence：按平台显示组合键")
        groups = [
            sequence_group(sequence(kControl | kShift, Qt.Key.Key_P), self),
            sequence_group(sequence(kAlt, Qt.Key.Key_Return), self),
            sequence_group(QKeySequence(QKeySequence.StandardKey.Find), self),
            sequence_group(
                QKeySequence.fromString("Ctrl+K, Ctrl+S"),
                self,
            ),
        ]
        self.add_row(card, groups)

    # kbd-group：句子中的快捷键
    def _build_sentence(self):
        card = self.add_section("句子中", "与文字一起排列")
        self.add_row(
            card,
            [
                muted_text("使用", self),
                sequence_group(sequence(kControl, Qt.Key.Key_B), self),
                muted_text("或", self),
                sequence_group(sequence(kControl, Qt.Key.Key_J), self),
                muted_text("打开命令面板", self),
            ],
        )

    # kbd-tooltip：快捷键由 QAction 绑定到按钮，提示中以反色显示
    def _build_tooltip(self):
        card = self.add_section("提示中", "按钮绑定快捷键，提示中显示同一组合键")
        file_group = Shad.ShadButtonGroup(self)
        shortcuts = (
            ("保存", "保存更改", sequence(kNone, Qt.Key.Key_S)),
            ("打印", "打印文档", sequence(kControl, Qt.Key.Key_P)),
        )
        for text, tool_tip, shortcut in shortcuts:
            button = Shad.ShadButton(file_group)
            button.setVariant(Variant.Outline)
            button.setText(text)
            button.setToolTip(tool_tip)
            # 快捷键挂在按钮上：按钮所在页面显示时生效，输入框编辑文字时不会抢占普通按键
            action = QAction(button)
            action.setText(tool_tip)
            action.setShortcut(shortcut)
            action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
            button.addAction(action)
            action.triggered.connect(button.click)
            keep(action)
            Shad.ShadTooltip.setShortcut(button, shortcut)
            button.clicked.connect(
                lambda *_args, description=tool_tip: self._notify(description, "已执行")
            )
            file_group.addWidget(button)
        self.add_item(card, file_group)

    # 跟随 QAction：快捷键变化时按键组自动更新，触发由 QAction 负责
    def _build_action(self):
        card = self.add_section(
            "跟随 QAction",
            "bindAction：显示 QAction 的快捷键并随之更新",
        )
        export_button = Shad.ShadButton(self)
        export_button.setVariant(Variant.Outline)
        export_button.setText("导出")
        export_action = QAction(export_button)
        export_action.setText("导出")
        plain = sequence(kControl, Qt.Key.Key_E)
        shifted = sequence(kControl | kShift, Qt.Key.Key_E)
        export_action.setShortcut(plain)
        export_action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        export_button.addAction(export_action)
        export_action.triggered.connect(export_button.click)
        keep(export_action)

        def notify_export(*_args):
            self._notify(
                "导出",
                export_action.shortcut().toString(QKeySequence.SequenceFormat.NativeText),
            )

        export_button.clicked.connect(notify_export)

        export_keys = Shad.ShadKbdGroup(self)
        export_keys.bindAction(export_action)

        switch_button = Shad.ShadButton(self)
        switch_button.setVariant(Variant.Ghost)
        switch_button.setText("切换快捷键")

        def switch_shortcut(*_args):
            export_action.setShortcut(
                shifted if export_action.shortcut() == plain else plain
            )

        switch_button.clicked.connect(switch_shortcut)
        self.add_row(card, [export_button, export_keys, switch_button])

    # 录制快捷键：只记录与显示，不注册快捷键
    def _build_record(self):
        card = self.add_section(
            "录制快捷键",
            "ShadKeySequenceEdit：点击后按下组合键录制",
        )
        recorder = Shad.ShadKeySequenceEdit(self)
        recorder.setFixedWidth(FIELD_WIDTH // 4 * 3 + 2 * FOCUS_RING_WIDTH)
        recorded_label = muted_text("", self)

        def update_recorded_label(*_args):
            # 显示用 NativeText（macOS 为 ⌘Y，其他平台为 Ctrl+Y）
            value = recorder.getKeySequence()
            if value.isEmpty():
                recorded_label.setText("当前值：未设置")
            else:
                recorded_label.setText(
                    "当前值：{}".format(
                        value.toString(QKeySequence.SequenceFormat.NativeText)
                    )
                )

        recorder.keySequenceChanged.connect(update_recorded_label)
        update_recorded_label()
        self.add_row(card, [recorder, recorded_label])

    # kbd-input-group：Ctrl+K 聚焦搜索框
    def _build_input_group(self):
        card = self.add_section("输入组中", "绑定快捷键，按下后聚焦搜索框")
        search_group = Shad.ShadInputGroup(self)
        search_group.setFixedWidth(FIELD_WIDTH + 2 * FOCUS_RING_WIDTH)
        search_group.getInput().setPlaceholderText("搜索...")
        search_group.addIcon(Position.InlineStart, Icon.Search)
        search_keys = Shad.ShadKbdGroup(search_group)
        search_keys.setKeySequence(sequence(kControl, Qt.Key.Key_K))
        search_keys.setShortcutEnabled(True)

        def focus_search():
            search_input = search_group.getInput()
            search_input.setFocus(Qt.FocusReason.ShortcutFocusReason)
            search_input.selectAll()

        search_keys.activated.connect(focus_search)
        search_group.addWidget(Position.InlineEnd, search_keys)
        self.add_item(card, search_group)

