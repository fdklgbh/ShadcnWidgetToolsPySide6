"""分页页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/PaginationPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage, keep

Shad = load()

TOTAL_ROWS = 237
ROWS_COMBO_WIDTH = 80


def create_muted_text(text, parent):
    label = Shad.ShadLabel(text, parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


def create_page_label(pagination, parent):
    """显示当前页的文字，随分页变化。"""
    label = create_muted_text("", parent)

    def update_text(*_args):
        label.setText("第 %d / %d 页" % (pagination.getCurrentPage(), pagination.getPageCount()))

    pagination.currentPageChanged.connect(update_text)
    update_text()
    return label


def page_count_for(rows_per_page):
    return (TOTAL_ROWS + rows_per_page - 1) // rows_per_page


class PaginationPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "分页",
            "ShadPagination：带上一页、页码与下一页的分页，支持输入页码跳转。",
            parent,
        )

        basic_card = self.add_section("基础用法", "页数较多时中间显示省略号，当前页为描边样式")
        basic_pagination = Shad.ShadPagination(20, self)
        basic_pagination.setCurrentPage(5)
        self.add_stretch_item(basic_card, basic_pagination)
        self.add_item(basic_card, create_page_label(basic_pagination, self))

        simple_card = self.add_section("简单", "setNavigationVisible(false)：只显示页码")
        simple_pagination = Shad.ShadPagination(5, self)
        simple_pagination.setNavigationVisible(False)
        simple_pagination.setCurrentPage(2)
        self.add_stretch_item(simple_card, simple_pagination)
        self.add_item(simple_card, create_page_label(simple_pagination, self))

        rows_card = self.add_section(
            "每页行数", "只显示上一页与下一页，切换每页行数后重新计算页数"
        )
        rows_bar = QWidget(self)
        rows_layout = QHBoxLayout(rows_bar)
        rows_layout.setContentsMargins(0, 0, 0, 0)
        rows_layout.setSpacing(8 - FOCUS_RING_WIDTH)
        rows_label = Shad.ShadLabel("每页行数", rows_bar)
        rows_combo = Shad.ShadComboBox(rows_bar)
        rows_combo.addItems(["10", "25", "50", "100"])
        rows_combo.setCurrentIndex(1)
        rows_combo.setFixedWidth(ROWS_COMBO_WIDTH + 2 * FOCUS_RING_WIDTH)
        rows_pagination = Shad.ShadPagination(page_count_for(25), rows_bar)
        rows_pagination.setPageButtonsVisible(False)
        rows_pagination.setAlignment(Qt.AlignmentFlag.AlignRight)
        rows_layout.addWidget(rows_label)
        rows_layout.addWidget(rows_combo)
        rows_layout.addWidget(rows_pagination, 1)
        keep(rows_layout)

        rows_result = create_muted_text("", self)

        def update_rows_result(*_args):
            rows_per_page = int(rows_combo.currentText())
            first = (rows_pagination.getCurrentPage() - 1) * rows_per_page + 1
            last = min(TOTAL_ROWS, first + rows_per_page - 1)
            rows_result.setText("第 %d - %d 条，共 %d 条" % (first, last, TOTAL_ROWS))

        def on_rows_changed(*_args):
            rows_pagination.setPageCount(page_count_for(int(rows_combo.currentText())))
            rows_pagination.setCurrentPage(1)
            update_rows_result()

        rows_combo.currentIndexChanged.connect(on_rows_changed)
        rows_pagination.currentPageChanged.connect(update_rows_result)
        update_rows_result()
        self.add_stretch_item(rows_card, rows_bar)
        self.add_item(rows_card, rows_result)

        jump_card = self.add_section(
            "页码跳转", "setJumpVisible(true)：输入页码后按 Enter 跳转，超出范围时显示错误态"
        )
        jump_pagination = Shad.ShadPagination(50, self)
        jump_pagination.setJumpVisible(True)
        self.add_stretch_item(jump_card, jump_pagination)
        self.add_item(jump_card, create_page_label(jump_pagination, self))

        icon_card = self.add_section(
            "只显示图标", "setNavigationTextVisible(false)：上一页与下一页只显示箭头"
        )
        icon_pagination = Shad.ShadPagination(10, self)
        icon_pagination.setNavigationTextVisible(False)
        icon_pagination.setCurrentPage(3)
        self.add_stretch_item(icon_card, icon_pagination)

        rtl_card = self.add_section("RTL", "从右到左时整体镜像，箭头方向翻转")
        rtl_pagination = Shad.ShadPagination(20, self)
        rtl_pagination.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        rtl_pagination.setCurrentPage(10)
        rtl_pagination.setJumpVisible(True)
        self.add_stretch_item(rtl_card, rtl_pagination)
