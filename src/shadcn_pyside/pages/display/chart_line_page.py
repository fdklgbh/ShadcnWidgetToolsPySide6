"""折线图页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ChartLinePage.cpp。"""

import math

from PySide6.QtCore import QDate

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.display.chart_bar_page import create_stress_toolbar, month_categories
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

# 缩放示例的天数
kDayCount = 91


def create_month_chart(parent, has_mobile):
    """1 月到 6 月的桌面端与移动端访问量。"""
    chart = Shad.ShadLineChart(parent)
    chart.setCategories(month_categories())
    desktop_index = chart.addSeries("", [186, 305, 237, 73, 209, 214], Shad.ShadThemeType.Chart1)
    mobile_index = (
        chart.addSeries("", [80, 200, 120, 190, 130, 140], Shad.ShadThemeType.Chart2) if has_mobile else -1
    )
    chart.setSeriesLabel(desktop_index, "桌面端")
    if mobile_index >= 0:
        chart.setSeriesLabel(mobile_index, "移动端")
    keep(chart)
    return chart


class ChartLinePage(ExamplePage):
    """ShadLineChart 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "折线图",
            "ShadLineChart：GPU 绘制的折线图，GPU 不可用时改用 CPU。",
            parent,
        )

        default_card = self.add_section("默认", "自然曲线，线宽 2，悬停显示光标线与提示")
        self.add_stretch_item(default_card, create_month_chart(self, False))

        linear_card = self.add_section("线性", "setCurveType(Linear)：相邻数据点直线相连")
        linear_chart = create_month_chart(self, False)
        linear_chart.setCurveType(Shad.ShadChartType.CurveType.Linear)
        self.add_stretch_item(linear_card, linear_chart)

        step_card = self.add_section("阶梯", "setCurveType(Step)：在相邻两点的中点处跳变")
        step_chart = create_month_chart(self, False)
        step_chart.setCurveType(Shad.ShadChartType.CurveType.Step)
        self.add_stretch_item(step_card, step_chart)

        multiple_card = self.add_section(
            "多系列", "每个系列一条线，setLegendVisible(true) 显示图例"
        )
        multiple_chart = create_month_chart(self, True)
        multiple_chart.setLegendVisible(True)
        multiple_chart.setTooltipIndicator(Shad.ShadChartType.TooltipIndicator.Line)
        self.add_stretch_item(multiple_card, multiple_chart)

        dots_card = self.add_section(
            "数据点", "setDotsVisible(true)：每个分类上显示数据点，由 GPU 按实例绘制"
        )
        dots_chart = create_month_chart(self, True)
        dots_chart.setDotsVisible(True)
        self.add_stretch_item(dots_card, dots_chart)

        axes_card = self.add_section(
            "坐标轴", "setYAxisVisible(true)：显示 Y 轴刻度，setLineWidth(1) 改细线"
        )
        axes_chart = create_month_chart(self, True)
        axes_chart.setYAxisVisible(True)
        axes_chart.setLineWidth(1.0)
        self.add_stretch_item(axes_card, axes_chart)

        zoom_card = self.add_section("缩放", "setZoomEnabled(true)：滚轮缩放、拖动平移、双击恢复")
        zoom_chart = Shad.ShadLineChart(self)
        first_date = QDate(2024, 4, 1)
        desktop = [
            round(220.0 + 120.0 * math.sin(day * 0.37) + 80.0 * math.sin(day * 0.11 + 1.0) + (day * 37) % 50)
            for day in range(kDayCount)
        ]
        mobile = [
            round(180.0 + 90.0 * math.sin(day * 0.29 + 2.0) + 60.0 * math.sin(day * 0.07) + (day * 53) % 40)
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
        zoom_mobile_index = zoom_chart.addSeries("", mobile, Shad.ShadThemeType.Chart2)
        zoom_chart.setSeriesLabel(zoom_desktop_index, "桌面端")
        zoom_chart.setSeriesLabel(zoom_mobile_index, "移动端")
        zoom_chart.setCurveType(Shad.ShadChartType.CurveType.Linear)
        zoom_chart.setZoomEnabled(True)
        self.add_stretch_item(zoom_card, zoom_chart)

        stress_card = self.add_section(
            "压力测试", "每帧追加 1000 条随机数据，只保留最近 50000 条；数据过密时按像素列抽稀"
        )
        stress_chart = Shad.ShadLineChart(self)
        # 压力测试要求序号 0 为移动端、1 为桌面端
        stress_mobile_index = stress_chart.addSeries("", [], Shad.ShadThemeType.Chart2)
        stress_desktop_index = stress_chart.addSeries("", [], Shad.ShadThemeType.Chart1)
        stress_chart.setSeriesLabel(stress_mobile_index, "移动端")
        stress_chart.setSeriesLabel(stress_desktop_index, "桌面端")
        stress_chart.setCurveType(Shad.ShadChartType.CurveType.Linear)
        stress_chart.setZoomEnabled(True)
        self.add_stretch_item(stress_card, create_stress_toolbar(self, stress_chart))
        self.add_stretch_item(stress_card, stress_chart)
