"""AI 对话流式客户端：移植自 ShadcnWidgetToolsExample/ExamplePage/AiChatClient.{h,cpp}。

支持 OpenAI 兼容格式、Anthropic Claude 与 DeepSeek 的 SSE 文本流，
同时提供图片编码、请求合并与中止能力。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import IntEnum

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QObject, Qt, QUrl, Signal
from PySide6.QtGui import QImage
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

kTransferTimeoutMs = 60000
kClaudeMaxTokens = 64000
kFirstErrorStatus = 400
kMaxErrorLength = 300
kMaxImageEdge = 1568
kJpegQuality = 90
kClaudeVersion = "2026-10-21"
kClaudeFallbackBeta = "server-side-fallback-2026-07-01"


class Provider(IntEnum):
    OpenAiCompatible = 0
    Claude = 1
    DeepSeek = 2


@dataclass
class Image:
    """一张已编码的图片：media_type 为 MIME 类型，data 为 base64 的 ASCII 字节。"""

    media_type: str = ""
    data: bytes = b""


@dataclass
class Message:
    role: str
    content: str
    images: list[Image] = field(default_factory=list)


@dataclass
class Config:
    provider: Provider = Provider.OpenAiCompatible
    base_url: str = ""
    api_key: str = ""
    model: str = ""
    effort: str = ""
    is_official: bool = True


def _trimmed_base_url(base_url: str) -> str:
    return base_url.strip().rstrip("/")


def _merged_messages(messages: list[Message]) -> list[Message]:
    result = []
    for message in messages:
        if not message.content and not message.images:
            continue
        if result and result[-1].role == message.role:
            previous = result[-1]
            if previous.content and message.content:
                previous.content += "\n\n"
            previous.content += message.content
            previous.images.extend(message.images)
            continue
        result.append(
            Message(message.role, message.content, list(message.images))
        )
    return result


def _message_content(message: Message, provider: Provider):
    if not message.images:
        return message.content
    blocks = []
    if provider != Provider.Claude and message.content:
        blocks.append({"type": "text", "text": message.content})
    for image in message.images:
        if provider == Provider.Claude:
            blocks.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": image.media_type,
                        "data": image.data.decode("latin1"),
                    },
                }
            )
        else:
            data_url = f"data:{image.media_type};base64,{image.data.decode('latin1')}"
            blocks.append({"type": "image_url", "image_url": {"url": data_url}})
    if provider == Provider.Claude and message.content:
        blocks.append({"type": "text", "text": message.content})
    return blocks


def _error_message(value) -> str:
    if isinstance(value, dict):
        message = value.get("message")
        return message if isinstance(message, str) else ""
    return value if isinstance(value, str) else ""


class AiChatClient(QObject):
    """通过 Qt Network 发送流式对话请求，页面只需连接四个信号。"""

    textReceived = Signal(str)
    refused = Signal()
    finished = Signal()
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._manager = QNetworkAccessManager(self)
        self._reply: QNetworkReply | None = None
        self._provider = Provider.OpenAiCompatible
        self._buffer = bytearray()
        self._stream_error = ""

    @staticmethod
    def officialBaseUrl(provider: Provider) -> str:
        if provider == Provider.Claude:
            return "https://api.anthropic.com"
        if provider == Provider.DeepSeek:
            return "https://api.deepseek.com"
        return "https://api.openai.com/v1"

    @staticmethod
    def defaultModel(provider: Provider) -> str:
        if provider == Provider.Claude:
            return "claude-opus-5-5"
        if provider == Provider.DeepSeek:
            return "deepseek-flash"
        return "gpt-6.2-sol"

    @staticmethod
    def effortLevels() -> list[str]:
        return ["low", "medium", "high", "xhigh", "max"]

    @staticmethod
    def encodeImage(image: QImage) -> Image:
        scaled = image
        if max(image.width(), image.height()) > kMaxImageEdge:
            scaled = image.scaled(
                kMaxImageEdge,
                kMaxImageEdge,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        has_alpha = scaled.hasAlphaChannel()
        fmt = "PNG" if has_alpha else "JPEG"
        quality = -1 if has_alpha else kJpegQuality
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        scaled.save(buffer, fmt, quality)
        data = bytes(buffer.data().toBase64())
        buffer.close()
        return Image("image/png" if has_alpha else "image/jpeg", data)

    def isRunning(self) -> bool:
        return self._reply is not None

    def abort(self):
        if self._reply is None:
            return
        reply = self._reply
        self._reply = None  # 先断开归属：abort() 触发的 finished 会被忽略
        reply.abort()

    def send(self, config: Config, messages: list[Message]):
        self.abort()
        self._provider = config.provider
        self._buffer.clear()
        self._stream_error = ""

        base_url = _trimmed_base_url(config.base_url)
        path = "/v1/messages" if config.provider == Provider.Claude else "/chat/completions"
        url = QUrl(base_url + path)
        if (
            not base_url
            or not url.isValid()
            or url.scheme() not in ("http", "https")
        ):
            self.failed.emit(f"接口地址无效：{config.base_url}")
            return

        message_array = [
            {"role": message.role, "content": _message_content(message, config.provider)}
            for message in _merged_messages(messages)
        ]
        body = {
            "model": config.model,
            "stream": True,
            "messages": message_array,
        }
        request = QNetworkRequest(url)
        request.setRawHeader(b"Content-Type", b"application/json")
        request.setRawHeader(b"Accept", b"text/event-stream")
        request.setTransferTimeout(kTransferTimeoutMs)
        if config.provider == Provider.Claude:
            request.setRawHeader(b"x-api-key", config.api_key.encode("utf-8"))
            request.setRawHeader(b"anthropic-version", kClaudeVersion.encode("ascii"))
            body["max_tokens"] = kClaudeMaxTokens
            if config.effort:
                body["output_config"] = {"effort": config.effort}
            if config.is_official:
                request.setRawHeader(b"anthropic-beta", kClaudeFallbackBeta.encode("ascii"))
                body["fallbacks"] = "default"
        else:
            request.setRawHeader(b"Authorization", b"Bearer " + config.api_key.encode("utf-8"))
            if config.effort:
                body["reasoning_effort"] = config.effort
            if config.provider == Provider.DeepSeek:
                body["thinking"] = {"type": "enabled" if config.effort else "disabled"}

        payload = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        reply = self._manager.post(request, QByteArray(payload))
        self._reply = reply
        reply.readyRead.connect(lambda reply=reply: self._handle_ready_read(reply))
        reply.finished.connect(lambda reply=reply: self._handle_reply_finished(reply))

    def _http_status(self, reply: QNetworkReply) -> int:
        value = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        return 0 if value is None else int(value)

    def _handle_ready_read(self, reply):
        if reply is not self._reply:
            return
        self._buffer.extend(bytes(reply.readAll()))
        if self._http_status(reply) >= kFirstErrorStatus:
            return
        self._consume_lines(False)

    def _handle_reply_finished(self, reply):
        try:
            if reply is self._reply:
                self._handle_finished(reply)
        finally:
            reply.deleteLater()

    def _handle_finished(self, reply: QNetworkReply):
        self._buffer.extend(bytes(reply.readAll()))
        status = self._http_status(reply)
        error = reply.error()
        error_text = reply.errorString()
        self._reply = None
        if error == QNetworkReply.NetworkError.OperationCanceledError:
            self.failed.emit(f"请求超时：{kTransferTimeoutMs // 1000} 秒内没有收到数据")
            return
        if status >= kFirstErrorStatus:
            self.failed.emit(f"HTTP {status}：{self._error_from_body(self._buffer)}")
            return
        if error != QNetworkReply.NetworkError.NoError:
            self.failed.emit(error_text)
            return
        self._consume_lines(True)
        if self._stream_error:
            self.failed.emit(self._stream_error)
            return
        self.finished.emit()

    def _consume_lines(self, is_final: bool):
        while True:
            end = self._buffer.find(b"\n")
            if end < 0:
                break
            line = bytes(self._buffer[:end])
            del self._buffer[: end + 1]
            if line.endswith(b"\r"):
                line = line[:-1]
            if line.startswith(b"data:"):
                self._handle_payload(line[5:].strip().decode("utf-8", "replace"))
        if is_final:
            if self._buffer.startswith(b"data:"):
                payload = self._buffer[5:].strip().decode("utf-8", "replace")
                self._handle_payload(payload)
            self._buffer.clear()

    def _handle_payload(self, payload: str):
        if not payload or payload == "[DONE]":
            return
        try:
            obj = json.loads(payload)
        except (ValueError, TypeError):
            return
        if not isinstance(obj, dict):
            return
        if "error" in obj:
            self._stream_error = _error_message(obj["error"])
            return
        if self._provider == Provider.Claude:
            kind = obj.get("type")
            delta = obj.get("delta")
            if not isinstance(delta, dict):
                delta = {}
            if kind == "content_block_delta" and delta.get("type") == "text_delta":
                text = delta.get("text")
                if isinstance(text, str) and text:
                    self.textReceived.emit(text)
            elif kind == "message_delta" and delta.get("stop_reason") == "refusal":
                self.refused.emit()
            return
        choices = obj.get("choices")
        if not isinstance(choices, list) or not choices:
            return
        choice = choices[0] if isinstance(choices[0], dict) else {}
        delta = choice.get("delta")
        if not isinstance(delta, dict):
            delta = {}
        text = delta.get("content")
        if isinstance(text, str) and text:
            self.textReceived.emit(text)

    def _error_from_body(self, body: bytearray | bytes) -> str:
        text_bytes = bytes(body)
        decoded = text_bytes.decode("utf-8", "replace")
        try:
            document = json.loads(decoded)
        except (ValueError, TypeError):
            document = None
        if isinstance(document, dict):
            message = _error_message(document.get("error"))
            if message:
                return message
        text = decoded.strip()
        return text[:kMaxErrorLength] if text else "没有返回错误信息"
