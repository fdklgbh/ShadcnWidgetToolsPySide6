"""通知页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ToastPage.cpp。

已导出 ShadToastOptions（actionText / duration / closable）与 ShadToaster.updateToast，
因此操作按钮、单条时长、异步任务更新都是原生行为。本参考页用 ShadToaster.actionTriggered(int id)
信号按 id 分发回调；需要直接传回调时也可用绑定层适配的 ShadToastOptions.onAction（见 callbacks.py）。
"""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import (
    FOCUS_RING_WIDTH,
    ExamplePage,
    add_stay_on_top_button,
    keep,
)

Shad = load()

Type = Shad.ShadToastType.Type
Position = Shad.ShadToastType.Position
Variant = Shad.ShadButtonType.Variant

CHILD_WINDOW_WIDTH = 440
CHILD_WINDOW_HEIGHT = 280
CHILD_WINDOW_PADDING = 24
CHILD_WINDOW_GAP = 16
BUTTON_GAP = 8 - 2 * FOCUS_RING_WIDTH

POSITION_NAMES = ["左上", "上中", "右上", "左下", "下中", "右下"]

TYPE_DEMOS = [
    ("默认", "事件已创建", "星期日，12 月 3 日 上午 9:00", Type.Default),
    ("成功", "保存成功", "所有更改已同步到云端。", Type.Success),
    ("信息", "有新版本可用", "版本 0.2 包含 Toast 与 Resizable 组件。", Type.Info),
    ("警告", "存储空间不足", "剩余空间低于 10%，请及时清理。", Type.Warning),
    ("错误", "上传失败", "网络连接已断开，请检查后重试。", Type.Error),
]


def _create_child_window(main_toaster):
    window = Shad.ShadWidget()
    add_stay_on_top_button(window)
    window.resize(CHILD_WINDOW_WIDTH, CHILD_WINDOW_HEIGHT)
    window.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
    window.setWindowTitle("子窗口通知")
    layout = QVBoxLayout(window)
    layout.setContentsMargins(
        CHILD_WINDOW_PADDING, CHILD_WINDOW_PADDING, CHILD_WINDOW_PADDING, CHILD_WINDOW_PADDING
    )
    layout.setSpacing(CHILD_WINDOW_GAP)
    description_label = Shad.ShadLabel(window)
    description_label.setColorRole(Shad.ShadThemeType.MutedForeground)
    description_label.setWordWrap(True)
    description_label.setText("ShadToaster::forWindow(window) 返回本窗口的 toaster。")
    layout.addWidget(description_label)
    layout.addStretch(1)
    button_layout = QHBoxLayout()
    button_layout.setContentsMargins(0, 0, 0, 0)
    button_layout.setSpacing(BUTTON_GAP)
    local_button = Shad.ShadButton(window)
    local_button.setText("在此窗口显示")
    main_button = Shad.ShadButton("", Variant.Outline, window)
    main_button.setText("在主窗口显示")

    def show_local():
        Shad.ShadToaster.forWindow(window).add(
            "子窗口中的通知", "显示在当前窗口。", Type.Success
        )

    def show_main():
        main_toaster.add("来自子窗口的通知", "显示在主窗口。")

    local_button.clicked.connect(show_local)
    main_button.clicked.connect(show_main)
    button_layout.addWidget(local_button)
    button_layout.addWidget(main_button)
    button_layout.addStretch(1)
    layout.addLayout(button_layout)
    keep(layout, button_layout)
    return window


class ToastPage(ExamplePage):
    def __init__(self, parent=None, toaster=None):
        super().__init__(
            "通知",
            "ShadToaster：在窗口内短暂显示的通知消息，悬停时展开。",
            parent,
        )
        if toaster is None:
            toaster = Shad.ShadToaster(self)
        self._toaster = toaster
        self._child_window = None

        position_card = self.add_section("位置", "切换位置后已显示的通知随之移动")
        position_group = Shad.ShadToggleGroup(Shad.ShadToggleGroupType.Single, self)
        position_group.setVariant(Shad.ShadToggleType.Variant.Outline)
        for name in POSITION_NAMES:
            position_group.addItem(name)
        position_group.setCurrentIndex(int(toaster.getPosition()))

        def on_position_changed(index):
            if index < 0:
                position_group.setCurrentIndex(int(toaster.getPosition()))
                return
            toaster.setPosition(Position(index))
            toaster.add("位置已切换", "通知现在显示在%s" % POSITION_NAMES[index])

        position_group.currentIndexChanged.connect(on_position_changed)
        self.add_item(position_card, position_group)

        type_card = self.add_section("类型", "不同类型显示不同的状态图标")
        type_buttons = []
        for button_text, title, description, toast_type in TYPE_DEMOS:
            button = Shad.ShadButton("", Variant.Outline, self)
            button.setText(button_text)
            button.clicked.connect(
                lambda _checked=False, t=title, d=description, k=toast_type: toaster.add(t, d, k)
            )
            type_buttons.append(button)
        self.add_row(type_card, type_buttons)

        action_card = self.add_section("操作按钮", "通知中显示操作按钮，点击后执行回调")

# C++ 用 ShadToastOptions::onAction 原地挂回调；本页保留按 toast id 记录待执行动作、
# 再统一处理 actionTriggered(int id) 的写法。直接赋 onAction 的适配入口见 callbacks.py。
        pending_actions = {}

        def on_action_triggered(toast_id):
            action = pending_actions.pop(toast_id, None)
            if action is not None:
                action()

        toaster.actionTriggered.connect(on_action_triggered)

        def on_delete_file(_checked=False):
            options = Shad.ShadToastOptions()
            options.title = "文件已删除"
            options.description = "报告.pdf 已移到回收站。"
            options.actionText = "撤销"

            def undo():
                toaster.dismiss(toast_id)
                toaster.add("已撤销", "报告.pdf 已恢复。", Type.Success)

            toast_id = toaster.add(options)
            pending_actions[toast_id] = undo

        undo_button = Shad.ShadButton("", Variant.Outline, self)
        undo_button.setText("删除文件")
        undo_button.clicked.connect(on_delete_file)
        self.add_row(action_card, [undo_button])

        promise_card = self.add_section("异步任务", "先显示加载状态，任务结束后更新为成功或失败")

        def run_task(is_failure):
            toast_id = toaster.add("正在创建事件", "请稍候……", Type.Loading)

            def finish():
                result = Shad.ShadToastOptions()
                if is_failure:
                    result.title = "创建失败"
                    result.description = "服务器暂时不可用。"
                    result.type = Type.Error
                else:
                    result.title = "事件已创建"
                    result.description = "星期日，12 月 3 日 上午 9:00"
                    result.type = Type.Success
                toaster.updateToast(toast_id, result)

            QTimer.singleShot(2000, finish)

        success_button = Shad.ShadButton("", Variant.Outline, self)
        success_button.setText("创建事件")
        success_button.clicked.connect(lambda: run_task(False))
        failure_button = Shad.ShadButton("", Variant.Outline, self)
        failure_button.setText("创建事件（模拟失败）")
        failure_button.clicked.connect(lambda: run_task(True))
        self.add_row(promise_card, [success_button, failure_button])

        stack_card = self.add_section("堆叠与关闭", "收起时显示最新 3 条，悬停展开")

        def burst():
            for index in range(1, 6):
                toaster.add(
                    "第 %d 条通知" % index, "悬停在通知上可以展开查看全部。", Type.Info
                )

        def persistent(_checked=False):
            options = Shad.ShadToastOptions()
            options.title = "需要手动关闭"
            options.description = "这条通知不会自动消失，点击右侧的关闭按钮。"
            options.duration = 0
            toaster.add(options)

        burst_button = Shad.ShadButton("", Variant.Outline, self)
        burst_button.setText("连续弹出 5 条")
        burst_button.clicked.connect(burst)
        persistent_button = Shad.ShadButton("", Variant.Outline, self)
        persistent_button.setText("不自动关闭")
        persistent_button.clicked.connect(persistent)
        dismiss_all_button = Shad.ShadButton("", Variant.Secondary, self)
        dismiss_all_button.setText("全部关闭")
        dismiss_all_button.clicked.connect(lambda: toaster.dismissAll())
        self.add_row(stack_card, [burst_button, persistent_button, dismiss_all_button])

        window_card = self.add_section("子窗口", "ShadToaster::forWindow 按窗口显示通知")
        window_button = Shad.ShadButton("", Variant.Outline, self)
        window_button.setText("打开子窗口")

        def open_child_window():
            window = _create_child_window(toaster)
            self._child_window = window
            window.show()
            window.raise_()
            window.move(
                window.x() + 40 if window.x() else 60, window.y() if window.y() else 120
            )

        window_button.clicked.connect(open_child_window)
        self.add_item(window_card, window_button)
