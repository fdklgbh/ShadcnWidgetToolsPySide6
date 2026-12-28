"""颜色色块：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ColorSwatch.cpp。"""

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from shadcn_pyside.bootstrap import load

Shad = load()
T = Shad.ShadThemeType

_SWATCH_WIDTH = 132
_CHIP_HEIGHT = 52
_SWATCH_HEIGHT = 96
_COMPACT_SIZE = 36
_CHIP_RADIUS = 8.0

# token 顺序与 C++ ShadThemeType::ThemeColor 的声明顺序一致（Background 起，Chart5 止）
THEME_COLORS = (
    (T.ThemeColor.Background, "background"),
    (T.ThemeColor.Foreground, "foreground"),
    (T.ThemeColor.Card, "card"),
    (T.ThemeColor.CardForeground, "card-foreground"),
    (T.ThemeColor.Popover, "popover"),
    (T.ThemeColor.PopoverForeground, "popover-foreground"),
    (T.ThemeColor.Primary, "primary"),
    (T.ThemeColor.PrimaryForeground, "primary-foreground"),
    (T.ThemeColor.Secondary, "secondary"),
    (T.ThemeColor.SecondaryForeground, "secondary-foreground"),
    (T.ThemeColor.Muted, "muted"),
    (T.ThemeColor.MutedForeground, "muted-foreground"),
    (T.ThemeColor.Accent, "accent"),
    (T.ThemeColor.AccentForeground, "accent-foreground"),
    (T.ThemeColor.Destructive, "destructive"),
    (T.ThemeColor.DestructiveForeground, "destructive-foreground"),
    (T.ThemeColor.Border, "border"),
    (T.ThemeColor.Input, "input"),
    (T.ThemeColor.Ring, "ring"),
    (T.ThemeColor.Sidebar, "sidebar"),
    (T.ThemeColor.SidebarForeground, "sidebar-foreground"),
    (T.ThemeColor.SidebarPrimary, "sidebar-primary"),
    (T.ThemeColor.SidebarPrimaryForeground, "sidebar-primary-foreground"),
    (T.ThemeColor.SidebarAccent, "sidebar-accent"),
    (T.ThemeColor.SidebarAccentForeground, "sidebar-accent-foreground"),
    (T.ThemeColor.SidebarBorder, "sidebar-border"),
    (T.ThemeColor.SidebarRing, "sidebar-ring"),
    (T.ThemeColor.Chart1, "chart-1"),
    (T.ThemeColor.Chart2, "chart-2"),
    (T.ThemeColor.Chart3, "chart-3"),
    (T.ThemeColor.Chart4, "chart-4"),
    (T.ThemeColor.Chart5, "chart-5"),
)

_TOKEN_NAMES = {color: name for color, name in THEME_COLORS}


def token_name(theme_color):
    """token 对应的 CSS 变量名，例如 muted-foreground。"""
    return _TOKEN_NAMES.get(theme_color, "")


def color_text(color):
    """#rrggbb；半透明颜色附带百分比，例如 #ffffff / 10%。"""
    if color.alpha() < 255:
        return "%s / %d%%" % (color.name(QColor.NameFormat.HexRgb), round(color.alphaF() * 100))
    return color.name(QColor.NameFormat.HexRgb)


class ColorSwatch(QWidget):
    """颜色色块：默认读取当前主题的颜色；set_preset_base_color 后改为读取该基色的预设颜色。"""

    def __init__(self, theme_color, is_compact, parent=None):
        super().__init__(parent)
        self._theme_color = theme_color
        self._is_compact = is_compact
        self._has_preset_base_color = False
        self._preset_base_color = T.BaseColor.Neutral
        self._theme = Shad.ShadTheme.getInstance()
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._update_tool_tip()
        self._theme.themeChanged.connect(self._on_theme_changed)

    def _on_theme_changed(self):
        self._update_tool_tip()
        self.update()

    def set_preset_base_color(self, base_color):
        self._has_preset_base_color = True
        self._preset_base_color = base_color
        self._update_tool_tip()
        self.update()

    def sizeHint(self):
        if self._is_compact:
            return QSize(_COMPACT_SIZE, _COMPACT_SIZE)
        return QSize(_SWATCH_WIDTH, _SWATCH_HEIGHT)

    def paintEvent(self, event):
        color = self._current_color()
        if self._is_compact:
            chip_rect = QRectF(0, 0, _COMPACT_SIZE, _COMPACT_SIZE)
        else:
            chip_rect = QRectF(0, 0, _SWATCH_WIDTH, _CHIP_HEIGHT)
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        # 色块描边使用当前主题的 border，保证与背景同色的 token 也能看清边界
        painter.setPen(QPen(self._theme.getColor(T.ThemeColor.Border), 1.0))
        painter.setBrush(color)
        painter.drawRoundedRect(
            chip_rect.adjusted(0.5, 0.5, -0.5, -0.5), _CHIP_RADIUS - 0.5, _CHIP_RADIUS - 0.5
        )
        if self._is_compact:
            return
        name_font = QFont(self.font())
        name_font.setPixelSize(13)
        name_font.setWeight(QFont.Weight.Medium)
        painter.setFont(name_font)
        painter.setPen(self._theme.getColor(T.ThemeColor.Foreground))
        painter.drawText(
            QRectF(0, _CHIP_HEIGHT + 4, _SWATCH_WIDTH, 20),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            token_name(self._theme_color),
        )
        value_font = QFont(self.font())
        value_font.setPixelSize(12)
        painter.setFont(value_font)
        painter.setPen(self._theme.getColor(T.ThemeColor.MutedForeground))
        painter.drawText(
            QRectF(0, _CHIP_HEIGHT + 24, _SWATCH_WIDTH, 18),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            color_text(color),
        )

    def _current_color(self):
        if self._has_preset_base_color:
            return Shad.ShadTheme.presetColor(
                self._preset_base_color, self._theme.getThemeMode(), self._theme_color
            )
        return self._theme.getColor(self._theme_color)

    def _update_tool_tip(self):
        self.setToolTip("%s: %s" % (token_name(self._theme_color), color_text(self._current_color())))
