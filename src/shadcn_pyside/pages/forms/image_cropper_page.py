"""图片裁剪页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ImageCropperPage.cpp。"""

from PySide6.QtCore import QPointF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QFileDialog, QLabel

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

CROPPER_HEIGHT = 360
PREVIEW_LIMIT = 200
SAMPLE_CIRCLE_COUNT = 7


def _create_sample_image():
    """示例图片：渐变背景、透明圆点与尺寸文字。"""
    size = QSize(1200, 800)
    image = QImage(size, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    gradient = QLinearGradient(0, 0, size.width(), size.height())
    gradient.setColorAt(0.0, QColor(0x60, 0xA5, 0xFA))
    gradient.setColorAt(0.5, QColor(0xA7, 0x8B, 0xFA))
    gradient.setColorAt(1.0, QColor(0xF4, 0x72, 0xB6))
    painter.fillRect(image.rect(), gradient)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 255, 255, 56))
    for index in range(SAMPLE_CIRCLE_COUNT):
        x = size.width() * (0.08 + 0.14 * index)
        y = size.height() * (0.3 if index % 2 == 0 else 0.7)
        radius = size.height() * (0.1 + 0.03 * (index % 3))
        painter.drawEllipse(QPointF(x, y), radius, radius)
    font = painter.font()
    font.setPixelSize(72)
    font.setWeight(QFont.Weight.DemiBold)
    painter.setFont(font)
    painter.setPen(Qt.GlobalColor.white)
    painter.drawText(image.rect(), Qt.AlignmentFlag.AlignCenter, "1200 × 800")
    painter.end()
    return image


def _to_preview_pixmap(image, ratio):
    """把裁剪结果缩放成预览图。"""
    limit = round(PREVIEW_LIMIT * ratio)
    scaled = image
    if image.width() > limit or image.height() > limit:
        scaled = image.scaled(
            limit,
            limit,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    pixmap = QPixmap.fromImage(scaled)
    pixmap.setDevicePixelRatio(ratio)
    return pixmap


class ImageCropperPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "图片裁剪",
            "ShadImageCropper：在图片上拖动裁剪框，支持固定比例、圆形裁剪、旋转与翻转。",
            parent,
        )

        sample = _create_sample_image()

        # 基础用法
        basic_card = self.add_section(
            "基础用法",
            "拖动框内移动，拖动手柄缩放，聚焦后用方向键微调，按住 Shift 加快 10 倍",
        )
        cropper = Shad.ShadImageCropper(self)
        cropper.setImage(sample)
        cropper.setFixedHeight(CROPPER_HEIGHT)
        self.add_stretch_item(basic_card, cropper)

        ratio_box = Shad.ShadComboBox(self)
        ratio_box.addItem("")
        ratio_box.addItem("1:1")
        ratio_box.addItem("4:3")
        ratio_box.addItem("16:9")
        ratio_box.setFixedWidth(120)
        ratio_box.setItemText(0, "自由")
        ratios = [0.0, 1.0, 4.0 / 3.0, 16.0 / 9.0]

        def on_ratio_changed(index):
            cropper.setAspectRatio(ratios[index] if 0 <= index < len(ratios) else 0.0)

        ratio_box.currentIndexChanged.connect(on_ratio_changed)

        rotate_left_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        rotate_left_button.setText("向左旋转")
        rotate_left_button.clicked.connect(cropper.rotateLeft)
        rotate_right_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        rotate_right_button.setText("向右旋转")
        rotate_right_button.clicked.connect(cropper.rotateRight)
        flip_horizontal_button = Shad.ShadButton(
            "", Shad.ShadButtonType.Variant.Outline, self
        )
        flip_horizontal_button.setText("水平翻转")
        flip_horizontal_button.clicked.connect(cropper.flipHorizontal)
        flip_vertical_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        flip_vertical_button.setText("垂直翻转")
        flip_vertical_button.clicked.connect(cropper.flipVertical)
        reset_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        reset_button.setText("重置")

        def reset_cropper():
            ratio_box.setCurrentIndex(0)
            cropper.setAspectRatio(0.0)
            cropper.reset()

        reset_button.clicked.connect(reset_cropper)
        self.add_row(
            basic_card,
            [
                ratio_box,
                rotate_left_button,
                rotate_right_button,
                flip_horizontal_button,
                flip_vertical_button,
                reset_button,
            ],
        )

        crop_button = Shad.ShadButton("", self)
        crop_button.setText("裁剪")
        preview_label = QLabel(self)
        size_text = Shad.ShadLabel(self)
        size_text.setColorRole(Shad.ShadThemeType.MutedForeground)
        cropped_size = {"size": QSize()}

        def update_size_text():
            size = cropped_size["size"]
            if size.isValid():
                size_text.setText("裁剪尺寸: %d × %d" % (size.width(), size.height()))

        def crop():
            result = cropper.croppedImage()
            if result.isNull():
                return
            preview_label.setPixmap(_to_preview_pixmap(result, self.devicePixelRatioF()))
            cropped_size["size"] = result.size()
            update_size_text()

        crop_button.clicked.connect(crop)
        self.add_row(basic_card, [crop_button, preview_label, size_text])

        # 圆形头像
        avatar_card = self.add_section(
            "圆形头像", "setShape(Circle)：固定 1:1，遮罩挖空为圆形，输出图片圆外透明"
        )
        avatar_cropper = Shad.ShadImageCropper(self)
        avatar_cropper.setShape(Shad.ShadImageCropperType.Shape.Circle)
        avatar_cropper.setImage(sample)
        avatar_cropper.setFixedHeight(CROPPER_HEIGHT)
        self.add_stretch_item(avatar_card, avatar_cropper)
        avatar = Shad.ShadAvatar(self)
        avatar.setAvatarSize(Shad.ShadAvatarType.Size.Large)
        avatar_button = Shad.ShadButton("", self)
        avatar_button.setText("生成头像")

        def make_avatar():
            result = avatar_cropper.croppedImage()
            if result.isNull():
                return
            avatar.setImage(_to_preview_pixmap(result, self.devicePixelRatioF()))

        avatar_button.clicked.connect(make_avatar)
        self.add_row(avatar_card, [avatar_button, avatar])

        # 选择图片
        file_card = self.add_section("选择图片", "从本地选择图片后进行裁剪")
        file_cropper = Shad.ShadImageCropper(self)
        file_cropper.setFixedHeight(CROPPER_HEIGHT)
        self.add_stretch_item(file_card, file_cropper)
        choose_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        choose_button.setShadIcon(Shad.ShadIconType.FolderOpen)
        choose_button.setText("选择图片")
        error_label = Shad.ShadLabel(self)
        error_label.setColorRole(Shad.ShadThemeType.Destructive)
        error_label.setText("图片加载失败")
        error_label.setVisible(False)

        def apply_image(image):
            if image.isNull():
                error_label.setVisible(True)
                return
            error_label.setVisible(False)
            file_cropper.setImage(image)

        def choose_image():
            path, _selected = QFileDialog.getOpenFileName(
                self, "选择图片", "", "图片文件 (*.png *.jpg *.jpeg *.bmp *.webp)"
            )
            if not path:
                return
            apply_image(QImage(path))

        choose_button.clicked.connect(choose_image)
        self.add_row(file_card, [choose_button, error_label])
