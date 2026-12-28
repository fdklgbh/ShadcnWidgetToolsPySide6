"""消息通知页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/NotificationPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import (
    FOCUS_RING_WIDTH,
    ExamplePage,
    add_stay_on_top_button,
    keep,
)

Shad = load()

Type = Shad.ShadNotificationType.Type
Position = Shad.ShadNotificationType.Position
Variant = Shad.ShadButtonType.Variant

DEFAULT_DURATION = 5000
POSITION_NAMES = ["上中", "下中", "左侧", "右侧", "左上", "右上", "左下", "右下"]

TYPE_DEMOS = [
    ("信息", "新版本", "版本 0.3 已发布，可以随时更新。", Type.Info),
    ("成功", "保存成功", "所有更改已同步到云端。", Type.Success),
    ("警告", "空间不足", "剩余空间低于 10%，请及时清理。", Type.Warning),
    ("错误", "上传失败", "网络连接已断开，请检查后重试。", Type.Error),
]


class NotificationPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "消息通知",
            "ShadNotification：从窗口边缘弹出的消息条，带倒计时，到时自动关闭。",
            parent,
        )
        self._position = Position.TopRight
        self._duration = DEFAULT_DURATION
        self._child_window = None

        type_card = self.add_section("类型", "不同类型显示不同的状态图标与倒计时颜色")
        type_buttons = []
        for button_text, title, text, notification_type in TYPE_DEMOS:
            button = Shad.ShadButton("", Variant.Outline, self)
            button.setText(button_text)
            button.clicked.connect(
                lambda _checked=False, k=notification_type, t=title, x=text: self._notify(k, t, x)
            )
            type_buttons.append(button)
        self.add_row(type_card, type_buttons)

        position_card = self.add_section("位置", "同一位置的消息条按顺序堆叠，关闭后其余的自动补位")
        position_group = Shad.ShadToggleGroup(Shad.ShadToggleGroupType.Single, self)
        position_group.setVariant(Shad.ShadToggleType.Variant.Outline)
        for name in POSITION_NAMES:
            position_group.addItem(name)
        position_group.setCurrentIndex(int(self._position))

        def on_position_changed(index):
            if index < 0:
                position_group.setCurrentIndex(int(self._position))
                return
            self._position = Position(index)
            self._notify(
                Type.Info, "位置已切换", "消息条现在显示在%s" % POSITION_NAMES[index]
            )

        position_group.currentIndexChanged.connect(on_position_changed)
        self.add_item(position_card, position_group)

        duration_card = self.add_section("显示时长", "倒计时结束后自动关闭")
        duration_slider = Shad.ShadSlider(Qt.Orientation.Horizontal, self)
        duration_slider.setRange(1, 10)
        duration_slider.setValue(self._duration // 1000)
        duration_slider.setFixedWidth(240)
        duration_label = Shad.ShadLabel(self)
        duration_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        duration_label.setText("%d 秒" % (self._duration // 1000))

        def on_duration_changed(value):
            self._duration = value * 1000
            duration_label.setText("%d 秒" % (self._duration // 1000))

        duration_slider.valueChanged.connect(on_duration_changed)
        self.add_row(duration_card, [duration_slider, duration_label])

        stack_card = self.add_section("堆叠与关闭", "超出窗口高度时先关闭最早的一条")
        long_text_button = Shad.ShadButton("", Variant.Outline, self)
        long_text_button.setText("长文本")
        long_text_button.clicked.connect(
            lambda: self._notify(
                Type.Info,
                "更新说明",
                "本次更新新增了消息通知组件，支持八个弹出位置、四种类型和倒计时进度条，"
                "文字较长时会自动换行，消息条的高度随之增加。",
            )
        )

        def burst():
            for index in range(1, 6):
                self._notify(
                    Type.Success,
                    "第 %d 条" % index,
                    "连续弹出的消息条依次排列。",
                    self._duration + index * 500,
                )

        burst_button = Shad.ShadButton("", Variant.Outline, self)
        burst_button.setText("连续弹出 5 条")
        burst_button.clicked.connect(burst)
        persistent_button = Shad.ShadButton("", Variant.Outline, self)
        persistent_button.setText("不自动关闭")
        persistent_button.clicked.connect(
            lambda: self._notify(
                Type.Warning, "需要手动关闭", "这条消息不会自动消失，点击右侧的关闭按钮。", 0
            )
        )
        close_all_button = Shad.ShadButton("", Variant.Secondary, self)
        close_all_button.setText("全部关闭")
        close_all_button.clicked.connect(lambda: Shad.ShadNotification.closeAll(self.window()))
        self.add_row(
            stack_card,
            [long_text_button, burst_button, persistent_button, close_all_button],
        )

        window_card = self.add_section("独立窗口", "通过 parent 参数指定在哪个窗口弹出")
        window_button = Shad.ShadButton("", Variant.Outline, self)
        window_button.setText("打开独立窗口")
        window_button.clicked.connect(self._open_child_window)
        self.add_item(window_card, window_button)

    def _notify(self, notification_type, title, text, duration=None, host=None):
        target = host if host is not None else self.window()
        delay = self._duration if duration is None else duration
        creator = {
            Type.Info: Shad.ShadNotification.info,
            Type.Success: Shad.ShadNotification.success,
            Type.Warning: Shad.ShadNotification.warning,
            Type.Error: Shad.ShadNotification.error,
        }[notification_type]
        creator(title, text, delay, self._position, target)

    def _open_child_window(self):
        if self._child_window is None:
            self._child_window = self._create_child_window()
        window = self._child_window
        window.show()
        window.raise_()

    def _create_child_window(self):
        child_window = Shad.ShadWidget()
        add_stay_on_top_button(child_window)
        child_window.resize(480, 320)
        child_window.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        child_window.setWindowTitle("独立窗口消息")
        layout = QVBoxLayout(child_window)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        description_label = Shad.ShadLabel(child_window)
        description_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        description_label.setWordWrap(True)
        description_label.setText(
            "把窗口作为最后一个参数传入，消息条就会在该窗口内弹出，位置和时长沿用页面上的设置。"
        )
        layout.addWidget(description_label)
        layout.addStretch(1)
        button_layout = QHBoxLayout()
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.setSpacing(8 - 2 * FOCUS_RING_WIDTH)
        local_button = Shad.ShadButton(child_window)
        local_button.setText("在此窗口显示")
        main_button = Shad.ShadButton("", Variant.Outline, child_window)
        main_button.setText("在主窗口显示")
        close_all_button = Shad.ShadButton("", Variant.Secondary, child_window)
        close_all_button.setText("全部关闭")
        local_button.clicked.connect(
            lambda: self._notify(
                Type.Success, "独立窗口中的消息", "显示在当前窗口。", host=child_window
            )
        )
        main_button.clicked.connect(
            lambda: self._notify(Type.Info, "来自独立窗口的消息", "显示在主窗口。")
        )
        close_all_button.clicked.connect(
            lambda: Shad.ShadNotification.closeAll(child_window)
        )
        button_layout.addWidget(local_button)
        button_layout.addWidget(main_button)
        button_layout.addWidget(close_all_button)
        button_layout.addStretch(1)
        layout.addLayout(button_layout)
        keep(layout, button_layout)
        return child_window
