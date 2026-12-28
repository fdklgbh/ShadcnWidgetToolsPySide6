"""热力图页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ChartHeatmapPage.cpp。"""

import math

from PySide6.QtCore import QElapsedTimer, QRandomGenerator
from PySide6.QtWidgets import QHBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

kDayCount = 7
kHourCount = 24
kWaterfallColumns = 128
kWaterfallMaxRows = 120
kWaterfallHeight = 320
# 刷新频率每秒统计一次
kRateWindowMs = 1000
kBarSpacing = 16


def create_week_chart(parent):
    """每天每小时的访问量，下午最高、周末较低。"""
    chart = Shad.ShadHeatmap(parent)
    values = []
    for day in range(kDayCount):
        day_scale = 1.0 if day < 5 else 0.6
        for hour in range(kHourCount):
            peak = math.exp(-(hour - 14.0) * (hour - 14.0) / 30.0)
            values.append(round(10.0 + 80.0 * peak * day_scale + (day * 7 + hour * 13) % 10))
    chart.setData(kDayCount, kHourCount, values)
    chart.setRowLabels(["周一", "周二", "周三", "周四", "周五", "周六", "周日"])
    chart.setColumnLabels(["{}时".format(hour) for hour in range(kHourCount)])
    keep(chart)
    return chart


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


class WaterfallData:
    """瀑布图的状态，数据只保存在图表中。"""

    def __init__(self):
        self.time = 0.0
        self.is_running = False
        self.frame_count = 0
        self.frames_per_second = 0.0
        self.rate_timer = QElapsedTimer()


def waterfall_status_text(data, chart):
    screen = chart.screen()
    refresh_rate = screen.refreshRate() if screen is not None else 0.0
    return "{} 绘制，行数 {} / {}，实际刷新 {} 帧/秒，屏幕刷新率 {} Hz".format(
        render_api_text(chart.getRenderApi()),
        chart.getRowCount(),
        kWaterfallMaxRows,
        "{:.1f}".format(data.frames_per_second),
        "{:.0f}".format(refresh_rate),
    )


def append_waterfall_row(data, chart):
    """一行频谱：两个移动的高斯峰加噪声。"""
    random = QRandomGenerator.global_()
    first_peak = kWaterfallColumns * (0.5 + 0.3 * math.sin(data.time))
    second_peak = kWaterfallColumns * (0.5 + 0.35 * math.cos(data.time * 0.7))
    row = []
    for column in range(kWaterfallColumns):
        first = 0.8 * math.exp(-(column - first_peak) * (column - first_peak) / 40.0)
        second = 0.5 * math.exp(-(column - second_peak) * (column - second_peak) / 10.0)
        row.append(min(max(0.05 + first + second + random.generateDouble() * 0.15, 0.0), 1.0))
    chart.appendRow(row, kWaterfallMaxRows)
    data.time += 0.04


class ChartHeatmapPage(ExamplePage):
    """ShadHeatmap 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "热力图",
            "ShadHeatmap：GPU 以纹理绘制的热力图，可用作瀑布图，GPU 不可用时改用 CPU。",
            parent,
        )

        default_card = self.add_section(
            "默认", "颜色从表面颜色过渡到 chart-1，范围按数据自动计算；行列标签放不下时间隔显示"
        )
        self.add_stretch_item(default_card, create_week_chart(self))

        range_card = self.add_section(
            "固定范围与颜色", "setValueRange(0, 100) 固定范围，setColorRole(Chart2) 更换颜色"
        )
        range_chart = create_week_chart(self)
        range_chart.setValueRange(0.0, 100.0)
        range_chart.setColorRole(Shad.ShadThemeType.Chart2)
        self.add_stretch_item(range_card, range_chart)

        waterfall_card = self.add_section(
            "瀑布图", "appendRow：每帧追加一行 128 个频点，只保留最近 120 行；GPU 绘制时只上传新增的行"
        )
        waterfall_bar = QWidget(self)
        waterfall_layout = QHBoxLayout(waterfall_bar)
        waterfall_layout.setContentsMargins(0, 0, 0, 0)
        waterfall_layout.setSpacing(kBarSpacing)
        keep(waterfall_layout, waterfall_bar)
        waterfall_switch = Shad.ShadSwitch(waterfall_bar)
        waterfall_switch.setText("开始滚动")
        waterfall_status = Shad.ShadLabel(waterfall_bar)
        waterfall_status.setColorRole(Shad.ShadThemeType.MutedForeground)
        waterfall_layout.addWidget(waterfall_switch)
        waterfall_layout.addWidget(waterfall_status)
        waterfall_layout.addStretch(1)
        waterfall_chart = Shad.ShadHeatmap(self)
        waterfall_chart.setFixedHeight(kWaterfallHeight)
        # 固定范围，追加时不必整张重新着色
        waterfall_chart.setValueRange(0.0, 1.0)
        waterfall_chart.setColorRole(Shad.ShadThemeType.Chart3)
        data = WaterfallData()
        waterfall_status.setText(waterfall_status_text(data, waterfall_chart))
        keep(waterfall_switch, waterfall_status, waterfall_chart)

        def on_frame_rendered():
            if not data.is_running:
                return
            data.frame_count += 1
            elapsed = data.rate_timer.elapsed()
            # 状态文字每秒更新一次，避免每帧重新布局
            if elapsed >= kRateWindowMs:
                data.frames_per_second = data.frame_count * 1000.0 / elapsed
                data.frame_count = 0
                data.rate_timer.restart()
                waterfall_status.setText(waterfall_status_text(data, waterfall_chart))
            append_waterfall_row(data, waterfall_chart)

        def on_toggled(checked):
            data.is_running = checked
            if not checked:
                return
            data.frame_count = 0
            data.rate_timer.start()
            append_waterfall_row(data, waterfall_chart)

        waterfall_chart.frameRendered.connect(on_frame_rendered)
        waterfall_switch.toggled.connect(on_toggled)
        self.add_stretch_item(waterfall_card, waterfall_bar)
        self.add_stretch_item(waterfall_card, waterfall_chart)
