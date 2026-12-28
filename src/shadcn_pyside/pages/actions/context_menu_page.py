"""右键菜单页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/ContextMenuPage.cpp。"""

from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QAction, QActionGroup, QFont, QKeySequence, QPainter, QPen
from PySide6.QtWidgets import QWidget

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

Icon = Shad.ShadIconType.IconName
AREA_WIDTH = 300
AREA_HEIGHT = 150


class ContextArea(QWidget):
    """虚线边框的右键区域（对应 C++ ContextArea）。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(AREA_WIDTH, AREA_HEIGHT)
        area_font = QFont(self.font())
        area_font.setPixelSize(14)
        self.setFont(area_font)
        self._text = ""
        Shad.ShadTheme.getInstance().themeChanged.connect(self.update)

    def set_text(self, text):
        self._text = text
        self.update()

    def paintEvent(self, event):
        theme = Shad.ShadTheme.getInstance()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(theme.getColor(Shad.ShadThemeType.Border))
        pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        radius = theme.getRadius(Shad.ShadThemeType.Medium)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.drawRoundedRect(rect, radius, radius)
        painter.setPen(theme.getColor(Shad.ShadThemeType.Foreground))
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self._text)
        painter.end()


def _create_status_label(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


def _track_triggered(menu, callback):
    # 回调只接收文字：QAction 由 C++ 工厂方法创建，菜单挂进卡片后它的 Python
    # 包装体可能被判失效，访问会抛 RuntimeError: Internal C++ object already
    # deleted，见 PORTING.md 第 3 节。
    for action in menu.findChildren(QAction):
        text = action.text()
        action.triggered.connect(lambda _checked=False, t=text: callback(t))


class ContextMenuPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__("右键菜单", "ShadContextMenu：右键菜单。", parent)
        shortcut_text = Shad.ShadKbdGroup.shortcutText

        basic_card = self.add_section("基础用法", "子菜单、复选与单选")
        area = ContextArea(self)
        basic_status = _create_status_label(self)
        # 先把区域挂进卡片，再创建菜单：C++ 工厂方法（addItem/addMenu/...）产生的 QAction
        # 包装体在容器挂载时会失效，顺序反过来点菜单项就报 Internal C++ object already deleted
        self.add_row(basic_card, [area, basic_status])
        menu = Shad.ShadContextMenu(area)
        menu.attachTo(area)
        back_action = menu.addItem(
            "后退", Icon.None_, shortcut_text(QKeySequence(Qt.Key.Key_BracketLeft | Qt.KeyboardModifier.ControlModifier))
        )
        forward_action = menu.addItem(
            "前进", Icon.None_, shortcut_text(QKeySequence(Qt.Key.Key_BracketRight | Qt.KeyboardModifier.ControlModifier))
        )
        forward_action.setEnabled(False)
        menu.addItem(
            "重新加载", Icon.None_, shortcut_text(QKeySequence(Qt.Key.Key_R | Qt.KeyboardModifier.ControlModifier))
        )
        tools_menu = menu.addMenu("更多工具")
        save_page_action = tools_menu.addItem("保存页面…")
        create_shortcut_action = tools_menu.addItem("创建快捷方式…")
        name_window_action = tools_menu.addItem("命名窗口…")
        tools_menu.addSeparator()
        developer_tools_action = tools_menu.addItem("开发者工具")
        tools_menu.addSeparator()
        delete_action = tools_menu.addItem("删除")
        tools_menu.setItemDestructive(delete_action, True)
        menu.addSeparator()
        bookmarks_action = menu.addCheckableItem("显示书签", True)
        full_urls_action = menu.addCheckableItem("显示完整网址")
        menu.addSeparator()
        member_label = menu.addLabel("成员", True)
        person_group = QActionGroup(menu)
        first_person_action = menu.addRadioItem("张三", person_group, True)
        second_person_action = menu.addRadioItem("李四", person_group)
        area.set_text("在此处右键")

        last_text = {"value": None}

        def update_basic_status():
            text = last_text["value"]
            basic_status.setText("最近点击: 无" if text is None else "最近点击: %s" % text)

        def on_triggered(text):
            last_text["value"] = text
            update_basic_status()

        _track_triggered(menu, on_triggered)
        _track_triggered(tools_menu, on_triggered)
        update_basic_status()
        keep(menu, tools_menu, person_group, *[back_action, forward_action, save_page_action,
             create_shortcut_action, name_window_action, developer_tools_action, delete_action,
             bookmarks_action, full_urls_action, first_person_action, second_person_action])

        position_card = self.add_section("按位置更新", "读取右键位置")
        position_area = ContextArea(self)
        position_status = _create_status_label(self)
        self.add_row(position_card, [position_area, position_status])
        position_menu = Shad.ShadContextMenu(position_area)
        position_menu.attachTo(position_area)
        position_action = position_menu.addItem("右键位置: 无", Icon.MousePointerClick)
        position_menu.addSeparator()
        copy_action = position_menu.addItem("复制", Icon.Copy)
        paste_action = position_menu.addItem("粘贴", Icon.ClipboardPaste)
        last_pos = {"pos": None}

        def update_position_texts():
            pos = last_pos["pos"]
            if pos is None:
                position_status.setText("右键位置: 无")
                return
            text = "右键位置: %d, %d" % (pos.x(), pos.y())
            position_action.setText(text)
            position_status.setText(text)

        def on_about_to_popup(_target, pos):
            last_pos["pos"] = QPoint(pos)
            update_position_texts()

        position_menu.aboutToPopup.connect(on_about_to_popup)
        position_area.set_text("在此处右键")
        update_position_texts()
        keep(position_menu, position_action, copy_action, paste_action)
