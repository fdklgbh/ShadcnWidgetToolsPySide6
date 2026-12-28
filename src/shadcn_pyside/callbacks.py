"""绑定层的 C++ ``std::function`` 回调适配。

shiboken6 的通用 shiboken typesystem 不能翻译原生 ``std::function`` 参数，
因此这些重载不会出现在生成的 ``ShadcnWidgetTools`` 模块里。本模块在
``bootstrap.load()`` 之后给已有的绑定类型补上四个 Python 友好的入口；
C++ 组件本身不改。原生侧只负责调用 Python 胶水函数和转换裸指针，用户
回调本身的类型检查、Qt 对象指针和生命周期都在这里处理。

四类回调::

    table = Shad.ShadDataTable()                  # 对象要一直存活
    table.setRowDetailFactory(lambda row: widget) # 返回 QWidget 或 None
    view.setDetachHandler(lambda source: detached)
    picker.addPreset("本周末", lambda: (start, end))
    options.onAction = lambda: toaster.dismissAll()

None 清除前三类回调（addPreset 的动态预设可用 clearPresets 清除）。
回调抛异常时打印为 Python unraisable exception，不跨过 C++ 栈；行详情
或拖出窗口可返回 None 正常取消。被返回的 QWidget / ShadTabView 会由本模块
保活到 Qt 真正销毁，调用方不必自己持有临时对象的引用。
"""
from __future__ import annotations

import functools
import shiboken6
from PySide6.QtCore import QDate
from PySide6.QtWidgets import QWidget

_installed_for = None
_BRIDGE = None
_retained = {}
_INT64_MIN = -(1 << 63)


def _pointer(obj):
    """Return the C++ address used by the generated wrapper (as an int)."""
    return int(shiboken6.getCppPointer(obj)[0])


def _release_retained(pointer, *_signal_args):
    """QObject.destroyed: the Qt object is gone, release our strong reference."""
    _retained.pop(pointer, None)


def _retain(widget):
    """Keep a Qt-created child/view alive until C++ Qt emits destroyed()."""
    pointer = _pointer(widget)
    if pointer in _retained:
        return pointer
    _retained[pointer] = widget
    try:
        widget.destroyed.connect(functools.partial(_release_retained, pointer))
    except Exception:
        _retained.pop(pointer, None)
        raise
    return pointer


def _valid_widget(widget):
    return bool(shiboken6.isValid(widget))


def _install(shad):
    global _BRIDGE
    try:
        import _shadcn_callbacks as bridge
    except ImportError as error:
        raise ImportError(
            "找不到 _shadcn_callbacks.pyd；请用 bindings/pyside6/build.ps1 重新编译绑定，"
            "或安装包含该适配扩展的 shadcn_pyside wheel。"
        ) from error
    _BRIDGE = bridge

    # ---- ShadDataTable.setRowDetailFactory(std::function<QWidget*(int)>) ----
    def setRowDetailFactory(self, factory=None):
        """按行创建详情控件；factory(row) 返回 QWidget 或 None。None 清除工厂。"""
        if not isinstance(self, shad.ShadDataTable):
            raise TypeError("setRowDetailFactory 的接收者必须是 ShadDataTable")
        if factory is not None and not callable(factory):
            raise TypeError("factory 必须是可调用对象或 None")
        if factory is None:
            bridge._set_row_detail_factory(_pointer(self), None)
            return

        def row_glue(row):
            widget = factory(int(row))
            if widget is None:
                return 0
            if not isinstance(widget, QWidget):
                raise TypeError("行详情工厂必须返回 QWidget 或 None")
            if not _valid_widget(widget):
                raise RuntimeError("行详情工厂返回了已销毁的 QWidget")
            return _retain(widget)

        bridge._set_row_detail_factory(_pointer(self), row_glue)

    setRowDetailFactory.__name__ = "setRowDetailFactory"
    shad.ShadDataTable.setRowDetailFactory = setRowDetailFactory

    # ---- ShadTabView.setDetachHandler(std::function<ShadTabView*(ShadTabView*)>) ----
    def setDetachHandler(self, handler=None):
        """工作区拖出时调用 handler(source)；返回接收 tab 的 ShadTabView 或 None。"""
        if not isinstance(self, shad.ShadTabView):
            raise TypeError("setDetachHandler 的接收者必须是 ShadTabView")
        if handler is not None and not callable(handler):
            raise TypeError("handler 必须是可调用对象或 None")
        if handler is None:
            bridge._set_tab_detach_handler(_pointer(self), None)
            return

        def detach_glue(source_pointer):
            # Reuse PySide's existing wrapper if there is one. The pointer is
            # passed by the native std::function binding, not stored in Python.
            source = shiboken6.wrapInstance(int(source_pointer), shad.ShadTabView)
            target = handler(source)
            if target is None:
                return 0
            if not isinstance(target, shad.ShadTabView):
                raise TypeError("拖出处理器必须返回 ShadTabView 或 None")
            if not _valid_widget(target):
                raise RuntimeError("拖出处理器返回了已销毁的 ShadTabView")
            pointer = _pointer(target)
            if pointer == int(source_pointer):
                return pointer  # C++ ignores self; do not retain a never-detached source
            return _retain(target)

        bridge._set_tab_detach_handler(_pointer(self), detach_glue)

    setDetachHandler.__name__ = "setDetachHandler"
    shad.ShadTabView.setDetachHandler = setDetachHandler

    # ---- ShadDatePicker.addPreset(text, std::function<pair<QDate,QDate>()>) ----
    _original_add_preset = shad.ShadDatePicker.addPreset

    def _julian_day_sentinel(value):
        if value is None:
            return _INT64_MIN  # QDate::fromJulianDay(0) is a real date (4714 BC)!
        if not isinstance(value, QDate):
            raise TypeError("日期解析器必须返回 (起始 QDate, 结束 QDate)；日期无效用 None")
        if not value.isValid():
            return _INT64_MIN
        return int(value.toJulianDay())

    def _resolve_range(resolver):
        result = resolver()
        if result is None:
            return _INT64_MIN, _INT64_MIN
        if not isinstance(result, (tuple, list)) or len(result) != 2:
            raise TypeError("日期解析器必须返回 (起始 QDate, 结束 QDate)，或 None")
        return _julian_day_sentinel(result[0]), _julian_day_sentinel(result[1])

    def addPreset(self, text, *args, **kwargs):
        """静态预设保留原重载；另支持 addPreset(text, resolver) 动态日期区间。

        resolver 每次求值返回 (start, end)。end 为无效 QDate 或 None 表示单日，
        起始日期无效表示该预设当前不可用。
        """
        # Presence matters: resolver=None is a TypeError below, not the static path.
        if "resolver" in kwargs:
            resolver_value = kwargs.pop("resolver")
            if args or kwargs:
                raise TypeError("动态 addPreset 只接受 text 和 resolver 两个参数")
            if not callable(resolver_value):
                raise TypeError("resolver 必须是可调用对象")
            bridge._add_date_preset(_pointer(self), text, functools.partial(_resolve_range, resolver_value))
            return
        if not kwargs and len(args) == 1 and callable(args[0]):
            bridge._add_date_preset(_pointer(self), text, functools.partial(_resolve_range, args[0]))
            return
        return _original_add_preset(self, text, *args, **kwargs)

    addPreset.__name__ = "addPreset"
    shad.ShadDatePicker.addPreset = addPreset

    # ---- ShadToastOptions::onAction ----
    def _get_on_action(self):
        return bridge._get_toast_action(_pointer(self))

    def _set_on_action(self, callback):
        if callback is not None and not callable(callback):
            raise TypeError("onAction 必须是零参数可调用对象或 None")
        bridge._set_toast_action(_pointer(self), callback)

    shad.ShadToastOptions.onAction = property(
        _get_on_action, _set_on_action,
        doc="点击通知操作按钮时调用 callback()；复制进 ShadToaster 后仍有效。")


def install(shad):
    """给 bootstrap.load() 返回的绑定模块安装一次适配（幂等）。"""
    global _installed_for
    if _installed_for is shad:
        return shad
    _install(shad)
    _installed_for = shad
    return shad


__all__ = ["install"]
