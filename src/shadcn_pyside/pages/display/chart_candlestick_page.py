"""K 线图页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ChartCandlestickPage.cpp。"""

from PySide6.QtCore import QDate, QRandomGenerator, QTime, QTimer

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

# 与 C++ 匿名命名空间里的常量一致
DAILY_COUNT = 120
HISTORY_COUNT = 365
REALTIME_HISTORY_COUNT = 60
REALTIME_MAX_COUNT = 120
INDICATOR_HEIGHT = 360
REALTIME_INTERVAL_MS = 200
TICKS_PER_CANDLE = 15
DAILY_SEED = 20250102
HISTORY_SEED = 20240101
REALTIME_SEED = 20261112


def make_candle(label="", open_=0.0, close=0.0, high=0.0, low=0.0, volume=0.0):
    """构造 ShadCandle（POD 值类型，已在绑定里导出）。"""
    candle = Shad.ShadCandle()
    candle.label = label
    candle.open = open_
    candle.close = close
    candle.high = high
    candle.low = low
    candle.volume = volume
    return candle


def generate_candles(count, start_price, seed, label_at):
    """对应 generateCandles：随机游走生成 K 线。"""
    random = QRandomGenerator(seed)
    candles = []
    close = start_price
    for index in range(count):
        candle = Shad.ShadCandle()
        candle.label = label_at(index)
        candle.open = close
        close = max(1.0, close * (1.0 + (random.generateDouble() - 0.48) * 0.04))
        candle.close = close
        candle.high = max(candle.open, candle.close) * (1.0 + random.generateDouble() * 0.015)
        candle.low = min(candle.open, candle.close) * (1.0 - random.generateDouble() * 0.015)
        candle.volume = round(50000.0 + random.generateDouble() * 150000.0)
        candles.append(candle)
    return candles


def generate_daily_candles(count, start_price, seed):
    """对应 generateDailyCandles：从 2025-01-02 起按天打标签。"""
    first_date = QDate(2025, 1, 2)
    return generate_candles(
        count, start_price, seed, lambda index: first_date.addDays(index).toString("MM-dd")
    )


class RealtimeData:
    """对应 C++ 的 RealtimeData 结构。"""

    def __init__(self):
        self.random = QRandomGenerator(REALTIME_SEED)
        self.time = QTime()
        self.tick_count = 0
        self.current = None


def tick_realtime(data, chart):
    """对应 tickRealtime：每 200ms 更新最后一根，每 15 tick 追加一根。"""
    current = data.current
    current.close = max(1.0, current.close * (1.0 + (data.random.generateDouble() - 0.5) * 0.004))
    current.high = max(current.high, current.close)
    current.low = min(current.low, current.close)
    current.volume += round(data.random.generateDouble() * 2000.0)
    chart.updateLastCandle(current)
    data.tick_count += 1
    if data.tick_count < TICKS_PER_CANDLE:
        return
    data.tick_count = 0
    data.time = data.time.addSecs(60)
    next_candle = Shad.ShadCandle()
    next_candle.label = data.time.toString("HH:mm")
    next_candle.open = current.close
    next_candle.high = current.close
    next_candle.low = current.close
    next_candle.close = current.close
    next_candle.volume = 0.0
    data.current = next_candle
    chart.appendCandles([next_candle], REALTIME_MAX_COUNT)


class ChartCandlestickPage(ExamplePage):
    """ShadCandlestickChart 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "K 线图",
            "ShadCandlestickChart：GPU 绘制的 K 线图（蜡烛图），GPU 不可用时改用 CPU。",
            parent,
        )

        default_card = self.add_section("默认", "120 根日 K，价格轴在右侧；悬停显示十字线与开高低收")
        default_chart = Shad.ShadCandlestickChart(self)
        default_chart.setCandles(generate_daily_candles(DAILY_COUNT, 100.0, DAILY_SEED))
        self.add_stretch_item(default_card, default_chart)

        indicator_card = self.add_section(
            "均线与成交量",
            "setMovingAverages({5, 10, 20}) 显示均线，setVolumeVisible(true) 显示成交量副图，"
            "setZoomEnabled(true) 可滚轮缩放、拖动平移",
        )
        indicator_chart = Shad.ShadCandlestickChart(self)
        indicator_chart.setFixedHeight(INDICATOR_HEIGHT)
        indicator_chart.setCandles(generate_daily_candles(HISTORY_COUNT, 3200.0, HISTORY_SEED))
        indicator_chart.setMovingAverages([5, 10, 20])
        indicator_chart.setVolumeVisible(True)
        indicator_chart.setLegendVisible(True)
        indicator_chart.setZoomEnabled(True)
        self.add_stretch_item(indicator_card, indicator_chart)

        color_card = self.add_section(
            "涨跌配色", "setColorScheme(GreenRising) 切换为绿涨红跌，开关可随时切换"
        )
        color_switch = Shad.ShadSwitch(self)
        color_switch.setText("绿涨红跌")
        color_switch.setChecked(True)
        color_chart = Shad.ShadCandlestickChart(self)
        color_chart.setCandles(generate_daily_candles(DAILY_COUNT, 100.0, DAILY_SEED))
        color_chart.setColorScheme(Shad.ShadChartType.CandleColorScheme.GreenRising)

        def on_color_toggled(checked):
            color_chart.setColorScheme(
                Shad.ShadChartType.CandleColorScheme.GreenRising
                if checked
                else Shad.ShadChartType.CandleColorScheme.RedRising
            )

        color_switch.toggled.connect(on_color_toggled)
        self.add_item(color_card, color_switch)
        self.add_stretch_item(color_card, color_chart)

        realtime_card = self.add_section(
            "实时行情",
            "updateLastCandle 每 200 毫秒更新最后一根，每 3 秒 appendCandles 追加一根，只保留最近 120 根",
        )
        realtime_switch = Shad.ShadSwitch(self)
        realtime_switch.setText("开始行情")
        realtime_chart = Shad.ShadCandlestickChart(self)
        realtime_chart.setFixedHeight(INDICATOR_HEIGHT)
        realtime_chart.setMovingAverages([5, 10])
        realtime_chart.setVolumeVisible(True)
        realtime_chart.setZoomEnabled(True)
        realtime = RealtimeData()
        open_time = QTime(9, 30)
        history = generate_candles(
            REALTIME_HISTORY_COUNT,
            25.0,
            REALTIME_SEED,
            lambda index: open_time.addSecs(index * 60).toString("HH:mm"),
        )
        realtime_chart.setCandles(history)
        realtime.current = history[-1]
        realtime.time = open_time.addSecs((REALTIME_HISTORY_COUNT - 1) * 60)
        realtime_timer = QTimer(realtime_chart)
        realtime_timer.setInterval(REALTIME_INTERVAL_MS)
        realtime_timer.timeout.connect(lambda: tick_realtime(realtime, realtime_chart))

        def on_realtime_toggled(checked):
            if checked:
                realtime_timer.start()
            else:
                realtime_timer.stop()

        realtime_switch.toggled.connect(on_realtime_toggled)
        self.add_item(realtime_card, realtime_switch)
        self.add_stretch_item(realtime_card, realtime_chart)

        keep(
            default_chart,
            indicator_chart,
            color_switch,
            color_chart,
            realtime_switch,
            realtime_chart,
            realtime_timer,
            realtime,
        )
