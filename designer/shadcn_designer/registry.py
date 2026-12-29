"""Qt Widgets Designer 自定义控件注册清单（116 个可直接放置的控件）。

所有类型都是 shadcn_designer.wrappers 里的动态同名子类，属性直接继承原生
Q_PROPERTY。对 dialog / popup / overlay / 需要运行时宿主的类是显式排除的，
原因见 EXCLUDED_WIDGETS，绝不把无法安全实例化的对象冒充为普通控件。
"""
from __future__ import annotations

from dataclasses import dataclass
from xml.etree import ElementTree

from PySide6.QtDesigner import QPyDesignerCustomWidgetCollection
from PySide6.QtWidgets import QWidget

from . import wrappers

GROUP_PREFIX = "Shadcn"

CATEGORY_LABELS: dict[str, str] = {
    "input": "输入与选择",
    "actions": "按钮与操作",
    "data": "数据展示",
    "feedback": "反馈与状态",
    "nav": "导航与菜单",
    "layout": "布局与容器",
    "editor": "编辑器与高级视图",
}

EXPECTED_GROUPS: tuple[str, ...] = tuple(
    f"{GROUP_PREFIX} - {label}" for label in CATEGORY_LABELS.values()
)

# 每行: (控件类名, Designer 默认宽度, Designer 默认高度)。
_CATALOG_BY_GROUP: dict[str, tuple[tuple[str, int, int], ...]] = {
    "input": (
        ("ShadAutoComplete", 274, 42),
        ("ShadCalendar", 280, 300),
        ("ShadCheckbox", 120, 24),
        ("ShadColorPicker", 320, 300),
        ("ShadComboBox", 220, 42),
        ("ShadDatePicker", 220, 42),
        ("ShadDateTimePicker", 304, 42),
        ("ShadDoubleSpinBox", 220, 42),
        ("ShadFileDropZone", 246, 146),
        ("ShadInput", 274, 42),
        ("ShadInputGroup", 280, 42),
        ("ShadInputOtp", 280, 42),
        ("ShadKeySequenceEdit", 220, 42),
        ("ShadQuestionnaire", 360, 200),
        ("ShadRadioButton", 120, 24),
        ("ShadRadioGroup", 220, 42),
        ("ShadRating", 140, 28),
        ("ShadSegmented", 260, 36),
        ("ShadSignaturePad", 360, 180),
        ("ShadSlider", 220, 24),
        ("ShadSpinBox", 220, 42),
        ("ShadSwitch", 110, 28),
        ("ShadTagInput", 280, 42),
        ("ShadTextarea", 280, 88),
        ("ShadTimePicker", 220, 42),
        ("ShadTransfer", 528, 320),
        ("ShadTreeSelect", 240, 42),
    ),
    "actions": (
        ("ShadButton", 88, 42),
        ("ShadButtonGroup", 200, 42),
        ("ShadButtonGroupText", 88, 42),
        ("ShadToggle", 88, 42),
        ("ShadToggleGroup", 220, 36),
        ("ShadPasskeyButton", 166, 42),
    ),
    "data": (
        ("ShadAreaChart", 400, 250),
        ("ShadAttachment", 240, 48),
        ("ShadAttachmentGroup", 280, 48),
        ("ShadAvatar", 44, 44),
        ("ShadAvatarGroup", 200, 44),
        ("ShadBadge", 72, 28),
        ("ShadBarChart", 400, 250),
        ("ShadCandlestickChart", 400, 250),
        ("ShadCarousel", 360, 120),
        ("ShadCarouselDots", 80, 28),
        ("ShadCarouselThumbnails", 200, 80),
        ("ShadChatBubble", 320, 48),
        ("ShadChatView", 360, 260),
        ("ShadCodeBlock", 400, 150),
        ("ShadDataTable", 480, 240),
        ("ShadDescriptions", 480, 140),
        ("ShadGraphView", 480, 320),
        ("ShadHeatmap", 400, 250),
        ("ShadItem", 280, 60),
        ("ShadItemGroup", 280, 140),
        ("ShadKbd", 48, 28),
        ("ShadKbdGroup", 120, 28),
        ("ShadLabel", 120, 28),
        ("ShadLineChart", 400, 250),
        ("ShadListView", 280, 200),
        ("ShadMarkdownView", 360, 160),
        ("ShadMarker", 80, 28),
        ("ShadMarquee", 280, 28),
        ("ShadPropertyGrid", 320, 220),
        ("ShadQrCode", 160, 160),
        ("ShadScatterChart", 400, 250),
        ("ShadStatistic", 180, 72),
        ("ShadTable", 480, 240),
        ("ShadTimeline", 320, 160),
        ("ShadTimelineItem", 240, 52),
        ("ShadTreeView", 280, 200),
    ),
    "feedback": (
        ("ShadAlert", 440, 64),
        ("ShadEmpty", 360, 160),
        ("ShadProgress", 240, 16),
        ("ShadRadialProgress", 140, 140),
        ("ShadResult", 280, 160),
        ("ShadSkeleton", 200, 16),
        ("ShadSpinner", 24, 24),
        ("ShadStatusBar", 320, 28),
    ),
    "nav": (
        ("ShadAnchor", 180, 140),
        ("ShadBreadcrumb", 320, 32),
        ("ShadCommand", 360, 220),
        ("ShadMenubar", 400, 42),
        ("ShadNavigationMenu", 400, 48),
        ("ShadNavigationMenuLink", 160, 40),
        ("ShadPagination", 260, 42),
        ("ShadSidebar", 256, 480),
        ("ShadSidebarGroup", 240, 120),
        ("ShadSidebarMenuButton", 220, 40),
        ("ShadSidebarTrigger", 44, 44),
        ("ShadSteps", 360, 44),
    ),
    "layout": (
        ("ShadAccordion", 400, 180),
        ("ShadCard", 320, 140),
        ("ShadCollapsible", 320, 72),
        ("ShadExpander", 320, 72),
        ("ShadField", 300, 80),
        ("ShadFieldGroup", 300, 120),
        ("ShadFieldSeparator", 300, 24),
        ("ShadFieldSet", 320, 160),
        ("ShadResizable", 400, 240),
        ("ShadScrollArea", 320, 200),
        ("ShadScrollBar", 14, 160),
        ("ShadSeparator", 200, 12),
        ("ShadStackedWidget", 360, 240),
        ("ShadTabs", 360, 160),
        ("ShadTabView", 400, 240),
        ("ShadToolbar", 320, 44),
    ),
    "editor": (
        ("ShadCodeEditor", 420, 260),
        ("ShadDiffView", 480, 220),
        ("ShadHexView", 480, 240),
        ("ShadImageCropper", 360, 260),
        ("ShadJsonView", 420, 240),
        ("ShadLogView", 420, 220),
        ("ShadRichTextEditor", 480, 260),
        ("ShadTerminal", 480, 260),
        ("ShadTrace", 360, 200),
        ("ShadTraceCollapsible", 320, 100),
        ("ShadTraceLine", 320, 48),
    ),
}

# 这些控件在构造后已有一个布局，允许 Designer 将普通子控件拖入其中。
# 对业务组件（例如手风琴、标签页）不凭猜测开启容器能力，先按普通控件提供。
CONTAINER_WIDGETS: frozenset[str] = frozenset({
    "ShadCard",
    "ShadScrollArea",
    "ShadResizable",
    "ShadStackedWidget",
})

# 注册 XML 中预先带入的子控件。QScrollArea 需要 contents widget 才能预览和
# 保存；QStackedWidget 默认没有页面，先提供一个空白页，Designer 才会把拖入
# 的控件收为该页的子级。uic 则分别生成 setWidget/addWidget 调用。
_CHILD_WIDGET_NAMES: dict[str, str] = {
    "ShadScrollArea": "scrollAreaWidgetContents",
    "ShadStackedWidget": "page",
}
_SCROLL_AREA_WIDGETS: frozenset[str] = frozenset({"ShadScrollArea"})


@dataclass(frozen=True, slots=True)
class WidgetSpec:
    widget_type: type
    group: str
    width: int
    height: int
    tool_tip: str
    module: str
    container: bool = False
    widget_resizable: bool = False
    child_widget_name: str | None = None

    @property
    def object_name(self) -> str:
        name = self.widget_type.__name__
        return name[0].lower() + name[1:]

    def dom_xml(self) -> str:
        ui = ElementTree.Element("ui", {"language": "c++"})
        widget = ElementTree.SubElement(
            ui, "widget", {"class": self.widget_type.__name__, "name": self.object_name}
        )
        geometry = ElementTree.SubElement(widget, "property", {"name": "geometry"})
        rect = ElementTree.SubElement(geometry, "rect")
        for name, value in (("x", 0), ("y", 0), ("width", self.width), ("height", self.height)):
            ElementTree.SubElement(rect, name).text = str(value)
        if self.widget_resizable:
            prop = ElementTree.SubElement(widget, "property", {"name": "widgetResizable"})
            ElementTree.SubElement(prop, "bool").text = "true"
        if self.child_widget_name:
            ElementTree.SubElement(
                widget, "widget", {"class": "QWidget", "name": self.child_widget_name}
            )
        custom_widgets = ElementTree.SubElement(ui, "customwidgets")
        custom = ElementTree.SubElement(custom_widgets, "customwidget")
        ElementTree.SubElement(custom, "class").text = self.widget_type.__name__
        ElementTree.SubElement(custom, "extends").text = _designer_base_class(self.widget_type)
        ElementTree.SubElement(custom, "header").text = self.module
        return ElementTree.tostring(ui, encoding="unicode")


def _designer_base_class(widget_type: type[QWidget]) -> str:
    registered_names = {spec.widget_type.__name__ for spec in WIDGET_SPECS}
    for base in widget_type.__mro__[1:]:
        # 跳过同名原生类；Designer 需要的是它继承的 Qt 控件类。
        if base.__name__ == widget_type.__name__:
            continue
        if base.__name__ in registered_names or base.__module__ == "PySide6.QtWidgets":
            return base.__name__
    raise ValueError(f"找不到 {widget_type.__name__} 对应的 Qt 基类")


def _build_specs() -> tuple[WidgetSpec, ...]:
    result: list[WidgetSpec] = []
    for group_key, entries in _CATALOG_BY_GROUP.items():
        group_label = f"{GROUP_PREFIX} - {CATEGORY_LABELS[group_key]}"
        for name, width, height in entries:
            widget_type = getattr(wrappers, name)
            is_scroll_area = name in _SCROLL_AREA_WIDGETS
            result.append(
                WidgetSpec(
                    widget_type=widget_type,
                    group=group_label,
                    width=width,
                    height=height,
                    tool_tip=f"ShadcnWidgetTools · {name}",
                    module=wrappers.__name__,
                    container=name in CONTAINER_WIDGETS,
                    widget_resizable=is_scroll_area,
                    child_widget_name=_CHILD_WIDGET_NAMES.get(name),
                )
            )
    return tuple(result)


WIDGET_SPECS: tuple[WidgetSpec, ...] = _build_specs()

# 明确不注册的 34 个原生类；其余 116 个在 WIDGET_SPECS 中。
EXCLUDED_WIDGETS: dict[str, str] = {
    "ShadBiometric": "功能对象，不是 QWidget",
    "ShadGraphEdge": "数据对象，不是 QWidget",
    "ShadGraphNode": "数据对象，不是 QWidget",
    "ShadI18n": "国际化服务，不是 QWidget",
    "ShadIcon": "图标工具对象，不是 QWidget",
    "ShadPasskey": "认证流程对象，不是 QWidget",
    "ShadScreenshot": "截图工具对象，不是 QWidget",
    "ShadTheme": "主题服务单例，不是 QWidget",
    "ShadTooltip": "全局提示服务，不是 QWidget",
    "ShadTour": "引导流程控制器，不是 QWidget",
    "ShadCategoryChart": "图表抽象类，不能独立实例化",
    "ShadChart": "图表抽象基类，不能独立实例化",
    "ShadNotification": "通知抽象基类，需要具体通知实现",
    "ShadDockPanel": "需要文档 id、图标和标题等运行时参数",
    "ShadToaster": "需要宿主窗口管理的消息管理器",
    "ShadWatermark": "需要指定目标控件后水印才有意义",
    "ShadAlertDialog": "模态对话框，应在代码里按需打开",
    "ShadColorDialog": "模态对话框，应在代码里按需打开",
    "ShadCommandDialog": "模态命令对话框，应在代码里按需打开",
    "ShadDialog": "模态对话框，应在代码里按需打开",
    "ShadInputDialog": "模态输入对话框，应在代码里按需打开",
    "ShadContextMenu": "上下文菜单，由交互事件打开",
    "ShadDropdownMenu": "下拉菜单，由触发按钮打开",
    "ShadPopconfirm": "确认气泡，由交互事件打开",
    "ShadPopover": "浮层气泡，由交互事件打开",
    "ShadHoverCard": "悬停卡片，由悬停事件打开",
    "ShadDrawer": "滑出式覆盖层，需要依附宿主窗口",
    "ShadImageViewer": "图片浏览弹层，需要运行时会话与数据",
    "ShadLoadingOverlay": "加载遮罩，由宿主控件的运行状态驱动",
    "ShadBackTop": "返回顶部浮层，依附滚动容器在运行时出现",
    "ShadWidget": "自绘标题栏的独立圆角窗口，不适合嵌入 Designer 页面",
    "ShadWindow": "自绘标题栏的应用窗口，不是可用于设计的嵌入控件",
    "ShadSidebarLayout": "应用外壳布局，需要 Sidebar 与内容页等运行态组合",
    "ShadDockManager": "停靠系统管理器，需要文档、面板和持久化状态",
}


def _validate_specs() -> None:
    names = [spec.widget_type.__name__ for spec in WIDGET_SPECS]
    if len(names) != 116 or len(names) != len(set(names)):
        raise ValueError(f"Designer 控件清单应包含 116 个唯一类名，实际 {len(names)}")
    expected_names = {name for entries in _CATALOG_BY_GROUP.values() for name, _, _ in entries}
    if set(names) != expected_names or set(names) != set(wrappers.DESIGNER_WIDGET_NAMES):
        raise ValueError("Designer 控件清单与包装类清单不一致")
    if {spec.group for spec in WIDGET_SPECS} != set(EXPECTED_GROUPS):
        raise ValueError("Designer 控件分组不匹配")
    if len(EXCLUDED_WIDGETS) != 34 or set(names) & set(EXCLUDED_WIDGETS):
        raise ValueError("排除清单必须与已注册清单互斥且恰好包含 34 个类")
    for spec in WIDGET_SPECS:
        name = spec.widget_type.__name__
        if not issubclass(spec.widget_type, QWidget):
            raise TypeError(f"{name} 不是 QWidget")
        if spec.module != wrappers.__name__:
            raise ValueError(f"{name} 的包装模块不正确")
        if spec.width <= 0 or spec.height <= 0:
            raise ValueError(f"{name} 的 Designer 默认尺寸必须为正数")
        root = ElementTree.fromstring(spec.dom_xml())
        if root.find("./widget").get("class") != name:
            raise ValueError(f"{name} 的 XML 根控件不正确")


def register_all() -> int:
    """向当前进程里的 Qt Widgets Designer 注册全部自定义控件。"""
    _validate_specs()
    for spec in WIDGET_SPECS:
        options = {
            "module": spec.module,
            "tool_tip": spec.tool_tip,
            "xml": spec.dom_xml(),
            "group": spec.group,
            "container": spec.container,
        }
        # 上游没有匹配的 Designer 控件图标资源：不传 icon，使用 Designer 默认图标，
        # 不借用其它项目的 qrc，也不伪造图标。
        QPyDesignerCustomWidgetCollection.registerCustomWidget(spec.widget_type, **options)
    return len(WIDGET_SPECS)


__all__ = ["WidgetSpec", "WIDGET_SPECS", "EXCLUDED_WIDGETS", "CATEGORY_LABELS", "EXPECTED_GROUPS", "register_all"]
