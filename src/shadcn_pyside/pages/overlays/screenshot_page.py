"""截图页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ScreenshotPage.cpp。"""

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QKeySequence, QPixmap
from PySide6.QtWidgets import QLabel

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FIELD_WIDTH, ExamplePage

Shad = load()

PREVIEW_WIDTH = 360
PREVIEW_HEIGHT = 220
DEFAULT_SHORTCUT = QKeySequence("Ctrl+Alt+S")


def _native_text(sequence):
    return sequence.toString(QKeySequence.SequenceFormat.NativeText)


DEFAULT_SHORTCUT_TEXT = _native_text(DEFAULT_SHORTCUT)


def _create_muted_text(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    label.setWordWrap(True)
    return label


class ScreenshotPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "截图",
            "ShadScreenshot：框选屏幕区域或单击窗口截图，可添加标注，复制、保存或钉在屏幕上。",
            parent,
        )
        variant = Shad.ShadButtonType.Variant

        # 基础用法
        basic_card = self.add_section(
            "基础用法", "拖动框选或单击窗口，Enter 完成，Esc 取消"
        )
        screenshot = Shad.ShadScreenshot(self)

        own_windows_switch = Shad.ShadSwitch(self)
        own_windows_switch.setText("截图包含本程序窗口")
        own_windows_switch.toggled.connect(screenshot.setOwnWindowsVisible)
        corner_pin_switch = Shad.ShadSwitch(self)
        corner_pin_switch.setText("选区右上角显示钉住按钮")
        corner_pin_switch.toggled.connect(screenshot.setCornerPinButtonVisible)
        self.add_row(basic_card, [own_windows_switch, corner_pin_switch])

        start_button = Shad.ShadButton("", variant.Default, self)
        start_button.setShadIcon(Shad.ShadIconType.Crop)
        start_button.setEnabled(Shad.ShadScreenshot.isSupported())
        start_button.setText("开始截图")
        view_button = Shad.ShadButton("", variant.Outline, self)
        view_button.setShadIcon(Shad.ShadIconType.Maximize)
        view_button.setEnabled(False)
        view_button.setText("查看大图")
        clear_button = Shad.ShadButton("", variant.Outline, self)
        clear_button.setShadIcon(Shad.ShadIconType.Trash2)
        clear_button.setEnabled(False)
        clear_button.setText("清除图片")
        close_pins_button = Shad.ShadButton("", variant.Outline, self)
        close_pins_button.setShadIcon(Shad.ShadIconType.PinOff)
        close_pins_button.setEnabled(False)
        close_pins_button.setText("关闭全部贴图")
        self.add_row(
            basic_card,
            [start_button, view_button, clear_button, close_pins_button],
        )

        status_label = _create_muted_text(self)
        self.add_stretch_item(basic_card, status_label)

        preview_label = QLabel(self)
        preview_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )
        preview_label.hide()
        self.add_item(basic_card, preview_label)

        viewer = Shad.ShadImageViewer(self)
        # 截图结果状态：status / 尺寸 / 文件路径
        state = {"status": "ready", "size": QSize(), "file_path": ""}

        def update_status_text():
            status = state["status"]
            if status == "ready":
                status_label.setText("结果: 无")
            elif status == "unavailable":
                status_label.setText(
                    "结果: 无法开始截图，当前平台不支持或没有屏幕录制权限"
                )
            elif status == "captured":
                status_label.setText(
                    "结果: 已截取 %d × %d"
                    % (state["size"].width(), state["size"].height()),
                )
            elif status == "saved":
                status_label.setText("结果: 已保存到 " + state["file_path"])
            elif status == "save_failed":
                status_label.setText("结果: 保存失败, " + state["file_path"])
            elif status == "cancelled":
                status_label.setText("结果: 已取消")
            elif status == "pinned":
                status_label.setText(
                    "结果: 已钉在屏幕上，拖动移动，滚轮缩放，双击或 Esc 关闭"
                )

        update_status_text()

        def on_start_clicked():
            if not screenshot.start():
                state["status"] = "unavailable"
                update_status_text()

        start_button.clicked.connect(lambda _checked=False: on_start_clicked())
        view_button.clicked.connect(lambda _checked=False: viewer.open(0))

        def on_clear_clicked():
            preview_label.clear()
            preview_label.hide()
            viewer.setPixmaps([])
            view_button.setEnabled(False)
            clear_button.setEnabled(False)
            state["status"] = "ready"
            state["size"] = QSize()
            state["file_path"] = ""
            update_status_text()

        clear_button.clicked.connect(lambda _checked=False: on_clear_clicked())

        def on_captured(image):
            pixmap = QPixmap.fromImage(image)
            ratio = self.devicePixelRatioF()
            preview = pixmap.scaled(
                QSize(int(PREVIEW_WIDTH * ratio), int(PREVIEW_HEIGHT * ratio)),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            preview.setDevicePixelRatio(ratio)
            preview_label.setPixmap(preview)
            preview_label.show()
            viewer.setPixmaps([pixmap])
            view_button.setEnabled(True)
            clear_button.setEnabled(True)
            state["status"] = "captured"
            state["size"] = image.size()
            update_status_text()

        screenshot.captured.connect(on_captured)

        def on_close_pins_clicked():
            screenshot.closeAllPins()
            close_pins_button.setEnabled(False)

        close_pins_button.clicked.connect(
            lambda _checked=False: on_close_pins_clicked()
        )

        def on_pinned():
            close_pins_button.setEnabled(True)
            state["status"] = "pinned"
            update_status_text()

        screenshot.pinned.connect(on_pinned)

        def on_saved(file_path):
            state["status"] = "saved"
            state["file_path"] = file_path
            update_status_text()

        screenshot.saved.connect(on_saved)

        def on_save_failed(file_path):
            state["status"] = "save_failed"
            state["file_path"] = file_path
            update_status_text()

        screenshot.saveFailed.connect(on_save_failed)

        def on_canceled():
            state["status"] = "cancelled"
            update_status_text()

        screenshot.canceled.connect(on_canceled)

        # 全局快捷键
        shortcut_card = self.add_section(
            "全局快捷键",
            "示例程序默认注册 " + DEFAULT_SHORTCUT_TEXT + "，在其他程序中也能开始截图",
        )
        shortcut_edit = Shad.ShadKeySequenceEdit(self)
        shortcut_edit.setFixedWidth(FIELD_WIDTH)
        shortcut_edit.setEnabled(Shad.ShadScreenshot.isShortcutSupported())
        shortcut_edit.setPlaceholderText("点击后按下快捷键")
        self.add_row(shortcut_card, [shortcut_edit])
        shortcut_label = _create_muted_text(self)
        self.add_stretch_item(shortcut_card, shortcut_label)

        shortcut_state = {
            "status": "none"
            if Shad.ShadScreenshot.isShortcutSupported()
            else "unsupported",
            "sequence": QKeySequence(),
        }

        def update_shortcut_text():
            text = _native_text(shortcut_state["sequence"])
            status = shortcut_state["status"]
            if status == "none":
                shortcut_label.setText("未注册快捷键")
            elif status == "unsupported":
                shortcut_label.setText("当前平台不支持全局快捷键")
            elif status == "registered":
                shortcut_label.setText("已注册 " + text)
            elif status == "failed":
                shortcut_label.setText("注册失败，" + text + " 被占用或不支持")

        update_shortcut_text()

        def apply_shortcut():
            if shortcut_edit.isRecording():
                return
            sequence = shortcut_edit.getKeySequence()
            is_registered = screenshot.setShortcut(sequence)
            shortcut_edit.setInvalid(not is_registered)
            shortcut_state["sequence"] = sequence
            if sequence.isEmpty():
                shortcut_state["status"] = "none"
            elif is_registered:
                shortcut_state["status"] = "registered"
            else:
                shortcut_state["status"] = "failed"
            update_shortcut_text()

        shortcut_edit.keySequenceChanged.connect(
            lambda *_args: apply_shortcut()
        )
        shortcut_edit.editingFinished.connect(apply_shortcut)
        if Shad.ShadScreenshot.isShortcutSupported():
            shortcut_edit.setKeySequence(DEFAULT_SHORTCUT)
            apply_shortcut()
