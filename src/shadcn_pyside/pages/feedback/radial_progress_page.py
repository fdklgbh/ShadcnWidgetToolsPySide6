"""环形进度页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/RadialProgressPage.cpp。"""

from PySide6.QtCore import Qt

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FIELD_WIDTH, ExamplePage

Shad = load()

Variant = Shad.ShadButtonType.Variant
Size = Shad.ShadButtonType.Size
Status = Shad.ShadRadialProgressType.Status
RadialVariant = Shad.ShadRadialProgressType.Variant


class RadialProgressPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "环形进度",
            "ShadRadialProgress：环形进度，支持整圆与仪表盘两种形态，数值变化带过渡动画。",
            parent,
        )

        basic_card = self.add_section("基础用法", "中心文字显示当前百分比，数字随动画变化")
        basic_progress = Shad.ShadRadialProgress(self)
        basic_progress.setValue(30)
        increase_button = Shad.ShadButton("", Variant.Outline, self)
        increase_button.setText("增加 10%")
        increase_button.setButtonSize(Size.Small)
        increase_button.clicked.connect(
            lambda: basic_progress.setValue(basic_progress.getValue() + 10)
        )
        decrease_button = Shad.ShadButton("", Variant.Outline, self)
        decrease_button.setText("减少 10%")
        decrease_button.setButtonSize(Size.Small)
        decrease_button.clicked.connect(
            lambda: basic_progress.setValue(basic_progress.getValue() - 10)
        )
        self.add_item(basic_card, basic_progress)
        self.add_row(basic_card, [increase_button, decrease_button])

        gauge_card = self.add_section("仪表盘", "Gauge 变体为 270° 圆弧，缺口朝下")
        gauge_progress = Shad.ShadRadialProgress(self)
        gauge_progress.setVariant(RadialVariant.Gauge)
        gauge_progress.setValue(60)
        gauge_slider = Shad.ShadSlider(Qt.Orientation.Horizontal, self)
        gauge_slider.setRange(0, 100)
        gauge_slider.setValue(60)
        gauge_slider.setFixedWidth(FIELD_WIDTH)
        gauge_slider.valueChanged.connect(gauge_progress.setValue)
        self.add_item(gauge_card, gauge_progress)
        self.add_item(gauge_card, gauge_slider)

        status_card = self.add_section("状态", "状态决定指示色，轨道为指示色的 20% 透明度")
        status_values = (25, 100, 60, 15)
        status_widgets = []
        for status, value in zip(
            (Status.Default, Status.Success, Status.Warning, Status.Destructive), status_values
        ):
            progress = Shad.ShadRadialProgress(self)
            progress.setStatus(status)
            progress.setValue(value)
            status_widgets.append(progress)
        self.add_row(status_card, status_widgets)

        size_card = self.add_section("尺寸与文字", "可设置直径与线宽，支持自定义文字或隐藏文字")
        size_widgets = []
        for diameter in (64, 120, 160):
            progress = Shad.ShadRadialProgress(self)
            progress.setDiameter(diameter)
            progress.setThickness(6 if diameter <= 64 else 10)
            progress.setValue(75)
            size_widgets.append(progress)
        custom_text_progress = Shad.ShadRadialProgress(self)
        custom_text_progress.setValue(100)
        custom_text_progress.setStatus(Status.Success)
        custom_text_progress.setText("已完成")
        size_widgets.append(custom_text_progress)
        hidden_text_progress = Shad.ShadRadialProgress(self)
        hidden_text_progress.setValue(45)
        hidden_text_progress.setTextVisible(False)
        size_widgets.append(hidden_text_progress)
        self.add_row(size_card, size_widgets)
