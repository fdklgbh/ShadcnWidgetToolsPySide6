"""Qt Designer 使用的同名原生控件包装类。

这些类保持原生继承链（因此在 Designer 里仍然是真正的 QPushButton、
QScrollArea、QStackedWidget 等），并在构造时给空控件填入一份可编辑的
中文预览。所有控件属性仍然来自 ShadcnWidgetTools 已暴露的 Q_PROPERTY；
这里没有复制或伪造属性。Designer 保存的 .ui 只记录用户改写的属性，
由 uic 生成的运行时代码再通过同名包装类的构造函数取得未改写的预览默认值。
不想带入任何预览数据时，请直接使用 shadcn 的原生控件，不必导入本模块。
"""
from __future__ import annotations

from shadcn.bootstrap import load

Shad = load()

DESIGNER_WIDGET_NAMES: tuple[str, ...] = (
    "ShadAutoComplete",
    "ShadCalendar",
    "ShadCheckbox",
    "ShadColorPicker",
    "ShadComboBox",
    "ShadDatePicker",
    "ShadDateTimePicker",
    "ShadDoubleSpinBox",
    "ShadFileDropZone",
    "ShadInput",
    "ShadInputGroup",
    "ShadInputOtp",
    "ShadKeySequenceEdit",
    "ShadQuestionnaire",
    "ShadRadioButton",
    "ShadRadioGroup",
    "ShadRating",
    "ShadSegmented",
    "ShadSignaturePad",
    "ShadSlider",
    "ShadSpinBox",
    "ShadSwitch",
    "ShadTagInput",
    "ShadTextarea",
    "ShadTimePicker",
    "ShadTransfer",
    "ShadTreeSelect",
    "ShadButton",
    "ShadButtonGroup",
    "ShadButtonGroupText",
    "ShadToggle",
    "ShadToggleGroup",
    "ShadPasskeyButton",
    "ShadAreaChart",
    "ShadAttachment",
    "ShadAttachmentGroup",
    "ShadAvatar",
    "ShadAvatarGroup",
    "ShadBadge",
    "ShadBarChart",
    "ShadCandlestickChart",
    "ShadCarousel",
    "ShadCarouselDots",
    "ShadCarouselThumbnails",
    "ShadChatBubble",
    "ShadChatView",
    "ShadCodeBlock",
    "ShadDataTable",
    "ShadDescriptions",
    "ShadGraphView",
    "ShadHeatmap",
    "ShadItem",
    "ShadItemGroup",
    "ShadKbd",
    "ShadKbdGroup",
    "ShadLabel",
    "ShadLineChart",
    "ShadListView",
    "ShadMarkdownView",
    "ShadMarker",
    "ShadMarquee",
    "ShadPropertyGrid",
    "ShadQrCode",
    "ShadScatterChart",
    "ShadStatistic",
    "ShadTable",
    "ShadTimeline",
    "ShadTimelineItem",
    "ShadTreeView",
    "ShadAlert",
    "ShadEmpty",
    "ShadProgress",
    "ShadRadialProgress",
    "ShadResult",
    "ShadSkeleton",
    "ShadSpinner",
    "ShadStatusBar",
    "ShadAnchor",
    "ShadBreadcrumb",
    "ShadCommand",
    "ShadMenubar",
    "ShadNavigationMenu",
    "ShadNavigationMenuLink",
    "ShadPagination",
    "ShadSidebar",
    "ShadSidebarGroup",
    "ShadSidebarMenuButton",
    "ShadSidebarTrigger",
    "ShadSteps",
    "ShadAccordion",
    "ShadCard",
    "ShadCollapsible",
    "ShadExpander",
    "ShadField",
    "ShadFieldGroup",
    "ShadFieldSeparator",
    "ShadFieldSet",
    "ShadResizable",
    "ShadScrollArea",
    "ShadScrollBar",
    "ShadSeparator",
    "ShadStackedWidget",
    "ShadTabs",
    "ShadTabView",
    "ShadToolbar",
    "ShadCodeEditor",
    "ShadDiffView",
    "ShadHexView",
    "ShadImageCropper",
    "ShadJsonView",
    "ShadLogView",
    "ShadRichTextEditor",
    "ShadTerminal",
    "ShadTrace",
    "ShadTraceCollapsible",
    "ShadTraceLine"
)

# (属性名, 设计期预览值)。只使用已有可写 Q_PROPERTY；用户可在属性编辑器改写。
_PREVIEW_DEFAULTS: dict[str, tuple[tuple[str, object], ...]] = {
    "ShadButton": (("text", "按钮"),),
    "ShadButtonGroupText": (("text", "按钮组"),),
    "ShadCheckbox": (("text", "复选框"),),
    "ShadRadioButton": (("text", "单选框"),),
    "ShadSwitch": (("text", "开关"),),
    "ShadToggle": (("text", "切换"),),
    "ShadLabel": (("text", "标签"),),
    "ShadBadge": (("text", "徽标"),),
    "ShadKbd": (("text", "K"),),
    "ShadMarker": (("text", "标记"),),
    "ShadNavigationMenuLink": (("text", "导航链接"),),
    "ShadSidebarMenuButton": (("text", "菜单项"),),
    "ShadPasskeyButton": (("text", "通行密钥"),),
    "ShadCard": (("title", "卡片"), ("description", "卡片描述"),),
    "ShadAlert": (("title", "提示"), ("description", "这是一条提示信息"),),
    "ShadEmpty": (("title", "暂无数据"), ("description", "这里还没有内容"),),
    "ShadItem": (("title", "列表项"), ("description", "列表项描述"),),
    "ShadField": (("label", "字段标签"),),
    "ShadFieldSet": (("legend", "字段组"), ("description", "补充说明"),),
    "ShadFieldSeparator": (("text", "或"),),
    "ShadStatistic": (("title", "指标"), ("value", 1234),),
    "ShadTimelineItem": (("title", "步骤"), ("time", "现在"), ("description", "步骤说明"),),
    "ShadMarkdownView": (("markdown", "# 标题\\n\\n正文"),),
    "ShadCodeBlock": (("code", "print('Hello, Shadcn!')"), ("language", "python"), ("title", "示例.py"),),
    "ShadRichTextEditor": (("placeholderText", "请输入内容"),),
    "ShadChatBubble": (("text", "你好，世界！"),),
    "ShadAvatar": (("fallbackText", "用"),),
    "ShadQrCode": (("text", "https://example.com"),),
    "ShadInput": (("placeholderText", "请输入内容"),),
    "ShadAutoComplete": (("placeholderText", "请输入内容"),),
    "ShadTextarea": (("placeholderText", "请输入内容"),),
    "ShadTagInput": (("placeholderText", "输入标签"),),
    "ShadDatePicker": (("placeholderText", "选择日期"),),
    "ShadDateTimePicker": (("placeholderText", "选择日期和时间"),),
    "ShadTimePicker": (("placeholderText", "选择时间"),),
    "ShadFileDropZone": (("title", "拖放文件到此处"), ("description", "或点击选择文件"),),
    "ShadSignaturePad": (("placeholderText", "请在此处签名"),),
    "ShadProgress": (("value", 60),),
    "ShadRadialProgress": (("value", 72), ("text", "72%"),),
    "ShadRating": (("rating", 4),),
}


def _seed_combo(widget) -> None:
    widget.addItems(["选项一", "选项二", "选项三"])


def _seed_tabs(widget) -> None:
    for title in ("概览", "分析", "报告"):
        widget.addTab(title)


def _seed_tab_view(widget) -> None:
    from PySide6.QtWidgets import QWidget

    icon = Shad.ShadIconType.IconName
    for icon_name, title in ((icon.File, "页面一"), (icon.Settings, "页面二")):
        widget.addTab(icon_name, title, QWidget())


def _seed_segmented(widget) -> None:
    for index, title in enumerate(("概览", "分析", "报告")):
        widget.addItem("")
        widget.setItemText(index, title)


def _seed_toggle_group(widget) -> None:
    for index, title in enumerate(("日", "周", "月")):
        widget.addItem("")
        widget.itemAt(index).setText(title)
    widget.setCurrentIndex(0)


def _seed_accordion(widget) -> None:
    for key, title, body in (
        ("shipping", "多久能发货？", "下单后 1 到 2 个工作日发货。"),
        ("returns", "可以退货吗？", "收货 30 天内可申请退货。"),
    ):
        content = widget.addItem(key, "", "")
        widget.setItemTitle(key, title)
        content.setText(body)
    widget.setExpandedItems(["shipping"])


def _seed_timeline(widget) -> None:
    for title, time, body in (
        ("订单已提交", "09:12", "等待商家确认"),
        ("商家已发货", "15:40", "包裹已交给快递公司"),
    ):
        item = widget.addItem("")
        item.setTitle(title)
        item.setTime(time)
        item.setDescription(body)


# 包装构造时填充动态预览；uic 运行时也走同一构造，因此不保存进 .ui。
# 产品数据请由使用 .ui 的代码通过原生 API 显式替换，或直接使用 shadcn 原生类。
_PREVIEW_SEEDERS = {
    "ShadAccordion": _seed_accordion,
    "ShadComboBox": _seed_combo,
    "ShadSegmented": _seed_segmented,
    "ShadTabView": _seed_tab_view,
    "ShadTabs": _seed_tabs,
    "ShadTimeline": _seed_timeline,
    "ShadToggleGroup": _seed_toggle_group,
}


def _make_wrapper(native):
    name = native.__name__
    defaults = _PREVIEW_DEFAULTS.get(name, ())
    seeder = _PREVIEW_SEEDERS.get(name)

    def __init__(self, parent=None):
        # 不少原生控件的首个参数是业务对象（如 Carousel、日期），parent 必须用
        # 关键字传入；并非所有类的第一个参数都是 parent。
        native.__init__(self, parent=parent)
        for property_name, value in defaults:
            if not self.setProperty(property_name, value):
                raise RuntimeError(f"{name}: 无法设置设计期属性 {property_name}")
        if seeder is not None:
            seeder(self)

    wrapper = type(
        name,
        (native,),
        {
            "__module__": __name__,
            "__qualname__": name,
            "__init__": __init__,
            "__doc__": f"Designer wrapper for {native.__module__}.{name}.",
        },
    )
    return wrapper


_WRAPPERS = {}
for _name in DESIGNER_WIDGET_NAMES:
    _native = getattr(Shad, _name)
    _WRAPPERS[_name] = _make_wrapper(_native)
    globals()[_name] = _WRAPPERS[_name]

__all__ = [*DESIGNER_WIDGET_NAMES]
