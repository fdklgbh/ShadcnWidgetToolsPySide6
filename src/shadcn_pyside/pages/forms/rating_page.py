"""评分页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/RatingPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()


def _create_muted_text(text, parent):
    """对应 createMutedText：muted 色的说明文字。"""
    label = Shad.ShadLabel(parent)
    label.setText(text)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


class RatingPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "评分",
            "ShadRating：星级评分，悬停时预览，点击设置评分，支持只读与自定义外观。",
            parent,
        )

        # 基础用法：显示当前评分
        basic_card = self.add_section("基础用法", "悬停预览，点击设置评分")
        basic_rating = Shad.ShadRating(self)
        basic_rating.setRating(3)
        basic_label = _create_muted_text("", self)

        def update_basic_label():
            basic_label.setText("当前评分：%d / 5" % basic_rating.getRating())

        basic_rating.ratingChanged.connect(update_basic_label)
        update_basic_label()
        self.add_row(basic_card, [basic_rating, basic_label])

        # 只读与禁用
        read_only_card = self.add_section("只读与禁用", "只读时仅显示评分，禁用时整体半透明")
        read_only_rating = Shad.ShadRating(self)
        read_only_rating.setRating(4)
        read_only_rating.setReadOnly(True)
        disabled_rating = Shad.ShadRating(self)
        disabled_rating.setRating(2)
        disabled_rating.setEnabled(False)
        self.add_row(read_only_card, [read_only_rating, disabled_rating])

        # 数量与尺寸
        size_card = self.add_section("数量与尺寸", "设置星星的数量、大小与间距")
        small_rating = Shad.ShadRating(self)
        small_rating.setStarSize(16)
        small_rating.setSpacing(2)
        small_rating.setRating(3)
        ten_rating = Shad.ShadRating(self)
        ten_rating.setMaximum(10)
        ten_rating.setRating(7)
        large_rating = Shad.ShadRating(self)
        large_rating.setStarSize(32)
        large_rating.setSpacing(6)
        large_rating.setMaximum(3)
        large_rating.setRating(2)
        self.add_item(size_card, small_rating)
        self.add_item(size_card, ten_rating)
        self.add_item(size_card, large_rating)

        # 自定义颜色
        color_card = self.add_section("自定义颜色", "setActiveColor：修改选中星星的颜色")
        amber_rating = Shad.ShadRating(self)
        amber_rating.setActiveColor(QColor(0xFB, 0xBF, 0x24))
        amber_rating.setRating(4)
        red_rating = Shad.ShadRating(self)
        red_rating.setActiveColor(QColor(0xEF, 0x44, 0x44))
        red_rating.setRating(5)
        self.add_row(color_card, [amber_rating, red_rating])

        # 键盘与 RTL
        keyboard_card = self.add_section("键盘与 RTL", "键盘调整评分，以及从右到左布局")
        keyboard_rating = Shad.ShadRating(self)
        keyboard_rating.setRating(2)
        rtl_rating = Shad.ShadRating(self)
        rtl_rating.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        rtl_rating.setRating(2)
        self.add_row(keyboard_card, [keyboard_rating, rtl_rating])
