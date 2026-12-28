"""检查绑定层四个 std::function 适配器的行为、异常边界和生命周期。

在仓库根目录运行（Windows、装有项目 .venv 与已编译的 shadcn）：
    python scripts/check_callback_adapters.py

脚本会创建真实 Qt 控件并点击日期预设 / toast 按钮，不访问网络。回调抛出的
Python 异常由桥接层送入 sys.unraisablehook；测试只收集预期异常，不让宿主崩溃。
"""
from __future__ import annotations

import gc
import os
import sys
import traceback
import weakref
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

import shiboken6
from PySide6.QtCore import QCoreApplication, QDate, QEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

app = QApplication(sys.argv[:1])
from example import app as app_module
from shadcn import callbacks
from shadcn.bootstrap import load

app_module._configure_application(app)
S = load()
results = []


def flush_deleted():
    """同步测试中的 DeferredDelete（真实事件循环中由 Qt 自动处理）。"""
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


def close_host(host):
    host.hide()
    host.close()
    host.deleteLater()
    flush_deleted()
    gc.collect()


class Unraisables:
    """临时接管 sys.unraisablehook，收集从 C++ 回调边界传来的 Python 异常。"""
    def __enter__(self):
        self.items = []
        self.old = sys.unraisablehook
        sys.unraisablehook = lambda info: self.items.append(info)
        return self

    def __exit__(self, *exc):
        sys.unraisablehook = self.old
        return False

    def kinds(self):
        return [item.exc_type for item in self.items]


def case(name):
    def decorate(fn):
        try:
            fn()
        except Exception as error:
            results.append((name, False))
            print("FAIL", name, repr(error), flush=True)
            traceback.print_exc()
        else:
            results.append((name, True))
            print("PASS", name, flush=True)
        return fn
    return decorate


@case("row detail: lazy creation, reparenting, replacement and cleanup")
def check_row_detail():
    assert callable(getattr(S.ShadDataTable, "setRowDetailFactory", None))
    host = QWidget()
    layout = QVBoxLayout(host)
    table = S.ShadDataTable(host)
    layout.addWidget(table)
    table.setHeaderLabels(["名称", "说明"])
    for row in range(3):
        assert table.addRow([f"行 {row}", f"内容 {row}"]) == row
    host.resize(760, 500)
    host.show()
    QTest.qWait(80)
    assert not table.isRowExpanded(0)

    calls = []
    made = []
    events = []
    table.rowExpandedChanged.connect(lambda row, expanded: events.append((row, expanded)))

    def factory(row):
        calls.append(row)
        detail = QWidget()
        detail_layout = QVBoxLayout(detail)
        detail_layout.addWidget(QLabel(f"第 {row} 行详情"))
        made.append(weakref.ref(detail))
        return detail

    factory_ref = weakref.ref(factory)
    table.setRowDetailFactory(factory)  # 调用不立即创建控件
    del factory
    assert calls == []
    gc.collect()
    assert factory_ref() is not None, "native std::function must keep the callback alive"

    table.setRowExpanded(0, True)
    table.setRowExpanded(0, True)  # 已展开时不重复调用工厂
    assert calls == [0], calls
    assert table.isRowExpanded(0) is True and not table.isRowExpanded(1)
    QTest.qWait(30)
    detail = made[0]()
    assert detail is not None and shiboken6.isValid(detail)
    assert type(calls[0]) is int  # 行号是 Python int
    detail_parent = detail.parent()
    assert detail_parent is not None and table.isAncestorOf(detail)
    assert detail.isVisible(), "native table should show the returned detail widget"
    assert detail.x() == 0 and detail.width() >= 500 and detail.height() > 0
    assert detail.height() >= detail.sizeHint().height()
    detail_pointer = callbacks._pointer(detail)
    assert callbacks._retained.get(detail_pointer) is detail
    assert events == [(0, True)], events

    table.setRowExpanded(1, True)
    QTest.qWait(20)
    assert calls == [0, 1] and table.isRowExpanded(1) and table.isRowExpanded(0)
    second = made[1]()
    assert second is not None and second is not detail and second.isVisible()
    assert second.parent() == detail_parent
    # 非法的行号不调用 Python，也不改变现有展开状态。
    table.setRowExpanded(-1, True)
    table.setRowExpanded(99, True)
    assert calls == [0, 1] and events[-1] == (1, True)

    table.setRowExpanded(0, False)
    assert table.isRowExpanded(0) is False and events[-1] == (0, False)
    assert made[0]() is detail  # C++ deleteLater 尚未处理
    flush_deleted()
    gc.collect()
    assert detail_pointer not in callbacks._retained, "destroyed() must release the retained widget"
    assert not shiboken6.isValid(detail), "collapse should destroy the detail widget through deleteLater"
    del detail
    gc.collect()
    assert made[0]() is None, "released wrapper should also be collectable"

    # 收起全部只销毁对应行；随后重新绑定工厂应释放旧 Python 回调。
    table.collapseAllRows()
    assert not table.isRowExpanded(1) and not any(table.isRowExpanded(r) for r in range(3))
    flush_deleted()
    gc.collect()
    assert second is not None and not shiboken6.isValid(second)
    del second
    gc.collect()
    table.setRowDetailFactory(lambda row: None)
    gc.collect()
    assert factory_ref() is None, "replacing the factory must release the previous callable"
    made.clear(); calls.clear(); events.clear()

    # 工厂返回 None 是拒绝展开；同一次失败后仍可再次调用。
    table.setRowDetailFactory(lambda row: None)
    table.setRowExpanded(0, True)
    assert not table.isRowExpanded(0) and not [e for e in events if e[1]]

    # Python 异常转成 unraisable，不能穿过 C++ / Qt 栈；失败时等效返回 None。
    def broken_factory(row):
        raise RuntimeError("row factory failed")
    table.setRowDetailFactory(broken_factory)
    with Unraisables() as caught:
        table.setRowExpanded(0, True)
    assert caught.kinds() == [RuntimeError], caught.kinds()
    assert "row factory failed" in str(caught.items[0].exc_value)
    assert not table.isRowExpanded(0) and not [e for e in events if e[1]]

    # 错误返回类型也必须被挡住，后续恢复的工厂照常工作。
    table.setRowDetailFactory(lambda row: object())
    with Unraisables() as caught:
        table.setRowExpanded(0, True)
    assert caught.kinds() == [TypeError], caught.kinds()
    assert not table.isRowExpanded(0)

    # 错误参数不替换已经生效的工厂。
    good_calls = []
    good_details = []
    def good_factory(row):
        detail = QWidget()
        good_calls.append(row)
        good_details.append(detail)
        return detail
    table.setRowDetailFactory(good_factory)
    for bad in (42, "no", []):
        try:
            table.setRowDetailFactory(bad)
        except TypeError:
            pass
        else:
            raise AssertionError("non-callable factory accepted")
    table.setRowExpanded(0, True)
    QTest.qWait(20)
    assert good_calls == [0] and table.isRowExpanded(0)
    good_detail = good_details[0]
    assert callbacks._retained.get(callbacks._pointer(good_detail)) is good_detail

    # None 清除工厂并收起当前行；展开箭头禁用由 native 负责。
    old_widget = good_detail
    old_pointer = callbacks._pointer(old_widget)
    table.setRowDetailFactory(None)
    assert not table.isRowExpanded(0)
    flush_deleted()
    gc.collect()
    assert old_pointer not in callbacks._retained and not shiboken6.isValid(old_widget)
    table.setRowExpanded(0, True)
    assert not table.isRowExpanded(0) and not table.isRowExpanded(1)
    close_host(host)
    gc.collect()
    assert not callbacks._retained, "closing table must release retained details"


@case("date presets: dynamic ranges, static overloads, invalidation and exceptions")
def check_date_presets():
    P = S.ShadDatePickerType.Preset
    M = S.ShadDatePickerType.Mode
    picker = S.ShadDatePicker(M.DateRange)
    picker.setDisplayFormat("yyyy-MM-dd")
    picker.setMinimumDate(QDate(2026, 1, 1))
    picker.setMaximumDate(QDate(2026, 12, 31))
    picker.resize(360, 44)
    picker.show()
    QTest.qWait(40)
    selected = []
    picker.presetSelected.connect(lambda index: selected.append(index))
    state = {"calls": 0, "kind": "ok", "value": (QDate(2026, 12, 10), QDate(2026, 12, 12))}

    def resolve():
        state["calls"] += 1
        if state["kind"] == "raise":
            raise ValueError("resolver failed")
        if state["kind"] == "wrong":
            return (QDate(2026, 1, 1),)
        if state["kind"] == "none":
            return None
        return state["value"]

    def button(label):
        hits = [b for b in picker.findChildren(S.ShadButton) if b.text() == label]
        assert len(hits) == 1, (label, [b.text() for b in picker.findChildren(S.ShadButton)])
        return hits[0]

    resolver_ref = weakref.ref(resolve)
    picker.addPreset("动态区间", resolve)
    del resolve
    gc.collect()
    assert picker.getPresetCount() == 1
    assert state["calls"] >= 1, "native updatePresets evaluates the resolver to decide enabled state"
    assert resolver_ref() is not None
    dynamic = button("动态区间")
    picker.showPopup()
    QTest.qWait(60)
    assert picker.isPopupVisible() and dynamic.isVisible() and dynamic.isEnabled()
    before = state["calls"]
    dynamic.click()
    QTest.qWait(20)
    assert state["calls"] > before, "clicking the native preset button should call the resolver"
    assert picker.getRangeStart() == QDate(2026, 12, 10)
    assert picker.getRangeEnd() == QDate(2026, 12, 12)
    assert selected == [0]
    assert not picker.isPopupVisible(), "native closeOnSelect should still hide the popup"
    assert dynamic.getVariant() == S.ShadButtonType.Variant.Secondary, "current preset should be secondary"

    # 反转的范围由 native 排序；end 无效表示单日，可在单日模式下取用。
    state["value"] = (QDate(2026, 12, 22), QDate(2026, 12, 18))
    picker.showPopup()
    QTest.qWait(30)
    dynamic.click()
    QTest.qWait(20)
    assert picker.getRangeStart() == QDate(2026, 12, 18)
    assert picker.getRangeEnd() == QDate(2026, 12, 22)
    assert selected == [0, 0]

    state["value"] = (QDate(2026, 11, 7), QDate())
    picker.setMode(M.SingleDate)
    assert picker.getDate() == QDate() and picker.getPresetCount() == 1
    picker.showPopup()
    QTest.qWait(30)
    assert dynamic.isEnabled()
    dynamic.click()
    QTest.qWait(20)
    assert picker.getDate() == QDate(2026, 11, 7) and selected[-1] == 0

    # 起始日期无效 → 按钮禁用，点击不改变日期，也不调用 resolver。
    state["value"] = (QDate(), QDate(2026, 11, 8))
    picker.setMode(M.DateRange)
    picker.setDateRange(QDate(2026, 2, 3), QDate(2026, 2, 4))
    picker.showPopup()
    QTest.qWait(30)
    assert not dynamic.isEnabled()
    count_before = state["calls"]
    dynamic.click()
    assert state["calls"] == count_before
    assert (picker.getRangeStart(), picker.getRangeEnd()) == (QDate(2026, 2, 3), QDate(2026, 2, 4))

    # 超可选范围的结束日期同样禁用。
    state["value"] = (QDate(2026, 12, 28), QDate(2027, 1, 2))
    picker.showPopup()
    QTest.qWait(30)
    assert not dynamic.isEnabled()
    dynamic.click()
    assert picker.getRangeStart() == QDate(2026, 2, 3)
    picker.hidePopup()

    # 抛异常 / 返回 None / 错误形状都等效为不可用；异常不得越过 C++。
    with Unraisables() as caught:
        state["kind"] = "raise"
        picker.showPopup()
        QTest.qWait(20)
        assert not dynamic.isEnabled()
        dynamic.click()
        picker.hidePopup()
    assert caught.kinds() and all(k is ValueError for k in caught.kinds()), caught.kinds()
    assert any("resolver failed" in str(i.exc_value) for i in caught.items)
    caught.items.clear()  # tracebacks otherwise keep the resolver alive from the test harness

    state["kind"] = "none"
    picker.showPopup()
    QTest.qWait(20)
    assert not dynamic.isEnabled()
    dynamic.click()
    picker.hidePopup()

    with Unraisables() as caught:
        state["kind"] = "wrong"
        picker.showPopup()
        QTest.qWait(20)
        assert not dynamic.isEnabled()
        dynamic.click()
        picker.hidePopup()
    assert caught.kinds() and all(k is TypeError for k in caught.kinds()), caught.kinds()
    caught.items.clear()
    assert picker.getRangeStart() == QDate(2026, 2, 3)

    # 恢复动态范围并验证 keyword resolver；错误参数不改变已有预设数。
    state["kind"] = "ok"
    state["value"] = (QDate(2026, 5, 1), QDate(2026, 5, 3))
    picker.showPopup()
    QTest.qWait(20)
    assert dynamic.isEnabled()
    dynamic.click()
    QTest.qWait(20)
    assert picker.getRangeStart() == QDate(2026, 5, 1) and picker.getRangeEnd() == QDate(2026, 5, 3)
    for bad_call in (lambda: picker.addPreset("坏解析器", resolver=None), lambda: picker.addPreset("坏解析器", resolver=42)):
        try:
            bad_call()
        except TypeError:
            pass
        else:
            raise AssertionError("non-callable resolver accepted")
    assert picker.getPresetCount() == 1

    picker.clearPresets()
    assert picker.getPresetCount() == 0
    flush_deleted()
    gc.collect()
    assert not shiboken6.isValid(dynamic)
    assert resolver_ref() is None, "clearPresets must release the Python resolver"
    assert selected[-1] == 0

    # 原生静态重载仍可用（按 QDate 的固定范围）；新增的 callable 重载不遮蔽它。
    kw_calls = []
    def kw_resolver():
        kw_calls.append(1)
        return (QDate(2026, 8, 1), QDate(2026, 8, 2))
    picker.addPreset("固定区间", QDate(2026, 3, 1), QDate(2026, 3, 4))
    picker.addPreset("关键字区间", resolver=kw_resolver)
    assert picker.getPresetCount() == 2
    fixed_before = state["calls"]
    button("固定区间").click()
    assert picker.getRangeStart() == QDate(2026, 3, 1) and picker.getRangeEnd() == QDate(2026, 3, 4)
    assert selected[-1] == 0 and state["calls"] == fixed_before
    assert len(kw_calls) >= 1
    button("关键字区间").click()
    assert picker.getRangeStart() == QDate(2026, 8, 1) and picker.getRangeEnd() == QDate(2026, 8, 2)
    assert selected[-1] == 1
    picker.clearPresets()
    assert picker.getPresetCount() == 0
    flush_deleted()
    picker.addPreset(P.Today)
    assert picker.getPresetCount() == 1
    picker.clearPresets()
    flush_deleted()
    gc.collect()

    picker.hide()
    picker.deleteLater()
    flush_deleted()
    gc.collect()


@case("toast: callable property, click dispatch, update replacement and unraisable errors")
def check_toast_actions():
    host = QWidget()
    host.resize(860, 560)
    host.show()
    toaster = S.ShadToaster(host)
    toaster.setDuration(0)
    toaster.setAnimationDuration(0)
    QTest.qWait(40)
    calls = []
    signaled = []
    toaster.actionTriggered.connect(lambda toast_id: signaled.append(toast_id))

    def button(label, enabled=True):
        hits = [b for b in toaster.findChildren(S.ShadButton) if b.text() == label and (not enabled or b.isEnabled())]
        assert len(hits) == 1, (label, [b.text() for b in toaster.findChildren(S.ShadButton)])
        return hits[0]

    opt = S.ShadToastOptions()
    assert opt.onAction is None
    opt.title = "文件已删除"
    opt.actionText = "撤销"
    opt.duration = 0
    opt.closable = False
    first_calls = []
    def first_action():
        first_calls.append("first")
    first_ref = weakref.ref(first_action)
    opt.onAction = first_action
    assert opt.onAction is first_action
    first_id = toaster.add(opt)
    del first_action
    gc.collect()
    assert first_ref() is not None, "toast copy must retain onAction after caller drops its reference"

    second_calls = []
    def second_action():
        second_calls.append("second")
    second_ref = weakref.ref(second_action)
    opt.title = "配置已更新"
    opt.actionText = "重做"
    opt.onAction = second_action
    second_id = toaster.add(opt)
    del second_action
    gc.collect()
    assert second_ref() is not None
    # 修改同一个 options 对象后，第一条原生 toast 的副本不应该改变。
    assert first_ref() is not None and first_id != second_id
    QTest.qWait(40)

    first_button = button("撤销")
    second_button = button("重做")
    # 新 toast 在最前展开；较早的一条收起时只显示 peek，其按钮不可见但 click() 仍走原生 clicked。
    assert second_button.isVisible()
    assert not first_calls and not second_calls and not signaled
    first_button.click()
    assert first_calls == ["first"] and second_calls == []
    assert signaled == [first_id], signaled
    second_button.click()
    assert second_calls == ["second"] and first_calls == ["first"]
    assert signaled == [first_id, second_id], signaled

    # updateToast 替换选项，旧回调的原生引用应在赋值后立即消失。
    replacement_calls = []
    def replacement_action():
        replacement_calls.append("replacement")
    replacement_ref = weakref.ref(replacement_action)
    opt.title = "已替换"
    opt.actionText = "重试"
    opt.onAction = replacement_action
    del replacement_action
    assert toaster.updateToast(first_id, opt) is True
    gc.collect()
    assert first_ref() is None, "updateToast must release the replaced first callback"
    assert replacement_ref() is not None and second_ref() is not None
    QTest.qWait(20)
    replaced_button = button("重试")
    assert first_button.text() == "重试" and replaced_button == first_button
    replaced_button.click()
    assert replacement_calls == ["replacement"] and first_calls == ["first"]
    assert signaled[-1] == first_id

    # 清空选项的回调不会误清空其它 toast；空选项同样可用。
    opt.onAction = None
    assert opt.onAction is None
    opt.actionText = ""
    assert toaster.updateToast(first_id, opt) is True
    gc.collect()
    assert replacement_ref() is None
    assert second_ref() is not None
    second_button.click()
    assert second_calls == ["second", "second"] and signaled[-1] == second_id

    # 错误 setter 不覆盖已有赋值。
    keep_calls = []
    def keep_action():
        keep_calls.append("keep")
    opt.actionText = "保留"
    opt.onAction = keep_action
    for bad in (42, "call", []):
        try:
            opt.onAction = bad
        except TypeError:
            pass
        else:
            raise AssertionError("non-callable onAction accepted")
    assert opt.onAction is keep_action
    opt.onAction = None
    assert opt.onAction is None
    opt.actionText = ""

    # Python 回调抛异常时记录 unraisable，但仍发出 actionTriggered（原信号路线不退化）。
    error_calls = []
    def failing_action():
        error_calls.append(1)
        raise ValueError("toast action failed")
    opt.title = "会抛错的动作"
    opt.actionText = "执行失败动作"
    opt.onAction = failing_action
    error_id = toaster.add(opt)
    QTest.qWait(30)
    error_button = button("执行失败动作")
    with Unraisables() as caught:
        error_button.click()
    assert error_calls == [1]
    assert caught.kinds() == [ValueError], caught.kinds()
    assert "toast action failed" in str(caught.items[0].exc_value)
    assert signaled[-1] == error_id
    # 清除回调后可再点，操作按钮仍触发 actionTriggered 而不调用旧函数。
    opt.onAction = None
    opt.actionText = ""
    assert toaster.updateToast(error_id, opt) is True
    error_button.click()
    assert error_calls == [1] and signaled[-1] == error_id

    # dismiss 后原生项退出并释放回调；使用 0 动画并轮询避免固定等待。
    toaster.dismiss(second_id)
    deadline = 0
    while second_ref() is not None and deadline < 1500:
        QTest.qWait(25)
        flush_deleted()
        gc.collect()
        deadline += 25
    assert second_ref() is None, "dismissal must eventually release the action callback"
    assert toaster.contains(second_id) is False and toaster.contains(first_id) is True
    assert toaster.updateToast(second_id, opt) is False
    assert toaster.count() == 2
    toaster.dismissAll()
    QTest.qWait(120)
    flush_deleted()
    gc.collect()
    close_host(host)


@case("tab detach handler: install/replace cleanup (native drag is a manual check)")
def check_tab_handler_install():
    # 这里验证方法已接通、参数被检查、回调随替换释放。真实拖出会进入系统 QDrag
    # 模态循环，需要桌面鼠标拖动，自动化回归不冒充完成了该交互。
    view = S.ShadTabView()
    try:
        view.setDetachHandler(42)
    except TypeError:
        pass
    else:
        raise AssertionError("non-callable detach handler accepted")
    view.setDetachHandler(None)
    first_calls = []
    def first(source):
        first_calls.append(source)
    first_ref = weakref.ref(first)
    view.setDetachHandler(first)
    del first
    gc.collect()
    assert first_ref() is not None, "native handler must keep the Python callable alive"
    second_calls = []
    def second(source):
        second_calls.append(source)
    second_ref = weakref.ref(second)
    view.setDetachHandler(second)
    del second
    gc.collect()
    assert first_ref() is None, "replacing the handler must release the old callable"
    assert second_ref() is not None
    view.setDetachHandler(None)
    gc.collect()
    assert second_ref() is None, "clearing the handler must release the callable"
    assert first_calls == [] and second_calls == []
    view.deleteLater()
    flush_deleted()
    assert not hasattr(S.ShadTabView, "tabDetachRequested"), "old core patch must not return"
    assert not hasattr(S.ShadTabView, "setDetachTarget"), "old core patch must not return"


bad = [name for name, ok in results if not ok]
print("SUMMARY", len(results) - len(bad), "/", len(results), "passed; failures:", bad, flush=True)
sys.stdout.flush()
sys.stderr.flush()
os._exit(1 if bad else 0)
