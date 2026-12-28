"""虚拟列表页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ListViewPage.cpp。

已知差异：
- C++ 用 ExampleI18n::bind 在切换语言时刷新文字，Python 版按 PORTING.md 约定直接写死中文，
  bind 里「立即执行一次」的部分改为在构造末尾显式调用一次 updateXxx 函数。
- C++ 的匿名命名空间类 LargeListModel / RepaintCounter 与助手函数改成模块级私有实现，
  数值与行为一致（RepaintCounter 改为 Python 的 QObject 子类，过滤 Paint 事件计数）。
"""

from PySide6.QtCore import QAbstractListModel, QEvent, QModelIndex, QObject, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QAbstractItemView

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

Icon = Shad.ShadIconType.IconName
Size = Shad.ShadItemType.Size
ButtonVariant = Shad.ShadButtonType.Variant
ButtonSize = Shad.ShadButtonType.Size
ImageShape = Shad.ShadTableType.ImageShape
ListRole = {
    "icon": Shad.ShadListView.IconRole,
    "description": Shad.ShadListView.DescriptionRole,
    "trailing": Shad.ShadListView.TrailingTextRole,
}

# 示例列表的尺寸
LIST_HEIGHT = 360
SIZE_LIST_WIDTH = 300
SIZE_LIST_HEIGHT = 260
LARGE_ROW_COUNT = 100000
# 滚动加载的分页大小、总行数与模拟延迟
PAGE_SIZE = 50
MAX_LOADED_ROWS = 500
LOAD_DELAY_MS = 800
TASK_BATCH_SIZE = 5
AVATAR_SIZE = 80
REPAINT_SAMPLE_MS = 1000

CONTACT_ICONS = (Icon.User, Icon.Mail, Icon.Phone, Icon.MessageSquare)

MEMBERS = (
    ("shadcn", "shadcn@example.com", "SC", QColor(0x18, 0x18, 0x1B), "所有者"),
    ("maxleiter", "maxleiter@example.com", "ML", QColor(0x25, 0x63, 0xEB), "管理员"),
    ("evilrabbit", "evilrabbit@example.com", "ER", QColor(0xDC, 0x26, 0x26), "成员"),
    ("leerob", "leerob@example.com", "LR", QColor(0x16, 0xA3, 0x4A), "成员"),
    ("rauchg", "rauchg@example.com", "GR", QColor(0x93, 0x33, 0xEA), "管理员"),
    ("delba", "delba@example.com", "DB", QColor(0xEA, 0x58, 0x0C), "成员"),
    ("steventey", "steventey@example.com", "ST", QColor(0x08, 0x91, 0xB2), "访客"),
    ("shuding", "shuding@example.com", "SD", QColor(0xDB, 0x27, 0x77), "访客"),
)

TASKS = (
    "设计评审",
    "编写接口文档",
    "修复登录问题",
    "更新依赖",
    "准备发布说明",
    "整理测试用例",
    "优化启动速度",
    "回复用户反馈",
)


class LargeListModel(QAbstractListModel):
    """按行号即时生成数据的大列表模型。"""

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else LARGE_ROW_COUNT

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or index.row() < 0 or index.row() >= LARGE_ROW_COUNT:
            return None
        row = index.row()
        if role == Qt.ItemDataRole.DisplayRole:
            return "联系人 %d" % (row + 1)
        if role == ListRole["description"]:
            return "contact%d@example.com" % (row + 1)
        if role == ListRole["trailing"]:
            return "%d 分钟前" % (row % 59 + 1)
        if role == ListRole["icon"]:
            return int(CONTACT_ICONS[row % 4])
        return None

    def refresh_texts(self):
        """切换语言后通知视图重新读取全部文字。"""
        self.dataChanged.emit(self.index(0, 0), self.index(LARGE_ROW_COUNT - 1, 0))


class RepaintCounter(QObject):
    """统计视口重绘次数。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._count = 0

    def take_count(self):
        """返回上次读取以来的重绘次数并清零。"""
        count = self._count
        self._count = 0
        return count

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.Paint:
            self._count += 1
        return super().eventFilter(watched, event)


def create_avatar(initials, color):
    """生成首字母头像。"""
    pixmap = QPixmap(AVATAR_SIZE, AVATAR_SIZE)
    pixmap.fill(color)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    font = painter.font()
    font.setPixelSize(AVATAR_SIZE * 2 // 5)
    font.setWeight(QFont.Weight.DemiBold)
    painter.setFont(font)
    painter.setPen(QColor(255, 255, 255))
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, initials)
    painter.end()
    return pixmap


def create_member_model(parent):
    """团队成员模型。"""
    model = QStandardItemModel(parent)
    for name, email, initials, color, role_text in MEMBERS:
        item = QStandardItem(name)
        item.setEditable(False)
        item.setData(email, ListRole["description"])
        item.setData(create_avatar(initials, color), Qt.ItemDataRole.DecorationRole)
        item.setData(role_text, ListRole["trailing"])
        model.appendRow(item)
    return model


def apply_message_texts(item, row):
    """滚动加载示例的消息文字。"""
    item.setText("第 %d 条消息" % (row + 1))
    item.setData("这是第 %d 条消息的摘要内容" % (row + 1), ListRole["description"])
    item.setData("%d 分钟前" % (row % 59 + 1), ListRole["trailing"])


def append_messages(model, count):
    for _index in range(count):
        item = QStandardItem()
        item.setEditable(False)
        item.setData(int(Icon.Bell), ListRole["icon"])
        apply_message_texts(item, model.rowCount())
        model.appendRow(item)


def apply_task_text(item, row):
    """空状态示例的任务文字。"""
    item.setText("任务 %d" % (row + 1))


def append_tasks(model, count):
    for _index in range(count):
        item = QStandardItem()
        item.setEditable(False)
        item.setData(int(Icon.ListTodo), ListRole["icon"])
        apply_task_text(item, model.rowCount())
        model.appendRow(item)


def create_list(model, height, parent):
    view = Shad.ShadListView(parent)
    view.setModel(model)
    view.setFixedHeight(height)
    return view


def create_muted_text(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


def create_tool_button(text, icon, parent):
    button = Shad.ShadButton("", ButtonVariant.Outline, parent)
    button.setText(text)
    button.setButtonSize(ButtonSize.Small)
    button.setShadIcon(icon)
    return button


class ListViewPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "虚拟列表",
            "ShadListView：继承 QListView，只绘制可见行，所有行等高，大量数据也能流畅滚动；行外观与 Item 一致。",
            parent,
        )

        large_card = self.add_section(
            "十万行数据",
            "模型在 data() 中按行号即时生成数据，不预先创建；滚动时只读取并绘制可见行",
        )
        large_model = LargeListModel(self)
        large_list = create_list(large_model, LIST_HEIGHT, self)
        self.add_stretch_item(large_card, large_list)
        large_count_label = create_muted_text(self)
        repaint_label = create_muted_text(self)
        self.add_row(large_card, [large_count_label, repaint_label])
        # 定时统计视口重绘次数，用于观察静止时不重绘
        repaint_counter = keep(RepaintCounter(large_list))
        large_list.viewport().installEventFilter(repaint_counter)
        repaint_state = {"count": 0}

        def update_repaint_label():
            if repaint_state["count"] > 0:
                repaint_label.setText("视口重绘：%d 次/秒" % repaint_state["count"])
            else:
                repaint_label.setText("视口重绘：静止")

        def on_repaint_sample(*_args):
            repaint_state["count"] = repaint_counter.take_count()
            update_repaint_label()

        repaint_timer = QTimer(self)
        repaint_timer.setInterval(REPAINT_SAMPLE_MS)
        repaint_timer.timeout.connect(on_repaint_sample)
        repaint_timer.start()

        large_count_label.setText("共 %d 行" % LARGE_ROW_COUNT)
        update_repaint_label()

        size_card = self.add_section(
            "尺寸与头像",
            "从左到右依次为 Medium、Small、ExtraSmall；三个列表共用同一个模型，图片按 setImageShape(Circle) 裁剪为圆形",
        )
        member_model = create_member_model(self)
        size_lists = []
        for size in (Size.Medium, Size.Small, Size.ExtraSmall):
            size_list = create_list(member_model, SIZE_LIST_HEIGHT, self)
            size_list.setFixedWidth(SIZE_LIST_WIDTH)
            size_list.setItemSize(size)
            size_list.setImageShape(ImageShape.Circle)
            size_lists.append(size_list)
        self.add_row(size_card, size_lists)

        check_card = self.add_section(
            "多选与复选框",
            "带 Qt::CheckStateRole 的行显示复选框，点击复选框或按空格切换；Ctrl / Shift 多选行，与复选框相互独立",
        )
        check_model = QStandardItemModel(self)
        for row in range(len(TASKS)):
            item = QStandardItem()
            item.setEditable(False)
            item.setCheckable(True)
            item.setCheckState(Qt.CheckState.Checked if row < 2 else Qt.CheckState.Unchecked)
            item.setData(int(Icon.ClipboardList), ListRole["icon"])
            check_model.appendRow(item)
        check_list = create_list(check_model, SIZE_LIST_HEIGHT, self)
        check_list.setItemSize(Size.Small)
        check_list.setDescriptionVisible(False)
        check_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.add_stretch_item(check_card, check_list)
        check_label = create_muted_text(self)
        self.add_item(check_card, check_label)

        def update_check_label(*_args):
            checked_count = 0
            for row in range(check_model.rowCount()):
                if check_model.item(row).checkState() == Qt.CheckState.Checked:
                    checked_count += 1
            selected_count = len(check_list.selectionModel().selectedRows())
            check_label.setText("已勾选 %d 项，已选中 %d 行" % (checked_count, selected_count))

        check_model.itemChanged.connect(update_check_label)
        check_list.selectionModel().selectionChanged.connect(update_check_label)
        for row in range(len(TASKS)):
            check_model.item(row).setText(TASKS[row])
        update_check_label()

        load_card = self.add_section(
            "滚动加载",
            "滚动到距底部 200px 以内时发出 reachedEnd，setLoadingMore(true) 在底部显示加载指示；每次加载 50 行，共 500 行",
        )
        load_model = QStandardItemModel(self)
        append_messages(load_model, PAGE_SIZE)
        load_list = create_list(load_model, LIST_HEIGHT, self)
        self.add_stretch_item(load_card, load_list)
        load_label = create_muted_text(self)
        self.add_item(load_card, load_label)

        def update_load_label():
            row_count = load_model.rowCount()
            if row_count >= MAX_LOADED_ROWS:
                load_label.setText("已全部加载 %d 行" % row_count)
            else:
                load_label.setText("已加载 %d / %d 行" % (row_count, MAX_LOADED_ROWS))

        def on_reached_end(*_args):
            if load_list.isLoadingMore() or load_model.rowCount() >= MAX_LOADED_ROWS:
                return
            load_list.setLoadingMore(True)

            def finish_loading():
                append_messages(load_model, min(PAGE_SIZE, MAX_LOADED_ROWS - load_model.rowCount()))
                load_list.setLoadingMore(False)
                update_load_label()

            # 模拟网络请求，列表销毁后定时器随之取消
            QTimer.singleShot(LOAD_DELAY_MS, load_list, finish_loading)

        load_list.reachedEnd.connect(on_reached_end)
        update_load_label()

        empty_card = self.add_section(
            "空列表", "模型没有行时显示 emptyState()，可设置图标、标题、描述与操作按钮"
        )
        task_model = QStandardItemModel(self)
        add_task_button = create_tool_button("添加任务", Icon.Plus, self)
        clear_task_button = create_tool_button("清空", Icon.Trash2, self)
        self.add_row(empty_card, [add_task_button, clear_task_button])
        task_list = create_list(task_model, SIZE_LIST_HEIGHT, self)
        task_list.setItemSize(Size.Small)
        task_list.setDescriptionVisible(False)
        self.add_stretch_item(empty_card, task_list)

        # 注意：ShadListView 被放进卡片布局后，此前取得的 emptyState() 包装体已被
        # shiboken 判为失效（C++ 对象本身仍在），因此这里在挂载之后再取 emptyState，
        # 与 C++ 的「先取再 addStretchItem」在视觉上等价。
        empty_state = task_list.emptyState()
        empty_state.setShadIcon(Icon.ClipboardList)
        empty_add_button = Shad.ShadButton("", ButtonVariant.Default, empty_state)
        empty_add_button.setButtonSize(ButtonSize.Small)
        empty_add_button.setShadIcon(Icon.Plus)
        empty_state.contentLayout().addWidget(empty_add_button)

        def on_add_task(*_args):
            append_tasks(task_model, TASK_BATCH_SIZE)

        def on_clear_task(*_args):
            task_model.removeRows(0, task_model.rowCount())

        add_task_button.clicked.connect(on_add_task)
        empty_add_button.clicked.connect(on_add_task)
        clear_task_button.clicked.connect(on_clear_task)

        empty_state.setTitle("暂无任务")
        empty_state.setDescription("添加的任务会显示在这里。")
        empty_add_button.setText("添加任务")
        for row in range(task_model.rowCount()):
            apply_task_text(task_model.item(row), row)
