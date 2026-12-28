"""差异对比页：1:1 移植 ShadcnWidgetToolsExample/ExamplePage/DiffViewPage.cpp。"""

from shadcn_pyside.bootstrap import load
from shadcn_pyside.pages.example import ExamplePage, keep

Shad = load()

kContextLines = 2


def old_code():
    return (
        "#include <QString>\n"
        "\n"
        "int sum(const QList<int>& values)\n"
        "{\n"
        "    int total = 0;\n"
        "    for (int i = 0; i < values.size(); ++i)\n"
        "    {\n"
        "        total += values[i];\n"
        "    }\n"
        "    return total;\n"
        "}\n"
        "\n"
        "void printSum(const QList<int>& values)\n"
        "{\n"
        '    qDebug() << "sum:" << sum(values);\n'
        "}\n"
    )


def new_code():
    return (
        "#include <QList>\n"
        "#include <QString>\n"
        "\n"
        "qint64 sum(const QList<int>& values)\n"
        "{\n"
        "    qint64 total = 0;\n"
        "    for (const int value : values)\n"
        "    {\n"
        "        total += value;\n"
        "    }\n"
        "    return total;\n"
        "}\n"
        "\n"
        "void printSum(const QList<int>& values)\n"
        "{\n"
        '    qInfo() << "sum:" << sum(values);\n'
        "}\n"
    )


def old_notes():
    return (
        "# Release Notes\n"
        "\n"
        "The chart components are rendered on the GPU through QRhi and fall back to the CPU "
        "when no GPU is available, so they keep working on remote desktops and virtual machines.\n"
        "\n"
        "The example program ships prebuilt packages for Windows and macOS.\n"
    )


def new_notes():
    return (
        "# Release Notes\n"
        "\n"
        "The chart components are rendered on the GPU through QRhi and fall back to software "
        "rendering when no GPU is available, so they keep working on remote desktops, virtual "
        "machines and containers.\n"
        "\n"
        "The example program ships prebuilt packages for Windows, macOS and Linux.\n"
    )


def old_config():
    return (
        "{\n"
        '  "name": "dashboard",\n'
        '  "version": "1.0.0",\n'
        '  "private": true,\n'
        '  "scripts": {\n'
        '    "dev": "vite",\n'
        '    "build": "vite build",\n'
        '    "preview": "vite preview",\n'
        '    "lint": "eslint ."\n'
        "  },\n"
        '  "dependencies": {\n'
        '    "clsx": "^2.1.1",\n'
        '    "lucide-react": "^0.468.0",\n'
        '    "react": "^18.3.1",\n'
        '    "react-dom": "^18.3.1",\n'
        '    "tailwind-merge": "^2.5.5"\n'
        "  },\n"
        '  "devDependencies": {\n'
        '    "eslint": "^9.17.0",\n'
        '    "tailwindcss": "^3.4.17",\n'
        '    "typescript": "^5.7.2",\n'
        '    "vite": "^6.0.5"\n'
        "  }\n"
        "}\n"
    )


def new_config():
    return (
        "{\n"
        '  "name": "dashboard",\n'
        '  "version": "1.1.0",\n'
        '  "private": true,\n'
        '  "scripts": {\n'
        '    "dev": "vite",\n'
        '    "build": "vite build",\n'
        '    "preview": "vite preview",\n'
        '    "lint": "eslint ."\n'
        "  },\n"
        '  "dependencies": {\n'
        '    "clsx": "^2.1.1",\n'
        '    "lucide-react": "^0.468.0",\n'
        '    "react": "^18.3.1",\n'
        '    "react-dom": "^18.3.1",\n'
        '    "tailwind-merge": "^2.5.5"\n'
        "  },\n"
        '  "devDependencies": {\n'
        '    "eslint": "^9.17.0",\n'
        '    "tailwindcss": "^3.4.17",\n'
        '    "typescript": "^5.7.2",\n'
        '    "vite": "^6.0.5",\n'
        '    "vitest": "^2.1.8"\n'
        "  }\n"
        "}\n"
    )


class DiffViewPage(ExamplePage):
    """ShadDiffView 示例页。"""

    def __init__(self, parent=None):
        super().__init__(
            "差异对比",
            "ShadDiffView：按行比较两段文本，标出新增、删除与行内发生变化的字符。",
            parent,
        )

        unified_card = self.add_section(
            "统一视图",
            'setTexts 设置旧文本与新文本，setLanguage("cpp") 开启语法高亮；左侧两列分别是旧行号与新行号',
        )
        unified_view = Shad.ShadDiffView(old_code(), new_code(), self)
        unified_view.setLanguage("cpp")
        count_label = Shad.ShadLabel(self)
        count_label.setColorRole(Shad.ShadThemeType.MutedForeground)
        count_label.setText(
            "新增 {} 行，删除 {} 行".format(
                unified_view.getAddedLineCount(), unified_view.getRemovedLineCount()
            )
        )
        self.add_stretch_item(unified_card, unified_view)
        self.add_item(unified_card, count_label)

        split_card = self.add_section("分栏视图", "setMode(Split)：旧文本在左、新文本在右，开关可随时切换")
        split_switch = Shad.ShadSwitch(self)
        split_switch.setChecked(True)
        split_switch.setText("分栏视图")
        split_view = Shad.ShadDiffView(old_code(), new_code(), self)
        split_view.setLanguage("cpp")
        split_view.setMode(Shad.ShadDiffViewType.Mode.Split)
        split_switch.toggled.connect(
            lambda checked: split_view.setMode(
                Shad.ShadDiffViewType.Mode.Split if checked else Shad.ShadDiffViewType.Mode.Unified
            )
        )
        self.add_item(split_card, split_switch)
        self.add_stretch_item(split_card, split_view)

        fold_card = self.add_section(
            "折叠未改动的行",
            "setContextLines(2)：每处改动前后只保留 2 行，其余未改动的行折叠为一行，点击后展开",
        )
        fold_view = Shad.ShadDiffView(old_config(), new_config(), self)
        fold_view.setLanguage("json")
        fold_view.setContextLines(kContextLines)
        self.add_stretch_item(fold_card, fold_view)

        wrap_card = self.add_section(
            "自动换行与选择", "setWordWrap(true) 让长行在栏位内折行；setSelectable(false) 关闭文字选择与复制"
        )
        wrap_switch = Shad.ShadSwitch(self)
        wrap_switch.setChecked(True)
        wrap_switch.setText("自动换行")
        selectable_switch = Shad.ShadSwitch(self)
        selectable_switch.setChecked(True)
        selectable_switch.setText("可选择")
        wrap_view = Shad.ShadDiffView(old_notes(), new_notes(), self)
        wrap_view.setWordWrap(True)
        wrap_switch.toggled.connect(lambda checked: wrap_view.setWordWrap(checked))
        selectable_switch.toggled.connect(lambda checked: wrap_view.setSelectable(checked))
        self.add_row(wrap_card, [wrap_switch, selectable_switch])
        self.add_stretch_item(wrap_card, wrap_view)

        keep(
            unified_view,
            count_label,
            split_switch,
            split_view,
            fold_view,
            wrap_switch,
            selectable_switch,
            wrap_view,
        )
