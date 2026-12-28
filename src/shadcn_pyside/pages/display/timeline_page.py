"""时间轴页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TimelinePage.cpp。"""

from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, hbox, keep

Shad = load()

Icon = Shad.ShadIconType.IconName
Color = Shad.ShadThemeType.ThemeColor
TimelineMode = Shad.ShadTimelineType.Mode
ButtonVariant = Shad.ShadButtonType.Variant
ButtonSize = Shad.ShadButtonType.Size

kTimelineWidth = 420
kAlternateWidth = 560


def add_timeline_item(timeline, title, time, description):
    """添加节点；time / description 为空时不设置。"""
    item = timeline.addItem("")
    item.setTitle(title)
    item.setTime(time or "")
    item.setDescription(description or "")
    return item


def add_order_items(timeline):
    add_timeline_item(timeline, "订单已提交", "2026-11-10 09:12", "等待商家确认")
    add_timeline_item(timeline, "商家已发货", "2026-11-10 15:40", "包裹已交给快递公司")
    add_timeline_item(timeline, "运输中", "2026-11-11 08:05", "已到达转运中心")
    add_timeline_item(timeline, "派送中", "2026-11-12 10:30", None)


def create_timeline(width, parent):
    timeline = Shad.ShadTimeline(parent)
    timeline.setMaximumWidth(width)
    keep(timeline)
    return timeline


class TimelinePage(ExamplePage):
    """ShadTimeline / ShadTimelineItem 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "时间轴",
            "ShadTimeline：按时间顺序纵向排列的节点，用于操作记录、版本历史与物流进度。",
            parent,
        )

        self._build_basic()
        self._build_color()
        self._build_alternate()
        self._build_pending()
        self._build_content()

    # ---- 基础用法 ----
    def _build_basic(self):
        card = self.add_section(
            "基础用法",
            "addItem 添加节点，每个节点包含时间、标题与描述",
        )
        timeline = create_timeline(kTimelineWidth, self)
        add_order_items(timeline)
        self.add_stretch_item(card, timeline)

    # ---- 颜色与图标 ----
    def _build_color(self):
        card = self.add_section(
            "颜色与图标",
            "setColor 设置圆点颜色，setIcon 用图标代替圆点",
        )
        timeline = create_timeline(kTimelineWidth, self)
        created_item = add_timeline_item(timeline, "创建仓库", "v0.1.0", "初始化项目结构")
        created_item.setIcon(Icon.GitCommitHorizontal)
        released_item = add_timeline_item(timeline, "发布正式版", "v1.0.0", "全部测试通过")
        released_item.setIcon(Icon.CircleCheck)
        released_item.setColor(Color.Chart2)
        failed_item = add_timeline_item(timeline, "构建失败", "v1.0.1", "依赖下载超时")
        failed_item.setColor(Color.Destructive)
        draft_item = add_timeline_item(timeline, "草稿", "v1.1.0", None)
        draft_item.setColor(Color.MutedForeground)
        self.add_stretch_item(card, timeline)

    # ---- 交替排列 ----
    def _build_alternate(self):
        card = self.add_section(
            "交替排列",
            "setMode(Alternate)：轴居中，节点左右交替，时间显示在另一侧；End 模式轴在结束侧",
        )
        alternate_timeline = create_timeline(kAlternateWidth, self)
        alternate_timeline.setMode(TimelineMode.Alternate)
        add_order_items(alternate_timeline)
        self.add_stretch_item(card, alternate_timeline)

        end_timeline = create_timeline(kTimelineWidth, self)
        end_timeline.setMode(TimelineMode.End)
        add_order_items(end_timeline)
        self.add_stretch_item(card, end_timeline)

    # ---- 进行中与倒序 ----
    def _build_pending(self):
        card = self.add_section(
            "进行中与倒序",
            "setPending 在末尾追加旋转图标的进行中节点，相连的一段为虚线；setReverse 倒序显示",
        )
        reverse_switch = Shad.ShadSwitch(self)
        reverse_switch.setText("倒序")
        keep(reverse_switch)
        self.add_item(card, reverse_switch)

        timeline = create_timeline(kTimelineWidth, self)
        add_order_items(timeline)
        timeline.setPending("等待签收...")
        reverse_switch.toggled.connect(timeline.setReverse)
        self.add_stretch_item(card, timeline)

    # ---- 自定义内容 ----
    def _build_content(self):
        card = self.add_section("自定义内容", "contentLayout 可在节点中放入任意组件")
        timeline = create_timeline(kTimelineWidth, self)
        review_item = add_timeline_item(
            timeline, "等待审核", "2026-11-15 14:00", "合并请求需要一位成员批准"
        )

        button_row = QWidget(self)
        approve_button = Shad.ShadButton(button_row)
        approve_button.setVariant(ButtonVariant.Default)
        approve_button.setButtonSize(ButtonSize.Small)
        approve_button.setText("批准")
        reject_button = Shad.ShadButton(button_row)
        reject_button.setVariant(ButtonVariant.Outline)
        reject_button.setButtonSize(ButtonSize.Small)
        reject_button.setText("拒绝")
        row_layout = hbox([approve_button, reject_button], spacing=2, margins=(0, 0, 0, 0))
        row_layout.addStretch(1)
        button_row.setLayout(row_layout)
        keep(button_row, approve_button, reject_button)
        review_item.contentLayout().addWidget(button_row)

        add_timeline_item(timeline, "已合并", "2026-11-15 16:20", None)
        self.add_stretch_item(card, timeline)

