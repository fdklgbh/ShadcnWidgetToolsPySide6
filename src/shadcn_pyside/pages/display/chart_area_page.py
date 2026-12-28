"""面积图页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ChartAreaPage.cpp。"""

import math

from PySide6.QtCore import QDate, QElapsedTimer, QRandomGenerator, Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import (
    FOCUS_RING_WIDTH,
    ExamplePage,
    add_stay_on_top_button,
    keep,
)

Shad = load()

# 交互示例：2024 年 4 月 1 日到 6 月 30 日，共 91 天
kDayCount = 91
# 时间范围下拉框的可视宽度（w-[160px]）
kRangeComboWidth = 160
# 压力测试：图表每提交一帧追加 1000 条随机数据，只保留最近 50000 条
kStressBatchCount = 1000
kStressMaxCount = 50000
# 刷新频率每秒统计一次
kStressRateWindowMs = 1000
# 开关与状态文字的间距
kStressBarSpacing = 16
# 新窗口的尺寸与间距
kApiWindowWidth = 720
kApiWindowHeight = 420
kApiWindowPadding = 24
kApiWindowGap = 16


def month_categories():
    return ["1月", "2月", "3月", "4月", "5月", "6月"]


def desktop_values():
    return [186, 305, 237, 73, 209, 214]


def mobile_values():
    return [80, 200, 120, 190, 130, 140]


def create_month_chart(parent, has_mobile):
    """1 月到 6 月的桌面端与移动端访问量。"""
    chart = Shad.ShadAreaChart(parent)
    chart.setCategories(month_categories())
    # 没有移动端系列时序号为 -1
    mobile_index = (
        chart.addSeries("", mobile_values(), Shad.ShadThemeType.Chart2) if has_mobile else -1
    )
    desktop_index = chart.addSeries("", desktop_values(), Shad.ShadThemeType.Chart1)
    if mobile_index >= 0:
        chart.setSeriesLabel(mobile_index, "移动端")
    chart.setSeriesLabel(desktop_index, "桌面端")
    keep(chart)
    return chart


class DailyData:
    """每日访问量：由几条正弦波叠加生成，数值固定，每次启动相同。"""

    def __init__(self):
        self.categories = []
        self.tick_labels = []
        self.desktop = []
        self.mobile = []


def daily_data(day_count):
    data = DailyData()
    first_date = QDate(2024, 4, 1)
    for day in range(kDayCount - day_count, kDayCount):
        date = first_date.addDays(day)
        data.categories.append("{}年{}月{}日".format(date.year(), date.month(), date.day()))
        data.tick_labels.append("{}月{}日".format(date.month(), date.day()))
        data.desktop.append(
            round(220.0 + 120.0 * math.sin(day * 0.37) + 80.0 * math.sin(day * 0.11 + 1.0) + (day * 37) % 50)
        )
        data.mobile.append(
            round(180.0 + 90.0 * math.sin(day * 0.29 + 2.0) + 60.0 * math.sin(day * 0.07) + (day * 53) % 40)
        )
    return data


def stress_category_text(index):
    return "第 {} 条".format(index)


class StressData:
    """数据只保存在图表中，这里只记录随机游走的状态与帧率统计。"""

    def __init__(self):
        self.next_index = 1
        self.desktop_value = 250.0
        self.mobile_value = 150.0
        self.count = 0
        self.is_running = False
        self.frame_count = 0
        self.frames_per_second = 0.0
        self.rate_timer = QElapsedTimer()


def append_stress_data(data, chart):
    """随机游走：每条在上一条的基础上随机增减，限制在固定区间内。"""
    random = QRandomGenerator.global_()
    categories = []
    desktop = []
    mobile = []
    for _ in range(kStressBatchCount):
        data.desktop_value = min(max(data.desktop_value + random.generateDouble() * 40.0 - 20.0, 50.0), 450.0)
        data.mobile_value = min(max(data.mobile_value + random.generateDouble() * 30.0 - 15.0, 30.0), 300.0)
        categories.append(stress_category_text(data.next_index))
        desktop.append(round(data.desktop_value))
        mobile.append(round(data.mobile_value))
        data.next_index += 1
    # 系列顺序：0 为移动端，1 为桌面端
    chart.appendData(categories, [mobile, desktop], kStressMaxCount)
    data.count = min(data.count + kStressBatchCount, kStressMaxCount)


def render_api_text(api):
    texts = {
        Shad.ShadChartType.RenderApi.Auto: "自动",
        Shad.ShadChartType.RenderApi.Software: "CPU",
        Shad.ShadChartType.RenderApi.OpenGL: "OpenGL",
        Shad.ShadChartType.RenderApi.Direct3D11: "Direct3D 11",
        Shad.ShadChartType.RenderApi.Direct3D12: "Direct3D 12",
        Shad.ShadChartType.RenderApi.Vulkan: "Vulkan",
        Shad.ShadChartType.RenderApi.Metal: "Metal",
    }
    return texts.get(api, "")


def stress_status_text(data, chart):
    """屏幕刷新率取图表当前所在屏幕。"""
    screen = chart.screen()
    refresh_rate = screen.refreshRate() if screen is not None else 0.0
    return "{} 绘制，数据点 {} / {}，实际刷新 {} 帧/秒，屏幕刷新率 {} Hz".format(
        render_api_text(chart.getRenderApi()),
        data.count,
        kStressMaxCount,
        "{:.1f}".format(data.frames_per_second),
        "{:.0f}".format(refresh_rate),
    )


def create_stress_demo(parent, has_api_switch):
    """工具栏：API 下拉框（has_api_switch 为 true 时）、压力测试开关与状态文字。"""
    stress_bar = QWidget(parent)
    stress_layout = QHBoxLayout(stress_bar)
    stress_layout.setContentsMargins(0, 0, 0, 0)
    stress_layout.setSpacing(kStressBarSpacing)
    keep(stress_layout, stress_bar)

    stress_switch = Shad.ShadSwitch(stress_bar)
    stress_switch.setText("压力测试")
    data = StressData()
    stress_status = Shad.ShadLabel(stress_bar)
    stress_status.setColorRole(Shad.ShadThemeType.MutedForeground)
    stress_layout.addWidget(stress_switch)
    stress_layout.addWidget(stress_status)
    stress_layout.addStretch(1)

    stress_chart = Shad.ShadAreaChart(parent)
    stress_mobile_index = stress_chart.addSeries("", [], Shad.ShadThemeType.Chart2)
    stress_desktop_index = stress_chart.addSeries("", [], Shad.ShadThemeType.Chart1)
    stress_chart.setSeriesLabel(stress_mobile_index, "移动端")
    stress_chart.setSeriesLabel(stress_desktop_index, "桌面端")
    stress_chart.setStackMode(Shad.ShadChartType.StackMode.Stacked)
    stress_chart.setZoomEnabled(True)
    stress_status.setText(stress_status_text(data, stress_chart))
    keep(stress_switch, stress_status, stress_chart)

    if has_api_switch:
        # 同一窗口只能用一种 GPU API，可选项为窗口的 GPU API 与 CPU
        apis = []
        if stress_chart.getRenderApi() != Shad.ShadChartType.RenderApi.Software:
            apis.append(stress_chart.getRenderApi())
        apis.append(Shad.ShadChartType.RenderApi.Software)
        api_combo = Shad.ShadComboBox(stress_bar)
        api_combo.setFixedWidth(kRangeComboWidth + 2 * FOCUS_RING_WIDTH)
        for _ in apis:
            api_combo.addItem("")
        for index, api in enumerate(apis):
            api_combo.setItemText(index, render_api_text(api))

        def on_api_changed(index):
            stress_chart.setRenderApi(apis[index] if 0 <= index < len(apis) else Shad.ShadChartType.RenderApi.Software)
            stress_status.setText(stress_status_text(data, stress_chart))

        api_combo.currentIndexChanged.connect(on_api_changed)
        stress_layout.insertWidget(0, api_combo)
        keep(api_combo)

    def push_stress_frame():
        append_stress_data(data, stress_chart)

    def on_frame_rendered():
        if not data.is_running:
            return
        data.frame_count += 1
        elapsed = data.rate_timer.elapsed()
        # 状态文字每秒更新一次，避免每帧重新布局
        if elapsed >= kStressRateWindowMs:
            data.frames_per_second = data.frame_count * 1000.0 / elapsed
            data.frame_count = 0
            data.rate_timer.restart()
            stress_status.setText(stress_status_text(data, stress_chart))
        push_stress_frame()

    def on_toggled(checked):
        data.is_running = checked
        if not checked:
            return
        data.frame_count = 0
        data.rate_timer.start()
        push_stress_frame()

    stress_chart.frameRendered.connect(on_frame_rendered)
    stress_switch.toggled.connect(on_toggled)
    return stress_bar, stress_chart


def create_render_api_window(api):
    """新窗口：压力测试图表使用 api 绘制。"""
    window = Shad.ShadWidget()
    add_stay_on_top_button(window)
    window.setWindowTitle("面积图：{}".format(render_api_text(api)))
    window.resize(kApiWindowWidth, kApiWindowHeight)
    # 不阻止主窗口退出
    window.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
    layout = QVBoxLayout(window)
    layout.setContentsMargins(kApiWindowPadding, kApiWindowPadding, kApiWindowPadding, kApiWindowPadding)
    layout.setSpacing(kApiWindowGap)
    # 新窗口固定使用所选 API，不提供切换
    bar, chart = create_stress_demo(window, False)
    chart.setRenderApi(api)
    # 图表在窗口背景上
    chart.setSurfaceColor(Shad.ShadThemeType.Background)
    layout.addWidget(bar)
    layout.addWidget(chart, 1)
    keep(window, layout)
    return window


class ChartAreaPage(ExamplePage):
    """ShadAreaChart 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "面积图",
            "ShadAreaChart：GPU 绘制的面积图，GPU 不可用时改用 CPU。",
            parent,
        )
        self._render_api_window = None
        self._render_api_window_api = None

        # 默认：自然曲线
        default_card = self.add_section("默认", "自然曲线，悬停显示光标线与提示")
        default_chart = create_month_chart(self, False)
        default_chart.setTooltipIndicator(Shad.ShadChartType.TooltipIndicator.Line)
        self.add_stretch_item(default_card, default_chart)

        linear_card = self.add_section("线性", "setCurveType(Linear)：相邻数据点直线相连")
        linear_chart = create_month_chart(self, False)
        linear_chart.setCurveType(Shad.ShadChartType.CurveType.Linear)
        self.add_stretch_item(linear_card, linear_chart)

        step_card = self.add_section("阶梯", "setCurveType(Step)：在相邻两点的中点处跳变")
        step_chart = create_month_chart(self, False)
        step_chart.setCurveType(Shad.ShadChartType.CurveType.Step)
        self.add_stretch_item(step_card, step_chart)

        legend_card = self.add_section("图例", "setLegendVisible(true)：图表下方显示系列名称")
        legend_chart = create_month_chart(self, True)
        legend_chart.setStackMode(Shad.ShadChartType.StackMode.Stacked)
        legend_chart.setLegendVisible(True)
        legend_chart.setTooltipIndicator(Shad.ShadChartType.TooltipIndicator.Line)
        self.add_stretch_item(legend_card, legend_chart)

        stacked_card = self.add_section("堆叠", "setStackMode(Stacked)：后一个系列叠加在前一个之上")
        stacked_chart = create_month_chart(self, True)
        stacked_chart.setStackMode(Shad.ShadChartType.StackMode.Stacked)
        self.add_stretch_item(stacked_card, stacked_chart)

        expanded_card = self.add_section(
            "百分比堆叠", "setStackMode(Expanded)：每个分类按总和归一化为 0% 到 100%"
        )
        expanded_chart = create_month_chart(self, True)
        other_index = expanded_chart.addSeries("", [45, 60, 52, 38, 70, 64], Shad.ShadThemeType.Chart3)
        expanded_chart.setSeriesLabel(other_index, "其他")
        expanded_chart.setStackMode(Shad.ShadChartType.StackMode.Expanded)
        expanded_chart.setYAxisVisible(True)
        expanded_chart.setTooltipIndicator(Shad.ShadChartType.TooltipIndicator.Line)
        self.add_stretch_item(expanded_card, expanded_chart)

        icon_card = self.add_section("图标", "setSeriesIcon：图例与提示用图标代替颜色标记")
        icon_chart = create_month_chart(self, True)
        icon_chart.setSeriesIcon(0, Shad.ShadIconType.TrendingUp)
        icon_chart.setSeriesIcon(1, Shad.ShadIconType.TrendingDown)
        icon_chart.setStackMode(Shad.ShadChartType.StackMode.Stacked)
        icon_chart.setLegendVisible(True)
        icon_chart.setTooltipIndicator(Shad.ShadChartType.TooltipIndicator.Line)
        self.add_stretch_item(icon_card, icon_chart)

        gradient_card = self.add_section("渐变", "setFillStyle(Gradient)：填充从上到下渐隐")
        gradient_chart = create_month_chart(self, True)
        gradient_chart.setStackMode(Shad.ShadChartType.StackMode.Stacked)
        gradient_chart.setFillStyle(Shad.ShadChartType.FillStyle.Gradient)
        self.add_stretch_item(gradient_card, gradient_chart)

        axes_card = self.add_section("坐标轴", "setYAxisVisible(true)：显示 Y 轴刻度，setYTickCount(3) 减少刻度")
        axes_chart = create_month_chart(self, True)
        axes_chart.setStackMode(Shad.ShadChartType.StackMode.Stacked)
        axes_chart.setYAxisVisible(True)
        axes_chart.setYTickCount(3)
        self.add_stretch_item(axes_card, axes_chart)

        # 交互：切换时间范围
        interactive_card = self.add_section(
            "交互", "切换时间范围后更新数据，X 轴刻度过密时自动间隔显示"
        )
        range_combo = Shad.ShadComboBox(self)
        range_combo.addItems(["最近 3 个月", "最近 30 天", "最近 7 天"])
        range_combo.setFixedWidth(kRangeComboWidth + 2 * FOCUS_RING_WIDTH)
        interactive_chart = Shad.ShadAreaChart(self)
        interactive_mobile_index = interactive_chart.addSeries("", [], Shad.ShadThemeType.Chart2)
        interactive_desktop_index = interactive_chart.addSeries("", [], Shad.ShadThemeType.Chart1)
        interactive_chart.setSeriesLabel(interactive_mobile_index, "移动端")
        interactive_chart.setSeriesLabel(interactive_desktop_index, "桌面端")
        interactive_chart.setStackMode(Shad.ShadChartType.StackMode.Stacked)
        interactive_chart.setFillStyle(Shad.ShadChartType.FillStyle.Gradient)
        interactive_chart.setLegendVisible(True)
        day_counts = [kDayCount, 30, 7]

        def apply_range(index):
            data = daily_data(day_counts[min(max(index, 0), 2)])
            interactive_chart.setCategories(data.categories)
            interactive_chart.setTickLabels(data.tick_labels)
            interactive_chart.setSeriesValues(0, data.mobile)
            interactive_chart.setSeriesValues(1, data.desktop)

        range_combo.currentIndexChanged.connect(apply_range)
        apply_range(0)
        self.add_item(interactive_card, range_combo)
        self.add_stretch_item(interactive_card, interactive_chart)
        keep(range_combo, interactive_chart)

        # 绘制 API 与压力测试
        stress_card = self.add_section(
            "绘制 API 与压力测试",
            "setRenderApi：在窗口的 GPU API 与 CPU 之间切换，其他 API 在新窗口中打开；"
            "每帧追加 1000 条随机数据，只保留最近 50000 条",
        )
        stress_bar, stress_chart = create_stress_demo(self, True)
        self.add_stretch_item(stress_card, stress_bar)
        self.add_stretch_item(stress_card, stress_chart)

        # 其他 GPU API 在新窗口中打开
        window_apis = list(Shad.ShadAreaChart.availableRenderApis())
        window_api_combo = Shad.ShadComboBox(self)
        for index, api in enumerate(window_apis):
            window_api_combo.addItem(render_api_text(api))
        window_api_combo.setFixedWidth(kRangeComboWidth + 2 * FOCUS_RING_WIDTH)
        open_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, self)
        open_button.setText("在新窗口中打开")

        def on_open_window():
            index = window_api_combo.currentIndex()
            api = window_apis[index] if 0 <= index < len(window_apis) else Shad.ShadChartType.RenderApi.Auto
            # 窗口的 API 显示后固定，换 API 时重建窗口
            if self._render_api_window is not None and self._render_api_window_api != api:
                self._render_api_window.deleteLater()
                self._render_api_window = None
            self._render_api_window_api = api
            if self._render_api_window is None:
                self._render_api_window = create_render_api_window(api)
            self._render_api_window.show()
            self._render_api_window.raise_()
            self._render_api_window.activateWindow()

        open_button.clicked.connect(on_open_window)
        keep(window_api_combo, open_button)
        self.add_row(stress_card, [window_api_combo, open_button])
