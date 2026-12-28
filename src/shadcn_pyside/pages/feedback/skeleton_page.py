"""骨架屏页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/SkeletonPage.cpp。"""

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

AVATAR_SIZE = 48
LINE_HEIGHT = 16
LONG_LINE_WIDTH = 250
SHORT_LINE_WIDTH = 200
IMAGE_HEIGHT = 125
AVATAR_GAP = 16
LINE_GAP = 8
IMAGE_GAP = 12


def _create_lines(parent):
    lines = QWidget(parent)
    layout = QVBoxLayout(lines)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(LINE_GAP)
    layout.addWidget(Shad.ShadSkeleton(QSize(LONG_LINE_WIDTH, LINE_HEIGHT), lines))
    layout.addWidget(Shad.ShadSkeleton(QSize(SHORT_LINE_WIDTH, LINE_HEIGHT), lines))
    keep(layout)
    return lines


class SkeletonPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "骨架屏",
            "ShadSkeleton：内容加载完成前的占位，全部骨架屏的脉冲动画保持同步。",
            parent,
        )

        basic_card = self.add_section("基础用法", "setCircular(true) 作为头像占位，其余为文字占位")
        basic_row = QWidget(self)
        basic_layout = QHBoxLayout(basic_row)
        basic_layout.setContentsMargins(0, 0, 0, 0)
        basic_layout.setSpacing(AVATAR_GAP)
        avatar = Shad.ShadSkeleton(QSize(AVATAR_SIZE, AVATAR_SIZE), basic_row)
        avatar.setCircular(True)
        basic_layout.addWidget(avatar, 0, Qt.AlignmentFlag.AlignVCenter)
        basic_layout.addWidget(_create_lines(basic_row), 0, Qt.AlignmentFlag.AlignVCenter)
        basic_layout.addStretch(1)
        keep(basic_layout)
        self.add_item(basic_card, basic_row)

        card_card = self.add_section("卡片", "setRadius 设置圆角，图片占位使用 rounded-xl")
        card_column = QWidget(self)
        card_layout = QVBoxLayout(card_column)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(IMAGE_GAP)
        image = Shad.ShadSkeleton(QSize(LONG_LINE_WIDTH, IMAGE_HEIGHT), card_column)
        image.setRadius(
            Shad.ShadTheme.getInstance().getRadius(Shad.ShadThemeType.ExtraLarge)
        )
        card_layout.addWidget(image)
        card_layout.addWidget(_create_lines(card_column))
        keep(card_layout)
        self.add_item(card_card, card_column)

        animation_card = self.add_section(
            "动画", "setAnimated(false) 关闭脉冲动画，显示为静止的色块"
        )
        animation_switch = Shad.ShadSwitch(self)
        animation_switch.setChecked(True)
        animation_switch.setText("脉冲动画")
        animation_column = QWidget(self)
        animation_layout = QVBoxLayout(animation_column)
        animation_layout.setContentsMargins(0, 0, 0, 0)
        animation_layout.setSpacing(LINE_GAP)
        skeletons = []
        for _index in range(3):
            skeleton = Shad.ShadSkeleton(animation_column)
            animation_layout.addWidget(skeleton)
            skeletons.append(skeleton)

        def on_toggled(checked):
            for skeleton in skeletons:
                skeleton.setAnimated(checked)

        animation_switch.toggled.connect(on_toggled)
        keep(animation_layout)
        self.add_item(animation_card, animation_switch)
        self.add_stretch_item(animation_card, animation_column)
