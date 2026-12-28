"""统计数值页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/StatisticPage.cpp。"""

from PySide6.QtCore import QDateTime, QRandomGenerator

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

# StatisticPage.cpp 中的常量
kStatisticWidth = 180
kRestartSeconds = 10


class StatisticPage(ExamplePage):
    """ShadStatistic 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "统计数值",
            "ShadStatistic：展示关键数值，支持前后缀、趋势、数值滚动动画与倒计时。",
            parent,
        )

        basic_card = self.add_section("基础用法", "数值变化时从当前值滚动到新值")

        users_statistic = Shad.ShadStatistic(self)
        users_statistic.setTitleIcon(Shad.ShadIconType.Users)
        users_statistic.setValue(112893)
        users_statistic.setTitle("活跃用户")

        balance_statistic = Shad.ShadStatistic(self)
        balance_statistic.setPrefix("¥")
        balance_statistic.setPrecision(2)
        balance_statistic.setValue(93421.5)
        balance_statistic.setTitle("账户余额")

        rate_statistic = Shad.ShadStatistic(self)
        rate_statistic.setSuffix("%")
        rate_statistic.setPrecision(1)
        rate_statistic.setValue(68.4)
        rate_statistic.setTitle("转化率")

        refresh_button = Shad.ShadButton("", Shad.ShadButtonType.Outline, self)
        refresh_button.setButtonSize(Shad.ShadButtonType.Size.Small)
        refresh_button.setText("随机刷新")

        def on_refresh():
            generator = QRandomGenerator.global_()
            users_statistic.setValue(generator.bounded(1000, 999999))
            balance_statistic.setValue(generator.bounded(1000, 9999999) / 100.0)
            rate_statistic.setValue(generator.bounded(0, 1000) / 10.0)

        refresh_button.clicked.connect(on_refresh)

        for statistic in (users_statistic, balance_statistic, rate_statistic):
            statistic.setMinimumWidth(kStatisticWidth)
        self.add_row(basic_card, [users_statistic, balance_statistic, rate_statistic])
        self.add_item(basic_card, refresh_button)

        trend_card = self.add_section("趋势", "上涨显示绿色向上箭头，下跌显示红色向下箭头")
        up_statistic = Shad.ShadStatistic(self)
        up_statistic.setTrend(Shad.ShadStatisticType.Trend.Up)
        up_statistic.setSuffix("%")
        up_statistic.setPrecision(2)
        up_statistic.setValue(11.28)
        up_statistic.setTitle("环比增长")

        down_statistic = Shad.ShadStatistic(self)
        down_statistic.setTrend(Shad.ShadStatisticType.Trend.Down)
        down_statistic.setSuffix("%")
        down_statistic.setPrecision(2)
        down_statistic.setValue(9.3)
        down_statistic.setTitle("环比下降")

        up_statistic.setMinimumWidth(kStatisticWidth)
        down_statistic.setMinimumWidth(kStatisticWidth)
        self.add_row(trend_card, [up_statistic, down_statistic])

        countdown_card = self.add_section(
            "倒计时", "setCountdown：每秒刷新，到点后显示全 0 并发出 finished 信号"
        )
        hours_target = QDateTime.currentDateTime().addSecs(2 * 3600)
        hours_statistic = Shad.ShadStatistic(self)
        hours_statistic.setTitle("距离活动开始")
        hours_statistic.setCountdown(hours_target, "HH:mm:ss")

        days_target = QDateTime.currentDateTime().addSecs(3 * 86400 + 5 * 3600 + 20 * 60)
        days_statistic = Shad.ShadStatistic(self)
        days_statistic.setTitle("距离活动结束")
        days_statistic.setCountdown(days_target, "D 天 HH:mm:ss")

        hours_statistic.setMinimumWidth(kStatisticWidth)
        days_statistic.setMinimumWidth(kStatisticWidth)
        self.add_row(countdown_card, [hours_statistic, days_statistic])

        short_statistic = Shad.ShadStatistic(self)
        short_statistic.setMinimumWidth(kStatisticWidth)
        short_statistic.setTitle("验证码有效期")

        finished_label = Shad.ShadLabel(self)
        finished_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        finished_label.setText("已结束")
        finished_label.hide()

        restart_button = Shad.ShadButton("", Shad.ShadButtonType.Outline, self)
        restart_button.setButtonSize(Shad.ShadButtonType.Size.Small)
        restart_button.setText("重新开始")

        def restart():
            finished_label.hide()
            short_statistic.setCountdown(
                QDateTime.currentDateTime().addSecs(kRestartSeconds), "mm:ss"
            )

        restart_button.clicked.connect(restart)
        short_statistic.finished.connect(finished_label.show)
        restart()
        self.add_row(countdown_card, [short_statistic, restart_button, finished_label])
