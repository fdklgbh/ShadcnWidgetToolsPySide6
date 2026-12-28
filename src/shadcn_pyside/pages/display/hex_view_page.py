"""Hex 查看器页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/HexViewPage.cpp。"""

from PySide6.QtCore import QCoreApplication, QFile, QFileInfo, QIODevice

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FIELD_WIDTH, ExamplePage, keep

Shad = load()

kViewHeight = 320
kSampleSize = 1024
kByteValueCount = 256
kDefaultBytesPerRowIndex = 1
kBytesPerRowOptionCount = 3
kBytesPerRowOptions = [8, 16, 32]
kOverwriteModeIndex = 0
kInsertModeIndex = 1
kNoFindResult = -2


def create_sample_data():
    """对应 createSampleData：前缀 + 0..255 循环 1024 字节。"""
    data = bytearray("ShadHexView sample data\n".encode("utf-8"))
    for index in range(kSampleSize):
        data.append(index % kByteValueCount)
    return bytes(data)


def create_hex_view(parent):
    view = Shad.ShadHexView(parent)
    view.setFixedHeight(kViewHeight)
    return view


def create_muted_label(parent):
    label = Shad.ShadLabel(parent)
    label.setColorRole(Shad.ShadThemeType.MutedForeground)
    return label


class HexViewPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "Hex 查看器",
            "ShadHexView：以偏移、十六进制和 ASCII 三栏显示二进制数据，两栏选区联动，可复制为十六进制或文本。",
            parent,
        )

        # 基础用法
        basic_card = self.add_section(
            "基础用法", "setData 载入数据；拖动或按住 Shift 配合方向键选择，右键复制"
        )
        basic_view = create_hex_view(self)
        basic_view.setData(create_sample_data())
        selection_label = create_muted_label(self)

        def update_selection_label():
            if not basic_view.hasSelection():
                selection_label.setText("未选中")
                return
            selection_label.setText(
                "偏移 0x%s，已选 %d 字节"
                % (format(basic_view.selectionStart(), "X"), basic_view.selectionLength())
            )

        update_selection_label()
        basic_view.selectionChanged.connect(update_selection_label)
        self.add_stretch_item(basic_card, basic_view)
        self.add_item(basic_card, selection_label)

        # 选项与跳转
        option_card = self.add_section(
            "选项与跳转",
            "setBytesPerRow 设置每行字节数，也可以拖动十六进制栏右侧的分隔线调节；setAsciiVisible 显示或隐藏 ASCII 栏，goTo 跳转到指定偏移",
        )
        option_view = create_hex_view(self)
        option_view.setData(create_sample_data())
        bytes_segmented = Shad.ShadSegmented(self)
        bytes_segmented.addItem("8")
        bytes_segmented.addItem("16")
        bytes_segmented.addItem("32")
        bytes_segmented.setCurrentIndex(kDefaultBytesPerRowIndex)

        def on_bytes_per_row_index(index):
            if 0 <= index < kBytesPerRowOptionCount:
                option_view.setBytesPerRow(kBytesPerRowOptions[index])

        bytes_segmented.currentIndexChanged.connect(on_bytes_per_row_index)

        def on_bytes_per_row_changed(count):
            index = -1
            for option in range(kBytesPerRowOptionCount):
                if kBytesPerRowOptions[option] == count:
                    index = option
            bytes_segmented.setCurrentIndex(index)

        option_view.bytesPerRowChanged.connect(on_bytes_per_row_changed)

        ascii_switch = Shad.ShadSwitch(self)
        ascii_switch.setChecked(True)
        ascii_switch.setText("ASCII 栏")
        ascii_switch.toggled.connect(option_view.setAsciiVisible)

        offset_input = Shad.ShadInput(self)
        offset_input.setFixedWidth(FIELD_WIDTH)
        offset_input.setPlaceholderText("偏移，例如 0x100")
        go_to_button = Shad.ShadButton(self)
        go_to_button.setText("跳转")

        def go_to_offset():
            text = offset_input.text().strip()
            try:
                # 对应 QString::toLongLong(&isValid, 0)：base 0 支持 0x / 0 前缀
                offset = int(text, 0)
            except ValueError:
                return
            if offset >= 0:
                option_view.goTo(offset)
                option_view.setFocus()

        go_to_button.clicked.connect(go_to_offset)
        offset_input.returnPressed.connect(go_to_offset)
        self.add_row(option_card, [bytes_segmented, ascii_switch])
        self.add_row(option_card, [offset_input, go_to_button])
        self.add_stretch_item(option_card, option_view)

        # 读取文件
        device_card = self.add_section(
            "读取文件",
            "setDevice 以 QIODevice 为数据源，只读取可见区域，这里打开的是示例程序自身",
        )
        device_view = create_hex_view(self)
        file_path = QCoreApplication.applicationFilePath()
        qfile = QFile(file_path, device_view)
        keep(qfile)
        is_loaded = qfile.open(QIODevice.OpenModeFlag.ReadOnly) and device_view.setDevice(qfile)
        device_view.setPlaceholderText("无法打开文件")
        file_label = create_muted_label(self)
        file_name = QFileInfo(file_path).fileName()
        if is_loaded:
            file_label.setText("%s，共 %d 字节" % (file_name, device_view.size()))
        else:
            file_label.setText("无法打开文件")
        self.add_stretch_item(device_card, device_view)
        self.add_item(device_card, file_label)

        # 编辑
        edit_card = self.add_section(
            "编辑",
            "setReadOnly(false) 后可以编辑：十六进制栏和 ASCII 栏都可以直接输入，Insert 切换插入模式，Ctrl+Z 撤销",
        )
        edit_view = create_hex_view(self)
        edit_view.setData(create_sample_data())
        edit_view.setReadOnly(False)
        undo_button = Shad.ShadButton(self)
        undo_button.setVariant(Shad.ShadButtonType.Outline)
        undo_button.setShadIcon(Shad.ShadIconType.Undo2)
        undo_button.setText("撤销")
        redo_button = Shad.ShadButton(self)
        redo_button.setVariant(Shad.ShadButtonType.Outline)
        redo_button.setShadIcon(Shad.ShadIconType.Redo2)
        redo_button.setText("重做")
        undo_button.clicked.connect(edit_view.undo)
        redo_button.clicked.connect(edit_view.redo)

        def update_undo_buttons():
            undo_button.setEnabled(edit_view.canUndo())
            redo_button.setEnabled(edit_view.canRedo())

        update_undo_buttons()
        edit_view.dataChanged.connect(update_undo_buttons)

        mode_segmented = Shad.ShadSegmented(self)
        mode_segmented.addItem("")
        mode_segmented.addItem("")
        mode_segmented.setCurrentIndex(
            kOverwriteModeIndex if edit_view.isOverwriteMode() else kInsertModeIndex
        )
        mode_segmented.setItemText(kOverwriteModeIndex, "覆盖")
        mode_segmented.setItemText(kInsertModeIndex, "插入")

        def on_mode_index(index):
            edit_view.setOverwriteMode(index != kInsertModeIndex)

        def on_overwrite_mode_changed(overwrite_mode):
            mode_segmented.setCurrentIndex(
                kOverwriteModeIndex if overwrite_mode else kInsertModeIndex
            )

        mode_segmented.currentIndexChanged.connect(on_mode_index)
        edit_view.overwriteModeChanged.connect(on_overwrite_mode_changed)
        edit_label = create_muted_label(self)

        def update_edit_label():
            if edit_view.isModified():
                edit_label.setText("共 %d 字节，已修改" % edit_view.size())
            else:
                edit_label.setText("共 %d 字节，未修改" % edit_view.size())

        update_edit_label()
        edit_view.dataChanged.connect(update_edit_label)
        edit_view.modifiedChanged.connect(update_edit_label)
        self.add_row(edit_card, [undo_button, redo_button, mode_segmented])
        self.add_stretch_item(edit_card, edit_view)
        self.add_item(edit_card, edit_label)

        # 查找
        find_card = self.add_section(
            "查找",
            "find 查找字节序列并选中匹配，到末尾后回绕；组件获得焦点时 Ctrl+F 打开查找栏，F3 查找下一个，Shift+F3 查找上一个",
        )
        find_view = create_hex_view(self)
        find_view.setData(create_sample_data())
        open_find_button = Shad.ShadButton(self)
        open_find_button.setVariant(Shad.ShadButtonType.Outline)
        open_find_button.setShadIcon(Shad.ShadIconType.Search)
        open_find_button.setText("打开查找栏")
        open_find_button.clicked.connect(lambda: find_view.setFindBarVisible(True))
        find_label = create_muted_label(self)
        last_find_offset = {"offset": kNoFindResult}

        def update_find_label():
            offset = last_find_offset["offset"]
            if offset == kNoFindResult:
                find_label.setText("尚未查找")
                return
            find_label.setText("未找到" if offset < 0 else "找到，偏移 0x%s" % format(offset, "X"))

        update_find_label()

        def on_find_finished(offset):
            last_find_offset["offset"] = offset
            update_find_label()

        find_view.findFinished.connect(on_find_finished)
        self.add_row(find_card, [open_find_button])
        self.add_stretch_item(find_card, find_view)
        self.add_item(find_card, find_label)
