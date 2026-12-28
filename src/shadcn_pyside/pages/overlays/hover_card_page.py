"""悬停卡片页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/HoverCardPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, hbox, vbox

Shad = load()

# w-80
PROFILE_CARD_WIDTH = 320
HINT_CARD_WIDTH = 200


def _create_label(text, pixel_size, weight, color_role, parent):
    """文字标签：指定字号、字重、颜色，并自动换行。"""
    label = Shad.ShadLabel(parent)
    label.setText(text)
    label_font = label.font()
    label_font.setPixelSize(pixel_size)
    label_font.setWeight(weight)
    label.setFont(label_font)
    label.setColorRole(color_role)
    label.setWordWrap(True)
    return label


def _create_profile(parent):
    """@nextjs 的资料卡内容：头像 + 名称 + 简介 + 加入时间。"""
    theme = Shad.ShadThemeType
    profile = QWidget(parent)
    avatar = Shad.ShadAvatar(profile)
    avatar.setFallbackText("VC")

    name_label = _create_label(
        "@nextjs", 14, QFont.Weight.DemiBold, theme.PopoverForeground, profile
    )
    description_label = _create_label(
        "React 框架，由 @vercel 创建并维护。",
        14,
        QFont.Weight.Normal,
        theme.PopoverForeground,
        profile,
    )
    # 加入时间前缀的日历图标由 ShadIcon::glyph 生成，绑定里没有 ShadIcon 类，无法绘制
    joined_label = _create_label(
        "2021 年 12 月加入",
        12,
        QFont.Weight.Normal,
        theme.MutedForeground,
        profile,
    )
    joined_label.setWordWrap(False)

    joined_layout = hbox([], spacing=8, margins=(0, 4, 0, 0))
    joined_layout.addWidget(joined_label, 1)
    text_layout = vbox(
        [name_label, description_label, joined_layout],
        spacing=4,
        margins=(0, 0, 0, 0),
    )
    main_layout = hbox([], spacing=16, margins=(0, 0, 0, 0))
    main_layout.addWidget(avatar, 0, Qt.AlignmentFlag.AlignTop)
    main_layout.addLayout(text_layout, 1)
    profile.setLayout(main_layout)
    return profile


class HoverCardPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("悬停卡片", "ShadHoverCard：悬停时显示的卡片。", parent)
        placement = Shad.ShadPlacementType
        variant = Shad.ShadButtonType.Variant

        # 基础用法
        basic_card = self.add_section("基础用法", "悬停后显示")
        profile_button = Shad.ShadButton("@nextjs", variant.Link, self)
        profile_card = Shad.ShadHoverCard(self)
        profile_card.setContentWidth(PROFILE_CARD_WIDTH)
        profile_card.contentLayout().addWidget(_create_profile(profile_card))
        profile_card.setTrigger(profile_button)
        self.add_row(basic_card, [profile_button])

        # 方向
        side_card = self.add_section("方向", "四个方向")
        options = [
            ("上方", placement.Top),
            ("右侧", placement.Right),
            ("下方", placement.Bottom),
            ("左侧", placement.Left),
        ]
        side_buttons = []
        for text, side in options:
            button = Shad.ShadButton("", variant.Outline, self)
            button.setText(text)
            card = Shad.ShadHoverCard(self)
            card.setContentWidth(HINT_CARD_WIDTH)
            card.setSide(side)
            card.setOpenDelay(200)
            card.contentLayout().addWidget(
                _create_label(
                    "显示在" + text,
                    14,
                    QFont.Weight.Normal,
                    Shad.ShadThemeType.PopoverForeground,
                    card,
                )
            )
            card.setTrigger(button)
            side_buttons.append(button)
        self.add_row(side_card, side_buttons)
