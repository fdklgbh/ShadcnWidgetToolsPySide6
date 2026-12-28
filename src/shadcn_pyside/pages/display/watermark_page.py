"""水印页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/WatermarkPage.cpp。"""

from PySide6.QtCore import QDate, QSize, Qt

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

Color = Shad.ShadThemeType.ThemeColor
Icon = Shad.ShadIconType.IconName

kHostHeight = 240


def muted_label(text, parent):
    label = Shad.ShadLabel(text, parent)
    label.setColorRole(Color.MutedForeground)
    return label


class WatermarkPage(ExamplePage):
    """ShadWatermark 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "水印",
            "ShadWatermark：在目标组件上平铺文字或图片水印，不拦截鼠标事件。",
            parent,
        )
        self._theme = Shad.ShadTheme.getInstance()

        self._build_text()
        self._build_multi_line()
        self._build_image()
        self._build_custom()

    def _create_host(self):
        host = Shad.ShadCard(self)
        host.setFixedHeight(kHostHeight)
        return host

    def _fill_host(self, host):
        title = Shad.ShadLabel(host)
        title.setText("季度经营报告")
        body = Shad.ShadLabel(host)
        body.setColorRole(Color.MutedForeground)
        body.setWordWrap(True)
        body.setText("本季度整体收入保持稳定增长，各业务线的成本控制良好，详细数据见附表。")
        host.contentLayout().addWidget(title)
        host.contentLayout().addWidget(body)
        host.contentLayout().addStretch()

    def _build_text(self):
        card = self.add_section("文字水印", "水印覆盖在内容之上，奇数行交错排列")
        host = self._create_host()
        self._fill_host(host)
        mark = keep(Shad.ShadWatermark(host))
        mark.setText("内部资料")
        self.add_stretch_item(card, host)

    def _build_multi_line(self):
        card = self.add_section("多行文字", "文字中的换行符会拆成多行")
        host = self._create_host()
        self._fill_host(host)
        mark = keep(Shad.ShadWatermark(host))
        mark.setText("ShadcnWidgetTools\n" + QDate.currentDate().toString(Qt.DateFormat.ISODate))
        self.add_stretch_item(card, host)

    def _build_image(self):
        card = self.add_section("图片水印", "使用图标渲染的图片，透明度 0.15")
        host = self._create_host()
        self._fill_host(host)
        mark = keep(Shad.ShadWatermark(host))
        self._image_watermark = mark
        mark.setOpacity(0.15)
        mark.setImageSize(QSize(40, 40))
        mark.setRotation(0.0)
        mark.setGap(QSize(60, 60))

        self._update_image()
        # 连接到本页的绑定方法；页面销毁后自动断开，避免全局主题单例保留过期闭包。
        self._theme.themeChanged.connect(self._update_image)
        self.add_stretch_item(card, host)

    def _update_image(self):
        self._image_watermark.setImage(
            Shad.ShadIcon.pixmap(
                Icon.Package,
                self._theme.getColor(Color.Foreground),
                40,
                2.0,
            ).toImage()
        )

    def _build_custom(self):
        card = self.add_section("自定义", "拖动滑块实时调整旋转角度、间距和字号")
        host = self._create_host()
        self._fill_host(host)
        mark = keep(Shad.ShadWatermark(host))
        mark.setText("ShadcnWidgetTools")
        self.add_stretch_item(card, host)

        rotation_label = muted_label("", self)
        rotation_slider = Shad.ShadSlider(Qt.Orientation.Horizontal, self)
        rotation_slider.setRange(-90, 90)
        rotation_slider.setValue(int(mark.getRotation()))

        def update_rotation_label(*_args):
            rotation_label.setText("旋转角度: {}".format(rotation_slider.value()))

        def on_rotation_changed(value):
            mark.setRotation(value)
            update_rotation_label()

        rotation_slider.valueChanged.connect(on_rotation_changed)
        update_rotation_label()
        self.add_stretch_item(card, rotation_label)
        self.add_stretch_item(card, rotation_slider)

        gap_label = muted_label("", self)
        gap_slider = Shad.ShadSlider(Qt.Orientation.Horizontal, self)
        gap_slider.setRange(40, 200)
        gap_slider.setValue(mark.getGap().width())

        def update_gap_label(*_args):
            gap_label.setText("间距: {}".format(gap_slider.value()))

        def on_gap_changed(value):
            mark.setGap(QSize(value, value))
            mark.setOffset(QPoint(value // 2, value // 2))
            update_gap_label()

        gap_slider.valueChanged.connect(on_gap_changed)
        update_gap_label()
        self.add_stretch_item(card, gap_label)
        self.add_stretch_item(card, gap_slider)

        font_label = muted_label("", self)
        font_slider = Shad.ShadSlider(Qt.Orientation.Horizontal, self)
        font_slider.setRange(12, 32)
        font_slider.setValue(mark.getFontPixelSize())

        def update_font_label(*_args):
            font_label.setText("字号: {}".format(font_slider.value()))

        def on_font_changed(value):
            mark.setFontPixelSize(value)
            update_font_label()

        font_slider.valueChanged.connect(on_font_changed)
        update_font_label()
        self.add_stretch_item(card, font_label)
        self.add_stretch_item(card, font_slider)
