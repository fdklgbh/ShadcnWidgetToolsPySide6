"""界面语言切换：对应 C++ 示例的 ShadI18n + ExampleI18n 机制。

C++ 示例把界面文字写成 tr()，用 .qm 翻译；语言切换时 ExampleI18n::bind 里的回调原地重设文字。
Python 版页面里是普通的中文字符串，没有 tr()，所以这里的做法是：

1. scripts/gen_translations.py 从示例的 4 个 .ts 抽出「中文源串 -> 译文」表，存进
   data/translations.json.gz（与示例一起放在 example/，运行时不依赖仓库里的 .ts）；
2. install() 给 shiboken 类型与 PySide6 的文字设置函数（setText / setTitle / addItem ... 以及
   __init__）打补丁：设置文字时查表替换。中文源串之外的文字原样通过；
3. set_language() 换表，并调用库自带的 ShadI18n.setLanguage()：组件库把自己的 .qm 注册在
   :/ShadcnWidgetTools/i18n，所以菜单、对话框按钮、日期格式等库内部文字随之切换；
4. 补丁只在“设置文字”的那一刻生效，因此切换语言后需要重建界面
   （MainWindow.reload_for_language），效果与 C++ 的原地刷新一致，代价是页面状态重置。
"""

from __future__ import annotations

import gzip
import json
import os

SOURCE_LANGUAGE = "zh_CN"

#: 与 ShadcnWidgetToolsExample/SettingsDialog.cpp 的语言下拉一一对应（语言名本身不翻译）
LANGUAGES = (
    ("zh_CN", "简体中文"),
    ("zh_TW", "繁體中文"),
    ("en", "English"),
    ("ja", "日本語"),
    ("ko", "한국어"),
)

#: 语言代码 -> QLocale 名称（对应 C++ 里的 QLocale(Chinese, TraditionalHanScript, Taiwan) 等）
LOCALE_NAMES = {
    "zh_CN": "zh_CN",
    "zh_TW": "zh_TW",
    "en": "en_US",
    "ja": "ja_JP",
    "ko": "ko_KR",
}

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "translations.json.gz")

#: 直接设置文字的成员函数：字符串参数查表替换
TEXT_METHODS = (
    "setText",
    "setTitle",
    "setDescription",
    "setSubtitle",
    "setLabel",
    "setLegend",
    "setHeaderText",
    "setFooterText",
    "setPlaceholderText",
    "setSearchPlaceholderText",
    "setFilterPlaceholderText",
    "setEmptyText",
    "setItemText",
    "setItemToolTip",
    "setToolTip",
    "setTooltip",
    "setAccessibleName",
    "setWindowTitle",
    "setMenuTitle",
    "setGroupTitle",
    "setBadgeText",
    "setSeriesLabel",
    "setPropertyLabel",
    "setPropertyDescription",
    "setStepText",
    "setStepTitle",
    "setStepDescription",
    "setPath",
    "setRowLabels",
    "setHorizontalHeaderLabels",
    "setNameFilters",
    "setOkButtonText",
    "setSubmitText",
    "setCancelButtonText",
    "setSpecialValueText",
    "setSuffix",
    "setPrefix",
    "setUnit",
    "setCountdown",
    "setPending",
    "setHint",
    "setHelperText",
    "setMessage",
    "setDetails",
    "setNotice",
    "setCaption",
    "setAltText",
    "setFooterNote",
    "setHeadline",
    "setFormattedValue",
    "setEmptyPlaceholder",
    "setLoadingText",
    "setActionText",
    "setConfirmText",
    "setTitles",
)

#: 追加条目、会连带创建子项的方法：同样翻译参数里的文字
ADDITIVE_METHODS = (
    "addItem",
    "addItems",
    "addAction",
    "addTab",
    "insertTab",
    "addCheckableItem",
    "addRadioItem",
    "addLabel",
    "addMenu",
    "addLink",
    "addGroup",
    "addText",
    "addStep",
    "addMessage",
    "addSubItem",
    "addPage",
    "addDropdown",
)

_QT_CLASS_NAMES = (
    "QWidget",
    "QLabel",
    "QAbstractButton",
    "QGroupBox",
    "QAction",
    "QComboBox",
    "QTabWidget",
    "QTableWidget",
    "QTreeWidget",
    "QListWidget",
    "QTableWidgetItem",
    "QTreeWidgetItem",
    "QListWidgetItem",
    "QStandardItem",
    "QLineEdit",
    "QTextEdit",
    "QPlainTextEdit",
    "QMenu",
    "QDockWidget",
    "QDialog",
)

_state = {
    "code": SOURCE_LANGUAGE,
    "table": {},
    "tables": {},
    "installed": False,
    "shad": None,
}


def current() -> str:
    """当前语言代码。"""
    return _state["code"]


def current_index() -> int:
    """当前语言在下拉里的序号。"""
    for index, (code, _name) in enumerate(LANGUAGES):
        if code == _state["code"]:
            return index
    return 0


def language_name(code: str) -> str:
    for candidate, name in LANGUAGES:
        if candidate == code:
            return name
    return code


def locale(code: str):
    """语言代码对应的 QLocale（与 C++ 的 QList<QLocale> 一致）。"""
    from PySide6.QtCore import QLocale

    return QLocale(LOCALE_NAMES.get(code, code))


def has_table(code: str) -> bool:
    return code != SOURCE_LANGUAGE


def _load_table(code: str):
    cached = _state["tables"].get(code)
    if cached is not None:
        return cached
    table = {}
    if has_table(code) and os.path.exists(DATA_FILE):
        with gzip.open(DATA_FILE, "rb") as handle:
            payload = json.loads(handle.read().decode("utf-8"))
        table = payload.get(code, {})
    _state["tables"][code] = table
    return table


def tr(text):
    """翻译单个中文源串；表里没有的原样返回（我们改写过的文案、f-string 组合串等）。"""
    if not text:
        return text
    table = _state["table"]
    if not table:
        return text
    return table.get(text, text)


def _translate(value):
    """翻译一个参数：字符串查表，列表/元组逐项处理，其它原样返回。"""
    if isinstance(value, str):
        return tr(value)
    if isinstance(value, (list, tuple)):
        items = [_translate(item) for item in value]
        return type(value)(items) if not isinstance(value, tuple) else tuple(items)
    return value


def _wrap(original):
    def wrapper(*args, **kwargs):
        if kwargs:
            args = tuple(_translate(arg) for arg in args)
            kwargs = {key: _translate(value) for key, value in kwargs.items()}
            return original(*args, **kwargs)
        if args:
            args = tuple(_translate(arg) for arg in args)
        return original(*args)

    wrapper.__name__ = getattr(original, "__name__", "wrapped")
    wrapper.__doc__ = getattr(original, "__doc__", None)
    wrapper._i18n_wrapped = True
    return wrapper


def _patch_class(cls) -> None:
    names = TEXT_METHODS + ADDITIVE_METHODS
    for name in names:
        original = getattr(cls, name, None)
        if original is None or not callable(original):
            continue
        if getattr(original, "_i18n_wrapped", False):
            continue
        setattr(cls, name, _wrap(original))
    # 构造时就带文字的情况（ShadLabel("已保存")、QAction("复制") 等）
    original_init = getattr(cls, "__init__", None)
    if original_init is not None and not getattr(original_init, "_i18n_wrapped", False):
        setattr(cls, "__init__", _wrap(original_init))


def _qt_classes():
    from PySide6 import QtGui, QtWidgets

    for name in _QT_CLASS_NAMES:
        cls = getattr(QtWidgets, name, None) or getattr(QtGui, name, None)
        if isinstance(cls, type):
            yield cls


def _shad_classes(Shad):
    for name in dir(Shad):
        if not name.startswith("Shad"):
            continue
        candidate = getattr(Shad, name)
        if isinstance(candidate, type):
            yield candidate


def install(Shad) -> None:
    """给文字设置函数打补丁。必须在创建界面之前调用一次。"""
    _state["shad"] = Shad
    if _state["installed"]:
        return
    for cls in _qt_classes():
        _patch_class(cls)
    for cls in _shad_classes(Shad):
        _patch_class(cls)
    _state["installed"] = True


def _apply_library_language(code: str) -> None:
    """让组件库自身的文字与区域设置跟着切换（库自带 .qm，注册在 :/ShadcnWidgetTools/i18n）。"""
    Shad = _state["shad"]
    if Shad is None:
        return
    try:
        Shad.ShadI18n.getInstance().setLanguage(locale(code))
    except Exception:  # pragma: no cover - 语言文件缺失时保持原文
        import traceback

        traceback.print_exc()


def set_language(code: str) -> bool:
    """切换语言；返回是否真的发生了变化。切换后需要重建界面才能看到效果。"""
    codes = [candidate for candidate, _name in LANGUAGES]
    if code not in codes:
        raise ValueError("unknown language: %s" % code)
    if code == _state["code"]:
        return False
    _state["code"] = code
    _state["table"] = _load_table(code)
    _apply_library_language(code)
    return True
