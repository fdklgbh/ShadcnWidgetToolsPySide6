"""下拉选择页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ComboBoxPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QStandardItemModel

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

# 触发框宽度（含左右各 3px 焦点环边距）
COMBO_BOX_WIDTH = 246
# 列表分隔符
LIST_SEPARATOR = "、"

Size = Shad.ShadComboBoxType.Size
SelectionMode = Shad.ShadComboBoxType.SelectionMode

FRUITS = ["Apple", "Banana", "Blueberry", "Grapes", "Pineapple"]

FRAMEWORKS = [
    "Next.js",
    "SvelteKit",
    "Nuxt.js",
    "Remix",
    "Astro",
    "Angular",
    "Vue.js",
    "React Router",
    "Solid Start",
    "Qwik City",
    "Gatsby",
    "Ember.js",
]

CITIES = [
    "New York",
    "Los Angeles",
    "Chicago",
    "San Francisco",
    "Seattle",
    "Boston",
    "Houston",
    "Miami",
    "Austin",
    "Las Vegas",
    "Singapore",
    "Bangkok",
    "Kuala Lumpur",
    "Jakarta",
    "Manila",
    "Ho Chi Minh City",
    "Hanoi",
    "Phnom Penh",
    "Yangon",
    "Chiang Mai",
]

# 选项文字前加国旗 Emoji，由系统的彩色 Emoji 字体绘制
TIMEZONES = [
    "🇹🇼 Taipei (UTC+8)",
    "🇯🇵 Tokyo (UTC+9)",
    "🇰🇷 Seoul (UTC+9)",
    "🇬🇧 London (UTC+0)",
    "🇫🇷 Paris (UTC+1)",
    "🇺🇸 New York (UTC-5)",
    "🇺🇸 Los Angeles (UTC-8)",
]


def _create_combo_box(placeholder, items, parent):
    combo_box = Shad.ShadComboBox(parent)
    combo_box.setPlaceholderText(placeholder)
    combo_box.addItems(items)
    # 默认不选中，显示占位文字
    combo_box.setCurrentIndex(-1)
    combo_box.setFixedWidth(COMBO_BOX_WIDTH)
    return combo_box


def _set_item_enabled(combo_box, row, is_enabled):
    model = combo_box.model()
    if not isinstance(model, QStandardItemModel):
        return
    item = model.item(row)
    if item is None:
        return
    flags = item.flags()
    if is_enabled:
        item.setFlags(flags | Qt.ItemFlag.ItemIsEnabled)
    else:
        item.setFlags(flags & ~Qt.ItemFlag.ItemIsEnabled)


class ComboBoxPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "下拉选择",
            "ShadComboBox：下拉选择组件，开启搜索后可模糊过滤选项。",
            parent,
        )

        # 基础用法
        basic_card = self.add_section(
            "基础用法", "点击或用键盘打开，直接输入文字可跳到匹配项"
        )
        fruit_combo_box = _create_combo_box("选择水果", FRUITS, self)
        fruit_label = Shad.ShadLabel(self)
        fruit_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_fruit_label(*args):
            text = fruit_combo_box.currentText()
            if not text:
                fruit_label.setText("当前选择: 无")
            else:
                fruit_label.setText("当前选择: " + text)

        fruit_combo_box.currentTextChanged.connect(update_fruit_label)
        self.add_row(basic_card, [fruit_combo_box, fruit_label])
        update_fruit_label()

        # 尺寸
        size_card = self.add_section("尺寸", "Medium 与 Small 两种尺寸")
        medium_combo_box = _create_combo_box("Medium", FRUITS, self)
        small_combo_box = _create_combo_box("Small", FRUITS, self)
        small_combo_box.setComboBoxSize(Size.Small)
        self.add_row(size_card, [medium_combo_box, small_combo_box])

        # 搜索
        search_card = self.add_section(
            "搜索", "开启搜索后按模糊匹配过滤，并按相关度排序"
        )
        framework_combo_box = _create_combo_box("选择框架", FRAMEWORKS, self)
        framework_combo_box.setSearchEnabled(True)
        framework_combo_box.setSearchPlaceholderText("搜索框架...")
        framework_combo_box.setEmptyText("没有找到框架")
        city_combo_box = _create_combo_box("选择城市", CITIES, self)
        city_combo_box.setSearchEnabled(True)
        city_combo_box.setSearchPlaceholderText("搜索城市...")
        self.add_row(search_card, [framework_combo_box, city_combo_box])

        # 多选
        multi_card = self.add_section(
            "多选", "每项带复选框可多选，已选项以徽章显示"
        )
        fruit_multi_combo_box = _create_combo_box("选择水果", FRUITS, self)
        fruit_multi_combo_box.setSelectionMode(SelectionMode.MultiSelection)
        fruit_multi_combo_box.setCheckedRows([0, 2])
        framework_multi_combo_box = _create_combo_box("选择框架", FRAMEWORKS, self)
        framework_multi_combo_box.setSelectionMode(SelectionMode.MultiSelection)
        framework_multi_combo_box.setSearchEnabled(True)
        framework_multi_combo_box.setSearchPlaceholderText("搜索框架...")
        multi_label = Shad.ShadLabel(self)
        multi_label.setColorRole(Shad.ShadThemeType.MutedForeground)

        def update_multi_label(*args):
            fruit_text = LIST_SEPARATOR.join(fruit_multi_combo_box.getCheckedTexts())
            framework_text = LIST_SEPARATOR.join(
                framework_multi_combo_box.getCheckedTexts()
            )
            multi_label.setText(
                "水果: {}    框架: {}".format(
                    fruit_text if fruit_text else "无",
                    framework_text if framework_text else "无",
                )
            )

        fruit_multi_combo_box.checkedRowsChanged.connect(update_multi_label)
        framework_multi_combo_box.checkedRowsChanged.connect(update_multi_label)
        self.add_row(multi_card, [fruit_multi_combo_box, framework_multi_combo_box])
        self.add_item(multi_card, multi_label)
        update_multi_label()

        # 分隔线与禁用项
        separator_card = self.add_section(
            "分隔线与禁用项", "插入分隔线，禁用的选项不能选择"
        )
        timezone_combo_box = _create_combo_box("选择时区", TIMEZONES, self)
        timezone_combo_box.insertSeparator(5)
        timezone_combo_box.insertSeparator(3)
        # 两条分隔线都插在 Seoul 之后，它仍位于第 2 行
        _set_item_enabled(timezone_combo_box, 2, False)
        self.add_row(separator_card, [timezone_combo_box])

        # 状态
        state_card = self.add_section(
            "状态", "错误态边框为危险色，禁用后半透明"
        )
        invalid_combo_box = _create_combo_box("必填项", FRUITS, self)
        invalid_combo_box.setInvalid(True)
        disabled_combo_box = _create_combo_box("禁用", FRUITS, self)
        disabled_combo_box.setCurrentIndex(0)
        disabled_combo_box.setEnabled(False)
        self.add_row(state_card, [invalid_combo_box, disabled_combo_box])
