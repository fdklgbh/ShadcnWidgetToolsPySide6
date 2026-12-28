"""AI 助手：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/AiChatPage.cpp。

连接设置与对话都由本地 AiChatClient 经 Qt Network 发起真实的 SSE 请求；
提示词输入框支持粘贴或拖入图片，用户消息里的图片可点击查看大图。
"""

import os
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QFileInfo, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.ai_chat_client import AiChatClient, Config, Image, Message, Provider
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

kMessageAreaHeight = 440
kControlWidth = 360
kMessageSpacing = 16
kBubbleMaxWidth = 520
kBubblePaddingX = 12
kBubblePaddingY = 8
kPromptMaxHeight = 160
kFollowThreshold = 4
kOpenAiIndex = 0
kOfficialIndex = 0
kOffEffortIndex = 0
kMaxImages = 5
kPreviewEdge = 320
kThumbnailEdge = 88
kThumbnailSpacing = 6
kApiKeyVariables = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "DEEPSEEK_API_KEY")
kImageSuffixes = {"png", "jpg", "jpeg", "gif", "webp", "bmp"}


def isImageFile(url) -> bool:
    if not url.isLocalFile():
        return False
    return QFileInfo(url.toLocalFile()).suffix().lower() in kImageSuffixes


def hasImageFile(mime) -> bool:
    return mime.hasUrls() and any(isImageFile(url) for url in mime.urls())


class PromptTextarea(Shad.ShadTextarea):
    """消息输入框：把粘贴/拖入的图片交给页面作为待发送附件，而不是当文字插入。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._image_handler = None

    def setImageHandler(self, handler):
        self._image_handler = handler

    def canInsertFromMimeData(self, source) -> bool:
        return (
            source.hasImage()
            or hasImageFile(source)
            or super().canInsertFromMimeData(source)
        )

    def insertFromMimeData(self, source):
        if self._image_handler is not None and source.hasImage():
            data = source.imageData()
            if isinstance(data, QPixmap):
                image = data.toImage()
            elif isinstance(data, QImage):
                image = data
            else:
                image = QImage(data) if data is not None else QImage()
            self._image_handler(image, "")
            return
        if self._image_handler is not None and hasImageFile(source):
            for url in source.urls():
                if isImageFile(url):
                    path = url.toLocalFile()
                    self._image_handler(QImage(path), QFileInfo(path).fileName())
            return
        super().insertFromMimeData(source)


class UserBubble(QWidget):
    """靠右的用户消息气泡：主题色圆角背景、可选图片缩略图与可选择文本。"""

    def __init__(self, text, images, on_image_clicked, parent=None):
        super().__init__(parent)
        self._on_image_clicked = on_image_clicked
        self._thumbnails = []

        layout = QVBoxLayout(self)
        keep(layout)
        layout.setContentsMargins(kBubblePaddingX, kBubblePaddingY, kBubblePaddingX, kBubblePaddingY)
        layout.setSpacing(kBubblePaddingY)
        if images:
            image_row = QHBoxLayout()
            keep(image_row)
            image_row.setSpacing(kThumbnailSpacing)
            screen = QGuiApplication.primaryScreen()
            ratio = screen.devicePixelRatio() if screen is not None else 1.0
            edge = int(kThumbnailEdge * ratio + 0.5)
            for image in images:
                pixmap = QPixmap.fromImage(
                    image.scaled(
                        edge,
                        edge,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                pixmap.setDevicePixelRatio(ratio)
                thumbnail = QLabel(self)
                thumbnail.setPixmap(pixmap)
                thumbnail.setCursor(Qt.CursorShape.PointingHandCursor)
                thumbnail.installEventFilter(self)
                self._thumbnails.append(thumbnail)
                image_row.addWidget(thumbnail)
            image_row.addStretch(1)
            layout.addLayout(image_row)
        if text:
            label = Shad.ShadLabel(text, self)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            layout.addWidget(label)
        self.setMaximumWidth(kBubbleMaxWidth)
        Shad.ShadTheme.getInstance().themeChanged.connect(self.update)

    def eventFilter(self, watched, event):
        index = -1
        for i, thumbnail in enumerate(self._thumbnails):
            if thumbnail is watched:
                index = i
                break
        if (
            index >= 0
            and event.type() == QEvent.Type.MouseButtonRelease
            and event.button() == Qt.MouseButton.LeftButton
            and self._on_image_clicked is not None
        ):
            self._on_image_clicked(index)
            return True
        return super().eventFilter(watched, event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        theme = Shad.ShadTheme.getInstance()
        painter.setBrush(QColor(theme.getColor(Shad.ShadThemeType.ThemeColor.Muted)))
        radius = theme.getRadius(Shad.ShadThemeType.Radius.Large)
        painter.drawRoundedRect(QRectF(self.rect()), radius, radius)
        painter.end()


@dataclass
class _ProviderState:
    custom_url: str = ""
    model: str = ""
    api_key: str = ""
    effort: str = "medium"
    is_official: bool = True


@dataclass
class _PendingImage:
    image: Image
    source: QImage
    preview: QImage
    attachment: object = None


class AiChatPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "AI 助手",
            "基于组件库的 AI 对话示例，支持流式输出。",
            parent,
        )
        self._client = AiChatClient(self)
        self._provider_index = kOpenAiIndex
        self._provider_states = []
        for index, variable in enumerate(kApiKeyVariables):
            self._provider_states.append(
                _ProviderState(
                    model=AiChatClient.defaultModel(Provider(index)),
                    api_key=os.environ.get(variable, ""),
                )
            )
        self._pending_images = []
        self._history = []
        self._reply_view = None
        self._reply_text = ""
        self._is_refused = False
        self._pending_marker = None
        self._is_following = True

        # ---------- 连接设置 ----------
        settings_card = self.add_section("连接设置", "")
        self._provider_combo = Shad.ShadComboBox(self)
        self._provider_combo.addItems(["", "Claude", "DeepSeek"])
        self._provider_combo.setItemText(kOpenAiIndex, "OpenAI 兼容格式")
        self._endpoint_combo = Shad.ShadComboBox(self)
        self._endpoint_combo.addItems(["", ""])
        self._endpoint_combo.setItemText(kOfficialIndex, "官方")
        self._endpoint_combo.setItemText(1, "自定义")
        self._url_input = Shad.ShadInput(self)
        self._model_input = Shad.ShadInput(self)
        self._key_input = Shad.ShadInput(self)
        self._key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._key_input.setTrailingAction(Shad.ShadInputType.TrailingAction.PasswordToggleAction)
        self._key_input.setPlaceholderText("在此粘贴 API Key")
        self._effort_combo = Shad.ShadComboBox(self)
        for control in (
            self._provider_combo,
            self._endpoint_combo,
            self._url_input,
            self._model_input,
            self._effort_combo,
            self._key_input,
        ):
            control.setFixedWidth(kControlWidth)
        for label, control in (
            ("服务商", self._provider_combo),
            ("接口地址", self._endpoint_combo),
            ("基础地址", self._url_input),
            ("模型", self._model_input),
            ("推理强度", self._effort_combo),
            ("API Key", self._key_input),
        ):
            self.add_stretch_item(settings_card, self._create_field(label, control, settings_card))

        self._provider_combo.currentIndexChanged.connect(self._on_provider_changed)
        self._endpoint_combo.currentIndexChanged.connect(self._on_endpoint_changed)
        self._url_input.textEdited.connect(self._on_url_edited)
        self._model_input.textEdited.connect(self._on_model_edited)
        self._key_input.textEdited.connect(self._on_key_edited)
        self._effort_combo.currentIndexChanged.connect(self._on_effort_changed)

        # ---------- 对话 ----------
        chat_card = self.add_section(
            "对话",
            "Ctrl+Enter 发送（macOS 上为 Cmd+Enter），回复以 Markdown 流式显示",
        )
        self._message_area = Shad.ShadScrollArea(self)
        self._message_area.setFixedHeight(kMessageAreaHeight)
        self._message_container = QWidget()
        self._message_column = QVBoxLayout(self._message_container)
        keep(self._message_column)
        self._message_column.setContentsMargins(0, 0, 0, 0)
        self._message_column.setSpacing(kMessageSpacing)
        self._empty_label = Shad.ShadLabel(self._message_container)
        self._empty_label.setColorRole(Shad.ShadThemeType.ThemeColor.MutedForeground)
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setText("发送一条消息开始对话")
        self._message_column.addWidget(self._empty_label)
        self._message_column.addStretch(1)
        self._message_area.setWidget(self._message_container)
        self.add_stretch_item(chat_card, self._message_area)
        self._message_scroll_bar = self._message_area.verticalScrollBar()
        self._message_scroll_bar.valueChanged.connect(self._on_scroll_value_changed)
        self._message_scroll_bar.rangeChanged.connect(self._on_scroll_range_changed)

        self._image_viewer = Shad.ShadImageViewer(self)
        self._attachment_group = Shad.ShadAttachmentGroup(self)
        self._attachment_group.hide()
        self._prompt_input = PromptTextarea(self)
        self._prompt_input.setImageHandler(self._add_pending_image)
        self._prompt_input.setAutoResize(True)
        self._prompt_input.setMaximumAutoHeight(kPromptMaxHeight)
        self._prompt_input.installEventFilter(self)

        self._send_button = Shad.ShadButton("", Shad.ShadButtonType.Default, self)
        self._send_button.setShadIcon(Shad.ShadIconType.SendHorizontal)
        self._attach_button = Shad.ShadButton("", Shad.ShadButtonType.Outline, self)
        self._attach_button.setShadIcon(Shad.ShadIconType.Paperclip)
        self._stop_button = Shad.ShadButton("", Shad.ShadButtonType.Outline, self)
        self._stop_button.setShadIcon(Shad.ShadIconType.Square)
        self._clear_button = Shad.ShadButton("", Shad.ShadButtonType.Ghost, self)
        self._clear_button.setShadIcon(Shad.ShadIconType.Trash2)
        self._prompt_input.setPlaceholderText("输入消息...")
        self._send_button.setText("发送")
        self._attach_button.setText("添加图片")
        self._stop_button.setText("停止")
        self._clear_button.setText("清空对话")
        self.add_stretch_item(chat_card, self._attachment_group)
        self.add_stretch_item(chat_card, self._prompt_input)
        self.add_row(
            chat_card,
            [self._send_button, self._attach_button, self._stop_button, self._clear_button],
        )
        self._send_button.clicked.connect(self.sendMessage)
        self._attach_button.clicked.connect(self.chooseImages)
        self._stop_button.clicked.connect(self.stopReply)
        self._clear_button.clicked.connect(self.clearConversation)

        self._client.textReceived.connect(self._on_text_received)
        self._client.refused.connect(self._on_refused)
        self._client.finished.connect(self._on_finished)
        self._client.failed.connect(self._on_failed)

        self._load_provider_state()
        self._update_controls()

    @staticmethod
    def _create_field(label, control, parent):
        field = Shad.ShadField("", control, parent)
        field.setOrientation(Shad.ShadFieldType.Orientation.Horizontal)
        field.setLabel(label)
        return field

    # ---------- 服务商配置 ----------
    def _current_provider(self) -> Provider:
        return Provider(self._provider_index)

    def _on_provider_changed(self, index):
        if index < 0:
            return
        self._provider_index = index
        self._load_provider_state()

    def _on_endpoint_changed(self, index):
        if index < 0:
            return
        self._provider_states[self._provider_index].is_official = index == kOfficialIndex
        self._update_endpoint_input()

    def _on_url_edited(self, text):
        self._provider_states[self._provider_index].custom_url = text

    def _on_model_edited(self, text):
        self._provider_states[self._provider_index].model = text

    def _on_key_edited(self, text):
        self._provider_states[self._provider_index].api_key = text

    def _on_effort_changed(self, index):
        if index < 0:
            return
        effort = self._effort_combo.itemData(index)
        self._provider_states[self._provider_index].effort = effort if isinstance(effort, str) else ""

    def _load_provider_state(self):
        state = self._provider_states[self._provider_index]
        was_blocked = self._endpoint_combo.blockSignals(True)
        try:
            self._endpoint_combo.setCurrentIndex(kOfficialIndex if state.is_official else 1)
        finally:
            self._endpoint_combo.blockSignals(was_blocked)
        self._model_input.setText(state.model)
        self._key_input.setText(state.api_key)
        self._fill_effort_items()
        self._update_endpoint_input()

    def _fill_effort_items(self):
        was_blocked = self._effort_combo.blockSignals(True)
        try:
            self._effort_combo.clear()
            self._effort_combo.addItem(self._effort_label(""), "")
            for level in AiChatClient.effortLevels():
                self._effort_combo.addItem(self._effort_label(level), level)
            index = self._effort_combo.findData(self._provider_states[self._provider_index].effort)
            self._effort_combo.setCurrentIndex(max(kOffEffortIndex, index))
        finally:
            self._effort_combo.blockSignals(was_blocked)

    @staticmethod
    def _effort_label(level):
        return {
            "low": "低",
            "medium": "中",
            "high": "高",
            "xhigh": "超高",
            "max": "最高",
        }.get(level, "关闭")

    def _update_endpoint_input(self):
        state = self._provider_states[self._provider_index]
        provider = self._current_provider()
        self._url_input.setText(
            AiChatClient.officialBaseUrl(provider) if state.is_official else state.custom_url
        )
        self._url_input.setPlaceholderText(
            "https://api.example.com/v1" if provider == Provider.OpenAiCompatible else "https://api.example.com"
        )
        self._update_controls()

    def _update_controls(self):
        is_running = self._client.isRunning()
        self._send_button.setEnabled(not is_running)
        self._stop_button.setEnabled(is_running)
        self._provider_combo.setEnabled(not is_running)
        self._endpoint_combo.setEnabled(not is_running)
        self._url_input.setEnabled(
            not is_running and not self._provider_states[self._provider_index].is_official
        )
        self._model_input.setEnabled(not is_running)
        self._key_input.setEnabled(not is_running)
        self._effort_combo.setEnabled(not is_running)

    # ---------- 消息滚动 ----------
    def _on_scroll_value_changed(self, value):
        self._is_following = value >= self._message_scroll_bar.maximum() - kFollowThreshold

    def _on_scroll_range_changed(self, _minimum, maximum):
        if self._is_following:
            self._message_scroll_bar.setValue(maximum)

    # ---------- 发送与接收 ----------
    def eventFilter(self, watched, event):
        # ExamplePage 构造期间就可能收到事件，此时子控件还没有建好。
        prompt_input = getattr(self, "_prompt_input", None)
        if prompt_input is not None and watched is prompt_input and event.type() == QEvent.Type.KeyPress:
            is_enter = event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            if is_enter and (event.modifiers() & Qt.KeyboardModifier.ControlModifier):
                self.sendMessage()
                return True
        return super().eventFilter(watched, event)

    def sendMessage(self, _checked=False):
        if self._client.isRunning():
            return
        text = self._prompt_input.toPlainText().strip()
        if not text and not self._pending_images:
            return
        state = self._provider_states[self._provider_index]
        config = Config(
            provider=self._current_provider(),
            base_url=AiChatClient.officialBaseUrl(self._current_provider()) if state.is_official else state.custom_url,
            api_key=self._key_input.text().strip(),
            model=self._model_input.text().strip(),
            effort=state.effort,
            is_official=state.is_official,
        )
        if not config.api_key:
            self._append_error("请先填写 API Key")
            return
        if not config.model:
            self._append_error("请先填写模型")
            return
        message = Message("user", text, [pending.image for pending in self._pending_images])
        images = [pending.source for pending in self._pending_images]
        self._prompt_input.clear()
        self._clear_pending_images()
        self._append_user_message(text, images)
        self._history.append(message)
        self._reply_view = None
        self._reply_text = ""
        self._is_refused = False
        self._pending_marker = Shad.ShadMarker(
            Shad.ShadIconType.Sparkles, "思考中...", self._message_container
        )
        self._pending_marker.setShimmer(True)
        self._append_widget(self._pending_marker)
        self._is_following = True
        self._client.send(config, self._history)
        self._update_controls()

    def stopReply(self, _checked=False):
        if not self._client.isRunning():
            return
        self._client.abort()
        self._remove_pending_marker()
        self._finish_reply()
        self._append_notice(Shad.ShadIconType.None_, "已停止", Shad.ShadMarkerType.Separator)
        self._update_controls()

    def clearConversation(self, _checked=False):
        self._client.abort()
        self._pending_marker = None
        self._reply_view = None
        self._reply_text = ""
        self._history.clear()
        for index in range(self._message_column.count() - 1, -1, -1):
            item = self._message_column.itemAt(index)
            widget = item.widget() if item is not None else None
            if widget is not None and widget is not self._empty_label:
                taken = self._message_column.takeAt(index)
                child = taken.widget() if taken is not None else None
                if child is not None:
                    child.deleteLater()
        self._empty_label.show()
        self._is_following = True
        self._update_controls()

    def _on_text_received(self, text):
        self._remove_pending_marker()
        if self._reply_view is None:
            self._reply_view = Shad.ShadMarkdownView(self._message_container)
            self._append_widget(self._reply_view)
        self._reply_text += text
        self._reply_view.appendMarkdown(text)

    def _on_refused(self):
        self._is_refused = True
        self._remove_pending_marker()
        self._append_notice(
            Shad.ShadIconType.ShieldAlert,
            "请求被安全策略拒绝",
            Shad.ShadMarkerType.Default,
        )

    def _on_finished(self):
        self._remove_pending_marker()
        if not self._reply_text and not self._is_refused:
            self._append_notice(
                Shad.ShadIconType.CircleAlert,
                "没有返回内容",
                Shad.ShadMarkerType.Default,
            )
        self._finish_reply()
        self._update_controls()

    def _on_failed(self, message):
        self._remove_pending_marker()
        self._finish_reply()
        self._append_error(message)
        self._update_controls()

    # ---------- 消息列表 ----------
    def _append_widget(self, widget):
        self._empty_label.hide()
        self._message_column.insertWidget(self._message_column.count() - 1, widget)

    def _append_user_message(self, text, images):
        row = QWidget(self._message_container)
        row_layout = QHBoxLayout(row)
        keep(row_layout)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.addStretch(1)
        bubble = UserBubble(text, images, lambda index, imgs=images: self._show_images(imgs, index), row)
        row_layout.addWidget(bubble)
        self._append_widget(row)

    def _append_notice(self, icon, text, variant):
        # 由实例调用，返回一个已插入消息列的标记。
        marker = Shad.ShadMarker(icon, text, self._message_container)
        marker.setVariant(variant)
        self._append_widget(marker)

    def _append_error(self, message):
        alert = Shad.ShadAlert(
            Shad.ShadIconType.CircleAlert,
            "请求失败",
            message,
            Shad.ShadAlertType.Destructive,
            self._message_container,
        )
        alert.setTextSelectable(True)
        self._append_widget(alert)

    def _remove_pending_marker(self):
        if self._pending_marker is None:
            return
        marker = self._pending_marker
        self._pending_marker = None
        self._message_column.removeWidget(marker)
        marker.deleteLater()

    def _finish_reply(self):
        if self._reply_text:
            self._history.append(Message("assistant", self._reply_text))
        self._reply_text = ""
        self._reply_view = None

    def _show_images(self, images, index):
        pixmaps = [QPixmap.fromImage(image) for image in images]
        self._image_viewer.setPixmaps(pixmaps)
        self._image_viewer.open(index)

    # ---------- 图片附件 ----------
    def chooseImages(self, _checked=False):
        paths, _selected = QFileDialog.getOpenFileNames(
            self,
            "选择图片",
            "",
            "图片 (*.png *.jpg *.jpeg *.gif *.webp *.bmp)",
        )
        for path in paths:
            self._add_pending_image(QImage(path), QFileInfo(path).fileName())

    def _add_pending_image(self, image, name):
        display_name = name if name else "粘贴的图片"
        if image.isNull():
            self._append_notice(
                Shad.ShadIconType.CircleAlert,
                f"无法读取图片：{display_name}",
                Shad.ShadMarkerType.Default,
            )
            return
        if len(self._pending_images) >= kMaxImages:
            self._append_notice(
                Shad.ShadIconType.CircleAlert,
                f"每条消息最多 {kMaxImages} 张图片",
                Shad.ShadMarkerType.Default,
            )
            return
        encoded = AiChatClient.encodeImage(image)
        if max(image.width(), image.height()) > kPreviewEdge:
            preview = image.scaled(
                kPreviewEdge,
                kPreviewEdge,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        else:
            preview = image
        attachment = Shad.ShadAttachment(
            Shad.ShadIconType.Image,
            display_name,
            f"{image.width()} × {image.height()}",
            self._attachment_group,
        )
        attachment.setImage(QPixmap.fromImage(preview))
        attachment.setClickable(True)
        remove_button = attachment.addAction(Shad.ShadIconType.X, "移除")
        remove_button.clicked.connect(
            lambda _checked=False, target=attachment: self._remove_pending_image(target)
        )
        attachment.clicked.connect(
            lambda _checked=False, target=attachment: self._show_pending_image(target)
        )
        pending = _PendingImage(encoded, image, preview, attachment)
        self._pending_images.append(pending)
        self._attachment_group.addAttachment(attachment)
        self._attachment_group.show()

    def _show_pending_image(self, attachment):
        images = []
        index = 0
        for pending in self._pending_images:
            if pending.attachment is attachment:
                index = len(images)
            images.append(pending.source)
        self._show_images(images, index)

    def _remove_pending_image(self, attachment):
        for index, pending in enumerate(self._pending_images):
            if pending.attachment is attachment:
                del self._pending_images[index]
                self._attachment_group.removeAttachment(attachment)
                attachment.deleteLater()
                break
        self._attachment_group.setVisible(bool(self._pending_images))

    def _clear_pending_images(self):
        self._pending_images.clear()
        self._attachment_group.clear()
        self._attachment_group.hide()
