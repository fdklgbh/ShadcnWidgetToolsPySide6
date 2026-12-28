"""抽屉页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/DrawerPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, hbox, vbox

Shad = load()

GOAL_DEFAULT = 350
GOAL_STEP = 10
GOAL_MINIMUM = 200
GOAL_MAXIMUM = 400
GOAL_FONT_SIZE = 72
GOAL_VALUE_WIDTH = 200
GOAL_GAP = 8
PARAGRAPH_COUNT = 12
PARAGRAPH_GAP = 16
NESTED_DEPTH = 3
# 吸附点示例的初始位置（百分比）
INITIAL_SNAP_PERCENT = 40
# 方向示例与其他示例共用的抽屉说明
SWIPE_DESCRIPTION = "拖动或点击外部关闭。"


def _add_footer_button(drawer, text, variant):
    button = Shad.ShadButton("", variant, drawer)
    button.setText(text)
    drawer.footerLayout().addWidget(button)
    button.clicked.connect(lambda _checked=False: drawer.close())
    return button


def _create_icon_button(icon, parent):
    button = Shad.ShadButton(parent)
    button.setVariant(Shad.ShadButtonType.Outline)
    button.setButtonSize(Shad.ShadButtonType.Size.Icon)
    button.setShadIcon(icon)
    button.setRoundedFull(True)
    return button


def _create_muted_text(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


def _create_paragraphs(count, parent):
    content = QWidget(parent)
    labels = []
    for index in range(count):
        paragraph = Shad.ShadLabel(content)
        paragraph.setText("第 %d 段示例文字。" % (index + 1))
        paragraph.setWordWrap(True)
        labels.append(paragraph)
    content.setLayout(vbox(labels, spacing=PARAGRAPH_GAP, margins=(0, 0, 0, 0)))
    return content


def _create_goal_drawer(parent):
    drawer = Shad.ShadDrawer(parent)
    drawer.setTitle("每日目标")
    drawer.setDescription("设置每天的活动目标。")

    goal = QWidget(drawer)
    minus_button = _create_icon_button(Shad.ShadIconType.Minus, goal)
    plus_button = _create_icon_button(Shad.ShadIconType.Plus, goal)

    value_label = Shad.ShadLabel(str(GOAL_DEFAULT), goal)
    value_font = value_label.font()
    value_font.setPixelSize(GOAL_FONT_SIZE)
    value_font.setWeight(QFont.Weight.Bold)
    value_label.setFont(value_font)
    value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    value_label.setFixedWidth(GOAL_VALUE_WIDTH)
    unit_label = _create_muted_text(goal)
    unit_label.setText("卡路里 / 天")
    unit_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    value_layout = vbox(
        [value_label, unit_label], spacing=0, margins=(0, 0, 0, 0)
    )

    layout = hbox([], spacing=GOAL_GAP, margins=(0, 0, 0, 0))
    layout.addStretch(1)
    layout.addWidget(minus_button, 0, Qt.AlignmentFlag.AlignVCenter)
    layout.addLayout(value_layout)
    layout.addWidget(plus_button, 0, Qt.AlignmentFlag.AlignVCenter)
    layout.addStretch(1)
    goal.setLayout(layout)
    drawer.contentLayout().addWidget(goal)

    # 当前目标值：数值钳制在 GOAL_MINIMUM..GOAL_MAXIMUM 之间
    goal_state = {"value": GOAL_DEFAULT}

    def adjust(delta):
        value = max(GOAL_MINIMUM, min(GOAL_MAXIMUM, goal_state["value"] + delta))
        goal_state["value"] = value
        value_label.setText(str(value))
        minus_button.setEnabled(value > GOAL_MINIMUM)
        plus_button.setEnabled(value < GOAL_MAXIMUM)

    minus_button.clicked.connect(lambda _checked=False: adjust(-GOAL_STEP))
    plus_button.clicked.connect(lambda _checked=False: adjust(GOAL_STEP))

    _add_footer_button(drawer, "提交", Shad.ShadButtonType.Default)
    _add_footer_button(drawer, "取消", Shad.ShadButtonType.Outline)
    return drawer


def _create_direction_drawer(title, description, direction, parent):
    drawer = Shad.ShadDrawer(parent)
    drawer.setTitle(title)
    drawer.setDescription(description)
    drawer.setSwipeDirection(direction)
    drawer.contentLayout().addStretch(1)
    _add_footer_button(drawer, "关闭", Shad.ShadButtonType.Outline)
    return drawer


def _create_scroll_drawer(parent):
    drawer = Shad.ShadDrawer(parent)
    drawer.setTitle("可滚动内容")
    drawer.setDescription("内容超出时滚动。")
    area = Shad.ShadScrollArea(drawer)
    area.setWidget(_create_paragraphs(PARAGRAPH_COUNT, area))
    drawer.contentLayout().addWidget(area, 1)
    _add_footer_button(drawer, "关闭", Shad.ShadButtonType.Outline)
    return drawer


def _create_nested_drawers(parent):
    drawers = []
    for level in range(1, NESTED_DEPTH + 1):
        drawer = Shad.ShadDrawer(parent)
        drawer.setTitle("第 %d 层" % level)
        drawer.setDescription("下层会缩小后退。")
        drawer.setSwipeHandleVisible(True)
        drawers.append(drawer)
    for index, drawer in enumerate(drawers):
        if index + 1 < len(drawers):
            next_drawer = drawers[index + 1]
            next_button = Shad.ShadButton(drawer)
            next_button.setText("打开第 %d 层" % (index + 2))
            drawer.footerLayout().addWidget(next_button)
            next_button.clicked.connect(
                lambda _checked=False, target=next_drawer: target.open()
            )
        _add_footer_button(drawer, "关闭", Shad.ShadButtonType.Outline)
    return drawers


def _create_snap_drawer(title, is_sequential, parent):
    drawer = Shad.ShadDrawer(parent)
    drawer.setTitle(title)
    drawer.setDescription("上下拖动切换位置。")
    drawer.setSwipeHandleVisible(True)
    drawer.setSnapPoints([0.4, 0.7, 1.0])
    drawer.setSequentialSnapEnabled(is_sequential)
    drawer.contentLayout().addWidget(_create_paragraphs(PARAGRAPH_COUNT, drawer))
    return drawer


class DrawerPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("抽屉", "ShadDrawer：从窗口边缘滑出的面板。", parent)
        variant = Shad.ShadButtonType.Variant
        direction_type = Shad.ShadDrawerType.SwipeDirection

        # 基础用法
        basic_card = self.add_section("基础用法", "默认从底部滑出")
        goal_drawer = _create_goal_drawer(self)
        goal_button = Shad.ShadButton("", variant.Outline, self)
        goal_button.setText("打开抽屉")
        goal_button.clicked.connect(lambda _checked=False: goal_drawer.open())
        self.add_item(basic_card, goal_button)

        # 方向
        direction_card = self.add_section("方向", "从四个边缘滑出")
        directions = [
            ("顶部", "从顶部滑出", direction_type.Up),
            ("右侧", "从右侧滑出", direction_type.Right),
            ("底部", "从底部滑出", direction_type.Down),
            ("左侧", "从左侧滑出", direction_type.Left),
        ]
        direction_buttons = []
        for button_text, title, direction in directions:
            drawer = _create_direction_drawer(title, SWIPE_DESCRIPTION, direction, self)
            button = Shad.ShadButton("", variant.Outline, self)
            button.setText(button_text)
            button.clicked.connect(lambda _checked=False, d=drawer: d.open())
            direction_buttons.append(button)
        self.add_row(direction_card, direction_buttons)

        # 拖动把手
        handle_card = self.add_section("拖动把手", "setSwipeHandleVisible")
        handle_drawer = _create_direction_drawer(
            "拖动把手", SWIPE_DESCRIPTION, direction_type.Down, self
        )
        handle_drawer.setSwipeHandleVisible(True)
        handle_button = Shad.ShadButton("", variant.Outline, self)
        handle_button.setText("显示把手")
        handle_button.clicked.connect(lambda _checked=False: handle_drawer.open())
        self.add_item(handle_card, handle_button)

        # 可滚动内容
        scroll_card = self.add_section("可滚动内容", "正文放入 ShadScrollArea")
        scroll_drawer = _create_scroll_drawer(self)
        scroll_button = Shad.ShadButton("", variant.Outline, self)
        scroll_button.setText("可滚动内容")
        scroll_button.clicked.connect(lambda _checked=False: scroll_drawer.open())
        self.add_item(scroll_card, scroll_button)

        # 嵌套
        nested_card = self.add_section("嵌套", "抽屉中再打开抽屉")
        nested_drawers = _create_nested_drawers(self)
        nested_button = Shad.ShadButton("", variant.Outline, self)
        nested_button.setText("打开第 1 层")
        nested_button.clicked.connect(
            lambda _checked=False: nested_drawers[0].open()
        )
        self.add_item(nested_card, nested_button)

        # 非模态
        modeless_card = self.add_section(
            "非模态", "setModal(false)：无遮罩，背景可操作"
        )
        modeless_drawer = _create_direction_drawer(
            "非模态", SWIPE_DESCRIPTION, direction_type.Right, self
        )
        modeless_drawer.setModal(False)
        modeless_button = Shad.ShadButton("", variant.Outline, self)
        modeless_button.setText("打开抽屉")
        modeless_button.clicked.connect(lambda _checked=False: modeless_drawer.open())
        counter_button = Shad.ShadButton("", variant.Secondary, self)
        click_count = {"value": 0}

        def update_counter_text():
            counter_button.setText("点击 %d 次" % click_count["value"])

        def on_counter_clicked():
            click_count["value"] += 1
            update_counter_text()

        update_counter_text()
        counter_button.clicked.connect(lambda _checked=False: on_counter_clicked())
        self.add_row(modeless_card, [modeless_button, counter_button])

        # 吸附点
        snap_card = self.add_section(
            "吸附点", "setSnapPoints：松手后停在最近的位置"
        )
        snap_status = _create_muted_text(self)
        snap_drawer = _create_snap_drawer("吸附点", False, self)
        sequential_drawer = _create_snap_drawer("逐级吸附", True, self)
        snap_percent = {"value": INITIAL_SNAP_PERCENT}

        def update_snap_status():
            snap_status.setText("吸附点：%d%%" % snap_percent["value"])

        def on_snap_point_changed(snap_point):
            snap_percent["value"] = round(snap_point * 100)
            update_snap_status()

        update_snap_status()
        for drawer in (snap_drawer, sequential_drawer):
            drawer.snapPointChanged.connect(on_snap_point_changed)
        snap_button = Shad.ShadButton("", variant.Outline, self)
        snap_button.setText("吸附点")
        snap_button.clicked.connect(lambda _checked=False: snap_drawer.open())
        sequential_button = Shad.ShadButton("", variant.Outline, self)
        sequential_button.setText("逐级吸附")
        sequential_button.clicked.connect(
            lambda _checked=False: sequential_drawer.open()
        )
        self.add_row(snap_card, [snap_button, sequential_button, snap_status])

        # 禁止点击外部关闭
        dismiss_card = self.add_section(
            "禁止点击外部关闭", "setPointerDismissalEnabled(false)"
        )
        dismiss_drawer = _create_direction_drawer(
            "点击外部不关闭", "拖动、Esc 或按钮关闭。", direction_type.Down, self
        )
        dismiss_drawer.setPointerDismissalEnabled(False)
        dismiss_button = Shad.ShadButton("", variant.Outline, self)
        dismiss_button.setText("打开抽屉")
        dismiss_button.clicked.connect(lambda _checked=False: dismiss_drawer.open())
        self.add_item(dismiss_card, dismiss_button)
