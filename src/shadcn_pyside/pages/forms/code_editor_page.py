"""代码编辑器页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/CodeEditorPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import FOCUS_RING_WIDTH, ExamplePage

Shad = load()

# 编辑器可视高度 240px，另加上下焦点环边距
EDITOR_HEIGHT = 240 + 2 * FOCUS_RING_WIDTH
SMALL_EDITOR_HEIGHT = 160 + 2 * FOCUS_RING_WIDTH
LANGUAGE_COMBO_WIDTH = 200

# 语言示例：名称、setLanguage 用的语言标识、示例代码
LANGUAGE_SAMPLES = (
    (
        "C++",
        "cpp",
        "#include <QApplication>\n"
        '#include "MainWindow.h"\n'
        "\n"
        "int main(int argc, char* argv[])\n"
        "{\n"
        "    QApplication app(argc, argv);\n"
        "    MainWindow window;\n"
        "    window.show();\n"
        "    return app.exec();\n"
        "}\n",
    ),
    (
        "Python",
        "python",
        "from dataclasses import dataclass\n"
        "\n"
        "\n"
        "@dataclass\n"
        "class User:\n"
        "    name: str\n"
        "    age: int = 0\n"
        "\n"
        "    def greet(self) -> str:\n"
        '        """返回问候语"""\n'
        '        return f"Hello, {self.name}!"\n',
    ),
    (
        "TypeScript",
        "ts",
        'type Status = "idle" | "loading" | "done"\n'
        "\n"
        "/* 读取用户列表 */\n"
        "export async function fetchUsers(page = 1): Promise<User[]> {\n"
        "  const response = await fetch(`/api/users?page=${page}`)\n"
        "  if (!response.ok) {\n"
        '    throw new Error("请求失败")\n'
        "  }\n"
        "  return response.json()\n"
        "}\n",
    ),
    (
        "JSON",
        "json",
        "{\n"
        '  "name": "shadcn-widget-tools",\n'
        '  "version": "0.1.0",\n'
        '  "private": true,\n'
        '  "dependencies": {\n'
        '    "qt": "6.8.0"\n'
        "  }\n"
        "}\n",
    ),
    (
        "CSS",
        "css",
        ".card {\n"
        "  display: flex;\n"
        "  gap: 1rem;\n"
        "  border-radius: 0.5rem;\n"
        "  color: #0a0a0a;\n"
        "}\n"
        "\n"
        ".card:hover {\n"
        "  background-color: rgb(245 245 245);\n"
        "}\n",
    ),
    (
        "Bash",
        "bash",
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "\n"
        'BUILD_DIR="build"\n'
        'cmake -S . -B "$BUILD_DIR" -DCMAKE_BUILD_TYPE=Release\n'
        'cmake --build "$BUILD_DIR" --parallel\n'
        'echo "构建完成"\n',
    ),
)

# Tab 宽度示例：用 Tab 缩进的 JavaScript
TAB_CODE = (
    "function clamp(value, min, max) {\n"
    "\tif (value < min) {\n"
    "\t\treturn min\n"
    "\t}\n"
    "\treturn Math.min(value, max)\n"
    "}\n"
)

# 错误态示例：version 不是合法的 JSON 字符串
INVALID_JSON = (
    "{\n"
    '  "name": "my-app",\n'
    '  "version": 0.1.0\n'
    "}\n"
)


def _create_editor(code, language, height, parent):
    editor = Shad.ShadCodeEditor(code, parent)
    editor.setLanguage(language)
    editor.setFixedHeight(height)
    return editor


class CodeEditorPage(ExamplePage):
    def __init__(self, parent=None):
        super().__init__(
            "代码编辑器",
            "ShadCodeEditor：带行号栏、语法高亮与当前行高亮的代码编辑器，继承 QPlainTextEdit。",
            parent,
        )

        # 编辑器内容可由用户修改，只在创建时设置一次
        samples = LANGUAGE_SAMPLES

        basic_card = self.add_section(
            "基础用法", "setLanguage 设置高亮语言，编辑时实时着色，光标所在行高亮"
        )
        self.add_stretch_item(
            basic_card,
            _create_editor(samples[0][2], samples[0][1], EDITOR_HEIGHT, self),
        )

        language_card = self.add_section(
            "切换语言", "支持 cpp、python、typescript、javascript、json、css、bash"
        )
        language_combo = Shad.ShadComboBox(self)
        language_combo.addItems([sample[0] for sample in samples])
        language_combo.setFixedWidth(LANGUAGE_COMBO_WIDTH)
        self.add_item(language_card, language_combo)
        language_editor = _create_editor(
            samples[0][2], samples[0][1], EDITOR_HEIGHT, self
        )
        self.add_stretch_item(language_card, language_editor)

        def on_language_changed(index):
            if index < 0 or index >= len(LANGUAGE_SAMPLES):
                return
            sample = LANGUAGE_SAMPLES[index]
            language_editor.setLanguage(sample[1])
            language_editor.setPlainText(sample[2])

        # 切换时按当前语言重新生成示例代码
        language_combo.currentIndexChanged.connect(on_language_changed)

        read_only_card = self.add_section(
            "只读", "setReadOnly(true) 后只能选择与复制，不显示当前行高亮"
        )
        read_only_editor = _create_editor(
            samples[3][2], samples[3][1], SMALL_EDITOR_HEIGHT, self
        )
        read_only_editor.setReadOnly(True)
        self.add_stretch_item(read_only_card, read_only_editor)

        numbers_card = self.add_section("隐藏行号", "setLineNumbersVisible(false) 隐藏行号栏")
        no_numbers_editor = _create_editor(
            samples[-1][2], samples[-1][1], SMALL_EDITOR_HEIGHT, self
        )
        no_numbers_editor.setLineNumbersVisible(False)
        self.add_stretch_item(numbers_card, no_numbers_editor)

        tab_card = self.add_section(
            "Tab 宽度", "setTabSize(2) 让 Tab 显示为 2 个空格宽"
        )
        tab_editor = _create_editor(TAB_CODE, "js", SMALL_EDITOR_HEIGHT, self)
        tab_editor.setTabSize(2)
        self.add_stretch_item(tab_card, tab_editor)

        invalid_card = self.add_section(
            "错误态", "setInvalid(true) 边框与焦点环变为 destructive 色"
        )
        invalid_editor = _create_editor(
            INVALID_JSON, "json", SMALL_EDITOR_HEIGHT, self
        )
        invalid_editor.setInvalid(True)
        self.add_stretch_item(invalid_card, invalid_editor)
