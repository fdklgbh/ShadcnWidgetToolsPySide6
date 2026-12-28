"""树形视图页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/TreeViewPage.cpp。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QAbstractItemView

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

Icon = Shad.ShadIconType.IconName
Color = Shad.ShadThemeType.ThemeColor
ButtonVariant = Shad.ShadButtonType.Variant
ButtonSize = Shad.ShadButtonType.Size

# 各示例中树形视图的高度，超出时在内部滚动
kTreeHeight = 300
kShortTreeHeight = 220
# 多列示例的列宽
kNameColumnWidth = 280
kSizeColumnWidth = 100

ICON_ROLE = int(Shad.ShadTreeView.IconRole)


def create_muted_text(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Color.MutedForeground)
    keep(label)
    return label


def create_item(text, icon):
    item = QStandardItem(text)
    item.setData(int(icon), ICON_ROLE)
    item.setEditable(False)
    return item


def create_tool_button(text, icon, parent):
    """树形视图上方的操作按钮：outline、sm、带图标。"""
    button = Shad.ShadButton(parent)
    button.setVariant(ButtonVariant.Outline)
    button.setText(text)
    button.setButtonSize(ButtonSize.Small)
    button.setShadIcon(icon)
    keep(button)
    return button


def create_tree(height, parent):
    tree = Shad.ShadTreeView(parent)
    tree.setFixedHeight(height)
    keep(tree)
    return tree


def create_file_model(parent):
    """项目目录结构。"""
    model = QStandardItemModel(parent)
    library = create_item("ShadcnWidgetTools", Icon.Folder)
    internal_folder = create_item("internal", Icon.Folder)
    internal_folder.appendRow(create_item("ShadStyleHelper.h", Icon.FileCode))
    internal_folder.appendRow(create_item("ShadStyleHelper.cpp", Icon.FileCode))
    private_folder = create_item("private", Icon.Folder)
    private_folder.appendRow(create_item("ShadButtonPrivate.h", Icon.FileCode))
    resource_folder = create_item("Resource", Icon.Folder)
    resource_folder.appendRow(create_item("lucide.ttf", Icon.File))
    library.appendRow(internal_folder)
    library.appendRow(private_folder)
    library.appendRow(resource_folder)
    library.appendRow(create_item("ShadButton.h", Icon.FileCode))
    library.appendRow(create_item("ShadButton.cpp", Icon.FileCode))
    library.appendRow(create_item("CMakeLists.txt", Icon.File))
    example = create_item("ShadcnWidgetToolsExample", Icon.Folder)
    example.appendRow(create_item("main.cpp", Icon.FileCode))
    example.appendRow(create_item("MainWindow.cpp", Icon.FileCode))
    model.appendRow(library)
    model.appendRow(example)
    model.appendRow(create_item("README.md", Icon.FileText))
    model.appendRow(create_item("LICENSE", Icon.File))
    keep(model)
    return model


def item_path(index):
    """从根节点到 index 的路径，例如 "ShadcnWidgetTools / internal / ShadStyleHelper.h"。"""
    parts = []
    current = index.siblingAtColumn(0)
    while current.isValid():
        parts.insert(0, current.data(Qt.ItemDataRole.DisplayRole))
        current = current.parent()
    return " / ".join(parts)


def append_permission_group(model, text, icon, permissions, checked_rows):
    """权限分组：父节点自动三态，子节点可勾选。"""
    group = create_item("", icon)
    group.setCheckable(True)
    group.setAutoTristate(True)
    group.setText(text)
    for _ in permissions:
        item = QStandardItem()
        item.setEditable(False)
        item.setCheckable(True)
        group.appendRow(item)
    model.appendRow(group)
    for row in range(len(permissions)):
        group.child(row).setText(permissions[row])
    for row in checked_rows:
        group.child(row).setCheckState(Qt.CheckState.Checked)
    # 初始状态由代码设置，父节点按子节点设为选中、半选或未选中；之后的点击由 ShadTreeView 联动
    group_state = Qt.CheckState.PartiallyChecked
    if not checked_rows:
        group_state = Qt.CheckState.Unchecked
    elif len(checked_rows) == len(permissions):
        group_state = Qt.CheckState.Checked
    group.setCheckState(group_state)
    return group


def create_file_row(name, icon, size, modified):
    """文件列表的一行：名称、大小、修改时间。"""
    name_item = create_item(name, icon)
    size_item = QStandardItem(size)
    size_item.setEditable(False)
    size_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    modified_item = QStandardItem(modified)
    modified_item.setEditable(False)
    return [name_item, size_item, modified_item]


class TreeViewPage(ExamplePage):
    """ShadTreeView 示例页：文件树、复选框、多列与表头、拖放排序、样式选项与 RTL。"""

    def __init__(self, parent=None):
        super().__init__(
            "树形视图",
            "ShadTreeView：继承 QTreeView 的树形视图，支持图标、复选框、多列与拖放。",
            parent,
        )

        self._build_basic()
        self._build_check()
        self._build_columns()
        self._build_drag()
        self._build_style()
        self._build_rtl()

    # ---- 基础用法 ----
    def _build_basic(self):
        card = self.add_section(
            "基础用法",
            "IconRole 指定 Lucide 图标，文件夹展开时自动切换图标",
        )
        file_tree = create_tree(kTreeHeight, self)
        file_tree.setModel(create_file_model(file_tree))
        file_tree.expand(file_tree.model().index(0, 0))

        path_label = create_muted_text(self)

        def update_path_label(*_args):
            current = file_tree.selectionModel().currentIndex()
            path_label.setText(item_path(current) if current.isValid() else "未选择")

        file_tree.selectionModel().currentChanged.connect(update_path_label)
        update_path_label()

        self.add_stretch_item(card, file_tree)
        self.add_item(card, path_label)

    # ---- 复选框 ----
    def _build_check(self):
        card = self.add_section(
            "复选框",
            "勾选父节点全选子节点，子节点部分勾选时父节点半选",
        )
        permission_tree = create_tree(kTreeHeight, self)
        permission_model = QStandardItemModel(permission_tree)
        keep(permission_model)
        append_permission_group(
            permission_model,
            "用户管理",
            Icon.Users,
            ["查看用户", "编辑用户", "删除用户"],
            [0, 1],
        )
        append_permission_group(
            permission_model,
            "内容管理",
            Icon.FileText,
            ["发布文章", "审核评论"],
            [0, 1],
        )
        append_permission_group(
            permission_model,
            "系统设置",
            Icon.Settings,
            ["修改主题", "备份数据"],
            [],
        )
        permission_tree.setModel(permission_model)
        permission_tree.expandAll()

        expand_all_button = create_tool_button("全部展开", Icon.ChevronsUpDown, self)
        collapse_all_button = create_tool_button("全部折叠", Icon.ChevronsDownUp, self)
        expand_all_button.clicked.connect(permission_tree.expandAll)
        collapse_all_button.clicked.connect(permission_tree.collapseAll)

        self.add_row(card, [expand_all_button, collapse_all_button])
        self.add_stretch_item(card, permission_tree)

    # ---- 多列与表头 ----
    def _build_columns(self):
        card = self.add_section("多列与表头", "显示表头后与表格的表头外观一致")
        column_tree = create_tree(kTreeHeight, self)
        column_model = QStandardItemModel(0, 3, column_tree)
        keep(column_model)
        column_model.setHeaderData(0, Qt.Orientation.Horizontal, "名称")
        column_model.setHeaderData(1, Qt.Orientation.Horizontal, "大小")
        column_model.setHeaderData(2, Qt.Orientation.Horizontal, "修改时间")

        documents = create_file_row("文档", Icon.Folder, "", "2026-10-20")
        documents[0].appendRow(create_file_row("季度报告.pdf", Icon.FileText, "2.4 MB", "2026-10-18"))
        documents[0].appendRow(create_file_row("会议纪要.docx", Icon.FileText, "86 KB", "2026-10-12"))
        pictures = create_file_row("图片", Icon.Folder, "", "2026-10-22")
        pictures[0].appendRow(create_file_row("封面.png", Icon.Image, "1.1 MB", "2026-10-22"))
        column_model.appendRow(documents)
        column_model.appendRow(pictures)
        column_model.appendRow(create_file_row("安装包.zip", Icon.Package, "48 MB", "2026-09-30"))

        column_tree.setModel(column_model)
        column_tree.setHeaderHidden(False)
        column_tree.setColumnWidth(0, kNameColumnWidth)
        column_tree.setColumnWidth(1, kSizeColumnWidth)
        column_tree.expandAll()
        self.add_stretch_item(card, column_tree)

    # ---- 拖放排序 ----
    def _build_drag(self):
        card = self.add_section(
            "拖放排序",
            "InternalMove：拖动节点调整顺序或移入文件夹",
        )
        drag_tree = create_tree(kTreeHeight, self)
        drag_tree.setModel(create_file_model(drag_tree))
        drag_tree.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        drag_tree.setDefaultDropAction(Qt.DropAction.MoveAction)
        drag_tree.setDropIndicatorShown(True)
        drag_tree.expandAll()
        self.add_stretch_item(card, drag_tree)

    # ---- 样式选项 ----
    def _build_style(self):
        card = self.add_section("样式选项", "关闭缩进线，行高改为 28")
        compact_tree = create_tree(kShortTreeHeight, self)
        compact_tree.setModel(create_file_model(compact_tree))
        compact_tree.setIndentGuidesVisible(False)
        compact_tree.setItemHeight(28)
        compact_tree.expandAll()
        self.add_stretch_item(card, compact_tree)

    # ---- RTL ----
    def _build_rtl(self):
        card = self.add_section("RTL", "从右到左时缩进、箭头与图标位于右侧")
        rtl_tree = create_tree(kShortTreeHeight, self)
        rtl_tree.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        rtl_tree.setModel(create_file_model(rtl_tree))
        rtl_tree.expand(rtl_tree.model().index(0, 0))
        self.add_stretch_item(card, rtl_tree)

