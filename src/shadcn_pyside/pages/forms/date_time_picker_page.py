"""日期时间选择页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/DateTimePickerPage.cpp。"""

from PySide6.QtCore import QDate, QDateTime, QTime

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage

Shad = load()

PICKER_WIDTH = 260 + 2 * FOCUS_RING_WIDTH
SELECTABLE_DAYS = 30


class DateTimePickerPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "日期时间选择",
            "ShadDateTimePicker：在一个浮层中选择日期与时间，左侧为日历，右侧为时、分、秒三列，点击确定后写入。",
            parent,
        )

        # 基础用法
        basic_card = self.add_section(
            "基础用法",
            "点击触发框打开浮层，选择日期与时间后点击确定；按 Esc 或点击外部关闭时不保存",
        )
        basic_picker = Shad.ShadDateTimePicker(self)
        basic_picker.setFixedWidth(PICKER_WIDTH)
        value_label = Shad.ShadLabel(self)
        value_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_value_label():
            date_time = basic_picker.getDateTime()
            if date_time.isValid():
                value_label.setText(
                    "当前选择: " + date_time.toString("yyyy-MM-dd HH:mm:ss")
                )
            else:
                value_label.setText("当前选择: 无")

        basic_picker.dateTimeChanged.connect(update_value_label)
        update_value_label()
        self.add_item(basic_card, basic_picker)
        self.add_item(basic_card, value_label)

        # 图标与格式
        format_card = self.add_section(
            "图标与格式",
            "setCalendarIconVisible、setChevronVisible 显示图标与下拉箭头；"
            "setSecondsVisible(false) 隐藏秒，setDisplayFormat 自定义显示格式",
        )
        format_picker = Shad.ShadDateTimePicker(self)
        format_picker.setFixedWidth(PICKER_WIDTH)
        format_picker.setCalendarIconVisible(True)
        format_picker.setChevronVisible(True)
        format_picker.setSecondsVisible(False)
        format_picker.setDisplayFormat("yyyy-MM-dd HH:mm")
        format_picker.setDateTime(QDateTime(QDate.currentDate(), QTime(9, 30)))
        self.add_item(format_card, format_picker)

        # 可选范围
        range_card = self.add_section(
            "可选范围",
            "calendar() 取得浮层中的日历，限制只能选择今天起 30 天内的日期；"
            "setNowButtonVisible(false) 隐藏此刻按钮",
        )
        range_picker = Shad.ShadDateTimePicker(self)
        range_picker.setFixedWidth(PICKER_WIDTH)
        range_picker.setCalendarIconVisible(True)
        range_picker.setNowButtonVisible(False)
        range_picker.calendar().setMinimumDate(QDate.currentDate())
        range_picker.calendar().setMaximumDate(QDate.currentDate().addDays(SELECTABLE_DAYS))
        range_picker.setPlaceholderText("选择预约时间")
        self.add_item(range_card, range_picker)

        # 禁用
        disabled_card = self.add_section("禁用", "setEnabled(false) 时不能打开浮层")
        disabled_picker = Shad.ShadDateTimePicker(self)
        disabled_picker.setFixedWidth(PICKER_WIDTH)
        disabled_picker.setDateTime(QDateTime(QDate.currentDate(), QTime(18, 0)))
        disabled_picker.setEnabled(False)
        self.add_item(disabled_card, disabled_picker)
