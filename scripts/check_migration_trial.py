"""逐项比对脚本生成页与手写页（控件状态、布局树、截图与信号联动）。

运行前提：已在仓库根目录初始化子模块并按 README 构建原生绑定，然后执行：
    .venv/Scripts/python.exe scripts/check_migration_trial.py
脚本只读取代码，不改动生产示例页面或注册表。
"""
from __future__ import annotations

import importlib
import importlib.util
import os
from pathlib import Path
import sys

from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QWidget

from shadcn.bootstrap import load


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from example.app import _configure_application


SAMPLES = Path(__file__).resolve().parent.parent / "docs" / "migration-trial-samples"
CASES = {
    "CheckboxPage": "example.pages.forms.checkbox_page",
    "BadgePage": "example.pages.display.badge_page",
    "SwitchPage": "example.pages.forms.switch_page",
}


def flush() -> None:
    app.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


def describe(widget) -> tuple:
    """用于比较的稳定可读属性快照；覆盖这三个页面最终会展示的状态。"""
    fields = [type(widget).__name__]
    if isinstance(widget, Shad.ShadCard):
        fields += [widget.getTitle(), widget.getDescription()]
    if isinstance(widget, Shad.ShadCheckbox):
        fields += [widget.text(), widget.isChecked(), widget.isTristate(), int(widget.checkState().value), widget.isInvalid(), widget.isEnabled()]
    elif isinstance(widget, Shad.ShadSwitch):
        fields += [widget.text(), widget.isChecked(), widget.isEnabled()]
    elif isinstance(widget, Shad.ShadBadge):
        fields += [widget.getText(), repr(widget.getVariant()), repr(widget.getShadIcon()), widget.isEnabled()]
    elif isinstance(widget, Shad.ShadLabel):
        fields += [widget.text(), widget.isEnabled()]
    elif type(widget).__name__ == "ShadWidget":
        fields += [widget.getText() if hasattr(widget, "getText") else "", widget.isEnabled()]
    return tuple(fields)


def child_snapshot(page) -> list[tuple]:
    widgets = [page, *page.findChildren(QWidget)]
    return [describe(w) for w in widgets if type(w).__name__.startswith("Shad") or type(w) is QWidget]


def layout_snapshot(layout) -> list:
    def item(it):
        widget = it.widget()
        if widget is not None:
            return ("widget", describe(widget))
        child_layout = it.layout()
        if child_layout is not None:
            return ("layout", type(child_layout).__name__, [item(child_layout.itemAt(i)) for i in range(child_layout.count())])
        spacer = it.spacerItem()
        if spacer is not None:
            return ("spacer", spacer.sizePolicy().horizontalPolicy().name, spacer.sizePolicy().verticalPolicy().name)
        return ("other",)
    return [item(layout.itemAt(i)) for i in range(layout.count())]


def load_generated(cls_name: str):
    module_name = "_generated_" + cls_name
    path = SAMPLES / (cls_name + ".py")
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return getattr(module, cls_name)


def status_label(page):
    found = [x for x in page.findChildren(Shad.ShadLabel) if x.text().startswith("当前状态")]
    assert len(found) == 1, [x.text() for x in page.findChildren(Shad.ShadLabel)]
    return found[0]


Shad = load()
app = QApplication(sys.argv[:1])
_configure_application(app)

if __name__ == "__main__":
    for cls_name, manual_module in CASES.items():
        generated_cls = load_generated(cls_name)
        manual = getattr(importlib.import_module(manual_module), cls_name)()
        generated = generated_cls()
        assert manual.get_title() == generated.get_title(), cls_name + " title"
        assert manual._description_label.text() == generated._description_label.text(), cls_name + " description"
        manual_widgets, generated_widgets = child_snapshot(manual), child_snapshot(generated)
        assert manual_widgets == generated_widgets, (cls_name, "widget snapshot differs")
        manual_layout, generated_layout = layout_snapshot(manual._page_layout), layout_snapshot(generated._page_layout)
        assert manual_layout == generated_layout, (cls_name, "layout snapshot differs")
        manual.resize(1120, 760)
        generated.resize(1120, 760)
        manual.show()
        generated.show()
        for _ in range(20):
            app.processEvents()
        flush()
        manual_image = manual.grab().toImage().convertToFormat(QImage.Format.Format_ARGB32)
        generated_image = generated.grab().toImage().convertToFormat(QImage.Format.Format_ARGB32)
        if manual_image != generated_image:
            diff = sum(1 for y in range(manual_image.height()) for x in range(manual_image.width()) if manual_image.pixel(x, y) != generated_image.pixel(x, y))
            raise AssertionError(f"{cls_name} pixel mismatch: {diff} pixels")
        print(f"PASS {cls_name}: {len(generated_widgets)} widget descriptors, {len(generated_layout)} layout roots, exact pixel match {manual_image.width()}x{manual_image.height()}")
        if cls_name == "SwitchPage":
            manual_switches = manual.findChildren(Shad.ShadSwitch)
            generated_switches = generated.findChildren(Shad.ShadSwitch)
            assert [describe(x) for x in manual_switches] == [describe(x) for x in generated_switches]
            # 只切换第一个（飞行模式）开关；另外三个是禁用/初始选中状态样例。
            for checked in (True, False, True):
                manual_switches[0].setChecked(checked)
                generated_switches[0].setChecked(checked)
                flush()
                expected = "当前状态: 打开" if checked else "当前状态: 关闭"
                assert status_label(manual).text() == expected == status_label(generated).text()
            print("PASS SwitchPage: toggled signal refreshes both generated and manual status labels")
        manual.close()
        generated.close()
        del manual, generated
        flush()
    print("ALL MIGRATION TRIAL CHECKS PASSED")
    sys.stdout.flush()
    # 与参考应用 main 一致：绕开部分 Windows 环境解释器收尾时的 Qt 崩溃。
    os._exit(0)
