"""提示页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/AlertPage.cpp。"""

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QSizePolicy

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

Icon = Shad.ShadIconType.IconName
# C++ 的 ShadIconType::None（值为 0）在 Python 里不能用 None 这个名字，改用枚举转换。
NO_ICON = Icon(0)
Variant = Shad.ShadAlertType.Variant


def _create_alert(icon, title, description, variant, parent):
    alert = Shad.ShadAlert(icon, title, description, variant, parent)
    alert.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    return alert


class AlertPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "提示",
            "ShadAlert：带图标、标题与描述的提示，右上角可放操作组件。",
            parent,
        )

        basic_card = self.add_section("基础用法", "图标可选，图标与标题同色")
        self.add_stretch_item(
            basic_card,
            _create_alert(
                Icon.CircleCheck,
                "Payment successful",
                "Your payment of $29.99 has been processed. A receipt has been sent to your email address.",
                Variant.Default,
                self,
            ),
        )
        self.add_stretch_item(
            basic_card,
            _create_alert(
                Icon.Info,
                "New feature available",
                "We've added dark mode support. You can enable it in your account settings.",
                Variant.Default,
                self,
            ),
        )

        destructive_card = self.add_section("危险样式", "标题、图标与描述使用危险色")
        self.add_stretch_item(
            destructive_card,
            _create_alert(
                Icon.CircleAlert,
                "Payment failed",
                "Your payment could not be processed. Please check your payment method and try again.",
                Variant.Destructive,
                self,
            ),
        )

        action_card = self.add_section("操作", "setAction：在右上角放置操作组件")
        action_alert = _create_alert(
            NO_ICON,
            "Dark mode is now available",
            "Enable it under your profile settings to get started.",
            Variant.Default,
            self,
        )
        enable_button = Shad.ShadButton("Enable", Shad.ShadButtonType.Variant.Default)
        enable_button.setButtonSize(Shad.ShadButtonType.Size.Small)
        action_alert.setAction(enable_button)
        self.add_stretch_item(action_card, action_alert)

        color_card = self.add_section(
            "自定义颜色", "setCustomColors：按亮色与暗色主题分别设置颜色"
        )
        color_alert = _create_alert(
            Icon.TriangleAlert,
            "Your subscription will expire in 3 days.",
            "Renew now to avoid service interruption or upgrade to a paid plan to continue using the service.",
            Variant.Default,
            self,
        )
        color_alert.setCustomColors(
            Shad.ShadThemeType.ThemeMode.Light,
            QColor(0xFF, 0xFB, 0xEB),
            QColor(0xFE, 0xE6, 0x85),
            QColor(0x7B, 0x33, 0x06),
        )
        color_alert.setCustomColors(
            Shad.ShadThemeType.ThemeMode.Dark,
            QColor(0x46, 0x19, 0x01),
            QColor(0x7B, 0x33, 0x06),
            QColor(0xFF, 0xFB, 0xEB),
        )
        self.add_stretch_item(color_card, color_alert)
