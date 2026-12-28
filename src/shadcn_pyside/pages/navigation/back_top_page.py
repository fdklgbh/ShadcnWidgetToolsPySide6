"""回到顶部页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/BackTopPage.cpp。"""

from PySide6.QtWidgets import QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

LIST_HEIGHT = 280
ROW_COUNT = 30
SKELETON_HEIGHT = 16
PAGE_SKELETON_COUNT = 24
LIST_VISIBILITY_HEIGHT = 200
LIST_OFFSET = 16


def create_muted_label(parent, text=""):
    label = Shad.ShadLabel(text, parent)
    label.setWordWrap(True)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    font = label.font()
    font.setWeight(font.weight().__class__.Normal)
    label.setFont(font)
    return label


class BackTopPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "回到顶部",
            "ShadBackTop：滚动一段距离后在右下角出现的圆形按钮，点击平滑滚动到顶部。",
            parent,
        )

        page_card = self.add_section(
            "基础用法", "ShadBackTop(this) 绑定整个示例页：向下滚动 400px 后右下角出现按钮"
        )
        page_label = create_muted_label(
            self, "继续向下滚动页面，按钮出现后点击回到顶部；动画期间手动滚动会中断动画。"
        )
        self.add_stretch_item(page_card, page_label)
        Shad.ShadBackTop(self)

        list_card = self.add_section(
            "滚动区域",
            "绑定任意 QAbstractScrollArea；setVisibilityHeight(200) 与 setOffset(16) 调整出现时机与位置",
        )
        list_area = Shad.ShadScrollArea(self)
        list_area.setFixedHeight(LIST_HEIGHT)
        list_content = QWidget()
        list_layout = QVBoxLayout(list_content)
        list_layout.setContentsMargins(0, 0, 0, 0)
        list_layout.setSpacing(12)
        for row in range(1, ROW_COUNT + 1):
            list_layout.addWidget(create_muted_label(list_content, "第 %d 行" % row))
        list_area.setWidget(list_content)
        list_back_top = Shad.ShadBackTop(list_area)
        list_back_top.setVisibilityHeight(LIST_VISIBILITY_HEIGHT)
        list_back_top.setOffset(LIST_OFFSET)
        self.add_stretch_item(list_card, list_area)
        keep(list_content, list_layout, list_area, list_back_top)

        filler_card = self.add_section("占位内容", "用于撑开页面高度")
        for _ in range(PAGE_SKELETON_COUNT):
            skeleton = Shad.ShadSkeleton(self)
            skeleton.setFixedHeight(SKELETON_HEIGHT)
            self.add_stretch_item(filler_card, skeleton)
