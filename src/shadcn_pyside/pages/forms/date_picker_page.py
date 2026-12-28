"""日期选择页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/DatePickerPage.cpp。"""

from PySide6.QtCore import QDate, QTime, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage, hbox, vbox

Shad = load()

# 字段宽度均为可视宽度，加上左右焦点环边距：w-44 / w-[212px] / w-60 / w-48 / w-32
BASIC_WIDTH = 176 + 2 * FOCUS_RING_WIDTH
DEMO_WIDTH = 212 + 2 * FOCUS_RING_WIDTH
RANGE_WIDTH = 240 + 2 * FOCUS_RING_WIDTH
INPUT_WIDTH = 192 + 2 * FOCUS_RING_WIDTH
TIME_DATE_WIDTH = 160 + 2 * FOCUS_RING_WIDTH
TIME_WIDTH = 128 + 2 * FOCUS_RING_WIDTH
# Field gap-3，FieldGroup 横向排列时的间距 gap-4
FIELD_GAP = 12
FIELD_GROUP_GAP = 16
# 范围示例：今年 1 月 20 日起 20 天
RANGE_START_MONTH = 1
RANGE_START_DAY = 20
RANGE_LENGTH = 20


def _iso_text(date):
    return date.toString("yyyy-MM-dd")


def _create_field(label_text, control, parent):
    """Field：标签在上、控件在下；标签左右留焦点环边距，与控件可视边缘对齐。"""
    field = QWidget(parent)
    label = Shad.ShadLabel(field)
    label.setText(label_text)
    label.setContentsMargins(FOCUS_RING_WIDTH, 0, FOCUS_RING_WIDTH, 0)
    label.setBuddy(control)
    control.setParent(field)
    layout = vbox(margins=(0, 0, 0, 0), spacing=FIELD_GAP - FOCUS_RING_WIDTH)
    layout.addWidget(label)
    layout.addWidget(control, 0, Qt.AlignmentFlag.AlignLeft)
    field.setLayout(layout)
    return field


def _create_muted_text(parent):
    """文字由调用方按当前状态设置。"""
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


class DatePickerPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "日期选择",
            "ShadDatePicker：触发框加浮层日历的日期选择器，ShadCalendar 也可单独使用。",
            parent,
        )

        # 日历：单独使用日历
        calendar_card = self.add_section("日历", "ShadCalendar 单独使用，支持键盘选择日期")
        calendar = Shad.ShadCalendar(self)
        calendar.setSelectedDate(QDate.currentDate())
        calendar_info = _create_muted_text(self)

        def update_calendar_info():
            date = calendar.getSelectedDate()
            calendar_info.setText("已选择：" + _iso_text(date) if date.isValid() else "未选择")

        calendar.selectionChanged.connect(update_calendar_info)
        update_calendar_info()
        self.add_item(calendar_card, calendar)
        self.add_item(calendar_card, calendar_info)

        # date-picker-basic：标签加触发框
        basic_card = self.add_section("基础用法", "点击触发框弹出日历，选择后关闭")
        basic_picker = Shad.ShadDatePicker(self)
        basic_picker.setFixedWidth(BASIC_WIDTH)
        self.add_item(basic_card, _create_field("日期", basic_picker, self))

        # date-picker-demo：结束侧显示下拉箭头
        demo_card = self.add_section("带下拉箭头", "触发框结束侧显示下拉箭头")
        demo_picker = Shad.ShadDatePicker(self)
        demo_picker.setFixedWidth(DEMO_WIDTH)
        demo_picker.setChevronVisible(True)
        self.add_item(demo_card, demo_picker)

        # date-picker-dob：下拉切换年月
        dob_card = self.add_section(
            "出生日期", "用下拉框切换月份与年份，并自定义显示格式"
        )
        dob_picker = Shad.ShadDatePicker(self)
        dob_picker.setFixedWidth(BASIC_WIDTH)
        dob_picker.setDisplayFormat("yyyy/M/d")
        dob_picker.calendar().setCaptionLayout(Shad.ShadCalendarType.Dropdown)
        dob_picker.calendar().setMaximumDate(QDate.currentDate())
        self.add_item(dob_card, _create_field("出生日期", dob_picker, self))

        # date-picker-range：两个月并排
        range_card = self.add_section("日期范围", "选择起止日期，并排显示两个月")
        range_picker = Shad.ShadDatePicker(Shad.ShadDatePickerType.Mode.DateRange, self)
        range_picker.setFixedWidth(RANGE_WIDTH)
        range_picker.setCalendarIconVisible(True)
        range_picker.setDisplayFormat("M月d日")
        range_picker.calendar().setMonthCount(2)
        range_start = QDate(QDate.currentDate().year(), RANGE_START_MONTH, RANGE_START_DAY)
        range_picker.setDateRange(range_start, range_start.addDays(RANGE_LENGTH))
        self.add_item(range_card, _create_field("日期范围", range_picker, self))

        # date-picker-input：输入组中放日历按钮
        input_card = self.add_section("输入框", "直接输入日期，或点击日历按钮选择")
        input_group = Shad.ShadInputGroup(self)
        input_group.setFixedWidth(INPUT_WIDTH)
        date_input = input_group.getInput()
        date_input.setPlaceholderText("2025-06-01")
        date_input.setText("2025-06-01")
        calendar_button = input_group.addButton(
            Shad.ShadInputGroupType.AddonPosition.InlineEnd,
            "",
            Shad.ShadIconType.Calendar,
            Shad.ShadButtonType.Size.IconExtraSmall,
        )
        calendar_button.setToolTip("选择日期")
        input_popover = Shad.ShadPopover(self)
        input_popover.setContentPadding(0)
        input_calendar = Shad.ShadCalendar(input_popover)
        input_popover.contentLayout().addWidget(input_calendar)
        input_calendar.setSelectedDate(QDate.fromString(date_input.text(), "yyyy-MM-dd"))

        def open_input_calendar():
            if input_popover.isVisible():
                return
            selected = input_calendar.getSelectedDate()
            input_calendar.setCurrentMonth(selected if selected.isValid() else QDate.currentDate())
            # 浮层宽度为日历宽度加左右 1px 边框
            input_popover.setContentWidth(input_calendar.sizeHint().width() + 2)
            input_popover.popup(
                input_group,
                Shad.ShadPlacementType.Side.Bottom,
                Shad.ShadPlacementType.Align.End,
            )
            input_calendar.setFocus(Qt.FocusReason.PopupFocusReason)

        calendar_button.clicked.connect(open_input_calendar)
        open_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Down), date_input)
        open_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        open_shortcut.activated.connect(open_input_calendar)

        def on_input_date_clicked(date):
            date_input.setText(_iso_text(date))
            input_popover.hide()

        input_calendar.dateClicked.connect(on_input_date_clicked)

        def on_input_text_changed(text):
            date = QDate.fromString(text, "yyyy-MM-dd")
            if date.isValid():
                input_calendar.setSelectedDate(date)
                input_calendar.setCurrentMonth(date)

        date_input.textChanged.connect(on_input_text_changed)
        self.add_item(input_card, _create_field("订阅日期", input_group, self))

        # date-picker-time：日期与时间并排
        time_card = self.add_section("日期与时间", "日期选择与时间选择并排使用")
        time_row = QWidget(self)
        time_layout = hbox(
            margins=(0, 0, 0, 0), spacing=FIELD_GROUP_GAP - 2 * FOCUS_RING_WIDTH
        )
        time_row.setLayout(time_layout)
        time_date_picker = Shad.ShadDatePicker(time_row)
        time_date_picker.setFixedWidth(TIME_DATE_WIDTH)
        time_date_picker.setChevronVisible(True)
        time_picker = Shad.ShadTimePicker(time_row)
        time_picker.setFixedWidth(TIME_WIDTH)
        time_picker.setChevronVisible(True)
        time_picker.setTime(QTime(10, 30, 0))
        time_layout.addWidget(
            _create_field("日期", time_date_picker, time_row), 0, Qt.AlignmentFlag.AlignTop
        )
        time_layout.addWidget(
            _create_field("时间", time_picker, time_row), 0, Qt.AlignmentFlag.AlignTop
        )
        time_layout.addStretch(1)
        self.add_item(time_card, time_row)

        # 时间选择：时分秒与只选时分
        time_picker_card = self.add_section(
            "时间选择", "ShadTimePicker 滚动或点击选择时间，可只选时与分"
        )
        time_picker_row = QWidget(self)
        time_picker_layout = hbox(
            margins=(0, 0, 0, 0), spacing=FIELD_GROUP_GAP - 2 * FOCUS_RING_WIDTH
        )
        time_picker_row.setLayout(time_picker_layout)
        seconds_picker = Shad.ShadTimePicker(time_picker_row)
        seconds_picker.setFixedWidth(TIME_WIDTH)
        seconds_picker.setClockIconVisible(True)
        minutes_picker = Shad.ShadTimePicker(time_picker_row)
        minutes_picker.setFixedWidth(TIME_WIDTH)
        minutes_picker.setClockIconVisible(True)
        minutes_picker.setSecondsVisible(False)
        time_picker_info = _create_muted_text(time_picker_row)
        # 最近一次选择的时间文字，为空表示尚未选择
        picked_time = {"text": ""}

        def update_time_picker_info():
            if picked_time["text"]:
                time_picker_info.setText("已选择时间：" + picked_time["text"])
            else:
                time_picker_info.setText("尚未选择")

        def on_seconds_changed(time):
            picked_time["text"] = time.toString("HH:mm:ss")
            update_time_picker_info()

        def on_minutes_changed(time):
            picked_time["text"] = time.toString("HH:mm")
            update_time_picker_info()

        seconds_picker.timeChanged.connect(on_seconds_changed)
        minutes_picker.timeChanged.connect(on_minutes_changed)
        update_time_picker_info()
        time_picker_layout.addWidget(
            _create_field("时分秒", seconds_picker, time_picker_row), 0, Qt.AlignmentFlag.AlignTop
        )
        time_picker_layout.addWidget(
            _create_field("时分", minutes_picker, time_picker_row), 0, Qt.AlignmentFlag.AlignTop
        )
        time_picker_layout.addWidget(time_picker_info, 0, Qt.AlignmentFlag.AlignBottom)
        time_picker_layout.addStretch(1)
        self.add_item(time_picker_card, time_picker_row)
