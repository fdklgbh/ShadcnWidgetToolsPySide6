"""进度条与滑块页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ProgressPage.cpp。"""

from PySide6.QtCore import Qt

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FIELD_WIDTH, ExamplePage

Shad = load()

Variant = Shad.ShadButtonType.Variant
Size = Shad.ShadButtonType.Size


class ProgressPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "进度条与滑块",
            "ShadProgress / ShadSlider：进度条与滑块，进度变化和滑块外圈都带过渡动画。",
            parent,
        )

        progress_card = self.add_section("进度条", "每次点击增加 10%，到 100% 后归零")
        progress = Shad.ShadProgress(self)
        progress.setValue(30)
        increase_button = Shad.ShadButton("", Variant.Outline, self)
        increase_button.setText("增加 10%")
        increase_button.setButtonSize(Size.Small)

        def on_increase():
            progress.setValue(0 if progress.getValue() >= 100 else progress.getValue() + 10)

        increase_button.clicked.connect(on_increase)
        self.add_stretch_item(progress_card, progress)
        self.add_item(progress_card, increase_button)

        slider_card = self.add_section("滑块", "拖动或点击轨道调整数值")
        slider = Shad.ShadSlider(Qt.Orientation.Horizontal, self)
        slider.setRange(0, 100)
        slider.setValue(50)
        value_label = Shad.ShadLabel(self)
        value_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        value_label.setText("当前值: %d" % slider.value())
        slider.valueChanged.connect(lambda value: value_label.setText("当前值: %d" % value))
        self.add_stretch_item(slider_card, slider)
        self.add_item(slider_card, value_label)

        range_card = self.add_section("范围选择", "setRangeMode(true)：用两个滑块选择范围")
        range_slider = Shad.ShadSlider(Qt.Orientation.Horizontal, self)
        range_slider.setRange(0, 100)
        range_slider.setRangeMode(True)
        range_slider.setRangeValues(25, 75)
        range_label = Shad.ShadLabel(self)
        range_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        range_label.setText("价格区间: %d - %d" % (range_slider.getLowerValue(), range_slider.value()))
        range_slider.rangeValuesChanged.connect(
            lambda lower, upper: range_label.setText("价格区间: %d - %d" % (lower, upper))
        )
        self.add_stretch_item(range_card, range_slider)
        self.add_item(range_card, range_label)

        step_card = self.add_section(
            "步长 / 禁用 / 纵向", "singleStep 为 10 时吸附到 10 的倍数"
        )
        step_slider = Shad.ShadSlider(Qt.Orientation.Horizontal, self)
        step_slider.setRange(0, 100)
        step_slider.setSingleStep(10)
        step_slider.setPageStep(10)
        step_slider.setValue(30)
        step_slider.setFixedWidth(FIELD_WIDTH)
        disabled_slider = Shad.ShadSlider(Qt.Orientation.Horizontal, self)
        disabled_slider.setRange(0, 100)
        disabled_slider.setValue(70)
        disabled_slider.setFixedWidth(FIELD_WIDTH)
        disabled_slider.setEnabled(False)
        vertical_slider = Shad.ShadSlider(Qt.Orientation.Vertical, self)
        vertical_slider.setRange(0, 100)
        vertical_slider.setValue(40)
        vertical_slider.setFixedHeight(160)
        self.add_item(step_card, step_slider)
        self.add_item(step_card, disabled_slider)
        self.add_item(step_card, vertical_slider)
