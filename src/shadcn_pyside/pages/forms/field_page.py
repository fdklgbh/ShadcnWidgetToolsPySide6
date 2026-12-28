"""表单项页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/FieldPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, hbox

Shad = load()

F = Shad.ShadFieldType

# max-w-md 与 max-w-sm
WIDE_FORM_WIDTH = 448
NARROW_FORM_WIDTH = 384
# 嵌套在分组中的表单项组 gap-4，复选框组 gap-3
NESTED_GROUP_SPACING = 16
CHECKBOX_GROUP_SPACING = 12
MIN_PASSWORD_LENGTH = 8


def _create_input(placeholder, parent=None):
    """对应 createInput：只设置占位文字。"""
    widget = Shad.ShadInput(parent)
    widget.setPlaceholderText(placeholder)
    return widget


def _create_combo_box(placeholder, items, parent=None):
    """对应 createComboBox：填选项、不选中，显示占位文字。"""
    widget = Shad.ShadComboBox(parent)
    widget.addItems(items)
    widget.setCurrentIndex(-1)
    widget.setPlaceholderText(placeholder)
    return widget


def _create_checkbox_field(label, checked, parent=None):
    """对应 createCheckboxField：横排、控件在起始侧的复选框表单项。"""
    checkbox = Shad.ShadCheckbox(parent)
    checkbox.setChecked(checked)
    field = Shad.ShadField("", checkbox, parent)
    field.setOrientation(F.Orientation.Horizontal)
    field.setControlPosition(F.ControlPosition.Start)
    field.setLabel(label)
    return field


def _create_row(widgets, parent=None):
    """对应 createRow：横排等宽、顶部对齐，对应 grid grid-cols-*。

    parent 必须给出：ShadFieldGroup::addWidget 由 C++ 调用 setParent，PySide 不会
    转移所有权，python 包装对象被回收时会连带删除 C++ 控件。
    """
    row = QWidget(parent)
    layout = hbox(margins=(0, 0, 0, 0), spacing=16)
    row.setLayout(layout)
    for widget in widgets:
        layout.addWidget(widget, 1, Qt.AlignmentFlag.AlignTop)
    return row


class FieldPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "表单项",
            "ShadField / ShadFieldSet / ShadFieldGroup：把标签、控件、说明与错误信息组合成表单项。",
            parent,
        )

        # 基础用法：付款表单
        payment_section = self.add_section("基础用法", "多个字段集纵向排列，组之间用分隔线隔开")
        payment_form = Shad.ShadFieldGroup(self)
        payment_form.setFixedWidth(WIDE_FORM_WIDTH)

        payment_set = Shad.ShadFieldSet(payment_form)
        payment_set.setLegend("付款方式")
        payment_set.setDescription("所有交易均已加密，安全可靠。")

        payment_fields = Shad.ShadFieldGroup(payment_set)
        card_name_field = Shad.ShadField("", _create_input("张三", payment_fields), payment_fields)
        card_name_field.setLabel("持卡人姓名")
        payment_fields.addWidget(card_name_field)

        card_number_field = Shad.ShadField(
            "", _create_input("1234 5678 9012 3456", payment_fields), payment_fields
        )
        card_number_field.setLabel("卡号")
        card_number_field.setDescription("请输入 16 位卡号。")
        payment_fields.addWidget(card_number_field)

        months = ["%02d" % month for month in range(1, 13)]
        years = ["2025", "2026", "2027", "2028", "2029", "2030"]
        month_field = Shad.ShadField(
            "", _create_combo_box("MM", months, payment_fields), payment_fields
        )
        year_field = Shad.ShadField(
            "", _create_combo_box("YYYY", years, payment_fields), payment_fields
        )
        month_field.setLabel("月份")
        year_field.setLabel("年份")
        cvv_field = Shad.ShadField("CVV", _create_input("123", payment_fields), payment_fields)
        payment_fields.addWidget(_create_row([month_field, year_field, cvv_field], payment_fields))
        payment_set.addWidget(payment_fields)
        payment_form.addWidget(payment_set)
        payment_form.addSeparator()

        billing_set = Shad.ShadFieldSet(payment_form)
        billing_set.setLegend("账单地址")
        billing_set.setDescription("与付款方式关联的账单地址。")
        billing_set.addWidget(_create_checkbox_field("与收货地址相同", True, billing_set))
        payment_form.addWidget(billing_set)

        comment_set = Shad.ShadFieldSet(payment_form)
        comment_textarea = Shad.ShadTextarea(comment_set)
        comment_field = Shad.ShadField("", comment_textarea, comment_set)
        comment_textarea.setPlaceholderText("添加其他备注")
        comment_field.setLabel("备注")
        comment_set.addWidget(comment_field)
        payment_form.addWidget(comment_set)

        payment_buttons = QWidget(payment_form)
        payment_buttons_layout = hbox(margins=(0, 0, 0, 0), spacing=8)
        payment_buttons.setLayout(payment_buttons_layout)
        payment_submit_button = Shad.ShadButton(payment_buttons)
        payment_submit_button.setText("提交")
        payment_cancel_button = Shad.ShadButton("", Shad.ShadButtonType.Variant.Outline, payment_buttons)
        payment_cancel_button.setText("取消")
        payment_buttons_layout.addWidget(payment_submit_button)
        payment_buttons_layout.addWidget(payment_cancel_button)
        payment_buttons_layout.addStretch(1)
        payment_form.addWidget(payment_buttons)
        self.add_item(payment_section, payment_form)

        # 输入框
        input_section = self.add_section("输入框", "在控件下方显示说明文字")
        input_group = Shad.ShadFieldGroup(self)
        input_group.setFixedWidth(NARROW_FORM_WIDTH)
        username_field = Shad.ShadField(
            "", _create_input("ShadcnWidgetTools", input_group), input_group
        )
        username_field.setLabel("用户名")
        username_field.setDescription("请选择一个唯一的用户名。")
        password_input = _create_input("请输入密码", input_group)
        password_input.setTrailingAction(Shad.ShadInputType.TrailingAction.PasswordToggleAction)
        password_field = Shad.ShadField("", password_input, input_group)
        password_field.setLabel("密码")
        password_field.setDescription("至少 8 个字符。")
        input_group.addWidget(username_field)
        input_group.addWidget(password_field)
        self.add_item(input_section, input_group)

        # 多行输入
        textarea_section = self.add_section("多行输入", "控件为 ShadTextarea")
        feedback_textarea = Shad.ShadTextarea(self)
        feedback_textarea.setPlaceholderText("你的反馈能帮助我们改进……")
        feedback_field = Shad.ShadField("", feedback_textarea, self)
        feedback_field.setLabel("反馈")
        feedback_field.setDescription("告诉我们你的想法。")
        feedback_field.setFixedWidth(NARROW_FORM_WIDTH)
        self.add_item(textarea_section, feedback_field)

        # 下拉选择
        select_section = self.add_section("下拉选择", "控件为 ShadComboBox")
        department_combo_box = _create_combo_box(
            "选择部门", ["工程", "设计", "市场", "销售", "客服"], self
        )
        department_field = Shad.ShadField("", department_combo_box, self)
        department_field.setLabel("部门")
        department_field.setDescription("选择你所在的部门。")
        department_field.setFixedWidth(NARROW_FORM_WIDTH)
        self.add_item(select_section, department_field)

        # 滑块
        slider_section = self.add_section("滑块", "控件为范围滑块，说明文字随取值更新")
        price_slider = Shad.ShadSlider(Qt.Orientation.Horizontal, self)
        price_slider.setRange(0, 1000)
        price_slider.setSingleStep(10)
        price_slider.setRangeMode(True)
        price_slider.setRangeValues(200, 800)
        price_field = Shad.ShadField("", price_slider, self)
        price_field.setFixedWidth(NARROW_FORM_WIDTH)
        price_field.setLabel("价格范围")

        def update_price_description():
            price_field.setDescription(
                "预算范围：¥%d - ¥%d" % (price_slider.getLowerValue(), price_slider.value())
            )

        price_slider.rangeValuesChanged.connect(update_price_description)
        update_price_description()
        self.add_item(slider_section, price_field)

        # 分组
        field_set_section = self.add_section("分组", "把相关的表单项放在同一个标题下")
        address_set = Shad.ShadFieldSet(self)
        address_set.setFixedWidth(WIDE_FORM_WIDTH)
        address_set.setLegend("地址信息")
        address_set.setDescription("我们需要你的地址来配送订单。")
        address_fields = Shad.ShadFieldGroup(address_set)
        address_fields.setSpacing(NESTED_GROUP_SPACING)
        street_field = Shad.ShadField("", _create_input("人民路 123 号", address_fields), address_fields)
        street_field.setLabel("街道地址")
        city_field = Shad.ShadField("", _create_input("上海", address_fields), address_fields)
        city_field.setLabel("城市")
        zip_field = Shad.ShadField("", _create_input("200000", address_fields), address_fields)
        zip_field.setLabel("邮编")
        address_fields.addWidget(street_field)
        address_fields.addWidget(_create_row([city_field, zip_field], address_fields))
        address_set.addWidget(address_fields)
        self.add_item(field_set_section, address_set)

        # 复选框
        checkbox_section = self.add_section("复选框", "横排，复选框位于起始侧")
        checkbox_form = Shad.ShadFieldGroup(self)
        checkbox_form.setFixedWidth(NARROW_FORM_WIDTH)
        desktop_set = Shad.ShadFieldSet(checkbox_form)
        desktop_set.setLegend("在桌面上显示这些项目")
        desktop_set.setDescription("选择要在桌面上显示的项目。")
        desktop_set.setLegendVariant(F.LegendVariant.Label)
        desktop_items = Shad.ShadFieldGroup(desktop_set)
        desktop_items.setSpacing(CHECKBOX_GROUP_SPACING)
        desktop_items.addWidget(_create_checkbox_field("硬盘", True, desktop_items))
        desktop_items.addWidget(_create_checkbox_field("外置磁盘", True, desktop_items))
        desktop_items.addWidget(_create_checkbox_field("CD、DVD 与 iPod", False, desktop_items))
        desktop_items.addWidget(_create_checkbox_field("已连接的服务器", False, desktop_items))
        desktop_set.addWidget(desktop_items)
        checkbox_form.addWidget(desktop_set)
        checkbox_form.addSeparator()
        sync_field = _create_checkbox_field("同步桌面与文稿文件夹", True, checkbox_form)
        sync_field.setDescription("桌面与文稿文件夹会同步到云端，可以在其他设备上访问。")
        checkbox_form.addWidget(sync_field)
        self.add_item(checkbox_section, checkbox_form)

        # 单选组
        radio_section = self.add_section("单选组", "ShadFieldSet 中直接放 ShadRadioGroup")
        plan_set = Shad.ShadFieldSet(self)
        plan_set.setLegendVariant(F.LegendVariant.Label)
        plan_set.setFixedWidth(NARROW_FORM_WIDTH)
        plan_set.setLegend("订阅方案")
        plan_set.setDescription("年付与终身方案可享受大幅折扣。")
        plan_group = Shad.ShadRadioGroup(plan_set)
        monthly_plan = plan_group.addItem("")
        yearly_plan = plan_group.addItem("")
        lifetime_plan = plan_group.addItem("")
        monthly_plan.setText("月付（¥9/月）")
        yearly_plan.setText("年付（¥99/年）")
        lifetime_plan.setText("终身（¥299）")
        plan_group.setCurrentIndex(0)
        plan_set.addWidget(plan_group)
        self.add_item(radio_section, plan_set)

        # 开关
        switch_section = self.add_section("开关", "横排，开关位于结束侧")
        mfa_field = Shad.ShadField(self)
        mfa_switch = Shad.ShadSwitch(parent=mfa_field)
        mfa_field.setControl(mfa_switch)
        mfa_field.setOrientation(F.Orientation.Horizontal)
        mfa_field.setLabel("多重身份验证")
        mfa_field.setDescription("开启后需要通过验证码或安全密钥完成登录。")
        mfa_field.setFixedWidth(WIDE_FORM_WIDTH)
        self.add_item(switch_section, mfa_field)

        # 选择卡片
        choice_section = self.add_section(
            "选择卡片", "setChoiceCard(true)：整个表单项为卡片，点击任意位置切换"
        )
        compute_set = Shad.ShadFieldSet(self)
        compute_set.setLegend("计算环境")
        compute_set.setDescription("选择集群的计算环境。")
        compute_set.setLegendVariant(F.LegendVariant.Label)
        compute_set.setFixedWidth(WIDE_FORM_WIDTH)
        compute_set.contentLayout().setSpacing(12)
        compute_buttons = QButtonGroup(compute_set)
        choice_demos = [
            ("Kubernetes", "在 Kubernetes 集群上运行 GPU 工作负载。"),
            ("虚拟机", "使用虚拟机集群运行 GPU 工作负载（即将推出）。"),
        ]
        for index, (title, description) in enumerate(choice_demos):
            radio = Shad.ShadRadioButton(compute_set)
            compute_buttons.addButton(radio)
            radio.setChecked(index == 0)
            choice_field = Shad.ShadField("", radio, compute_set)
            choice_field.setOrientation(F.Orientation.Horizontal)
            choice_field.setLabel(title)
            choice_field.setDescription(description)
            choice_field.setChoiceCard(True)
            compute_set.addWidget(choice_field)
        self.add_item(choice_section, compute_set)

        # 字段组与分隔线
        group_section = self.add_section("字段组与分隔线", "在两组之间插入分隔线，可以带文字")
        notification_form = Shad.ShadFieldGroup(self)
        notification_form.setFixedWidth(NARROW_FORM_WIDTH)
        notification_demos = [
            ("回复与评论", "选择接收回复与评论通知的方式。"),
            ("任务", "选择接收任务通知的方式。"),
        ]
        for index, (legend, description) in enumerate(notification_demos):
            notification_set = Shad.ShadFieldSet(notification_form)
            notification_set.setLegend(legend)
            notification_set.setDescription(description)
            notification_set.setLegendVariant(F.LegendVariant.Label)
            options = Shad.ShadFieldGroup(notification_set)
            options.setSpacing(CHECKBOX_GROUP_SPACING)
            options.addWidget(_create_checkbox_field("推送通知", True, options))
            options.addWidget(_create_checkbox_field("邮件通知", False, options))
            notification_set.addWidget(options)
            if index > 0:
                separator = notification_form.addSeparator()
                separator.setText("以及")
            notification_form.addWidget(notification_set)
        self.add_item(group_section, notification_form)

        # 三种方向
        orientation_section = self.add_section(
            "三种方向", "竖排、横排，以及按宽度自动切换的响应式"
        )
        vertical_field = Shad.ShadField("", _create_input("请输入姓名", self), self)
        vertical_field.setLabel("姓名")
        vertical_field.setDescription("Vertical：标签、控件、说明依次排列。")
        vertical_field.setFixedWidth(NARROW_FORM_WIDTH)

        horizontal_field = Shad.ShadField("", _create_input("请输入姓名", self), self)
        horizontal_field.setLabel("姓名")
        horizontal_field.setOrientation(F.Orientation.Horizontal)
        horizontal_field.setDescription("Horizontal：文字与控件并排。")
        horizontal_field.setFixedWidth(560)

        wide_responsive_field = Shad.ShadField("", _create_input("请输入姓名", self), self)
        wide_responsive_field.setLabel("姓名")
        wide_responsive_field.setOrientation(F.Orientation.Responsive)
        wide_responsive_field.setDescription("Responsive，宽度 560：横排。")
        wide_responsive_field.setFixedWidth(560)

        narrow_responsive_field = Shad.ShadField("", _create_input("请输入姓名", self), self)
        narrow_responsive_field.setLabel("姓名")
        narrow_responsive_field.setOrientation(F.Orientation.Responsive)
        narrow_responsive_field.setDescription("Responsive，宽度 320：竖排。")
        narrow_responsive_field.setFixedWidth(320)

        for field in (
            vertical_field,
            horizontal_field,
            wide_responsive_field,
            narrow_responsive_field,
        ):
            self.add_item(orientation_section, field)

        # 校验与错误
        validation_section = self.add_section("校验与错误", "出错时标签与控件变色，并显示错误信息")
        validation_form = Shad.ShadFieldGroup(self)
        validation_form.setFixedWidth(NARROW_FORM_WIDTH)
        name_input = _create_input("ShadcnWidgetTools", validation_form)
        name_field = Shad.ShadField("", name_input, validation_form)
        name_field.setLabel("用户名")
        secret_input = _create_input("请输入密码", validation_form)
        secret_input.setTrailingAction(Shad.ShadInputType.TrailingAction.PasswordToggleAction)
        secret_field = Shad.ShadField("", secret_input, validation_form)
        secret_field.setLabel("密码")
        secret_field.setDescription("至少 8 个字符，且包含数字。")

        validation_buttons = QWidget(validation_form)
        validation_buttons_layout = hbox(margins=(0, 0, 0, 0))
        validation_buttons.setLayout(validation_buttons_layout)
        submit_button = Shad.ShadButton(validation_buttons)
        submit_button.setText("提交")
        result_label = Shad.ShadLabel(validation_buttons)
        result_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        validation_buttons_layout.addWidget(submit_button)
        validation_buttons_layout.addWidget(result_label, 1)

        validation_form.addWidget(name_field)
        validation_form.addWidget(secret_field)
        validation_form.addWidget(validation_buttons)

        validation = {"submitted": False, "name_valid": True, "password_empty": False,
                      "password_short": False, "has_digit": True}

        def show_validation():
            """按最近一次提交的校验结果显示错误与结果文字，未提交时不显示。"""
            if not validation["submitted"]:
                return
            name_field.setInvalid(not validation["name_valid"])
            name_field.setError("" if validation["name_valid"] else "请输入用户名。")
            password_errors = []
            if validation["password_empty"]:
                password_errors.append("请输入密码。")
            else:
                if validation["password_short"]:
                    password_errors.append("密码至少需要 8 个字符。")
                if not validation["has_digit"]:
                    password_errors.append("密码需要包含至少一个数字。")
            secret_field.setInvalid(bool(password_errors))
            secret_field.setErrors(password_errors)
            result_label.setText(
                "提交成功。" if validation["name_valid"] and not password_errors else ""
            )

        def submit():
            password = secret_input.text()
            validation["submitted"] = True
            validation["name_valid"] = bool(name_input.text().strip())
            validation["password_empty"] = not password
            validation["password_short"] = len(password) < MIN_PASSWORD_LENGTH
            validation["has_digit"] = any(character.isdigit() for character in password)
            show_validation()

        submit_button.clicked.connect(submit)
        self.add_item(validation_section, validation_form)
