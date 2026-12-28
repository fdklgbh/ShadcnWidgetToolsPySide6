"""加载指示页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/SpinnerPage.cpp。"""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, hbox, keep, vbox
from shadcn_pyside.pages.example import ExamplePage
from shadcn_pyside.pages.muted_item import MutedItem

Shad = load()

INPUT_GROUP_WIDTH = 448
EMPTY_MEDIA_SIZE = 40
SIZE_GAP = 24

BtnVariant = Shad.ShadButtonType.Variant
BtnSize = Shad.ShadButtonType.Size
BadgeVariant = Shad.ShadBadgeType.Variant
Icon = Shad.ShadIconType.IconName
Position = Shad.ShadInputGroupType.AddonPosition


class EmptyMedia(QWidget):
    """空状态的图标框：bg-muted rounded-lg，中间放一个 Spinner。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._theme = Shad.ShadTheme.getInstance()
        self.setFixedSize(EMPTY_MEDIA_SIZE, EMPTY_MEDIA_SIZE)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(Shad.ShadSpinner(self), 0, Qt.AlignmentFlag.AlignCenter)
        keep(layout)
        self._theme.themeChanged.connect(self.update)

    def paintEvent(self, event):
        radius = self._theme.getRadius(Shad.ShadThemeType.Large)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._theme.getColor(Shad.ShadThemeType.Muted))
        painter.drawRoundedRect(QRectF(self.rect()), radius, radius)


def _create_label(text, pixel_size, weight, parent):
    label = Shad.ShadLabel(parent)
    label.setText(text)
    font = label.font()
    font.setPixelSize(pixel_size)
    font.setWeight(weight)
    label.setFont(font)
    return label


def _create_loading_button(text, variant, parent):
    button = Shad.ShadButton("", variant, parent)
    button.setText(text)
    button.setButtonSize(BtnSize.Small)
    button.setLoading(True)
    button.setEnabled(False)
    return button


def _create_loading_badge(text, variant, parent):
    badge = Shad.ShadBadge("", variant, parent)
    badge.setText(text)
    badge.setShadIcon(Icon.LoaderCircle)
    return badge


class SpinnerPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "加载指示",
            "ShadSpinner：表示正在加载的旋转图标，按钮、徽章与输入组中同样可用。",
            parent,
        )

        basic_card = self.add_section("基础用法", "匀速旋转，隐藏时暂停，显示后继续")
        payment_item = MutedItem(self)
        payment_title = _create_label("正在处理付款...", 14, QFont.Weight.Medium, payment_item)
        payment_amount = Shad.ShadLabel("¥100.00", payment_item)
        item_layout = payment_item.item_layout()
        item_layout.addWidget(Shad.ShadSpinner(payment_item))
        item_layout.addWidget(payment_title, 1)
        item_layout.addWidget(payment_amount)
        self.add_stretch_item(basic_card, payment_item)

        size_card = self.add_section("尺寸", "setSpinnerSize：设置不同的图标尺寸")
        size_row = QWidget(self)
        size_layout = QHBoxLayout(size_row)
        size_layout.setContentsMargins(0, 0, 0, 0)
        size_layout.setSpacing(SIZE_GAP)
        for size in (12, 16, 24, 32):
            spinner = Shad.ShadSpinner(size_row)
            spinner.setSpinnerSize(size)
            size_layout.addWidget(spinner, 0, Qt.AlignmentFlag.AlignVCenter)
        size_layout.addStretch(1)
        keep(size_layout)
        self.add_item(size_card, size_row)

        custom_card = self.add_section("自定义", "更换图标与颜色，或停止旋转")
        loader_spinner = Shad.ShadSpinner(self)
        loader_spinner.setShadIcon(Icon.Loader)
        muted_spinner = Shad.ShadSpinner(self)
        muted_spinner.setColorRole(Shad.ShadThemeType.MutedForeground)
        destructive_spinner = Shad.ShadSpinner(self)
        destructive_spinner.setColorRole(Shad.ShadThemeType.Destructive)
        custom_color_spinner = Shad.ShadSpinner(self)
        custom_color_spinner.setColor(QColor(59, 130, 246))
        toggle_spinner = Shad.ShadSpinner(self)
        toggle_button = Shad.ShadButton("", BtnVariant.Outline, self)
        toggle_button.setButtonSize(BtnSize.Small)
        toggle_button.setText("暂停")

        def on_toggle():
            toggle_spinner.setRunning(not toggle_spinner.isRunning())
            toggle_button.setText("暂停" if toggle_spinner.isRunning() else "继续")

        toggle_button.clicked.connect(on_toggle)
        self.add_row(
            custom_card,
            [
                loader_spinner,
                muted_spinner,
                destructive_spinner,
                custom_color_spinner,
                toggle_spinner,
                toggle_button,
            ],
        )

        button_card = self.add_section("按钮", "setLoading：在按钮图标位置显示加载动画")
        self.add_row(
            button_card,
            [
                _create_loading_button("加载中...", BtnVariant.Default, self),
                _create_loading_button("请稍候", BtnVariant.Outline, self),
                _create_loading_button("处理中", BtnVariant.Secondary, self),
            ],
        )

        badge_card = self.add_section("徽章", "徽章中的加载图标在可见时自动旋转")
        self.add_row(
            badge_card,
            [
                _create_loading_badge("同步中", BadgeVariant.Default, self),
                _create_loading_badge("更新中", BadgeVariant.Secondary, self),
                _create_loading_badge("处理中", BadgeVariant.Outline, self),
            ],
        )

        input_group_card = self.add_section(
            "输入组", "把 Spinner 放进输入组的附加区"
        )
        input_group_column = QWidget(self)
        input_group_layout = QVBoxLayout(input_group_column)
        input_group_layout.setContentsMargins(0, 0, 0, 0)
        input_group_layout.setSpacing(16 - 2 * FOCUS_RING_WIDTH)

        message_group = Shad.ShadInputGroup(input_group_column)
        message_group.setFixedWidth(INPUT_GROUP_WIDTH)
        message_group.getInput().setPlaceholderText("发送消息...")
        message_group.getInput().setEnabled(False)
        message_spinner = Shad.ShadSpinner(message_group)
        message_spinner.setColorRole(Shad.ShadThemeType.MutedForeground)
        message_group.addWidget(Position.InlineEnd, message_spinner)

        validate_group = Shad.ShadInputGroup(
            Shad.ShadInputGroupType.PlainText, input_group_column
        )
        validate_group.setFixedWidth(INPUT_GROUP_WIDTH)
        validate_group.getTextarea().setPlaceholderText("发送消息...")
        validate_group.getTextarea().setEnabled(False)
        validate_spinner = Shad.ShadSpinner(validate_group)
        validate_spinner.setColorRole(Shad.ShadThemeType.MutedForeground)
        validate_group.addWidget(Position.BlockEnd, validate_spinner)
        validate_text = validate_group.addText(Position.BlockEnd, "正在验证...")
        keep(validate_text)
        validate_group.addStretch(Position.BlockEnd)
        send_button = validate_group.addButton(
            Position.BlockEnd, "", Icon.ArrowUp, BtnSize.IconExtraSmall
        )
        send_button.setVariant(BtnVariant.Default)
        send_button.setToolTip("发送")

        input_group_layout.addWidget(message_group)
        input_group_layout.addWidget(validate_group)
        keep(input_group_layout)
        self.add_item(input_group_card, input_group_column)

        empty_card = self.add_section("空状态", "用现有组件组合出加载中的空状态")
        empty_area = QWidget(self)
        empty_layout = QVBoxLayout(empty_area)
        empty_layout.setContentsMargins(0, 24, 0, 24)
        empty_layout.setSpacing(8)
        empty_title = _create_label("正在处理你的请求", 18, QFont.Weight.Medium, empty_area)
        empty_title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        empty_description = _create_label(
            "请稍候，我们正在处理你的请求，请不要刷新页面。",
            14,
            QFont.Weight.Normal,
            empty_area,
        )
        empty_description.setColorRole(Shad.ShadThemeType.MutedForeground)
        empty_description.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        empty_description.setWordWrap(True)
        cancel_button = Shad.ShadButton("取消", BtnVariant.Outline, empty_area)
        cancel_button.setButtonSize(BtnSize.Small)
        empty_layout.addWidget(EmptyMedia(empty_area), 0, Qt.AlignmentFlag.AlignHCenter)
        empty_layout.addSpacing(8)
        empty_layout.addWidget(empty_title)
        empty_layout.addWidget(empty_description)
        empty_layout.addSpacing(16 - FOCUS_RING_WIDTH)
        empty_layout.addWidget(cancel_button, 0, Qt.AlignmentFlag.AlignHCenter)
        keep(empty_layout)
        self.add_stretch_item(empty_card, empty_area)
