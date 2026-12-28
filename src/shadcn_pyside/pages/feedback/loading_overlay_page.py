"""加载遮罩页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/LoadingOverlayPage.cpp。"""

from PySide6.QtCore import QTimer

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

CARD_WIDTH = 360
LONG_LOAD_MS = 2000
SHORT_LOAD_MS = 100
DELAY_MS = 300
SKELETON_COUNT = 4
SKELETON_HEIGHT = 16


def _create_target_card(title, description, parent):
    card = Shad.ShadCard(parent)
    card.setFixedWidth(CARD_WIDTH)
    card.setTitle(title)
    card.setDescription(description)
    return card


def _create_overlay(card):
    overlay = Shad.ShadLoadingOverlay(card)
    overlay.setRadius(Shad.ShadTheme.getInstance().getRadius(Shad.ShadThemeType.ExtraLarge))
    return overlay


def _load_for(overlay, duration_ms):
    overlay.start()
    QTimer.singleShot(duration_ms, overlay.stop)


class LoadingOverlayPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "加载遮罩",
            "ShadLoadingOverlay：盖在任意组件上的加载遮罩，居中显示转圈与文字，加载期间被盖住的组件不响应操作。",
            parent,
        )

        basic_card = self.add_section(
            "基础用法",
            "ShadLoadingOverlay(target) 绑定目标组件，start() 与 stop() 控制显示；点击保存后表单被遮住 2 秒",
        )
        form_card = _create_target_card("个人资料", "修改后点击保存", self)
        name_input = Shad.ShadInput(form_card)
        name_input.setPlaceholderText("姓名")
        email_input = Shad.ShadInput(form_card)
        email_input.setPlaceholderText("邮箱")
        save_button = Shad.ShadButton(form_card)
        save_button.setText("保存")
        form_card.contentLayout().addWidget(name_input)
        form_card.contentLayout().addWidget(email_input)
        form_card.contentLayout().addWidget(save_button)
        form_overlay = _create_overlay(form_card)
        save_button.clicked.connect(lambda: _load_for(form_overlay, LONG_LOAD_MS))
        self.add_item(basic_card, form_card)

        text_card = self.add_section(
            "文字与延迟",
            "setText 设置转圈下方的文字；setDelay(300) 在加载超过 300ms 时才显示，避免短暂的加载造成闪烁",
        )
        list_card = _create_target_card("数据列表", "加载很快结束时不会出现遮罩", self)
        for _index in range(SKELETON_COUNT):
            skeleton = Shad.ShadSkeleton(list_card)
            skeleton.setFixedHeight(SKELETON_HEIGHT)
            list_card.contentLayout().addWidget(skeleton)
        list_overlay = _create_overlay(list_card)
        list_overlay.setDelay(DELAY_MS)
        list_overlay.setText("正在加载数据...")
        short_button = Shad.ShadButton(self)
        short_button.setVariant(Shad.ShadButtonType.Variant.Outline)
        short_button.setText("加载 100 毫秒")
        short_button.clicked.connect(lambda: _load_for(list_overlay, SHORT_LOAD_MS))
        long_button = Shad.ShadButton(self)
        long_button.setVariant(Shad.ShadButtonType.Variant.Outline)
        long_button.setText("加载 2 秒")
        long_button.clicked.connect(lambda: _load_for(list_overlay, LONG_LOAD_MS))
        self.add_row(text_card, [short_button, long_button])
        self.add_item(text_card, list_card)
