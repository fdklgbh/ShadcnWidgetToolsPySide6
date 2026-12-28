"""RTL 布局页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/RtlPage.cpp。

演示区域固定为从右到左（Qt.RightToLeft），子组件继承该方向后绘制、交互与弹出层
位置全部镜像。已知差异：C++ 的 ShadFlowLayout 在此用 Python 版 FlowLayout 等价替代；
ExampleLayout::addStayOnTopButton 因 ShadDialog/ShadWidget 未绑定 setButtonFlags 而省略。
"""

from PySide6.QtCore import QLocale, Qt, QUrl
from PySide6.QtGui import QFont, QKeySequence
from PySide6.QtWidgets import QBoxLayout, QHBoxLayout, QLineEdit, QSizePolicy, QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.flow_layout import FlowLayout
from shadcn_pyside.pages.example import (
    FOCUS_RING_WIDTH,
    ExamplePage,
    add_stay_on_top_button,
    keep,
    vbox,
)
from shadcn_pyside.pages.muted_item import MutedItem

Shad = load()

Icon = Shad.ShadIconType.IconName
Variant = Shad.ShadButtonType.Variant
Size = Shad.ShadButtonType.Size
Placement = Shad.ShadPlacementType
ThemeColor = Shad.ShadThemeType

# 登录卡片宽度
LOGIN_CARD_WIDTH = 400
# 对话框宽度 sm:max-w-sm
RTL_DIALOG_WIDTH = 384
# 独立窗口尺寸
RTL_WINDOW_WIDTH = 420
RTL_WINDOW_HEIGHT = 300
# 日期选择触发框 w-[212px]，加上左右焦点环边距
RTL_DATE_PICKER_WIDTH = 212 + 2 * FOCUS_RING_WIDTH
# 时间选择触发框 w-36，加上左右焦点环边距
RTL_TIME_PICKER_WIDTH = 144 + 2 * FOCUS_RING_WIDTH
# 侧栏示例的高度
RTL_SIDEBAR_HEIGHT = 360
# 下拉框与搜索框的可视宽度，加上左右焦点环边距
COMPACT_FIELD_WIDTH = 200 + 2 * FOCUS_RING_WIDTH


# 固定为从右到左的演示区域，子组件全部继承该方向
def create_rtl_area(parent):
    area = QWidget(parent)
    area.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    return area


# 表单字段标签：左右各留焦点环边距，与输入框可视边缘对齐
def create_field_label(text, parent):
    label = Shad.ShadLabel(text, parent)
    label.setContentsMargins(FOCUS_RING_WIDTH, 0, FOCUS_RING_WIDTH, 0)
    return label


# 编辑资料对话框，方向继承自 RTL 区域内的父组件
def create_rtl_dialog(parent):
    dialog = Shad.ShadDialog(
        "تعديل الملف الشخصي",
        "قم بإجراء تغييرات على ملفك الشخصي هنا. انقر فوق حفظ عند الانتهاء.",
        parent,
    )
    dialog.resize(RTL_DIALOG_WIDTH, dialog.height())
    add_stay_on_top_button(dialog)
    # 字段之间 gap-7，标签与输入框 gap-3，均扣除输入框的焦点环边距
    dialog.contentLayout().setSpacing(28 - FOCUS_RING_WIDTH)
    fields = (("الاسم", "Pedro Duarte"), ("اسم المستخدم", "@peduarte"))
    for label_text, value in fields:
        field_layout = vbox(spacing=12 - FOCUS_RING_WIDTH)
        field_label = create_field_label(label_text, dialog)
        field_input = Shad.ShadInput(dialog)
        field_input.setText(value)
        field_label.setBuddy(field_input)
        field_layout.addWidget(field_label)
        field_layout.addWidget(field_input)
        dialog.contentLayout().addLayout(field_layout)
    cancel_button = Shad.ShadButton("إلغاء", Variant.Outline, dialog)
    save_button = Shad.ShadButton("حفظ التغييرات", Variant.Default, dialog)
    save_button.setDefault(True)
    dialog.footerLayout().addWidget(cancel_button)
    dialog.footerLayout().addWidget(save_button)
    cancel_button.clicked.connect(dialog.reject)
    save_button.clicked.connect(dialog.accept)
    keep(dialog, cancel_button, save_button)
    return dialog


# 独立窗口：不设父组件，否则在 Windows 上会始终位于主窗口之上
def create_rtl_window():
    window = Shad.ShadWidget()
    window.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
    add_stay_on_top_button(window)
    window.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    window.setWindowTitle("الإعدادات")
    window.resize(RTL_WINDOW_WIDTH, RTL_WINDOW_HEIGHT)
    layout = vbox(spacing=16, margins=(24, 24, 24, 24))
    window.setLayout(layout)
    heading = Shad.ShadLabel("الإشعارات", window)
    heading_font = heading.font()
    heading_font.setPixelSize(16)
    heading_font.setWeight(QFont.Weight.DemiBold)
    heading.setFont(heading_font)
    description = Shad.ShadLabel("اختر الإشعارات التي تريد تلقيها.", window)
    description.setColorRole(ThemeColor.MutedForeground)
    description.setWordWrap(True)
    email_switch = Shad.ShadSwitch("إشعارات البريد الإلكتروني", window)
    email_switch.setChecked(True)
    push_switch = Shad.ShadSwitch("الإشعارات الفورية", window)
    done_button = Shad.ShadButton("تم", Variant.Default, window)
    layout.addWidget(heading)
    layout.addWidget(description)
    layout.addWidget(email_switch, 0, Qt.AlignmentFlag.AlignLeft)
    layout.addWidget(push_switch, 0, Qt.AlignmentFlag.AlignLeft)
    layout.addStretch(1)
    layout.addWidget(done_button, 0, Qt.AlignmentFlag.AlignRight)
    done_button.clicked.connect(window.close)
    keep(window, email_switch, push_switch, done_button)
    return window


class RtlPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "RTL 布局",
            "组件跟随 Qt 的 layoutDirection，从右到左时绘制、交互与弹出层位置全部镜像。",
            parent,
        )
        self._rtl_window = None
        self._build_login()
        self._build_breadcrumb()
        self._build_button_group()
        self._build_overlay()
        self._build_widgets()
        self._build_code_block()
        self._build_trace()
        self._build_tabs()
        self._build_dialog()
        self._build_window()
        self._build_spinner()
        self._build_qr_code()
        self._build_date_picker()
        self._build_sidebar()

    # ---- 阿拉伯语登录卡片 ----
    def _build_login(self):
        section = self.add_section("阿拉伯语登录卡片", "操作按钮位于左上角，输入框图标与按钮组镜像")
        area = create_rtl_area(self)
        area_layout = vbox(margins=(0, 0, 0, 0))
        area.setLayout(area_layout)

        card = Shad.ShadCard(
            "تسجيل الدخول إلى حسابك",
            "أدخل بريدك الإلكتروني أدناه لتسجيل الدخول إلى حسابك",
            area,
        )
        card.setFixedWidth(LOGIN_CARD_WIDTH)
        card.setHeaderAction(Shad.ShadButton("إنشاء حساب", Variant.Link, card))

        content = card.contentLayout()
        # 字段之间 gap-6，标签与输入框之间 gap-2，均扣除输入框 3px 焦点环边距
        content.setSpacing(24 - 2 * FOCUS_RING_WIDTH)

        email_label = create_field_label("البريد الإلكتروني", card)
        email_input = Shad.ShadInput(card)
        email_input.setLeadingIcon(Icon.Mail)
        email_input.setPlaceholderText("m@example.com")
        email_label.setBuddy(email_input)
        email_layout = vbox(spacing=8 - FOCUS_RING_WIDTH)
        email_layout.addWidget(email_label)
        email_layout.addWidget(email_input)

        # 密码标签与「忘记密码」链接分列两端（ml-auto）
        password_label = create_field_label("كلمة المرور", card)
        forgot_button = Shad.ShadButton("نسيت كلمة المرور؟", Variant.Link, card)
        forgot_button.setButtonSize(Size.Small)
        password_header = QHBoxLayout()
        password_header.setSpacing(0)
        password_header.addWidget(password_label)
        password_header.addStretch(1)
        password_header.addWidget(forgot_button)
        password_input = Shad.ShadInput(card)
        password_input.setEchoMode(QLineEdit.EchoMode.Password)
        password_input.setTrailingAction(Shad.ShadInputType.PasswordToggleAction)
        password_label.setBuddy(password_input)
        password_layout = vbox(spacing=8 - FOCUS_RING_WIDTH)
        password_layout.addLayout(password_header)
        password_layout.addWidget(password_input)
        keep(password_header)

        content.addLayout(email_layout)
        content.addLayout(password_layout)

        # 底部按钮纵向排列（flex-col gap-2），扣除相邻按钮的焦点环边距
        footer = card.footerLayout()
        footer.setDirection(QBoxLayout.Direction.TopToBottom)
        footer.setSpacing(8 - 2 * FOCUS_RING_WIDTH)
        login_button = Shad.ShadButton("تسجيل الدخول", Variant.Default, card)
        login_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        google_button = Shad.ShadButton("تسجيل الدخول باستخدام Google", Variant.Outline, card)
        google_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        footer.addWidget(login_button)
        footer.addWidget(google_button)

        # AlignLeft 为逻辑对齐，RTL 下卡片靠右；演示区域占满整行
        area_layout.addWidget(card, 0, Qt.AlignmentFlag.AlignLeft)
        self.add_stretch_item(section, area)
        keep(card, email_input, password_input, login_button, google_button, forgot_button)

    # ---- 面包屑 ----
    def _build_breadcrumb(self):
        section = self.add_section("面包屑", "项从右向左排列，下拉菜单右对齐")
        area = create_rtl_area(self)
        area_layout = vbox(margins=(0, 0, 0, 0))
        area.setLayout(area_layout)

        breadcrumb = Shad.ShadBreadcrumb(area)
        breadcrumb.setSeparatorIcon(Icon.Dot)
        components_menu = Shad.ShadDropdownMenu(area)
        components_menu.addItem("التوثيق")
        components_menu.addItem("السمات")
        components_menu.addItem("جيت هاب")
        breadcrumb.addLink("الرئيسية")
        breadcrumb.addDropdown("المكونات", components_menu)
        breadcrumb.addPage("مسار التنقل")
        # 第二条使用默认的 ChevronRight 分隔符，RTL 下显示为向左的箭头
        chevron_breadcrumb = Shad.ShadBreadcrumb(area)
        chevron_breadcrumb.setPath(["الرئيسية", "المكونات", "مسار التنقل"])
        area_layout.addWidget(breadcrumb, 0, Qt.AlignmentFlag.AlignLeft)
        area_layout.addWidget(chevron_breadcrumb, 0, Qt.AlignmentFlag.AlignLeft)
        self.add_stretch_item(section, area)
        keep(breadcrumb, chevron_breadcrumb, components_menu)

    # ---- 按钮组 ----
    def _build_button_group(self):
        section = self.add_section("按钮组", "从右向左排列，圆角与拼接边框随方向镜像")
        area = create_rtl_area(self)
        area_layout = vbox(margins=(0, 0, 0, 0))
        area.setLayout(area_layout)

        mail_group = Shad.ShadButtonGroup(area)
        for text in ("أرشفة", "إبلاغ", "تأجيل"):
            mail_group.addWidget(Shad.ShadButton(text, Variant.Outline, mail_group))
        mail_more_button = Shad.ShadButton("", Variant.Outline, mail_group)
        mail_more_button.setButtonSize(Size.Icon)
        mail_more_button.setShadIcon(Icon.Ellipsis)
        mail_group.addWidget(mail_more_button)

        search_group = Shad.ShadButtonGroup(area)
        search_input = Shad.ShadInput(search_group)
        search_input.setPlaceholderText("بحث...")
        search_button = Shad.ShadButton("", Variant.Outline, search_group)
        search_button.setButtonSize(Size.Icon)
        search_button.setShadIcon(Icon.Search)
        search_group.addWidget(search_input)
        search_group.addWidget(search_button)
        area_layout.addWidget(mail_group, 0, Qt.AlignmentFlag.AlignLeft)
        area_layout.addWidget(search_group, 0, Qt.AlignmentFlag.AlignLeft)
        self.add_stretch_item(section, area)
        keep(mail_group, search_group, mail_more_button, search_input, search_button)

    # ---- 浮层、提示与输入组 ----
    def _build_overlay(self):
        section = self.add_section(
            "浮层、提示与输入组", "浮层右对齐，提示左右互换，输入组附加区镜像"
        )
        area = create_rtl_area(self)
        area_layout = vbox(margins=(0, 0, 0, 0), spacing=16)
        area.setLayout(area_layout)
        # 先挂进卡片再添加流式布局，避免 heightForWidth 重入崩溃
        self.add_stretch_item(section, area)

        popover_button = Shad.ShadButton("فتح النافذة", Variant.Outline, area)
        popover = Shad.ShadPopover(area)
        popover.setTitle("الأبعاد")
        popover.setDescription("قم بتعيين أبعاد الطبقة.")
        width_input = Shad.ShadInput(popover)
        width_input.setText("100%")
        popover.contentLayout().addWidget(width_input)
        popover_button.clicked.connect(
            lambda: popover.toggle(popover_button, Placement.Side.Bottom, Placement.Align.Start)
        )
        tooltip_button = Shad.ShadButton("تمرير", Variant.Outline, area)
        tooltip_button.setToolTip("إضافة إلى المكتبة")
        Shad.ShadTooltip.setSide(tooltip_button, Placement.Side.Right)

        overlay_row = FlowLayout()
        overlay_row.addWidget(popover_button)
        overlay_row.addWidget(tooltip_button)
        area_layout.addLayout(overlay_row)
        keep(overlay_row)

        input_group = Shad.ShadInputGroup(area)
        input_group.setFixedWidth(LOGIN_CARD_WIDTH)
        input_group.getInput().setPlaceholderText("بحث...")
        input_group.addIcon(Shad.ShadInputGroupType.InlineStart, Icon.Search)
        # Ctrl+K 聚焦搜索框
        search_keys = Shad.ShadKbdGroup(input_group)
        search_keys.setKeySequence(QKeySequence("Ctrl+K"))
        search_keys.setShortcutEnabled(True)
        search_keys.activated.connect(
            lambda: input_group.getInput().setFocus(Qt.FocusReason.ShortcutFocusReason)
        )
        input_group.addWidget(Shad.ShadInputGroupType.InlineEnd, search_keys)
        area_layout.addWidget(input_group, 0, Qt.AlignmentFlag.AlignLeft)
        keep(popover, popover_button, tooltip_button, input_group, search_keys, width_input)

    # ---- 常用组件 ----
    def _build_widgets(self):
        section = self.add_section("常用组件", "复选框、开关、滑块等常用组件在 RTL 下的效果")
        area = create_rtl_area(self)
        area_layout = vbox(margins=(0, 0, 0, 0), spacing=16)
        area.setLayout(area_layout)
        # 必须先挂进卡片再往里添加 FlowLayout，否则 PySide6 在布局未挂载时会反复
        # 重入 heightForWidth 并崩溃（两个以上流式布局时必崩）。
        self.add_stretch_item(section, area)
        kept = [area]

        remember_checkbox = Shad.ShadCheckbox("تذكرني", area)
        remember_checkbox.setChecked(True)
        notify_switch = Shad.ShadSwitch("الإشعارات", area)
        notify_switch.setChecked(True)
        # 同一父组件下的单选框自动互斥
        monthly_radio = Shad.ShadRadioButton("شهري", area)
        monthly_radio.setChecked(True)
        yearly_radio = Shad.ShadRadioButton("سنوي", area)
        choice_row = FlowLayout()
        for widget in (remember_checkbox, notify_switch, monthly_radio, yearly_radio):
            choice_row.addWidget(widget)
        area_layout.addLayout(choice_row)
        kept.extend([remember_checkbox, notify_switch, monthly_radio, yearly_radio, choice_row])

        city_combo = Shad.ShadComboBox(area)
        city_combo.setFixedWidth(COMPACT_FIELD_WIDTH)
        city_combo.setPlaceholderText("اختر مدينة")
        city_combo.setSearchEnabled(True)
        city_combo.setSearchPlaceholderText("بحث...")
        city_combo.setEmptyText("لا توجد نتائج")
        city_combo.addItems(["الرياض", "دبي", "القاهرة", "عمّان", "الدوحة"])
        search_input = Shad.ShadInput(area)
        search_input.setFixedWidth(COMPACT_FIELD_WIDTH)
        search_input.setLeadingIcon(Icon.Search)
        search_input.setTrailingAction(Shad.ShadInputType.ClearAction)
        search_input.setPlaceholderText("بحث...")
        menu_button = Shad.ShadButton("الحساب", Variant.Outline, area)
        menu_button.setShadIcon(Icon.User)
        account_menu = Shad.ShadDropdownMenu(self)
        account_menu.addLabel("حسابي")
        shortcut_text = Shad.ShadKbdGroup.shortcutText
        account_menu.addItem(
            "الملف الشخصي", Icon.User, shortcut_text(QKeySequence("Ctrl+Shift+P"))
        )
        account_menu.addItem("الإعدادات", Icon.Settings, shortcut_text(QKeySequence("Ctrl+S")))
        account_menu.addCheckableItem("الوضع المضغوط", True)
        account_menu.addSeparator()
        delete_action = account_menu.addItem("حذف الحساب", Icon.Trash2)
        account_menu.setItemDestructive(delete_action, True)
        # 菜单使用按钮的布局方向，默认与按钮的起始侧（右侧）对齐
        menu_button.clicked.connect(lambda: account_menu.popup(menu_button))

        field_row = FlowLayout()
        for widget in (city_combo, search_input, menu_button):
            field_row.addWidget(widget)
        area_layout.addLayout(field_row)

        format_group = Shad.ShadToggleGroup(Shad.ShadToggleGroupType.SelectionMode.Multiple, area)
        for icon in (Icon.Bold, Icon.Italic, Icon.Underline):
            format_group.addItem(icon)
        format_group.setItemChecked(0, True)
        new_badge = Shad.ShadBadge("جديد", Shad.ShadBadgeType.Variant.Default, area)
        value_row = FlowLayout()
        value_row.addWidget(format_group)
        value_row.addWidget(new_badge)
        area_layout.addLayout(value_row)

        progress = Shad.ShadProgress(area)
        progress.setValue(60)
        slider = Shad.ShadSlider(Qt.Orientation.Horizontal, area)
        slider.setRange(0, 100)
        slider.setValue(40)
        # 进度条、滑块占满整行，进度从右侧开始
        area_layout.addWidget(progress)
        area_layout.addWidget(slider)

        alert = Shad.ShadAlert(
            Icon.CircleCheck,
            "تم حفظ التغييرات",
            "يمكنك تعديل إعدادات حسابك في أي وقت من صفحة الإعدادات.",
            Shad.ShadAlertType.Default,
            area,
        )
        area_layout.addWidget(alert)
        kept.extend([city_combo, search_input, menu_button, account_menu, format_group,
                     new_badge, progress, slider, alert, field_row, value_row])
        keep(*kept)

    # ---- 代码块 ----
    def _build_code_block(self):
        section = self.add_section("代码块", "标题靠右、复制按钮在左，代码保持从左到右")
        area = create_rtl_area(self)
        area_layout = vbox(margins=(0, 0, 0, 0), spacing=16)
        area.setLayout(area_layout)
        format_date_code = (
            "// تنسيق التاريخ للعرض في الواجهة\n"
            "export function formatDate(date: Date) {\n"
            '  return date.toLocaleDateString("en-US")\n'
            '  return date.toLocaleDateString("ar-SA")\n'
            "}\n"
        )
        diff_block = Shad.ShadCodeBlock(format_date_code, area)
        diff_block.setTitle("تنسيق التاريخ")
        diff_block.setTitleIcon(Icon.FileCode)
        diff_block.setLanguage("ts")
        diff_block.setLineNumbersVisible(True)
        diff_block.setLineVariant(2, Shad.ShadCodeBlockType.RemovedLine)
        diff_block.setLineVariant(3, Shad.ShadCodeBlockType.AddedLine)
        diff_block.setCopyButtonVisible(True)
        floating_block = Shad.ShadCodeBlock("$ pnpm build\n ✓ Compiled successfully in 4.2s\n", area)
        floating_block.setLanguage("bash")
        floating_block.setCopyButtonVisible(True)
        area_layout.addWidget(diff_block)
        area_layout.addWidget(floating_block)
        self.add_stretch_item(section, area)
        keep(diff_block, floating_block)

    # ---- 执行记录 ----
    def _build_trace(self):
        section = self.add_section("执行记录", "图标在右、描述在左，箭头朝左，详情区缩进在右")
        area = create_rtl_area(self)
        area_layout = vbox(margins=(0, 0, 0, 0))
        area.setLayout(area_layout)

        # 必须先挂到最终父级再往里添行，否则 reparent 会销毁已创建的行
        trace = Shad.ShadTrace(area)
        area_layout.addWidget(trace)
        turn = trace.addCollapsible(Icon.Terminal, "تم تشغيل أمرين، فشل أحدهما")
        turn.getTriggerLine().setStatus(Shad.ShadTraceType.Error)
        steps = Shad.ShadTrace(turn)
        turn.contentLayout().addWidget(steps)
        steps.addLine(Icon.CircleCheck, "تم تشغيل pnpm install").setDescription("9s")
        steps.addLine(Icon.CircleAlert, "فشل تشغيل pnpm lint").setStatus(Shad.ShadTraceType.Error)
        steps.addLine(Icon.LoaderCircle, "جارٍ تشغيل pnpm build").setStatus(Shad.ShadTraceType.Running)
        link = steps.addLine(Icon.Globe, "تثبيت Astro | docs.astro.build")
        link.setIndicatorIcon(Icon.ArrowUpRight)
        link.setUrl(QUrl("https://docs.astro.build/en/install-and-setup/"))
        turn.addText("تم تثبيت الحزم، لكن فحص الشيفرة فشل بسبب خطأ في الإعدادات.")
        turn.setExpanded(True)
        trace.addLine(Icon.FilePen, "تم تعديل components/login-form.tsx").setDescription("+12 −3")
        self.add_stretch_item(section, area)
        keep(trace, turn, steps, link)

    # ---- 标签页 ----
    def _build_tabs(self):
        section = self.add_section("标签页", "标签从右向左排列，纵向时标签栏位于右侧")
        area = create_rtl_area(self)
        area_layout = vbox(margins=(0, 0, 0, 0), spacing=16)
        area.setLayout(area_layout)

        tabs = Shad.ShadTabs(area)
        tabs.addTab(
            "الحساب",
            Shad.ShadCard("الحساب", "قم بإجراء تغييرات على حسابك هنا.", tabs),
        )
        tabs.addTab(
            "كلمة المرور",
            Shad.ShadCard("كلمة المرور", "قم بتغيير كلمة المرور الخاصة بك هنا.", tabs),
        )
        tabs.addTab(
            "الإشعارات",
            Shad.ShadCard("الإشعارات", "اختر طريقة تلقي الإشعارات.", tabs),
        )
        line_tabs = Shad.ShadTabs(area)
        line_tabs.setVariant(Shad.ShadTabsType.Variant.Line)
        line_tabs.addTab(Icon.AppWindow, "معاينة")
        line_tabs.addTab(Icon.Code, "الشيفرة")
        vertical_tabs = Shad.ShadTabs(area)
        vertical_tabs.setVariant(Shad.ShadTabsType.Variant.Line)
        vertical_tabs.setOrientation(Qt.Orientation.Vertical)
        for text in ("الحساب", "كلمة المرور", "الإشعارات"):
            vertical_tabs.addTab(text)
        # 第一个标签页占满整行，其余按内容宽度靠起始侧（AlignLeft 为逻辑对齐，RTL 下靠右）
        area_layout.addWidget(tabs)
        area_layout.addWidget(line_tabs, 0, Qt.AlignmentFlag.AlignLeft)
        area_layout.addWidget(vertical_tabs, 0, Qt.AlignmentFlag.AlignLeft)
        self.add_stretch_item(section, area)
        keep(tabs, line_tabs, vertical_tabs)

    # ---- 对话框 ----
    def _build_dialog(self):
        section = self.add_section("对话框", "跟随父组件方向，窗口按钮在左，标题与描述靠右")
        area = create_rtl_area(self)
        area_layout = vbox(margins=(0, 0, 0, 0))
        area.setLayout(area_layout)
        dialog_button = Shad.ShadButton("فتح الحوار", Variant.Outline, area)
        dialog_button.clicked.connect(
            lambda: self._open_rtl_dialog(dialog_button)
        )
        area_layout.addWidget(dialog_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.add_stretch_item(section, area)
        keep(dialog_button)

    def _open_rtl_dialog(self, parent):
        dialog = create_rtl_dialog(parent)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.open()

    # ---- 独立窗口 ----
    def _build_window(self):
        section = self.add_section("独立窗口", "标题栏镜像，窗口按钮在左，内容从右向左排列")
        area = create_rtl_area(self)
        area_layout = vbox(margins=(0, 0, 0, 0))
        area.setLayout(area_layout)
        widget_button = Shad.ShadButton("فتح النافذة", Variant.Outline, area)
        widget_button.clicked.connect(self._open_rtl_window)
        area_layout.addWidget(widget_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.add_stretch_item(section, area)
        keep(widget_button)

    def _open_rtl_window(self):
        # 独立窗口没有父组件，需要自己持有引用
        if self._rtl_window is None:
            self._rtl_window = create_rtl_window()
        window = self._rtl_window
        window.show()
        window.raise_()
        screen = window.screen()
        if screen is not None:
            geometry = screen.availableGeometry()
            window.move(
                geometry.center().x() - window.width() // 2,
                geometry.center().y() - window.height() // 2,
            )
        window.activateWindow()

    # ---- 加载指示 ----
    def _build_spinner(self):
        section = self.add_section("加载指示", "Spinner 在右、金额在左，旋转方向不变")
        area = create_rtl_area(self)
        area_layout = vbox(margins=(0, 0, 0, 0))
        area.setLayout(area_layout)
        payment_item = MutedItem(area)
        payment_title = Shad.ShadLabel("جاري معالجة الدفع...", payment_item)
        payment_font = payment_title.font()
        payment_font.setWeight(QFont.Weight.Medium)
        payment_title.setFont(payment_font)
        payment_amount = Shad.ShadLabel("١٠٠.٠٠ دولار", payment_item)
        spinner = Shad.ShadSpinner(payment_item)
        payment_item.item_layout().addWidget(spinner)
        payment_item.item_layout().addWidget(payment_title, 1)
        payment_item.item_layout().addWidget(payment_amount)
        area_layout.addWidget(payment_item)
        self.add_stretch_item(section, area)
        keep(payment_item, payment_title, payment_amount, spinner)

    # ---- 二维码 ----
    def _build_qr_code(self):
        section = self.add_section("二维码", "二维码不镜像，位于右侧，说明文字从右向左")
        area = create_rtl_area(self)
        area_layout = QHBoxLayout(area)
        area_layout.setContentsMargins(0, 0, 0, 0)
        area_layout.setSpacing(16)
        qr_code = Shad.ShadQrCode("ShadcnWidgetTools", area)
        qr_label = Shad.ShadLabel("امسح الرمز لعرض النص.", area)
        qr_label.setColorRole(ThemeColor.MutedForeground)
        area_layout.addWidget(qr_code)
        area_layout.addWidget(qr_label, 0, Qt.AlignmentFlag.AlignVCenter)
        area_layout.addStretch(1)
        self.add_stretch_item(section, area)
        keep(qr_code, qr_label, area_layout)

    # ---- 日期与时间选择 ----
    def _build_date_picker(self):
        section = self.add_section("日期与时间选择", "下拉箭头在左、浮层右对齐，日历从右向左排列")
        area = create_rtl_area(self)
        area_layout = QHBoxLayout(area)
        area_layout.setContentsMargins(0, 0, 0, 0)
        area_layout.setSpacing(16 - 2 * FOCUS_RING_WIDTH)
        date_picker = Shad.ShadDatePicker(area)
        date_picker.setLocale(QLocale(QLocale.Language.Arabic, QLocale.Country.SaudiArabia))
        date_picker.setPlaceholderText("اختر تاريخًا")
        date_picker.setChevronVisible(True)
        date_picker.setFixedWidth(RTL_DATE_PICKER_WIDTH)
        # 时间选择：触发框镜像（时钟图标在右、下拉箭头在左），面板中的列仍按「时 分 秒」从左到右
        time_picker = Shad.ShadTimePicker(area)
        time_picker.setPlaceholderText("اختر وقتًا")
        time_picker.setClockIconVisible(True)
        time_picker.setChevronVisible(True)
        time_picker.setFixedWidth(RTL_TIME_PICKER_WIDTH)
        area_layout.addWidget(date_picker)
        area_layout.addWidget(time_picker)
        area_layout.addStretch(1)
        self.add_stretch_item(section, area)
        keep(date_picker, time_picker, area_layout)

    # ---- 侧栏 ----
    def _build_sidebar(self):
        section = self.add_section("侧栏", "侧栏位于右侧，徽章、操作按钮与箭头在左侧")
        area = create_rtl_area(self)
        area_layout = vbox(margins=(0, 0, 0, 0))
        area.setLayout(area_layout)

        sidebar_layout = Shad.ShadSidebarLayout(area)
        sidebar_layout.setFixedHeight(RTL_SIDEBAR_HEIGHT)
        sidebar_layout.setShortcutEnabled(False)
        sidebar = Shad.ShadSidebar(sidebar_layout)
        sidebar.setCollapsible(Shad.ShadSidebarType.Collapsible.Icon)
        group = sidebar.addGroup("المنصة")
        playground = group.addItem(Icon.SquareTerminal, "ساحة التجربة")
        playground.addSubItem("السجل")
        playground.addSubItem("المفضلة")
        playground.setSubMenuExpanded(True)
        models_button = group.addItem(Icon.Bot, "النماذج")
        models_button.setBadgeText("٣")
        docs_button = group.addItem(Icon.BookOpen, "التوثيق")
        docs_button.setActionIcon(Icon.Ellipsis)
        sidebar_layout.setSidebar(sidebar)

        content = QWidget(sidebar_layout)
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(16, 16, 16, 16)
        trigger = Shad.ShadSidebarTrigger(sidebar, content)
        content_layout.addWidget(trigger, 0, Qt.AlignmentFlag.AlignTop)
        content_layout.addStretch(1)
        sidebar_layout.setContentWidget(content)
        area_layout.addWidget(sidebar_layout)
        self.add_stretch_item(section, area)
        keep(sidebar_layout, sidebar, content, content_layout, trigger, playground,
             models_button, docs_button)
