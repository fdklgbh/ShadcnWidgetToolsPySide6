"""锚点页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/AnchorPage.cpp。"""

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

ANCHOR_WIDTH = 180
DOCUMENT_HEIGHT = 320
HEADING_FONT_SIZE = 16
SUBHEADING_FONT_SIZE = 14
PARAGRAPH_FONT_SIZE = 14
PARAGRAPH_COUNT = 3
SECTION_SPACING = 12
PAGE_OFFSET = 16

HEADINGS = (
    ("安装", 0),
    ("使用 FetchContent", 1),
    ("使用 find_package", 1),
    ("主题", 0),
    ("国际化", 0),
    ("常见问题", 0),
)

PARAGRAPH_TEXT = "这是一段占位文字，用于撑开内容的高度，便于观察滚动时当前链接的变化。"


def create_label(pixel_size, weight, color_role, parent):
    label = Shad.ShadLabel(parent)
    label.setWordWrap(True)
    label.setColorRole(color_role)
    font = label.font()
    font.setPixelSize(pixel_size)
    font.setWeight(weight)
    label.setFont(font)
    return label


class AnchorPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "锚点",
            "ShadAnchor：页面内的目录导航，点击平滑滚动到对应位置，滚动时自动高亮当前链接。",
            parent,
        )

        basic_card = self.add_section(
            "基础用法",
            "addLink 添加链接，level 设置缩进；在右侧滚动区域中滚动，左侧自动切换当前链接",
        )
        basic_row = QWidget(self)
        basic_layout = QHBoxLayout(basic_row)
        basic_layout.setContentsMargins(0, 0, 0, 0)
        basic_layout.setSpacing(16)
        document_anchor = Shad.ShadAnchor(basic_row)
        document_anchor.setFixedWidth(ANCHOR_WIDTH)

        document_area = Shad.ShadScrollArea(basic_row)
        document_area.setFixedHeight(DOCUMENT_HEIGHT)
        document = QWidget()
        document_layout = QVBoxLayout(document)
        document_layout.setContentsMargins(0, 0, 16, 0)
        document_layout.setSpacing(SECTION_SPACING)
        for title, level in HEADINGS:
            heading_label = create_label(
                HEADING_FONT_SIZE if level == 0 else SUBHEADING_FONT_SIZE,
                QFont.Weight.DemiBold,
                Shad.ShadThemeType.Foreground,
                document,
            )
            heading_label.setText(title)
            document_layout.addWidget(heading_label)
            link_index = document_anchor.addLink("", heading_label, level)
            document_anchor.setLinkTitle(link_index, title)
            for _ in range(PARAGRAPH_COUNT):
                document_layout.addWidget(
                    create_label(
                        PARAGRAPH_FONT_SIZE,
                        QFont.Weight.Normal,
                        Shad.ShadThemeType.MutedForeground,
                        document,
                    )
                )
                document_layout.itemAt(document_layout.count() - 1).widget().setText(PARAGRAPH_TEXT)
        document_layout.addStretch(1)
        document_area.setWidget(document)
        document_anchor.setScrollArea(document_area)
        basic_layout.addWidget(document_anchor, 0, Qt_AlignTop())
        basic_layout.addWidget(document_area, 1)
        keep(basic_layout, document, document_layout, document_area)
        self.add_stretch_item(basic_card, basic_row)

        current_label = Shad.ShadLabel(self)
        current_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_current(*_args):
            index = document_anchor.getCurrentIndex()
            if index < 0:
                current_label.setText("当前链接: 无")
            else:
                current_label.setText("当前链接: %s" % document_anchor.getLinkTitle(index))

        document_anchor.currentIndexChanged.connect(update_current)
        update_current()
        self.add_item(basic_card, current_label)

        page_card = self.add_section(
            "页面导航",
            "setScrollArea 绑定整个示例页，setOffset(16) 让区块顶部与页面顶部保留 16px",
        )
        page_anchor = Shad.ShadAnchor(self)
        page_anchor.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        page_anchor.setOffset(PAGE_OFFSET)
        self.add_item(page_card, page_anchor)

        offset_card = self.add_section(
            "滚动偏移",
            "offset 同时决定判断当前链接的位置：区块顶部越过可视区顶部加 offset 的位置即视为进入该区块",
        )
        offset_label = create_label(
            PARAGRAPH_FONT_SIZE, QFont.Weight.Normal, Shad.ShadThemeType.MutedForeground, self
        )
        offset_label.setText("滚动到底部后，最后几个区块无法再到达顶部，此时切换到最后一个可见的链接。")
        self.add_stretch_item(offset_card, offset_label)

        basic_link = page_anchor.addLink("", basic_card)
        page_link = page_anchor.addLink("", page_card)
        offset_link = page_anchor.addLink("", offset_card)
        page_anchor.setLinkTitle(basic_link, "基础用法")
        page_anchor.setLinkTitle(page_link, "页面导航")
        page_anchor.setLinkTitle(offset_link, "滚动偏移")
        page_anchor.setScrollArea(self)


def Qt_AlignTop():
    from PySide6.QtCore import Qt

    return Qt.AlignmentFlag.AlignTop
