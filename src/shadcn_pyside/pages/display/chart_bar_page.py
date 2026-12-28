"""柱状图页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ChartBarPage.cpp。

ChartStressTest.h/.cpp 是折线图与柱状图共用的压力测试工具，Python 侧在这里用同样逻辑重写
（create_stress_toolbar），chart_line_page.py 直接复用。
"""

import math

from PySide6.QtCore import QDate, QElapsedTimer, QRandomGenerator
from PySide6.QtWidgets import QHBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

# 缩放示例的天数
kDayCount = 91

# ChartStressTest.cpp 中的常量
kBatchCount = 1000
kMaxCount = 50000
kRateWindowMs = 1000
kBarSpacing = 16


def render_api_text(api):
    """ChartStressTest::renderApiText。"""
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


def chart_status_text(state, chart):
    """ChartStressTest::statusText：%1 绘制，数据点 %2 / %3，实际刷新 %4 帧/秒，屏幕刷新率 %5 Hz。"""
    screen = chart.screen()
    refresh_rate = screen.refreshRate() if screen is not None else 0.0
    return "{} 绘制，数据点 {} / {}，实际刷新 {} 帧/秒，屏幕刷新率 {} Hz".format(
        render_api_text(chart.getRenderApi()),
        state["count"],
        kMaxCount,
        format(state["fps"], ".1f"),
        format(refresh_rate, ".0f"),
    )


def append_stress_data(state, chart):
    """ChartStressTest::appendData：随机游走，每批 1000 条，只保留最近 50000 条。"""
    generator = QRandomGenerator.global_()
    categories = []
    desktop = []
    mobile = []
    for _ in range(kBatchCount):
        state["desktop"] = min(450.0, max(50.0, state["desktop"] + generator.generateDouble() * 40.0 - 20.0))
        state["mobile"] = min(300.0, max(30.0, state["mobile"] + generator.generateDouble() * 30.0 - 15.0))
        categories.append("第 {} 条".format(state["nextIndex"]))
        desktop.append(round(state["desktop"]))
        mobile.append(round(state["mobile"]))
        state["nextIndex"] += 1
    chart.appendData(categories, [mobile, desktop], kMaxCount)
    state["count"] = min(state["count"] + kBatchCount, kMaxCount)


def create_stress_toolbar(parent, chart):
    """ChartStressTest::createToolbar：开关与状态文字；chart 需要两个系列，序号 0 为移动端、1 为桌面端。"""
    toolbar = QWidget(parent)
    stress_switch = Shad.ShadSwitch(toolbar)
    stress_switch.setText("压力测试")
    status = Shad.ShadLabel(toolbar)
    status.setColorRole(Shad.ShadThemeType.MutedForeground)

    state = {
        "nextIndex": 1,
        "desktop": 250.0,
        "mobile": 150.0,
        "count": 0,
        "running": False,
        "frameCount": 0,
        "fps": 0.0,
        "timer": QElapsedTimer(),
    }
    # QHBoxLayout(toolbar) 直接把布局挂到 toolbar 上；Python 侧创建必须保活
    layout = QHBoxLayout(toolbar)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(kBarSpacing)
    layout.addWidget(stress_switch)
    layout.addWidget(status)
    layout.addStretch(1)
    keep(toolbar, layout, stress_switch, status)
    status.setText(chart_status_text(state, chart))

    def on_frame_rendered():
        if not state["running"]:
            return
        state["frameCount"] += 1
        elapsed = state["timer"].elapsed()
        # 状态文字每秒更新一次，避免每帧重新布局
        if elapsed >= kRateWindowMs:
            state["fps"] = state["frameCount"] * 1000.0 / elapsed
            state["frameCount"] = 0
            state["timer"].restart()
            status.setText(chart_status_text(state, chart))
        append_stress_data(state, chart)

    def on_toggled(checked):
        state["running"] = checked
        if not checked:
            return
        state["frameCount"] = 0
        state["timer"].start()
        append_stress_data(state, chart)

    chart.frameRendered.connect(on_frame_rendered)
    stress_switch.toggled.connect(on_toggled)
    # 回调与 widget 一起保活
    keep(on_frame_rendered, on_toggled)
    return toolbar


def month_categories():
    return ["1月", "2月", "3月", "4月", "5月", "6月"]


def create_month_chart(parent, has_mobile):
    """1 月到 6 月的桌面端与移动端访问量。"""
    chart = Shad.ShadBarChart(parent)
    chart.setCategories(month_categories())
    desktop_index = chart.addSeries("", [186, 305, 237, 73, 209, 214], Shad.ShadThemeType.Chart1)
    mobile_index = chart.addSeries("", [80, 200, 120, 190, 130, 140], Shad.ShadThemeType.Chart2) if has_mobile else -1
    chart.setSeriesLabel(desktop_index, "桌面端")
    if mobile_index >= 0:
        chart.setSeriesLabel(mobile_index, "移动端")
    keep(chart)
    return chart


class ChartBarPage(ExamplePage):
    """ShadBarChart 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "柱状图",
            "ShadBarChart：GPU 绘制的柱状图，GPU 不可用时改用 CPU。",
            parent,
        )

        default_card = self.add_section("默认", "setBarRadius(8)：柱子四个角为圆角，悬停只显示提示")
        default_chart = create_month_chart(self, False)
        default_chart.setBarRadius(8.0)
        self.add_stretch_item(default_card, default_chart)

        multiple_card = self.add_section("多系列", "同一分类内各系列并排，间隔 4")
        multiple_chart = create_month_chart(self, True)
        multiple_chart.setTooltipIndicator(Shad.ShadChartType.TooltipIndicator.Dashed)
        self.add_stretch_item(multiple_card, multiple_chart)

        stacked_card = self.add_section(
            "堆叠", "setStackMode(Stacked)：只圆整根柱子的两端，setLegendVisible(true) 显示图例"
        )
        stacked_chart = create_month_chart(self, True)
        stacked_chart.setStackMode(Shad.ShadChartType.StackMode.Stacked)
        stacked_chart.setLegendVisible(True)
        self.add_stretch_item(stacked_card, stacked_chart)

        expanded_card = self.add_section(
            "百分比堆叠", "setStackMode(Expanded)：每个分类按总和归一化为 0% 到 100%"
        )
        expanded_chart = create_month_chart(self, True)
        other_index = expanded_chart.addSeries("", [45, 60, 52, 38, 70, 64], Shad.ShadThemeType.Chart3)
        expanded_chart.setSeriesLabel(other_index, "其他")
        expanded_chart.setStackMode(Shad.ShadChartType.StackMode.Expanded)
        expanded_chart.setYAxisVisible(True)
        self.add_stretch_item(expanded_card, expanded_chart)

        square_card = self.add_section("直角", "setBarRadius(0)：柱子为直角，setYAxisVisible(true) 显示 Y 轴刻度")
        square_chart = create_month_chart(self, True)
        square_chart.setBarRadius(0.0)
        square_chart.setYAxisVisible(True)
        self.add_stretch_item(square_card, square_chart)

        zoom_card = self.add_section("缩放", "setZoomEnabled(true)：滚轮缩放、拖动平移、双击恢复")
        zoom_chart = Shad.ShadBarChart(self)
        first_date = QDate(2024, 4, 1)
        desktop = [
            round(220.0 + 120.0 * math.sin(day * 0.37) + 80.0 * math.sin(day * 0.11 + 1.0) + (day * 37) % 50)
            for day in range(kDayCount)
        ]
        categories = []
        tick_labels = []
        for day in range(kDayCount):
            date = first_date.addDays(day)
            categories.append("{}年{}月{}日".format(date.year(), date.month(), date.day()))
            tick_labels.append("{}月{}日".format(date.month(), date.day()))
        zoom_chart.setCategories(categories)
        zoom_chart.setTickLabels(tick_labels)
        zoom_desktop_index = zoom_chart.addSeries("", desktop, Shad.ShadThemeType.Chart1)
        zoom_chart.setSeriesLabel(zoom_desktop_index, "桌面端")
        zoom_chart.setBarRadius(2.0)
        zoom_chart.setZoomEnabled(True)
        self.add_stretch_item(zoom_card, zoom_chart)

        stress_card = self.add_section(
            "压力测试",
            "每帧追加 1000 条随机数据，只保留最近 50000 条；分类多于像素宽度时按像素列合并",
        )
        stress_chart = Shad.ShadBarChart(self)
        # 压力测试要求序号 0 为移动端、1 为桌面端
        stress_mobile_index = stress_chart.addSeries("", [], Shad.ShadThemeType.Chart2)
        stress_desktop_index = stress_chart.addSeries("", [], Shad.ShadThemeType.Chart1)
        stress_chart.setSeriesLabel(stress_mobile_index, "移动端")
        stress_chart.setSeriesLabel(stress_desktop_index, "桌面端")
        stress_chart.setStackMode(Shad.ShadChartType.StackMode.Stacked)
        stress_chart.setZoomEnabled(True)
        self.add_stretch_item(stress_card, create_stress_toolbar(self, stress_chart))
        self.add_stretch_item(stress_card, stress_chart)
