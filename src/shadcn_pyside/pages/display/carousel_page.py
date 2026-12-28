"""轮播页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/CarouselPage.cpp。"""

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

# 幻灯片内容的宽度：基础用法 max-w-xs，尺寸与循环示例 max-w-sm
kNarrowContentWidth = 320
kWideContentWidth = 384
# 纵向示例的视口高度 h-[200px]，幻灯片间距 pt-1
kVerticalViewportHeight = 200
kVerticalSpacing = 4
# 默认间距 pl-4
kDefaultSpacing = 16
kSlideCount = 5
# 幻灯片外层的 p-1
kSlidePadding = 4
# 数字字号：text-4xl / text-3xl / text-2xl
kLargeTextSize = 36
kMediumTextSize = 30
kSmallTextSize = 24
kTileColorCount = 8
kColorSlideHeight = 216
kThumbnailPixmapSize = 128
kCompanionSpacing = 8


class NumberSlide(QWidget):
    """p-1 内放一张卡片（bg-card rounded-xl border），卡片中间是一个数字。

    is_square 为 True 时按宽度保持正方形（aspect-square），对应横向示例；
    纵向示例的高度由轮播决定。
    """

    def __init__(self, text, hint, text_pixel_size, is_square, parent=None):
        super().__init__(parent)
        self._text = text
        self._hint = QSize(hint)
        self._text_pixel_size = text_pixel_size
        self._is_square = is_square
        Shad.ShadTheme.getInstance().themeChanged.connect(self.update)

    def sizeHint(self):
        return QSize(self._hint)

    def hasHeightForWidth(self):
        return self._is_square

    def heightForWidth(self, width):
        return width if self._is_square else QWidget.heightForWidth(self, width)

    def paintEvent(self, event):
        theme = Shad.ShadTheme.getInstance()
        radius = theme.getRadius(Shad.ShadThemeType.ExtraLarge)
        # 边框画在卡片内侧，与 CSS border 一致
        card_rect = QRectF(self.rect()).adjusted(
            kSlidePadding + 0.5,
            kSlidePadding + 0.5,
            -kSlidePadding - 0.5,
            -kSlidePadding - 0.5,
        )
        painter = QPainter(self)
        painter.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing, True
        )
        painter.setPen(QPen(theme.getColor(Shad.ShadThemeType.Border), 1.0))
        painter.setBrush(theme.getColor(Shad.ShadThemeType.Card))
        painter.drawRoundedRect(card_rect, radius, radius)
        text_font = QFont(self.font())
        text_font.setPixelSize(self._text_pixel_size)
        text_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(text_font)
        painter.setPen(theme.getColor(Shad.ShadThemeType.CardForeground))
        painter.drawText(card_rect, int(Qt.AlignmentFlag.AlignCenter), self._text)


def slide_extent(content_width, items_per_view, spacing):
    """一屏 items_per_view 张时每张幻灯片的宽度：(内容宽度 + 间距) / 张数 - 间距。"""
    return (content_width + spacing) // items_per_view - spacing


def create_horizontal_carousel(content_width, items_per_view, spacing, text_pixel_size, parent):
    """横向轮播：内容宽度为 content_width，放入 5 张正方形数字幻灯片。"""
    carousel = Shad.ShadCarousel(parent)
    carousel.setItemsPerView(items_per_view)
    carousel.setSpacing(spacing)
    extent = slide_extent(content_width, items_per_view, spacing)
    for index in range(kSlideCount):
        carousel.addItem(
            NumberSlide(str(index + 1), QSize(extent, extent), text_pixel_size, True, carousel)
        )
    return carousel


def create_muted_text(text, parent):
    label = Shad.ShadLabel(parent)
    label.setText(text)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


kTileColors = (
    QColor(0xEF, 0x44, 0x44),
    QColor(0xF9, 0x73, 0x16),
    QColor(0xEA, 0xB3, 0x08),
    QColor(0x22, 0xC5, 0x5E),
    QColor(0x06, 0xB6, 0xD4),
    QColor(0x3B, 0x82, 0xF6),
    QColor(0x8B, 0x5C, 0xF6),
    QColor(0xEC, 0x48, 0x99),
)


def tile_color(index):
    return kTileColors[index % kTileColorCount]


def paint_tile(painter, rect, index, text_pixel_size, font):
    tile_font = QFont(font)
    tile_font.setPixelSize(text_pixel_size)
    tile_font.setWeight(QFont.Weight.DemiBold)
    painter.fillRect(rect, tile_color(index))
    painter.setFont(tile_font)
    painter.setPen(QColor(Qt.GlobalColor.white))
    painter.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), str(index + 1))


class ColorSlide(QWidget):
    def __init__(self, index, hint, parent=None):
        super().__init__(parent)
        self._index = index
        self._hint = QSize(hint)

    def sizeHint(self):
        return QSize(self._hint)

    def paintEvent(self, event):
        theme = Shad.ShadTheme.getInstance()
        radius = theme.getRadius(Shad.ShadThemeType.ExtraLarge)
        painter = QPainter(self)
        painter.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing, True
        )
        clip_path = QPainterPath()
        clip_path.addRoundedRect(QRectF(self.rect()), radius, radius)
        painter.setClipPath(clip_path)
        paint_tile(painter, QRectF(self.rect()), self._index, kLargeTextSize, self.font())


def create_color_carousel(count, parent):
    carousel = Shad.ShadCarousel(parent)
    for index in range(count):
        carousel.addItem(ColorSlide(index, QSize(kWideContentWidth, kColorSlideHeight), carousel))
    return carousel


def create_thumbnails(carousel, count, parent):
    thumbnails = Shad.ShadCarouselThumbnails(carousel, parent)
    for index in range(count):
        pixmap = QPixmap(kThumbnailPixmapSize, kThumbnailPixmapSize)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        paint_tile(
            painter,
            QRectF(pixmap.rect()),
            index,
            kThumbnailPixmapSize // 3,
            thumbnails.font(),
        )
        painter.end()
        thumbnails.addThumbnail(pixmap)
    return thumbnails


def _column(parent, spacing):
    """对应 C++ 里临时建的 QWidget + QVBoxLayout(0 边距, spacing)。"""
    container = QWidget(parent)
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(spacing)
    keep(layout)
    return container, layout


class CarouselPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "轮播",
            "ShadCarousel：可拖动的幻灯片轮播，支持一屏多张、纵向、循环与自动播放。",
            parent,
        )

        # 基础用法：一屏一张，两侧为上一张 / 下一张按钮
        basic_card = self.add_section("基础用法", "点击两侧按钮或拖动切换幻灯片")
        # 横向轮播的高度随宽度变化（heightForWidth）；addItem 的左对齐会让布局按整行宽度预留高度，
        # 轮播被拉高，这里用 addRow（流式布局）按尺寸提示摆放，宽度与高度一致
        self.add_row(
            basic_card,
            [create_horizontal_carousel(kNarrowContentWidth, 1, kDefaultSpacing, kLargeTextSize, self)],
        )

        # 尺寸：一屏 3 张
        size_card = self.add_section("尺寸", "setItemsPerView(3)：一屏同时显示 3 张幻灯片")
        size_carousel = create_horizontal_carousel(
            kWideContentWidth, 3, kDefaultSpacing, kMediumTextSize, self
        )
        size_carousel.setAlign(Shad.ShadCarouselType.Align.Start)
        self.add_row(size_card, [size_carousel])

        # 间距：8 与 16 对比
        spacing_card = self.add_section("间距", "setSpacing：设置幻灯片之间的距离")
        for spacing in (8, kDefaultSpacing):
            carousel = create_horizontal_carousel(
                kWideContentWidth, 3, spacing, kSmallTextSize, self
            )
            carousel.setAlign(Shad.ShadCarouselType.Align.Start)
            self.add_row(spacing_card, [carousel])

        # 方向：纵向，视口高 200，一屏 2 张
        orientation_card = self.add_section(
            "方向", "setOrientation(Qt::Vertical)：幻灯片纵向排列，按钮在上下两端"
        )
        vertical_carousel = Shad.ShadCarousel(self)
        vertical_carousel.setOrientation(Qt.Orientation.Vertical)
        vertical_carousel.setItemsPerView(2)
        vertical_carousel.setSpacing(kVerticalSpacing)
        vertical_carousel.setAlign(Shad.ShadCarouselType.Align.Start)
        vertical_slide_height = slide_extent(kVerticalViewportHeight, 2, kVerticalSpacing)
        for index in range(kSlideCount):
            vertical_carousel.addItem(
                NumberSlide(
                    str(index + 1),
                    QSize(kNarrowContentWidth, vertical_slide_height),
                    kMediumTextSize,
                    False,
                    vertical_carousel,
                )
            )
        self.add_item(orientation_card, vertical_carousel)

        # 循环：首尾无缝衔接
        loop_card = self.add_section("循环", "setLoop(true)：首尾无缝衔接，按钮不会禁用")
        loop_carousel = create_horizontal_carousel(
            kWideContentWidth, 3, kDefaultSpacing, kMediumTextSize, self
        )
        loop_carousel.setAlign(Shad.ShadCarouselType.Align.Start)
        loop_carousel.setLoop(True)
        self.add_row(loop_card, [loop_carousel])

        # API 与事件：显示当前停靠点
        api_card = self.add_section("API 与事件", "读取当前停靠点与数量，监听切换信号")
        api_container, api_layout = _column(self, 8)
        api_carousel = create_horizontal_carousel(
            kNarrowContentWidth, 1, kDefaultSpacing, kLargeTextSize, api_container
        )
        # 对应 py-2 text-center text-sm text-muted-foreground
        slide_label = create_muted_text("", api_container)
        slide_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        def update_slide_label(*_args):
            slide_label.setText(
                "第 %d 张，共 %d 张" % (api_carousel.currentIndex() + 1, api_carousel.snapCount())
            )

        api_carousel.currentChanged.connect(update_slide_label)
        api_carousel.snapCountChanged.connect(update_slide_label)
        update_slide_label()
        api_layout.addWidget(api_carousel)
        api_layout.addWidget(slide_label)
        self.add_row(api_card, [api_container])

        # 自动播放
        autoplay_card = self.add_section(
            "自动播放", "setAutoplayInterval：定时切换，悬停时暂停"
        )
        autoplay_carousel = create_horizontal_carousel(
            kNarrowContentWidth, 1, kDefaultSpacing, kLargeTextSize, self
        )
        autoplay_carousel.setAutoplayInterval(2000)
        self.add_row(autoplay_card, [autoplay_carousel])

        placement_card = self.add_section(
            "按钮位置",
            "setNavigationPlacement(Inside) 把按钮放进内容区；默认为 Outside，按钮在内容区两侧",
        )
        inside_carousel = create_color_carousel(kTileColorCount // 2, self)
        inside_carousel.setNavigationPlacement(Shad.ShadCarouselType.NavigationPlacement.Inside)
        self.add_row(placement_card, [inside_carousel])

        dots_card = self.add_section(
            "圆点", "ShadCarouselDots 绑定轮播后显示分页圆点，点击圆点跳转"
        )
        dots_container, dots_layout = _column(self, kCompanionSpacing)
        dots_carousel = create_color_carousel(kTileColorCount // 2, dots_container)
        dots_carousel.setLoop(True)
        dots_layout.addWidget(dots_carousel)
        dots_layout.addWidget(Shad.ShadCarouselDots(dots_carousel, dots_container))
        self.add_row(dots_card, [dots_container])

        thumbnails_card = self.add_section(
            "缩略图",
            "ShadCarouselThumbnails 绑定轮播，addThumbnail 逐张添加缩略图，点击缩略图跳转，当前项带描边",
        )
        thumbnails_container, thumbnails_layout = _column(self, kCompanionSpacing)
        thumbnails_carousel = create_color_carousel(kTileColorCount // 2, thumbnails_container)
        thumbnails_layout.addWidget(thumbnails_carousel)
        thumbnails_layout.addWidget(
            create_thumbnails(thumbnails_carousel, kTileColorCount // 2, thumbnails_container)
        )
        self.add_row(thumbnails_card, [thumbnails_container])

        miniatures_card = self.add_section(
            "缩略图行内按钮",
            "隐藏轮播自身的按钮，setNavigationVisible(true) 把按钮放到缩略图两端；缩略图放不下时自动滚动到当前项",
        )
        miniatures_container, miniatures_layout = _column(self, kCompanionSpacing)
        miniatures_carousel = create_color_carousel(kTileColorCount, miniatures_container)
        miniatures_carousel.setNavigationVisible(False)
        miniatures = create_thumbnails(miniatures_carousel, kTileColorCount, miniatures_container)
        miniatures.setNavigationVisible(True)
        miniatures_layout.addWidget(miniatures_carousel)
        miniatures_layout.addWidget(miniatures)
        self.add_row(miniatures_card, [miniatures_container])

        # RTL：第一张在右侧，拖动与方向键随之镜像
        rtl_card = self.add_section("RTL", "从右到左布局下幻灯片顺序与拖动方向镜像")
        rtl_carousel = Shad.ShadCarousel(self)
        rtl_carousel.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        rtl_carousel.setItemsPerView(2)
        rtl_extent = slide_extent(kNarrowContentWidth, 2, kDefaultSpacing)
        for index in range(kSlideCount):
            # 阿拉伯-印度数字 ١ 到 ٥
            rtl_carousel.addItem(
                NumberSlide(
                    chr(0x0661 + index),
                    QSize(rtl_extent, rtl_extent),
                    kMediumTextSize,
                    True,
                    rtl_carousel,
                )
            )
        self.add_row(rtl_card, [rtl_carousel])

