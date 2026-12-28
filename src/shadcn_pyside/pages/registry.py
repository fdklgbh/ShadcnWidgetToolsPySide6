"""导航结构：1:1 对应 ShadcnWidgetToolsExample/MainWindow.cpp 的页面注册表。

顺序、分组、分类名称、图标都与 C++ 版一致；页面模块按需惰性导入，
尚未移植的页面会在 shell 里跳过并记录，不影响其它页面。
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PageSpec:
    """一个演示页：模块名（相对 shadcn_pyside.pages）、类名、起始组用的图标名。"""

    module: str
    cls: str
    icon: str = ""

    @property
    def import_path(self):
        return f"shadcn_pyside.pages.{self.module}"


@dataclass(frozen=True)
class CategorySpec:
    """组件组里的一个分类（侧栏里的可折叠按钮 + 一组子页面）。"""

    label: str
    icon: str
    pages: tuple


@dataclass(frozen=True)
class GroupSpec:
    """侧栏里的一个分组；起始组没有标题，直接挂页面。"""

    label: str = ""
    pages: tuple = ()
    categories: tuple = ()


# 起始分组：首页 / 主题 / RTL / AI 助手（与 C++ MainWindow 的注册顺序一致）
START_GROUP = GroupSpec(
    pages=(
        PageSpec("home_page", "HomePage", "House"),
        PageSpec("theme_page", "ThemePage", "Palette"),
        PageSpec("rtl_page", "RtlPage", "Languages"),
        PageSpec("ai_chat_page", "AiChatPage", "Sparkles"),
    ),
)

# 组件分组
COMPONENT_GROUP = GroupSpec(
    label="组件",
    categories=(
        CategorySpec(
            "按钮与操作",
            "MousePointerClick",
            (
                PageSpec("actions.button_page", "ButtonPage"),
                PageSpec("actions.toggle_page", "TogglePage"),
                PageSpec("actions.segmented_page", "SegmentedPage"),
                PageSpec("actions.dropdown_menu_page", "DropdownMenuPage"),
                PageSpec("actions.menubar_page", "MenubarPage"),
                PageSpec("actions.toolbar_page", "ToolbarPage"),
                PageSpec("actions.context_menu_page", "ContextMenuPage"),
                PageSpec("actions.command_page", "CommandPage"),
                PageSpec("actions.status_bar_page", "StatusBarPage"),
            ),
        ),
        CategorySpec(
            "数据录入",
            "FormInput",
            (
                PageSpec("forms.field_page", "FieldPage"),
                PageSpec("forms.label_page", "LabelPage"),
                PageSpec("forms.input_page", "InputPage"),
                PageSpec("forms.input_group_page", "InputGroupPage"),
                PageSpec("forms.input_otp_page", "InputOtpPage"),
                PageSpec("forms.tag_input_page", "TagInputPage"),
                PageSpec("forms.passkey_page", "PasskeyPage"),
                PageSpec("forms.biometric_page", "BiometricPage"),
                PageSpec("forms.code_editor_page", "CodeEditorPage"),
                PageSpec("forms.rich_text_editor_page", "RichTextEditorPage"),
                PageSpec("forms.spin_box_page", "SpinBoxPage"),
                PageSpec("forms.combo_box_page", "ComboBoxPage"),
                PageSpec("forms.auto_complete_page", "AutoCompletePage"),
                PageSpec("forms.tree_select_page", "TreeSelectPage"),
                PageSpec("forms.transfer_page", "TransferPage"),
                PageSpec("forms.checkbox_page", "CheckboxPage"),
                PageSpec("forms.switch_page", "SwitchPage"),
                PageSpec("forms.radio_group_page", "RadioGroupPage"),
                PageSpec("forms.rating_page", "RatingPage"),
                PageSpec("forms.color_picker_page", "ColorPickerPage"),
                PageSpec("forms.date_picker_page", "DatePickerPage"),
                PageSpec("forms.date_time_picker_page", "DateTimePickerPage"),
                PageSpec("forms.attachment_page", "AttachmentPage"),
                PageSpec("forms.image_cropper_page", "ImageCropperPage"),
                PageSpec("forms.signature_pad_page", "SignaturePadPage"),
                PageSpec("forms.questionnaire_page", "QuestionnairePage"),
            ),
        ),
        CategorySpec(
            "数据展示",
            "LayoutGrid",
            (
                PageSpec("display.card_page", "CardPage"),
                PageSpec("display.accordion_page", "AccordionPage"),
                PageSpec("display.collapsible_page", "CollapsiblePage"),
                PageSpec("display.expander_page", "ExpanderPage"),
                PageSpec("display.item_page", "ItemPage"),
                PageSpec("display.list_view_page", "ListViewPage"),
                PageSpec("display.carousel_page", "CarouselPage"),
                PageSpec("display.image_viewer_page", "ImageViewerPage"),
                PageSpec("display.avatar_page", "AvatarPage"),
                PageSpec("display.badge_page", "BadgePage"),
                PageSpec("display.table_page", "TablePage"),
                PageSpec("display.data_table_page", "DataTablePage"),
                PageSpec("display.descriptions_page", "DescriptionsPage"),
                PageSpec("display.property_grid_page", "PropertyGridPage"),
                PageSpec("display.tree_view_page", "TreeViewPage"),
                PageSpec("display.graph_view_page", "GraphViewPage"),
                PageSpec("display.chart_area_page", "ChartAreaPage"),
                PageSpec("display.chart_line_page", "ChartLinePage"),
                PageSpec("display.chart_bar_page", "ChartBarPage"),
                PageSpec("display.chart_scatter_page", "ChartScatterPage"),
                PageSpec("display.chart_heatmap_page", "ChartHeatmapPage"),
                PageSpec("display.chart_candlestick_page", "ChartCandlestickPage"),
                PageSpec("display.statistic_page", "StatisticPage"),
                PageSpec("display.code_block_page", "CodeBlockPage"),
                PageSpec("display.diff_view_page", "DiffViewPage"),
                PageSpec("display.markdown_view_page", "MarkdownViewPage"),
                PageSpec("display.trace_page", "TracePage"),
                PageSpec("display.log_view_page", "LogViewPage"),
                PageSpec("display.terminal_page", "TerminalPage"),
                PageSpec("display.json_view_page", "JsonViewPage"),
                PageSpec("display.hex_view_page", "HexViewPage"),
                PageSpec("display.chat_view_page", "ChatViewPage"),
                PageSpec("display.timeline_page", "TimelinePage"),
                PageSpec("display.marker_page", "MarkerPage"),
                PageSpec("display.kbd_page", "KbdPage"),
                PageSpec("display.qr_code_page", "QrCodePage"),
                PageSpec("display.watermark_page", "WatermarkPage"),
                PageSpec("display.marquee_page", "MarqueePage"),
            ),
        ),
        CategorySpec(
            "反馈",
            "Bell",
            (
                PageSpec("feedback.alert_page", "AlertPage"),
                PageSpec("feedback.empty_page", "EmptyPage"),
                PageSpec("feedback.result_page", "ResultPage"),
                PageSpec("feedback.progress_page", "ProgressPage"),
                PageSpec("feedback.radial_progress_page", "RadialProgressPage"),
                PageSpec("feedback.spinner_page", "SpinnerPage"),
                PageSpec("feedback.loading_overlay_page", "LoadingOverlayPage"),
                PageSpec("feedback.skeleton_page", "SkeletonPage"),
                PageSpec("feedback.toast_page", "ToastPage"),
                PageSpec("feedback.notification_page", "NotificationPage"),
            ),
        ),
        CategorySpec(
            "浮层与窗口",
            "AppWindow",
            (
                PageSpec("overlays.popover_page", "PopoverPage"),
                PageSpec("overlays.popconfirm_page", "PopconfirmPage"),
                PageSpec("overlays.tooltip_page", "TooltipPage"),
                PageSpec("overlays.hover_card_page", "HoverCardPage"),
                PageSpec("overlays.tour_page", "TourPage"),
                PageSpec("overlays.dialog_page", "DialogPage"),
                PageSpec("overlays.alert_dialog_page", "AlertDialogPage"),
                PageSpec("overlays.input_dialog_page", "InputDialogPage"),
                PageSpec("overlays.drawer_page", "DrawerPage"),
                PageSpec("overlays.widget_page", "WidgetPage"),
                PageSpec("overlays.screenshot_page", "ScreenshotPage"),
            ),
        ),
        CategorySpec(
            "导航与布局",
            "Compass",
            (
                PageSpec("navigation.navigation_menu_page", "NavigationMenuPage"),
                PageSpec("navigation.breadcrumb_page", "BreadcrumbPage"),
                PageSpec("navigation.pagination_page", "PaginationPage"),
                PageSpec("navigation.steps_page", "StepsPage"),
                PageSpec("navigation.anchor_page", "AnchorPage"),
                PageSpec("navigation.back_top_page", "BackTopPage"),
                PageSpec("navigation.tabs_page", "TabsPage"),
                PageSpec("navigation.tab_view_page", "TabViewPage"),
                PageSpec("navigation.dock_page", "DockPage"),
                PageSpec("navigation.sidebar_page", "SidebarPage"),
                PageSpec("navigation.separator_page", "SeparatorPage"),
            ),
        ),
    ),
)

GROUPS = (START_GROUP, COMPONENT_GROUP)


def all_page_specs():
    """所有页面规格，用于统计与调试。"""
    specs = list(START_GROUP.pages)
    for category in COMPONENT_GROUP.categories:
        specs.extend(category.pages)
    return specs
