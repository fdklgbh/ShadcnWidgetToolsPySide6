"""日志视图页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/LogViewPage.cpp。"""

from PySide6.QtCore import QTimer

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FIELD_WIDTH, ExamplePage, keep

Shad = load()

kLogHeight = 240
kStreamIntervalMs = 200
kStreamMaxEntryCount = 500
kFilterEntryCount = 40
kStreamMessageCount = 6


def create_log_view(parent):
    log_view = Shad.ShadLogView(parent)
    log_view.setFixedHeight(kLogHeight)
    log_view.setPlaceholderText("暂无日志")
    return log_view


def append_stream_entry(log_view, index):
    kind = index % kStreamMessageCount
    if kind == 0:
        log_view.info("收到请求 GET /api/items/{}".format(index))
    elif kind == 1:
        log_view.debug("查询耗时 {} ms".format(12 + index % 30))
    elif kind == 2:
        log_view.debug("缓存命中率 {}%".format(60 + index % 35))
    elif kind == 3:
        log_view.success("任务 {} 已完成".format(index))
    elif kind == 4:
        log_view.warning("响应较慢：{} ms，超过阈值".format(800 + index % 400))
    else:
        log_view.error("请求 {} 失败：连接超时".format(index))


def create_outline_button(parent):
    button = Shad.ShadButton(parent)
    button.setVariant(Shad.ShadButtonType.Outline)
    return button


class LogViewPage(ExamplePage):
    """ShadLogView 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "日志视图",
            "ShadLogView：按级别着色的日志输出，可按级别与关键字过滤，停在末尾时自动跟随新日志。",
            parent,
        )

        basic_card = self.add_section(
            "基础用法",
            "debug、info、success、warning、error 追加一条日志；右键可复制、全选与清空",
        )
        basic_view = create_log_view(self)
        basic_view.info("应用已启动")
        basic_view.debug("读取配置文件 config.json")
        basic_view.success("已连接到服务器")
        basic_view.warning("磁盘剩余空间不足 10%")
        basic_view.error("无法打开文件：权限不足")

        level_buttons = []
        for kind in ("Debug", "Info", "Success", "Warning", "Error"):
            button = create_outline_button(self)
            button.setText(kind)
            level_buttons.append((kind, button))

        def make_handler(view, kind):
            def handler():
                text = "这是一条 {} 日志".format(kind)
                if kind == "Debug":
                    view.debug(text)
                elif kind == "Info":
                    view.info(text)
                elif kind == "Success":
                    view.success(text)
                elif kind == "Warning":
                    view.warning(text)
                else:
                    view.error(text)

            return handler

        for kind, button in level_buttons:
            button.clicked.connect(make_handler(basic_view, kind))

        self.add_row(basic_card, [button for _kind, button in level_buttons])
        self.add_stretch_item(basic_card, basic_view)

        filter_card = self.add_section(
            "过滤",
            "setMinimumLevel 按级别过滤，setFilterText 按关键字过滤，忽略大小写",
        )
        filter_view = create_log_view(self)
        for index in range(1, kFilterEntryCount + 1):
            append_stream_entry(filter_view, index)

        level_segmented = Shad.ShadSegmented(self)
        level_segmented.addItem("")
        level_segmented.addItem("Info")
        level_segmented.addItem("Warning")
        level_segmented.addItem("Error")
        level_segmented.setItemText(0, "全部")

        filter_input = Shad.ShadInput(self)
        filter_input.setFixedWidth(FIELD_WIDTH)
        filter_input.setLeadingIcon(Shad.ShadIconType.IconName.Search)
        filter_input.setTrailingAction(Shad.ShadInputType.TrailingAction.ClearAction)
        filter_input.setPlaceholderText("按关键字过滤")

        filter_label = Shad.ShadLabel(self)
        filter_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_filter_label():
            filter_label.setText(
                "显示 {} / {} 条".format(filter_view.visibleCount(), filter_view.count())
            )

        update_filter_label()
        levels = [
            Shad.ShadLogViewType.Level.Debug,
            Shad.ShadLogViewType.Level.Info,
            Shad.ShadLogViewType.Level.Warning,
            Shad.ShadLogViewType.Level.Error,
        ]

        def on_level_changed(index):
            filter_view.setMinimumLevel(levels[index])
            update_filter_label()

        def on_filter_text_changed(text):
            filter_view.setFilterText(text)
            update_filter_label()

        level_segmented.currentIndexChanged.connect(on_level_changed)
        filter_input.textChanged.connect(on_filter_text_changed)

        self.add_row(filter_card, [level_segmented, filter_input])
        self.add_stretch_item(filter_card, filter_view)
        self.add_item(filter_card, filter_label)

        stream_card = self.add_section(
            "实时输出",
            "每 200ms 追加一条日志；setMaxEntryCount(500) 超出后丢弃最早的日志，向上滚动后暂停跟随",
        )
        stream_view = create_log_view(self)
        stream_view.setMaxEntryCount(kStreamMaxEntryCount)

        stream_timer = QTimer(stream_view)
        stream_timer.setInterval(kStreamIntervalMs)
        counter = {"index": 0}

        def on_tick():
            counter["index"] += 1
            append_stream_entry(stream_view, counter["index"])

        stream_timer.timeout.connect(on_tick)

        toggle_button = Shad.ShadButton(self)

        def update_toggle_button():
            toggle_button.setText("停止" if stream_timer.isActive() else "开始")

        update_toggle_button()

        def on_toggle():
            if stream_timer.isActive():
                stream_timer.stop()
            else:
                stream_timer.start()
            update_toggle_button()

        toggle_button.clicked.connect(on_toggle)

        clear_button = create_outline_button(self)
        clear_button.setText("清空")
        clear_button.clicked.connect(stream_view.clear)

        auto_scroll_switch = Shad.ShadSwitch(self)
        auto_scroll_switch.setChecked(True)
        auto_scroll_switch.setText("自动滚动")
        auto_scroll_switch.toggled.connect(stream_view.setAutoScroll)

        word_wrap_switch = Shad.ShadSwitch(self)
        word_wrap_switch.setText("自动换行")
        word_wrap_switch.toggled.connect(stream_view.setWordWrap)

        count_label = Shad.ShadLabel(self)
        count_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        count_label.setText("共 {} 条".format(stream_view.count()))
        stream_view.countChanged.connect(
            lambda _count: count_label.setText("共 {} 条".format(stream_view.count()))
        )

        self.add_row(
            stream_card, [toggle_button, clear_button, auto_scroll_switch, word_wrap_switch]
        )
        self.add_stretch_item(stream_card, stream_view)
        self.add_item(stream_card, count_label)

        keep(
            basic_view,
            *[button for _kind, button in level_buttons],
            filter_view,
            level_segmented,
            filter_input,
            filter_label,
            stream_view,
            stream_timer,
            toggle_button,
            clear_button,
            auto_scroll_switch,
            word_wrap_switch,
            count_label,
        )
