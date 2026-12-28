"""流式布局：1:1 移植 ShadcnWidgetTools/ShadFlowLayout + private/ShadFlowLayoutPrivate.cpp。

组件按 sizeHint 从左到右排列，一行放不下时自动换行，同一行内垂直居中；
通过 heightForWidth 向外层报告换行后的高度，可直接放进 QScrollArea（widgetResizable）的内容组件中。
之所以用 Python 实现：ShadFlowLayout 无法被 shiboken 绑定（addLayoutOwnership 失败）。
"""

from PySide6.QtCore import QMargins, QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QApplication, QLayout


class FlowLayout(QLayout):
    """对应 ShadFlowLayout，默认水平/垂直间距均为 8px。"""

    def __init__(self, parent=None, horizontal_spacing=8, vertical_spacing=8):
        super().__init__(parent)
        self._items = []
        # 计算高度时会回调子组件的 sizeHint，某些组件会再次向外层询问高度，
        # 这里用一个重入保护避免无限递归（重入时直接返回上次的结果）。
        self._laying_out = False
        self._last_height = 0
        self._horizontal_spacing = max(0, horizontal_spacing)
        self._vertical_spacing = max(0, vertical_spacing)
        self.setContentsMargins(0, 0, 0, 0)

    # ---- ShadFlowLayout::setHorizontalSpacing / getHorizontalSpacing ----
    def setHorizontalSpacing(self, spacing):
        self._horizontal_spacing = max(0, spacing)
        self.invalidate()

    def getHorizontalSpacing(self):
        return self._horizontal_spacing

    def setVerticalSpacing(self, spacing):
        self._vertical_spacing = max(0, spacing)
        self.invalidate()

    def getVerticalSpacing(self):
        return self._vertical_spacing

    # ---- QLayout 接口 ----
    def addItem(self, item):
        self._items.append(item)
        self.invalidate()

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index):
        if 0 <= index < len(self._items):
            item = self._items.pop(index)
            self.invalidate()
            return item
        return None

    def expandingDirections(self):
        return Qt.Orientations()

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        if self._laying_out:
            return self._last_height
        self._laying_out = True
        try:
            self._last_height = self._do_layout(QRect(0, 0, width, 0), True)
            return self._last_height
        finally:
            self._laying_out = False

    def minimumSize(self):
        size = QSize(0, 0)
        for item in self._items:
            if not item.isEmpty():
                size = size.expandedTo(item.sizeHint())
        margins = self.contentsMargins()
        return size + QSize(margins.left() + margins.right(), margins.top() + margins.bottom())

    def sizeHint(self):
        return self.minimumSize()

    def setGeometry(self, rect):
        super().setGeometry(rect)
        if self._laying_out:
            return
        self._laying_out = True
        try:
            self._do_layout(rect, False)
        finally:
            self._laying_out = False

    # ---- ShadFlowLayoutPrivate::doLayout ----
    def _do_layout(self, rect, is_test_only):
        margins = self.contentsMargins()
        effective = rect.marginsRemoved(margins)

        # 隐藏的组件不占位置
        visible = [item for item in self._items if not item.isEmpty()]

        y = effective.y()
        line_count = 0
        line_start = 0
        total = len(visible)
        while line_start < total:
            # 确定这一行放哪些组件：每行至少放一个，加上下一个会超出宽度时换行
            line_end = line_start
            line_width = 0
            line_height = 0
            while line_end < total:
                item_size = visible[line_end].sizeHint()
                if line_end == line_start:
                    next_width = item_size.width()
                else:
                    next_width = line_width + self._horizontal_spacing + item_size.width()
                if line_end > line_start and next_width > effective.width():
                    break
                line_width = next_width
                line_height = max(line_height, item_size.height())
                line_end += 1

            if not is_test_only:
                x = effective.x()
                for index in range(line_start, line_end):
                    item = visible[index]
                    item_size = item.sizeHint()
                    # 同一行内垂直居中
                    logical = QRect(QPoint(x, y + (line_height - item_size.height()) // 2), item_size)
                    item.setGeometry(self._visual_rect(effective, logical))
                    x += item_size.width() + self._horizontal_spacing

            y += line_height + self._vertical_spacing
            line_count += 1
            line_start = line_end

        if line_count > 0:
            content_height = y - self._vertical_spacing - effective.y()
        else:
            content_height = 0
        return content_height + margins.top() + margins.bottom()

    def _visual_rect(self, effective, logical):
        """RTL 时在 effective 内水平镜像，组件从右向左排列（对应 ShadStyleHelper::visualRect）。"""
        parent = self.parentWidget()
        if parent is not None:
            direction = parent.layoutDirection()
        else:
            direction = QApplication.layoutDirection()
        if direction != Qt.RightToLeft:
            return logical
        offset = logical.x() - effective.x()
        return QRect(
            effective.x() + effective.width() - offset - logical.width(),
            logical.y(),
            logical.width(),
            logical.height(),
        )
