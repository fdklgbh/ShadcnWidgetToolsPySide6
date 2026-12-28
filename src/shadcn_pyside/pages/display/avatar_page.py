"""头像页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/AvatarPage.cpp。"""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

Size = Shad.ShadAvatarType.Size
Icon = Shad.ShadIconType.IconName
Variant = Shad.ShadButtonType.Variant
ButtonSize = Shad.ShadButtonType.Size

# 生成图片的边长，头像按屏幕缩放比例从中缩小
kPhotoSize = 160
# 下拉菜单示例中按钮主体与头像之间的焦点环边距
kButtonFocusMargin = 3


class PhotoStyle:
    """示例用的人物头像：按两种颜色生成渐变背景与简化的人像剪影。"""

    def __init__(self, fallback, top, bottom):
        self.fallback = fallback
        self.top = top
        self.bottom = bottom


kPhotoStyles = (
    PhotoStyle("CN", QColor(0x60, 0xA5, 0xFA), QColor(0x1E, 0x3A, 0x8A)),
    PhotoStyle("LR", QColor(0xF9, 0xA8, 0xD4), QColor(0x9D, 0x17, 0x4D)),
    PhotoStyle("ER", QColor(0x86, 0xEF, 0xAC), QColor(0x16, 0x65, 0x34)),
)


def create_photo(style):
    photo = QPixmap(kPhotoSize, kPhotoSize)
    photo.fill(Qt.GlobalColor.transparent)
    painter = QPainter(photo)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    gradient = QLinearGradient(QPointF(0, 0), QPointF(kPhotoSize, kPhotoSize))
    gradient.setColorAt(0.0, style.top)
    gradient.setColorAt(1.0, style.bottom)
    painter.fillRect(photo.rect(), gradient)
    # 头部与肩膀
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 255, 255, 200))
    painter.drawEllipse(
        QRectF(kPhotoSize * 0.32, kPhotoSize * 0.2, kPhotoSize * 0.36, kPhotoSize * 0.36)
    )
    painter.drawEllipse(
        QRectF(kPhotoSize * 0.14, kPhotoSize * 0.62, kPhotoSize * 0.72, kPhotoSize * 0.6)
    )
    painter.end()
    return photo


def create_avatar(style_index, with_image, size, parent):
    style = kPhotoStyles[style_index]
    avatar = Shad.ShadAvatar(style.fallback, parent)
    avatar.setAvatarSize(size)
    if with_image:
        avatar.setImage(create_photo(style))
    return avatar


def create_size_row(style_index, with_image, parent):
    """三种尺寸各一个头像，按 sm / default / lg 顺序。"""
    return [create_avatar(style_index, with_image, size, parent) for size in (Size.Small, Size.Medium, Size.Large)]


def create_group(size, is_grayscale, parent):
    """包含三个头像的头像组。"""
    group = Shad.ShadAvatarGroup(parent)
    group.setAvatarSize(size)
    for index in range(len(kPhotoStyles)):
        avatar = create_avatar(index, True, size, group)
        avatar.setGrayscale(is_grayscale)
        group.addAvatar(avatar)
    return group


class AvatarPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "头像",
            "ShadAvatar / ShadAvatarGroup：圆形头像，图片不可用时显示后备文字，支持徽章与头像组。",
            parent,
        )

        # 基础用法：图片、后备文字、加载失败与后备图标
        basic_card = self.add_section("基础用法", "图片、后备文字、加载失败与后备图标")
        missing_avatar = Shad.ShadAvatar("ER", self)
        missing_avatar.setImagePath("not-exist/avatar.png")
        icon_avatar = Shad.ShadAvatar(self)
        icon_avatar.setFallbackIcon(Icon.User)
        self.add_row(
            basic_card,
            [
                create_avatar(0, True, Size.Medium, self),
                create_avatar(0, False, Size.Medium, self),
                missing_avatar,
                icon_avatar,
            ],
        )

        # 尺寸
        size_card = self.add_section("尺寸", "setAvatarSize：小、中、大三种尺寸")
        self.add_row(size_card, create_size_row(0, True, self))
        self.add_row(size_card, create_size_row(0, False, self))

        # 徽章
        badge_card = self.add_section("徽章", "setBadgeVisible：显示徽章圆点，可改颜色表示在线")
        theme = Shad.ShadTheme.getInstance()
        for with_image in (True, False):
            row = create_size_row(1, with_image, self)
            for avatar in row:
                avatar.setBadgeVisible(True)
            if with_image:
                # 对应 bg-green-600 dark:bg-green-800
                online_avatar = create_avatar(2, True, Size.Medium, self)
                online_avatar.setBadgeVisible(True)
                self._online_avatar = online_avatar
                self._theme = theme
                # 用本页的绑定方法接收全局主题信号；页面销毁后 Qt 自动断开连接。
                theme.themeChanged.connect(self._update_online_color)
                self._update_online_color()
                row.append(online_avatar)
            self.add_row(badge_card, row)

        # 带图标的徽章
        badge_icon_card = self.add_section(
            "带图标的徽章", "setBadgeIcon：在徽章中显示图标，小尺寸不显示"
        )
        for with_image in (True, False):
            row = create_size_row(2, with_image, self)
            for avatar in row:
                avatar.setBadgeVisible(True)
                avatar.setBadgeIcon(Icon.Plus if with_image else Icon.Check)
            self.add_row(badge_icon_card, row)

        # 头像组
        group_card = self.add_section("头像组", "多个头像重叠排列，组内尺寸统一")
        groups = []
        count_groups = []
        icon_groups = []
        for size in (Size.Small, Size.Medium, Size.Large):
            groups.append(create_group(size, False, self))
            count_group = create_group(size, False, self)
            count_group.setCountText("+3")
            count_groups.append(count_group)
            # 第三组的图片为灰度，对应 className="grayscale"
            icon_group = create_group(size, size == Size.Large, self)
            icon_group.setCountIcon(Icon.Plus)
            icon_groups.append(icon_group)
        self.add_row(group_card, groups)

        count_card = self.add_section("带数量的头像组", "setCountText：在头像组末尾显示计数")
        self.add_row(count_card, count_groups)

        icon_count_card = self.add_section(
            "带图标的头像组", "setCountIcon：在头像组末尾显示图标"
        )
        self.add_row(icon_count_card, icon_groups)

        # 下拉菜单：头像作为触发按钮的内容
        dropdown_card = self.add_section("下拉菜单", "把头像放进圆形按钮，点击弹出下拉菜单")
        trigger_button = Shad.ShadButton(self)
        trigger_button.setVariant(Variant.Ghost)
        trigger_button.setButtonSize(ButtonSize.Icon)
        trigger_button.setRoundedFull(True)
        trigger_avatar = create_avatar(0, True, Size.Medium, trigger_button)
        # 头像不接收鼠标事件，点击交给按钮；按钮主体 36px，头像组件 36px，与按钮主体重合
        trigger_avatar.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        trigger_avatar.move(kButtonFocusMargin, kButtonFocusMargin)
        account_menu = Shad.ShadDropdownMenu(trigger_button)
        profile_action = account_menu.addItem("个人资料", Icon.User)
        billing_action = account_menu.addItem("账单", Icon.CreditCard)
        settings_action = account_menu.addItem("设置", Icon.Settings)
        account_menu.addSeparator()
        logout_action = account_menu.addItem("退出登录", Icon.LogOut)
        account_menu.setItemDestructive(logout_action, True)
        keep(profile_action, billing_action, settings_action, logout_action)
        trigger_button.setAccessibleName("账户菜单")
        trigger_button.clicked.connect(
            lambda: account_menu.popup(trigger_button, Qt.AlignmentFlag.AlignRight)
        )
        self.add_row(dropdown_card, [trigger_button])

        # RTL：徽章位于左下角，头像组从右向右排列
        rtl_card = self.add_section("RTL", "从右到左布局下徽章与头像组镜像")
        rtl_container = QWidget(self)
        rtl_container.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        rtl_layout = QHBoxLayout(rtl_container)
        rtl_layout.setContentsMargins(0, 0, 0, 0)
        rtl_layout.setSpacing(16)
        rtl_avatar = create_avatar(1, True, Size.Large, rtl_container)
        rtl_avatar.setBadgeVisible(True)
        rtl_group = create_group(Size.Medium, False, rtl_container)
        # 阿拉伯-印度数字 ٣
        rtl_group.setCountText("+" + chr(0x0663))
        rtl_layout.addWidget(rtl_avatar)
        rtl_layout.addWidget(rtl_group)
        rtl_layout.addStretch(1)
        keep(rtl_layout)
        self.add_item(rtl_card, rtl_container)

    def _update_online_color(self):
        self._online_avatar.setBadgeColor(
            QColor(0x16, 0x65, 0x34) if self._theme.isDark() else QColor(0x16, 0xA3, 0x4A)
        )
