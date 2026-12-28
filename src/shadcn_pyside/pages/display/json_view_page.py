"""JSON 查看器页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/JsonViewPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage

Shad = load()

Color = Shad.ShadThemeType.ThemeColor
Variant = Shad.ShadButtonType.Variant

kViewHeight = 320
kEditorHeight = 160
kSampleExpandDepth = 2

SAMPLE_JSON = (
    '{"name":"example-app","version":"2.4.1","private":false,"license":null,'
    '"downloads":128450,"ratio":0.875,"keywords":["qt","widgets","json"],'
    '"repository":{"type":"git","url":"https://example.com/example-app.git",'
    '"branches":{"default":"main","protected":["main","release"]}},'
    '"contributors":[{"name":"Alice","commits":312,"active":true},'
    '{"name":"Bob","commits":97,"active":false}],'
    '"description":"多行文字\\n第二行，包含制表符\\t与引号 \\"quoted\\""}'
)

EDITOR_JSON = '{\n  "id": 1,\n  "items": [1, 2, 3],\n  "ok": true\n}'

EDITABLE_JSON = (
    '{"title":"待办清单","done":false,"count":2,"tags":["work","home"],'
    '"owner":{"name":"Alice","email":null}}'
)


def create_outline_button(parent):
    button = Shad.ShadButton(parent)
    button.setVariant(Variant.Outline)
    return button


class JsonViewPage(ExamplePage):
    """ShadJsonView 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "JSON 查看器",
            "ShadJsonView：树形显示 JSON，可展开折叠、按类型着色，右键复制值或路径。",
            parent,
        )

        self._build_basic()
        self._build_parse()
        self._build_edit()

    def _build_basic(self):
        card = self.add_section(
            "基础用法",
            "setJson 载入内容；点击箭头或双击行展开折叠，方向键移动当前项，"
            "折叠时显示子项数；右上角按钮复制原文",
        )
        view = Shad.ShadJsonView(self)
        view.setFixedHeight(kViewHeight)
        view.setCopyButtonVisible(True)
        view.setInitialExpandDepth(kSampleExpandDepth)
        view.setJson(SAMPLE_JSON)

        expand_all_button = create_outline_button(self)
        expand_all_button.setText("展开全部")
        expand_all_button.clicked.connect(lambda: view.expandAll())

        collapse_all_button = create_outline_button(self)
        collapse_all_button.setText("折叠全部")
        collapse_all_button.clicked.connect(lambda: view.collapseAll())

        depth_button = create_outline_button(self)
        depth_button.setText("展开到第 {} 层".format(kSampleExpandDepth))
        depth_button.clicked.connect(lambda: view.expandToDepth(kSampleExpandDepth))

        path_label = Shad.ShadLabel(self)
        path_label.setColorRole(Color.MutedForeground)

        def update_path_label(*_args):
            path = view.getCurrentPath()
            path_label.setText("未选中" if not path else "当前路径：{}".format(path))

        update_path_label()
        view.currentPathChanged.connect(update_path_label)

        self.add_row(card, [expand_all_button, collapse_all_button, depth_button])
        self.add_stretch_item(card, view)
        self.add_item(card, path_label)

    def _build_parse(self):
        card = self.add_section(
            "解析输入",
            "setJson 解析失败时返回 false 并发出 parseFailed，原内容保持不变",
        )
        editor = Shad.ShadTextarea(self)
        editor.setFixedHeight(kEditorHeight)
        editor.setPlainText(EDITOR_JSON)

        parse_view = Shad.ShadJsonView(self)
        parse_view.setFixedHeight(kViewHeight)
        parse_view.setInitialExpandDepth(-1)
        parse_view.setPlaceholderText("暂无内容")

        status_label = Shad.ShadLabel(self)

        def on_parse_failed(message, offset):
            status_label.setColorRole(Color.Destructive)
            status_label.setText("解析失败（位置 {}）：{}".format(offset, message))

        parse_view.parseFailed.connect(on_parse_failed)

        parse_button = Shad.ShadButton(self)
        parse_button.setText("解析")

        def parse_json():
            if parse_view.setJson(editor.toPlainText()):
                status_label.setColorRole(Color.MutedForeground)
                status_label.setText("解析成功")

        parse_button.clicked.connect(parse_json)

        self.add_stretch_item(card, editor)
        self.add_row(card, [parse_button, status_label])
        self.add_stretch_item(card, parse_view)

    def _build_edit(self):
        card = self.add_section(
            "编辑",
            "setReadOnly(false) 后可编辑：双击值或键名编辑，右键添加和删除，Ctrl+Z 撤销",
        )
        edit_view = Shad.ShadJsonView(self)
        edit_view.setFixedHeight(kViewHeight)
        edit_view.setInitialExpandDepth(-1)
        edit_view.setReadOnly(False)
        edit_view.setJson(EDITABLE_JSON)

        undo_button = create_outline_button(self)
        undo_button.setText("撤销")
        undo_button.clicked.connect(lambda: edit_view.undo())

        redo_button = create_outline_button(self)
        redo_button.setText("重做")
        redo_button.clicked.connect(lambda: edit_view.redo())

        edited_label = Shad.ShadLabel(self)
        edited_label.setColorRole(Color.MutedForeground)
        state = {"path": ""}

        def update_edited_label():
            path = state["path"]
            edited_label.setText("尚未编辑" if not path else "最近编辑：{}".format(path))

        def update_history_buttons():
            undo_button.setEnabled(edit_view.canUndo())
            redo_button.setEnabled(edit_view.canRedo())

        update_edited_label()
        update_history_buttons()

        def on_value_edited(path):
            state["path"] = path
            update_edited_label()
            update_history_buttons()

        edit_view.valueEdited.connect(on_value_edited)

        self.add_row(card, [undo_button, redo_button])
        self.add_stretch_item(card, edit_view)
        self.add_item(card, edited_label)

