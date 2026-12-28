"""示例用横向条目容器：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ExampleMutedItem.cpp。

近似 shadcn Item variant="muted"：bg-muted/50 rounded-lg p-4 gap-4。
"""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QHBoxLayout, QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import keep

Shad = load()

PADDING = 16
GAP = 16
BACKGROUND_ALPHA = 0.5


class MutedItem(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._theme = Shad.ShadTheme.getInstance()
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(PADDING, PADDING, PADDING, PADDING)
        self._layout.setSpacing(GAP)
        self._theme.themeChanged.connect(self.update)
        keep(self._layout)

    def item_layout(self):
        return self._layout

    def paintEvent(self, event):
        background = self._theme.getColor(Shad.ShadThemeType.Muted)
        background.setAlphaF(background.alphaF() * BACKGROUND_ALPHA)
        radius = self._theme.getRadius(Shad.ShadThemeType.Large)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(background)
        painter.drawRoundedRect(QRectF(self.rect()), radius, radius)
