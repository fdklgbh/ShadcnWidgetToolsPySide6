"""散点图页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ChartScatterPage.cpp。"""

import math

from PySide6.QtCore import QElapsedTimer, QPointF, QRandomGenerator
from PySide6.QtWidgets import QHBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

# 固定种子，每次启动数据相同
kSampleSeed = 20240401
kClusterPointCount = 120
kStressBatchCount = 2000
kStressMaxCount = 200000
# 刷新频率每秒统计一次
kStressRateWindowMs = 1000
kStressBarSpacing = 16
kPi = 3.14159265358979323846


def gaussian(random):
    """正态分布随机数（Box-Muller）。"""
    u = max(1e-12, random.generateDouble())
    v = random.generateDouble()
    return math.sqrt(-2.0 * math.log(u)) * math.cos(2.0 * kPi * v)


def cluster_points(random, center, spread):
    points = []
    for _ in range(kClusterPointCount):
        points.append(
            QPointF(
                center.x() + gaussian(random) * spread.x(),
                center.y() + gaussian(random) * spread.y(),
            )
        )
    return points


def create_sample_chart(parent):
    """身高（cm）与体重（kg）两组样本。"""
    random = QRandomGenerator(kSampleSeed)
    chart = Shad.ShadScatterChart(parent)
    # 先 A 后 B 依次生成，保证随机样本与之前一致
    group_a_index = chart.addSeries(
        "", cluster_points(random, QPointF(165.0, 58.0), QPointF(6.0, 6.0)), Shad.ShadThemeType.Chart1
    )
    group_b_index = chart.addSeries(
        "", cluster_points(random, QPointF(178.0, 74.0), QPointF(7.0, 8.0)), Shad.ShadThemeType.Chart2
    )
    chart.setSeriesLabel(group_a_index, "A 组")
    chart.setSeriesLabel(group_b_index, "B 组")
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


class StressData:
    """压力测试的状态，数据只保存在图表中。"""

    def __init__(self):
        self.phase = 0.0
        self.count = 0
        self.is_running = False
        self.frame_count = 0
        self.frames_per_second = 0.0
        self.rate_timer = QElapsedTimer()


def stress_status_text(data, chart):
    screen = chart.screen()
    refresh_rate = screen.refreshRate() if screen is not None else 0.0
    return "{} 绘制，点数 {} / {}，实际刷新 {} 帧/秒，屏幕刷新率 {} Hz".format(
        render_api_text(chart.getRenderApi()),
        data.count,
        2 * kStressMaxCount,
        "{:.1f}".format(data.frames_per_second),
        "{:.0f}".format(refresh_rate),
    )


def append_stress_points(data, chart):
    """X 均匀分布，Y 为随相位移动的正弦加噪声。"""
    random = QRandomGenerator.global_()
    for series in range(2):
        points = []
        offset = 0.0 if series == 0 else kPi
        for _ in range(kStressBatchCount):
            x = random.generateDouble() * 100.0
            y = 50.0 + 25.0 * math.sin(x / 12.0 + data.phase + offset) + (random.generateDouble() - 0.5) * 12.0
            points.append(QPointF(x, y))
        chart.appendPoints(series, points, kStressMaxCount)
    data.phase += 0.05
    data.count = min(data.count + 2 * kStressBatchCount, 2 * kStressMaxCount)


class ChartScatterPage(ExamplePage):
    """ShadScatterChart 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "散点图",
            "ShadScatterChart：GPU 按实例绘制的散点图，适合几十万个点，GPU 不可用时改用 CPU。",
            parent,
        )

        default_card = self.add_section(
            "默认", "X、Y 都是数值轴，范围按数据自动取整齐刻度；悬停显示最近的点"
        )
        self.add_stretch_item(default_card, create_sample_chart(self))

        legend_card = self.add_section("图例", "setLegendVisible(true)：图表下方显示系列名称")
        legend_chart = create_sample_chart(self)
        legend_chart.setLegendVisible(True)
        self.add_stretch_item(legend_card, legend_chart)

        radius_card = self.add_section("点半径", "setPointRadius(5)：放大圆点，setGridVisible(false) 隐藏网格线")
        radius_chart = create_sample_chart(self)
        radius_chart.setPointRadius(5.0)
        radius_chart.setGridVisible(False)
        self.add_stretch_item(radius_card, radius_chart)

        stress_card = self.add_section(
            "实时追加与压力测试",
            "appendPoints：每帧每个系列追加 2000 个点，各保留最近 200000 个；GPU 绘制时只上传新增的点",
        )
        stress_bar = QWidget(self)
        stress_layout = QHBoxLayout(stress_bar)
        stress_layout.setContentsMargins(0, 0, 0, 0)
        stress_layout.setSpacing(kStressBarSpacing)
        keep(stress_layout, stress_bar)
        stress_switch = Shad.ShadSwitch(stress_bar)
        stress_switch.setText("压力测试")
        stress_status = Shad.ShadLabel(stress_bar)
        stress_status.setColorRole(Shad.ShadThemeType.MutedForeground)
        stress_layout.addWidget(stress_switch)
        stress_layout.addWidget(stress_status)
        stress_layout.addStretch(1)
        stress_chart = Shad.ShadScatterChart(self)
        stress_a_index = stress_chart.addSeries("", [], Shad.ShadThemeType.Chart1)
        stress_b_index = stress_chart.addSeries("", [], Shad.ShadThemeType.Chart2)
        stress_chart.setSeriesLabel(stress_a_index, "A 组")
        stress_chart.setSeriesLabel(stress_b_index, "B 组")
        stress_chart.setPointRadius(1.5)
        data = StressData()
        stress_status.setText(stress_status_text(data, stress_chart))
        keep(stress_switch, stress_status, stress_chart)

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
            append_stress_points(data, stress_chart)

        def on_toggled(checked):
            data.is_running = checked
            if not checked:
                return
            data.frame_count = 0
            data.rate_timer.start()
            append_stress_points(data, stress_chart)

        stress_chart.frameRendered.connect(on_frame_rendered)
        stress_switch.toggled.connect(on_toggled)
        self.add_stretch_item(stress_card, stress_bar)
        self.add_stretch_item(stress_card, stress_chart)
