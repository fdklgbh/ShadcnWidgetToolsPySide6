"""shadcn-designer 插件的无窗口集成回归。

在仓库根目录运行（真实 PySide6 / Qt 6.10.1；不会打开 Designer 窗口）：
    .venv/Scripts/python.exe scripts/check_designer_integration.py

覆盖：116 个包装类的原生继承、可写设计期属性与预览，Designer 注册接口返回的
分组/容器/XML，Qt uic 对全部控件的编译与实例化，QScrollArea / QStackedWidget
预置子控件的运行时挂接，以及真实 Designer 保存的嵌套 StackedWidget 示例。
真正的 Designer GUI 拖放与保存验收见 docs/designer.md。
"""
from __future__ import annotations

import copy
import importlib.util
import os
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
for _path in (ROOT / "src", ROOT / "designer"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtDesigner import QPyDesignerCustomWidgetCollection
from PySide6.QtWidgets import QApplication, QComboBox, QWidget

from shadcn.bootstrap import load
from shadcn_designer import registry, wrappers

RESULTS: list[str] = []


def _pass(message: str) -> None:
    RESULTS.append(message)
    print(f"PASS {message}", flush=True)


def _compile_ui(ui_path: Path, output_path: Path) -> None:
    """用 PySide6 自带的真实 uic 可执行文件生成 Python，不经 pyside6-uic 包装脚本。"""
    import PySide6

    executable = Path(PySide6.__file__).with_name("uic.exe" if os.name == "nt" else "uic")
    assert executable.is_file(), f"缺少 uic 可执行文件: {executable}"
    result = subprocess.run(
        [str(executable), "-g", "python", str(ui_path), "-o", str(output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    assert result.returncode == 0, f"uic 失败 ({result.returncode}): {result.stdout}\n{result.stderr}"
    assert output_path.is_file(), "uic 未生成 Python 文件"


def _load_generated(path: Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def check_metadata() -> None:
    from importlib.metadata import distribution

    import shadcn_designer
    from shadcn import __version__ as library_version

    assert shadcn_designer.__version__ == library_version
    dist = distribution("shadcn-designer")
    assert dist.version == library_version
    points = [(ep.name, ep.value) for ep in dist.entry_points if ep.group == "console_scripts"]
    assert points == [("shadcn-designer", "shadcn_designer:main")], points
    requires = {req.split(" ")[0].split("=")[0].split("<")[0].split(">")[0].lower() for req in (dist.requires or [])}
    assert requires == {"shadcn", "pyside6"}, requires
    _pass(f"shadcn-designer {library_version} 是独立发行包，只有 shadcn-designer 控制台入口")


def check_catalog() -> None:
    specs = registry.WIDGET_SPECS
    total = len(specs)
    assert isinstance(specs, tuple) and total > 0
    names = tuple(spec.widget_type.__name__ for spec in specs)
    assert len(set(names)) == total
    assert isinstance(wrappers.DESIGNER_WIDGET_NAMES, tuple)
    assert names == wrappers.DESIGNER_WIDGET_NAMES
    counts = {key: sum(1 for name, _, _ in entries) for key, entries in registry._CATALOG_BY_GROUP.items()}
    assert counts == {key: len(entries) for key, entries in registry._CATALOG_BY_GROUP.items()}, counts
    assert len(registry.EXPECTED_GROUPS) == len(registry.CATEGORY_LABELS)
    assert len(registry.EXCLUDED_WIDGETS) > 0
    assert not (set(names) & set(registry.EXCLUDED_WIDGETS))
    assert registry.CONTAINER_WIDGETS == {"ShadCard", "ShadScrollArea", "ShadResizable", "ShadStackedWidget"}
    _pass(f"控件目录：{total} 个唯一类、{len(registry.EXPECTED_GROUPS)} 组、{len(registry.EXCLUDED_WIDGETS)} 个明确排除类；包装名清单是真正的 tuple")


def check_wrapper_instances() -> None:
    Shad = load()
    assert wrappers.Shad is Shad
    for spec in registry.WIDGET_SPECS:
        name = spec.widget_type.__name__
        native = getattr(Shad, name)
        widget = spec.widget_type()
        try:
            assert isinstance(widget, native) and isinstance(widget, QWidget), name
            assert type(widget).__name__ == name and type(widget).__module__ == "shadcn_designer.wrappers"
            for property_name, expected in wrappers._PREVIEW_DEFAULTS.get(name, ()):
                actual = widget.property(property_name)
                assert actual == expected, f"{name}.{property_name}: {actual!r} != {expected!r}"
            if name == "ShadComboBox":
                assert isinstance(widget, QComboBox) and widget.count() == 3
                assert [widget.itemText(i) for i in range(3)] == ["选项一", "选项二", "选项三"]
        finally:
            widget.deleteLater()
            QApplication.processEvents()
    _pass(f"{len(registry.WIDGET_SPECS)} 个包装类均可默认构造，原生继承和全部可写预览属性值吻合（含带初值的动态内容）")


def check_registration():
    total = len(registry.WIDGET_SPECS)
    count = registry.register_all()
    assert count == total
    collection = QPyDesignerCustomWidgetCollection.instance()
    interfaces = collection.customWidgets()
    assert len(interfaces) == total, len(interfaces)
    by_name = {iface.name(): iface for iface in interfaces}
    assert len(by_name) == total
    for spec in registry.WIDGET_SPECS:
        name = spec.widget_type.__name__
        iface = by_name[name]
        assert iface.group() == spec.group, name
        assert iface.toolTip() == spec.tool_tip, name
        assert iface.includeFile() == "shadcn_designer.wrappers", name
        assert bool(iface.isContainer()) == spec.container, name
        root = ET.fromstring(iface.domXml())
        assert root.tag == "ui" and root.get("language") == "c++", name
        widget = root.find("widget")
        assert widget.get("class") == name and widget.get("name") == spec.object_name, name
        rect = widget.find("./property[@name='geometry']/rect")
        assert rect is not None, name
        assert tuple(int(rect.findtext(key)) for key in ("x", "y", "width", "height")) == (0, 0, spec.width, spec.height), name
        resizable = widget.find("./property[@name='widgetResizable']/bool")
        assert (resizable is not None) == spec.widget_resizable, name
        children = widget.findall("widget")
        if spec.child_widget_name:
            assert len(children) == 1 and children[0].get("class") == "QWidget", name
            assert children[0].get("name") == spec.child_widget_name, name
        else:
            assert children == [], name
        custom = root.find("./customwidgets/customwidget")
        assert custom is not None and custom.findtext("class") == name, name
        assert custom.findtext("header") == "shadcn_designer.wrappers", name
        assert custom.findtext("extends") == registry._designer_base_class(spec.widget_type), name
    _pass(f"QPyDesignerCustomWidgetCollection 返回 {total} 个接口：名称、分组、提示、容器标志、默认 XML 全部吻合")
    return interfaces


def _union_ui(interfaces) -> str:
    root = ET.Element("ui", {"version": "4.0"})
    ET.SubElement(root, "class").text = "AllWidgetsForm"
    host = ET.SubElement(root, "widget", {"class": "QWidget", "name": "AllWidgetsForm"})
    geometry = ET.SubElement(host, "property", {"name": "geometry"})
    rect = ET.SubElement(geometry, "rect")
    for key, value in (("x", 0), ("y", 0), ("width", 1600), ("height", 1200)):
        ET.SubElement(rect, key).text = str(value)
    ET.SubElement(host, "property", {"name": "windowTitle"}).append(ET.Element("string"))
    host.find("./property[@name='windowTitle']/string").text = "AllWidgetsForm"
    customwidgets = ET.SubElement(root, "customwidgets")
    seen: set[str] = set()
    for iface in interfaces:
        source = ET.fromstring(iface.domXml())
        widget = source.find("widget")
        assert widget is not None
        host.append(copy.deepcopy(widget))
        custom = source.find("./customwidgets/customwidget")
        assert custom is not None
        name = custom.findtext("class")
        if name not in seen:
            customwidgets.append(copy.deepcopy(custom))
            seen.add(name)
    ET.SubElement(root, "resources")
    ET.SubElement(root, "connections")
    ET.indent(root, space=" ")
    return "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n" + ET.tostring(root, encoding="unicode")


def check_all_uic(interfaces) -> None:
    with tempfile.TemporaryDirectory(prefix="shadcn-designer-uic-") as temp:
        folder = Path(temp)
        ui_path = folder / "all_widgets.ui"
        py_path = folder / "all_widgets_uic.py"
        ui_path.write_text(_union_ui(interfaces), encoding="utf-8")
        _compile_ui(ui_path, py_path)
        generated = py_path.read_text(encoding="utf-8")
        assert "from shadcn_designer.wrappers import" in generated
        module = _load_generated(py_path, "_shadcn_designer_all_widgets_ui")
        host = QWidget()
        ui = module.Ui_AllWidgetsForm()
        ui.setupUi(host)
        for spec in registry.WIDGET_SPECS:
            widget = getattr(ui, spec.object_name, None)
            if widget is None:
                widget = host.findChild(spec.widget_type, spec.object_name)
            assert isinstance(widget, spec.widget_type), spec.object_name
            assert widget.objectName() == spec.object_name
            assert widget.parent() is not None, spec.object_name
            if spec.child_widget_name == "scrollAreaWidgetContents":
                contents = widget.widget()
                assert type(contents) is QWidget and contents.objectName() == "scrollAreaWidgetContents", spec.object_name
                # QScrollArea puts its contents widget under the viewport.
                assert widget.isAncestorOf(contents), spec.object_name
            elif spec.child_widget_name == "page":
                assert widget.count() == 1 and widget.currentIndex() == 0, spec.object_name
                page = widget.widget(0)
                assert type(page) is QWidget and page.objectName() == "page", spec.object_name
                assert page.parent() is widget, spec.object_name
        assert ui.shadButton.text() == "按钮"
        assert ui.shadComboBox.count() == 3
        host.deleteLater()
        QApplication.processEvents()
    _pass(f"真实 uic.exe 编译包含全部 {len(registry.WIDGET_SPECS)} 个控件的 .ui 并 setupUi 成功；类型、名称、父子关系均正确")


def check_nested_fixture() -> None:
    fixture = ROOT / "docs" / "examples" / "designer-nested.ui"
    assert fixture.is_file()
    tree = ET.parse(fixture)
    stack = tree.find(".//widget[@class='ShadStackedWidget']")
    assert stack is not None and stack.find("widget").get("name") == "page"
    assert stack.find("widget/widget").get("class") == "ShadButton"
    with tempfile.TemporaryDirectory(prefix="shadcn-designer-nested-") as temp:
        folder = Path(temp)
        py_path = folder / "nested_uic.py"
        _compile_ui(fixture, py_path)
        module = _load_generated(py_path, "_shadcn_designer_nested_ui")
        host = QWidget()
        ui = module.Ui_StackedForm()
        ui.setupUi(host)
        stack_widget = getattr(ui, "shadStackedWidget")
        assert isinstance(stack_widget, wrappers.ShadStackedWidget)
        assert stack_widget.count() == 1 and stack_widget.currentIndex() == 0
        assert (stack_widget.x(), stack_widget.y(), stack_widget.width(), stack_widget.height()) == (80, 100, 360, 240)
        page = stack_widget.widget(0)
        assert type(page) is QWidget and page.objectName() == "page" and page.parent() is stack_widget
        button = getattr(ui, "shadButton")
        assert isinstance(button, wrappers.ShadButton) and button.parent() is page
        assert (button.x(), button.y(), button.width(), button.height()) == (80, 80, 88, 42)
        assert button.text() == "按钮"
        host.deleteLater()
        QApplication.processEvents()
    _pass("真实 Designer 保存的嵌套示例经 uic 运行正确：页面成为 StackedWidget 的 page，按钮是 page 的子控件")


def check_launcher() -> None:
    import PySide6.scripts.pyside_tool as pyside_tool

    import shadcn_designer
    from shadcn_designer import launcher

    keys = ("PYSIDE_DESIGNER_PLUGINS", "PYTHONPATH", "PYTHONHOME", "TEMP", "TMP", "TMPDIR", "SHADCN_DESIGNER_TEMP", "LOCALAPPDATA", "XDG_CACHE_HOME")
    saved = {key: os.environ.get(key) for key in keys}
    original = pyside_tool.designer
    called = []
    try:
        def fake_designer():
            called.append(True)
            return 0
        pyside_tool.designer = fake_designer
        with tempfile.TemporaryDirectory(prefix="shadcn-designer-launcher-") as temp:
            work = Path(temp)
            valid = work / "valid-temp"
            valid.mkdir()
            for key in launcher._TEMP_ENV_KEYS:
                os.environ[key] = str(valid)
            os.environ.pop("SHADCN_DESIGNER_TEMP", None)
            assert launcher.main() == 0 and called == [True]
            assert all(os.environ[key] == str(valid.resolve()) for key in launcher._TEMP_ENV_KEYS)
            plugin_dir = Path(shadcn_designer.__file__).resolve().parent / "plugins"
            assert os.environ["PYSIDE_DESIGNER_PLUGINS"].split(os.pathsep)[0] == str(plugin_dir)
            assert (plugin_dir / "register_shadcn_widgets.py").is_file()
            assert str(Path(shadcn_designer.__file__).resolve().parent.parent) in os.environ.get("PYTHONPATH", "").split(os.pathsep)
            if os.name == "nt":
                assert os.environ["PYTHONHOME"] == sys.base_prefix

            # 无效的 TEMP 必须被跳过，而不是让 Designer 稍后在 Qt 内报「拒绝访问」。
            not_a_dir = work / "not-a-dir"
            not_a_dir.write_text("not a directory", encoding="utf-8")
            cache_root = work / "cache"
            for key in (*launcher._TEMP_ENV_KEYS, "LOCALAPPDATA", "XDG_CACHE_HOME"):
                os.environ[key] = str(not_a_dir)
            os.environ["LOCALAPPDATA"] = str(cache_root)
            os.environ["XDG_CACHE_HOME"] = str(cache_root)
            called.clear()
            assert launcher.main() == 0 and called == [True]
            expected_cache = cache_root / "shadcn-designer" / "temp"
            assert expected_cache.is_dir() and launcher._is_writable_directory(expected_cache)
            assert all(os.environ[key] == str(expected_cache.resolve()) for key in launcher._TEMP_ENV_KEYS)

            # 显式覆盖优先；即使原 TEMP 可用，也使用调用方指定的目录。
            override = work / "explicit-override"
            os.environ["SHADCN_DESIGNER_TEMP"] = str(override)
            for key in launcher._TEMP_ENV_KEYS:
                os.environ[key] = str(valid)
            called.clear()
            assert launcher.main() == 0 and called == [True]
            assert override.is_dir() and all(os.environ[key] == str(override.resolve()) for key in launcher._TEMP_ENV_KEYS)

            # 显式覆盖也不可写时给出错误且绝不启动 Qt。
            called.clear()
            os.environ["SHADCN_DESIGNER_TEMP"] = str(not_a_dir / "child")
            assert launcher.main() == 1 and called == []
    finally:
        pyside_tool.designer = original
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    _pass("启动器把插件目录放到 PYSIDE_DESIGNER_PLUGINS 首位、传播导入路径、保留 Designer 返回值并为不可写 TEMP 选择可写目录")


def main() -> int:
    app = QApplication.instance() or QApplication([])
    failures = []
    checks = [
        ("metadata", check_metadata),
        ("catalog", check_catalog),
        ("wrapper instances", check_wrapper_instances),
    ]
    interfaces = None
    for name, fn in checks:
        try:
            fn()
        except Exception as exc:
            traceback.print_exc()
            failures.append(f"{name}: {type(exc).__name__}: {exc}")
    try:
        interfaces = check_registration()
    except Exception as exc:
        traceback.print_exc()
        failures.append(f"registration: {type(exc).__name__}: {exc}")
    later = [("uic all widgets", lambda: check_all_uic(interfaces)), ("nested fixture", check_nested_fixture), ("launcher", check_launcher)]
    for name, fn in later:
        if name == "uic all widgets" and interfaces is None:
            continue
        try:
            fn()
        except Exception as exc:
            traceback.print_exc()
            failures.append(f"{name}: {type(exc).__name__}: {exc}")
    total = len(RESULTS) + len(failures)
    print(f"SUMMARY {len(RESULTS)} / {total} passed; failures: {failures}", flush=True)
    for widget in QApplication.topLevelWidgets():
        widget.close()
    app.processEvents()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(1 if failures else 0)


if __name__ == "__main__":
    main()
