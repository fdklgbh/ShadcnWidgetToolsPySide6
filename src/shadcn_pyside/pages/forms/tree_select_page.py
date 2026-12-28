"""树形选择页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TreeSelectPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

TREE_SELECT_WIDTH = 246
# 多选触发框更宽，能显示更多徽章
MULTI_TREE_SELECT_WIDTH = 326


def _add_region(tree_select, text, parent):
    """添加一个地区节点。"""
    item = tree_select.addItem("", parent)
    item.setText(text)
    return item


def _fill_regions(tree_select):
    """三级地区示例数据，返回后面要用到的节点。"""
    north = _add_region(tree_select, "北部", None)
    taipei = _add_region(tree_select, "台北市", north)
    _add_region(tree_select, "中正区", taipei)
    daan = _add_region(tree_select, "大安区", taipei)
    _add_region(tree_select, "信义区", taipei)
    new_taipei = _add_region(tree_select, "新北市", north)
    _add_region(tree_select, "板桥区", new_taipei)
    _add_region(tree_select, "淡水区", new_taipei)
    _add_region(tree_select, "三重区", new_taipei)
    central = _add_region(tree_select, "中部", None)
    taichung = _add_region(tree_select, "台中市", central)
    xitun = _add_region(tree_select, "西屯区", taichung)
    _add_region(tree_select, "北屯区", taichung)
    changhua = _add_region(tree_select, "彰化县", central)
    _add_region(tree_select, "彰化市", changhua)
    _add_region(tree_select, "鹿港镇", changhua)
    south = _add_region(tree_select, "南部", None)
    kaohsiung = _add_region(tree_select, "高雄市", south)
    _add_region(tree_select, "苓雅区", kaohsiung)
    _add_region(tree_select, "左营区", kaohsiung)
    return {"taipei": taipei, "daan": daan, "xitun": xitun}


def _create_tree_select(mode, placeholder, width, parent):
    tree_select = Shad.ShadTreeSelect(mode, parent)
    tree_select.setPlaceholderText(placeholder)
    tree_select.setFixedWidth(width)
    return tree_select


def _create_value_label(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


def _bind_current_label(tree_select, label):
    """单选的当前值标签。"""

    def update_label():
        text = tree_select.getCurrentText()
        label.setText("当前选择: " + text if text else "当前选择: 无")

    tree_select.currentIndexChanged.connect(update_label)
    update_label()


def _bind_checked_label(tree_select, label, name):
    """多选的勾选结果标签，name 为策略名称。"""

    def update_label():
        text = "、".join(tree_select.getCheckedTexts())
        label.setText(name + ": " + (text if text else "无"))

    tree_select.checkedIndexesChanged.connect(update_label)
    update_label()


class TreeSelectPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "树形选择",
            "ShadTreeSelect：在下拉的树中选择节点，支持单选、多选、父子勾选联动与搜索。",
            parent,
        )

        # 基础用法
        basic_card = self.add_section(
            "基础用法", "点击节点即选中并关闭弹出层，方向键导航，左右键折叠展开"
        )
        basic_tree_select = _create_tree_select(
            Shad.ShadComboBoxType.SelectionMode.SingleSelection,
            "选择地区",
            TREE_SELECT_WIDTH,
            self,
        )
        _fill_regions(basic_tree_select)
        basic_label = _create_value_label(self)
        _bind_current_label(basic_tree_select, basic_label)
        self.add_row(basic_card, [basic_tree_select, basic_label])

        # 只选叶子节点
        leaf_card = self.add_section(
            "只选叶子节点",
            "开启 leafOnly 后点击地区、县市只展开或折叠，触发框显示完整路径",
        )
        leaf_tree_select = _create_tree_select(
            Shad.ShadComboBoxType.SelectionMode.SingleSelection,
            "选择区县",
            TREE_SELECT_WIDTH,
            self,
        )
        leaf_items = _fill_regions(leaf_tree_select)
        leaf_tree_select.setLeafOnly(True)
        leaf_tree_select.setFullPathVisible(True)
        leaf_tree_select.setCurrentIndex(leaf_items["daan"].index())
        leaf_label = _create_value_label(self)
        _bind_current_label(leaf_tree_select, leaf_label)
        self.add_row(leaf_card, [leaf_tree_select, leaf_label])

        # 搜索
        search_card = self.add_section(
            "搜索", "按模糊匹配过滤，匹配节点的祖先自动展开，匹配节点的下级全部保留"
        )
        search_tree_select = _create_tree_select(
            Shad.ShadComboBoxType.SelectionMode.SingleSelection,
            "选择地区",
            TREE_SELECT_WIDTH,
            self,
        )
        _fill_regions(search_tree_select)
        search_tree_select.setSearchEnabled(True)
        search_tree_select.setSearchPlaceholderText("搜索地区...")
        search_tree_select.setEmptyText("没有找到地区")
        search_label = _create_value_label(self)
        _bind_current_label(search_tree_select, search_label)
        self.add_row(search_card, [search_tree_select, search_label])

        # 多选
        multi_card = self.add_section(
            "多选",
            "勾选父节点同步全部下级，三种回显策略对比：ShowChild 只显示叶子节点，"
            "ShowParent 下级全选时只显示父节点，ShowAll 显示全部勾选节点",
        )
        strategies = [
            Shad.ShadTreeSelectType.CheckedStrategy.ShowChild,
            Shad.ShadTreeSelectType.CheckedStrategy.ShowParent,
            Shad.ShadTreeSelectType.CheckedStrategy.ShowAll,
        ]
        strategy_names = ["ShowChild", "ShowParent", "ShowAll"]
        for index, strategy in enumerate(strategies):
            multi_tree_select = _create_tree_select(
                Shad.ShadComboBoxType.SelectionMode.MultiSelection,
                "选择地区",
                MULTI_TREE_SELECT_WIDTH,
                self,
            )
            multi_items = _fill_regions(multi_tree_select)
            multi_tree_select.setCheckedStrategy(strategy)
            # 第一个开启搜索，演示多选与搜索组合
            if index == 0:
                multi_tree_select.setSearchEnabled(True)
                multi_tree_select.setSearchPlaceholderText("搜索地区...")
            multi_tree_select.setIndexChecked(multi_items["taipei"].index(), True)
            multi_tree_select.setIndexChecked(multi_items["xitun"].index(), True)
            multi_label = _create_value_label(self)
            _bind_checked_label(multi_tree_select, multi_label, strategy_names[index])
            self.add_row(multi_card, [multi_tree_select, multi_label])

        # 尺寸与状态
        state_card = self.add_section(
            "尺寸与状态", "Small 尺寸为 24px，错误态边框为危险色，禁用后半透明"
        )
        small_tree_select = _create_tree_select(
            Shad.ShadComboBoxType.SelectionMode.SingleSelection,
            "Small",
            TREE_SELECT_WIDTH,
            self,
        )
        _fill_regions(small_tree_select)
        small_tree_select.setTreeSelectSize(Shad.ShadComboBoxType.Size.Small)
        invalid_tree_select = _create_tree_select(
            Shad.ShadComboBoxType.SelectionMode.SingleSelection,
            "必填项",
            TREE_SELECT_WIDTH,
            self,
        )
        _fill_regions(invalid_tree_select)
        invalid_tree_select.setInvalid(True)
        disabled_tree_select = _create_tree_select(
            Shad.ShadComboBoxType.SelectionMode.SingleSelection,
            "禁用",
            TREE_SELECT_WIDTH,
            self,
        )
        disabled_items = _fill_regions(disabled_tree_select)
        disabled_tree_select.setCurrentIndex(disabled_items["taipei"].index())
        disabled_tree_select.setEnabled(False)
        self.add_row(
            state_card, [small_tree_select, invalid_tree_select, disabled_tree_select]
        )
