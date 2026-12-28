"""图片预览页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ImageViewerPage.cpp。"""

from PySide6.QtCore import QPointF, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QImageReader, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QFileDialog

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

Outline = Shad.ShadButtonType.Variant.Outline
Icon = Shad.ShadIconType

# 长图上每隔一段画一条刻度，方便观察拖动位置
kRulerStep = 400
kLabelFontSize = 48
kRulerFontSize = 28
kCircleCount = 6
kThumbnailSize = 192


class SampleImage:
    def __init__(self, title, size, top, bottom):
        self.title = title
        self.size = QSize(size)
        self.top = top
        self.bottom = bottom


def create_sample(sample):
    """生成不依赖本地文件的示例图片。"""
    size = sample.size
    pixmap = QPixmap(size)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    gradient = QLinearGradient(0, 0, size.width(), size.height())
    gradient.setColorAt(0.0, sample.top)
    gradient.setColorAt(1.0, sample.bottom)
    painter.fillRect(pixmap.rect(), gradient)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 255, 255, 46))
    radius = min(size.width(), size.height()) * 0.18
    for index in range(kCircleCount):
        x = size.width() * (0.12 + 0.16 * index)
        y = size.height() * (0.3 if index % 2 == 0 else 0.7)
        painter.drawEllipse(QPointF(x, y), radius, radius)
    if size.height() > size.width() * 2:
        ruler_font = QFont(painter.font())
        ruler_font.setPixelSize(kRulerFontSize)
        painter.setFont(ruler_font)
        y = kRulerStep
        while y < size.height():
            painter.fillRect(QRect(0, y - 1, size.width(), 2), QColor(255, 255, 255, 120))
            painter.setPen(QColor(255, 255, 255))
            painter.drawText(
                QRect(16, y - kRulerFontSize - 12, size.width() - 32, kRulerFontSize + 8),
                int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                str(y),
            )
            y += kRulerStep
    label_font = QFont(painter.font())
    label_font.setPixelSize(min(kLabelFontSize, size.width() // 8))
    label_font.setWeight(QFont.Weight.DemiBold)
    painter.setFont(label_font)
    painter.setPen(QColor(255, 255, 255))
    painter.drawText(
        pixmap.rect(),
        int(Qt.AlignmentFlag.AlignCenter),
        "%d × %d" % (size.width(), size.height()),
    )
    painter.end()
    return pixmap


def image_file_filter():
    """包含 Qt 支持的全部图片格式的文件过滤条件。"""
    patterns = ["*.%s" % bytes(fmt).decode("latin1") for fmt in QImageReader.supportedImageFormats()]
    return "图片文件 (%s)" % " ".join(patterns)


SAMPLES = (
    SampleImage("横图", QSize(1280, 800), QColor(0x60, 0xA5, 0xFA), QColor(0x1E, 0x3A, 0x8A)),
    SampleImage("竖图", QSize(720, 1080), QColor(0xF4, 0x72, 0xB6), QColor(0x83, 0x18, 0x43)),
    SampleImage("方图", QSize(960, 960), QColor(0x34, 0xD3, 0x99), QColor(0x06, 0x5F, 0x46)),
    SampleImage("长图", QSize(480, 3200), QColor(0xFB, 0xBF, 0x24), QColor(0x9A, 0x34, 0x12)),
    SampleImage("小图", QSize(240, 160), QColor(0xA7, 0x8B, 0xFA), QColor(0x4C, 0x1D, 0x95)),
)


class ImageViewerPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "图片预览",
            "ShadImageViewer：覆盖窗口预览图片，支持缩放、拖动、旋转、翻转与多图切换。",
            parent,
        )

        pixmaps = [create_sample(sample) for sample in SAMPLES]

        basic_card = self.add_section(
            "基础用法",
            "点击缩略图，从对应的图片开始预览；滚轮缩放，拖动平移，双击切换适应窗口与实际大小",
        )
        viewer = Shad.ShadImageViewer(self)
        viewer.setPixmaps(pixmaps)
        thumbnail_group = Shad.ShadAttachmentGroup(self)
        for index, sample in enumerate(SAMPLES):
            attachment = Shad.ShadAttachment(thumbnail_group)
            attachment.setOrientation(Qt.Orientation.Vertical)
            # 缩略图先缩小，避免附件每次绘制都缩放大图
            attachment.setImage(
                pixmaps[index].scaled(
                    kThumbnailSize,
                    kThumbnailSize,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            attachment.setDescription("%d × %d" % (sample.size.width(), sample.size.height()))
            attachment.setClickable(True)
            attachment.setTitle(sample.title)
            attachment.setToolTip("预览%s" % sample.title)
            attachment.clicked.connect(
                lambda _checked=False, index=index: viewer.open(index)
            )
            thumbnail_group.addAttachment(attachment)
        self.add_stretch_item(basic_card, thumbnail_group)

        local_card = self.add_section(
            "本地图片",
            "setImagePaths：在线程池中异步解码，加载时显示加载指示，按 EXIF 方向自动旋转",
        )
        local_button = Shad.ShadButton("", Outline, self)
        local_button.setShadIcon(Icon.FolderOpen)
        local_button.setText("选择图片...")

        def choose_local_images():
            paths, _selected = QFileDialog.getOpenFileNames(
                self, "选择图片", "", image_file_filter()
            )
            if not paths:
                return
            Shad.ShadImageViewer.preview(self, paths, 0)

        local_button.clicked.connect(choose_local_images)
        self.add_item(local_card, local_button)

        error_card = self.add_section(
            "加载失败", "文件不存在或无法解码时显示 ImageOff 图标与提示文字"
        )
        error_button = Shad.ShadButton("", Outline, self)
        error_button.setShadIcon(Icon.ImageOff)
        error_button.setText("打开不存在的图片")
        error_button.clicked.connect(
            lambda: Shad.ShadImageViewer.preview(
                self, ["missing/not-found.png", "missing/also-missing.jpg"], 0
            )
        )
        self.add_item(error_card, error_button)

        toolbar_card = self.add_section("隐藏工具栏", "setToolbarVisible(false)")
        plain_viewer = Shad.ShadImageViewer(self)
        plain_viewer.setPixmaps(pixmaps[:3])
        plain_viewer.setToolbarVisible(False)
        plain_button = Shad.ShadButton("", Outline, self)
        plain_button.setShadIcon(Icon.Images)
        plain_button.setText("打开预览")
        plain_button.clicked.connect(lambda: plain_viewer.open(0))
        self.add_item(toolbar_card, plain_button)

