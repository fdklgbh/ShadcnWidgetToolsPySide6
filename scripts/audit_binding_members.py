#!/usr/bin/env python3
"""Member-level binding audit: C++ AST, shiboken wrapper tables, runtime."""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))
from gen_pyside_classlist import CLASS_RE, OPTIONAL_BINDINGS, OPTIONAL_CLASSES  # noqa: E402

Q_OBJECT_NOISE = {"metaObject", "qt_metacast", "qt_metacall", "tr", "qt_static_metacall", "qt_check_for_QGADGET_macro"}
NATIVE_EVENT_RETURN = "bool"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _string_array(text: str, symbol: str) -> list[str] | None:
    opening = re.search(r"static\s+const\s+char\s*\*\s*" + re.escape(symbol) +
                        r"\s*\[\s*\]\s*=\s*\{", text)
    if not opening:
        return None
    # Brace matching, not a regex up to \n};: shiboken terminates the table
    # with a nullptr sentinel on the same line, and also emits a compressed
    # byte table afterward. Both must stay outside the signature strings.
    start = pos = opening.end() - 1
    depth = 0
    while pos < len(text):
        if text.startswith('//', pos):
            endline = text.find('\n', pos)
            pos = len(text) if endline < 0 else endline + 1
            continue
        if text.startswith('/*', pos):
            endcomment = text.find('*/', pos + 2)
            if endcomment < 0:
                return None
            pos = endcomment + 2
            continue
        if text.startswith('R"', pos):
            paren = text.find('(', pos + 2)
            if paren < 0:
                return None
            delimiter = text[pos + 2:paren]
            endraw = text.find(')' + delimiter + '"', paren + 1)
            if endraw < 0:
                return None
            pos = endraw + len(delimiter) + 2
            continue
        ch = text[pos]
        if ch == '"':
            pos += 1
            while pos < len(text):
                if text[pos] == '\\':
                    pos += 2
                elif text[pos] == '"':
                    pos += 1
                    break
                else:
                    pos += 1
            continue
        if ch == "'":
            pos += 1
            while pos < len(text):
                if text[pos] == '\\':
                    pos += 2
                elif text[pos] == "'":
                    pos += 1
                    break
                else:
                    pos += 1
            continue
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                body = text[start + 1:pos]
                break
        pos += 1
    else:
        return None
    strings: list[str] = []
    pos = 0

    def skip_trivia(at: int) -> int:
        while at < len(body):
            if body[at].isspace():
                at += 1
            elif body.startswith('//', at):
                at = body.find('\n', at)
                if at < 0:
                    at = len(body)
            elif body.startswith('/*', at):
                at = body.find('*/', at + 2)
                if at < 0:
                    at = len(body)
                else:
                    at += 2
            else:
                break
        return at

    while True:
        pos = skip_trivia(pos)
        if pos >= len(body):
            break
        if body[pos] == ',':
            pos += 1
            continue
        if body.startswith('nullptr', pos):
            # Shiboken terminates these arrays with a nullptr sentinel.
            pos += len('nullptr')
            continue
        if body.startswith('R"', pos):
            # Raw strings may contain unescaped quotes, backslashes and newlines.
            paren = body.find('(', pos + 2)
            if paren < 0:
                return None
            delimiter = body[pos + 2:paren]
            suffix = ')' + delimiter + '"'
            end = body.find(suffix, paren + 1)
            if end < 0:
                return None
            strings.append(body[paren + 1:end])
            pos = end + len(suffix)
            continue
        if body[pos] == '"':
            end = pos + 1
            while end < len(body):
                if body[end] == '\\':
                    end += 2
                elif body[end] == '"':
                    break
                else:
                    end += 1
            if end >= len(body):
                return None
            try:
                strings.append(ast.literal_eval(body[pos:end + 1]))
            except (SyntaxError, ValueError):
                return None
            pos = end + 1
            continue
        # Unexpected C++ tokens must fail closed, not produce partial data.
        return None
    return strings


def _split_params(value: str) -> list[str]:
    parts: list[str] = []
    start = depth = 0
    quote: str | None = None
    escape = False
    pairs = {"(": ")", "[": "]", "{": "}"}
    for i, ch in enumerate(value):
        if quote:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch in pairs:
            depth += 1
        elif ch in pairs.values():
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            parts.append(value[start:i].strip())
            start = i + 1
    tail = value[start:].strip()
    if tail:
        parts.append(tail)
    return parts


@dataclass
class WrapperFunction:
    cls: str
    name: str
    overload: int | None
    params: list[dict[str, Any]]
    parameter_list: str
    returns: str | None
    raw: str

    @property
    def arity(self) -> int:
        return len([p for p in self.params if not p["keyword_only"]])

    def to_json(self) -> dict[str, Any]:
        return {"name": self.name, "overload": self.overload, "params": self.params,
                "returns": self.returns, "raw": self.raw}


def parse_wrapper_function(cls: str, raw: str) -> WrapperFunction:
    text = raw.strip()
    prefix = None
    prefixed = re.match(r"^([0-9]+):(.*)$", text)
    if prefixed:
        prefix, text = int(prefixed.group(1)), prefixed.group(2).strip()
    arrow = -1
    depth = 0
    for i in range(len(text) - 1):
        ch = text[i]
        if ch in "[({":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == "-" and text[i + 1] == ">" and depth == 0:
            arrow = i
            break
    returns = text[arrow + 2:].strip() if arrow >= 0 else None
    left = text[:arrow].strip() if arrow >= 0 else text
    open_at = left.find("(")
    if open_at < 0 or not left.endswith(")"):
        raise ValueError(f"not a generated signature: {raw!r}")
    qualified = left[:open_at].strip().removeprefix("ShadcnWidgetTools.")
    name = qualified.rsplit(".", 1)[-1]
    inner = left[open_at + 1:-1]
    params: list[dict[str, Any]] = []
    keyword_only = False
    for item in _split_params(inner):
        if item.strip() in ("*:KeywordOnly=None", "*,KeywordOnly=None"):
            keyword_only = True
            continue
        if "=" in item:
            name_part, default = item.split("=", 1)
            has_default, default_text = True, default.strip()
        else:
            name_part, default_text, has_default = item, None, False
        arg_name, sep, type_part = name_part.strip().rpartition(":")
        if not sep:
            if name_part.strip() == "/":
                continue
            # shiboken emits the Python receiver as bare "self" (without a
            # type annotation), including for constructors.
            if name_part.strip() == "self" and not params:
                type_part, arg_name = "", "self"
            else:
                raise ValueError(f"missing argument type separator: {item!r}")
        params.append({"name": arg_name.strip(), "type": type_part.strip(), "has_default": has_default,
                       "default": default_text, "keyword_only": keyword_only})
    return WrapperFunction(cls, name, prefix, params, inner, returns, raw.strip())


def parse_wrapper(text: str, cls: str) -> dict[str, Any]:
    signatures = _string_array(text, f"{cls}_SignatureStrings")
    props = _string_array(text, f"Sbk_{cls}_PropertyStrings")
    functions: list[WrapperFunction] = []
    errors: list[str] = []
    for raw in signatures or []:
        try:
            fn = parse_wrapper_function(cls, raw)
            if not fn.name:
                raise ValueError("empty function name")
            functions.append(fn)
        except ValueError as exc:
            errors.append(str(exc))
    return {"found": signatures is not None, "functions": functions, "properties": props or [], "errors": errors}


PROPERTY_ATTRS = {"READ", "WRITE", "MEMBER", "RESET", "NOTIFY", "REVISION", "DESIGNABLE", "SCRIPTABLE",
                  "STORED", "USER", "BINDABLE", "CONSTANT", "FINAL", "REQUIRED"}


def _property(tokens: list[Any]) -> dict[str, Any]:
    words = [t.spelling for t in tokens[2:-1]]
    at = next((i for i, word in enumerate(words) if word in PROPERTY_ATTRS), len(words))
    if at < 2:
        raise ValueError("Q_PROPERTY has no type/name: " + " ".join(words))
    prop: dict[str, Any] = {"type": " ".join(words[:at - 1]), "name": words[at - 1], "attributes": {},
                            "raw": " ".join(words)}
    i = at
    while i < len(words):
        key = words[i]
        if key not in PROPERTY_ATTRS:
            i += 1
            continue
        value_keys = {"READ", "WRITE", "MEMBER", "RESET", "NOTIFY", "REVISION", "BINDABLE"}
        if key in value_keys and i + 1 < len(words) and words[i + 1] not in PROPERTY_ATTRS:
            prop["attributes"][key] = words[i + 1]
            i += 2
        else:
            prop["attributes"][key] = True
            i += 1
    return prop


def collect_declarations(header_dir: Path, qt_dir: Path, class_names: list[str],
                         extra_header_dirs: tuple[Path, ...] = ()) -> dict[str, Any]:
    """Parse one generated umbrella translation unit and return JSON-safe declarations."""
    try:
        import clang.cindex as cindex
    except ImportError as exc:
        raise RuntimeError("member audit needs libclang Python bindings (uv run --with libclang==18.1.1)") from exc
    import ntpath
    import tempfile
    headers = sorted([*header_dir.glob("*.h"), *(p for directory in extra_header_dirs for p in directory.glob("*.h"))])
    wanted = set(class_names)
    exports = {name for header in headers for name, _base in CLASS_RE.findall(header.read_text(encoding="utf-8", errors="replace"))}
    # ShadToastOptions is an exported-by-use?  It is a plain struct without the
    # export macro.  It is included only as a helper if the runtime exposes it.
    header_lookup = {h.name.lower(): h for h in headers}
    with tempfile.TemporaryDirectory(prefix="shadcn_audit_") as tmp:
        umbrella = Path(tmp) / "all_headers.h"
        umbrella.write_text("\n".join('#include "%s"' % h.as_posix() for h in headers) + "\n", encoding="utf-8")
        args = ["-x", "c++", "-std=c++17", "-fms-extensions", "-fms-compatibility", "-fdelayed-template-parsing",
                "-Wno-everything", "-I" + str(header_dir), *["-I" + str(p) for p in extra_header_dirs], "-I" + str(qt_dir)] + [
                "-I" + str(p) for p in sorted(qt_dir.iterdir()) if p.is_dir()]
        translation = cindex.Index.create().parse(str(umbrella), args=args,
                                                   options=cindex.TranslationUnit.PARSE_SKIP_FUNCTION_BODIES)
    diagnostic_errors = [f"{d.location.file}:{d.location.line}: {d.spelling}" for d in translation.diagnostics
                         if d.severity >= 3]
    # MSVC STL headers can reject an older libclang; diagnostics in user and
    # upstream headers are still actionable.  Do not silently ignore those.
    blocked = [e for e in diagnostic_errors if e.startswith(str(header_dir)) or header_dir.name in e
               or "Shad" in e]
    found: dict[str, Any] = {}

    def visit(cursor: Any) -> None:
        location = cursor.location
        if (location.file and cursor.kind in (cindex.CursorKind.CLASS_DECL, cindex.CursorKind.STRUCT_DECL)
                and cursor.spelling in wanted and cursor.is_definition()
                and ntpath.basename(location.file.name).lower() in header_lookup
                and ntpath.basename(location.file.name) != "all_headers.h"):
            found.setdefault(cursor.spelling, cursor)
        for child in cursor.get_children():
            visit(child)

    visit(translation.cursor)
    result: dict[str, Any] = {}
    for name in sorted(found):
        cursor = found[name]
        toks = list(cursor.get_tokens())
        depth = 0
        signal = False
        signal_start: int | None = None
        intervals: list[tuple[int, int]] = []
        properties: list[dict[str, Any]] = []
        token_errors: list[str] = []
        for i, tok in enumerate(toks):
            spelling = tok.spelling
            if spelling == "{":
                depth += 1
            elif spelling == "}":
                depth -= 1
            if depth != 1:
                continue
            if spelling == "Q_PROPERTY":
                start = i
                parens = 0
                j = i + 1
                while j < len(toks):
                    if toks[j].spelling == "(":
                        parens += 1
                    elif toks[j].spelling == ")":
                        parens -= 1
                        if parens == 0:
                            break
                    j += 1
                try:
                    properties.append(_property(toks[start:j + 1]))
                except ValueError as exc:
                    token_errors.append(str(exc))
                continue
            if i + 1 < len(toks) and toks[i + 1].spelling == ":" and spelling in (
                    "Q_SIGNALS", "signals", "Q_SLOT", "Q_SLOTS", "slots", "public", "protected", "private"):
                if spelling in ("Q_SIGNALS", "signals"):
                    if not signal:
                        signal_start = toks[i + 1].location.offset + 1
                        signal = True
                elif signal and signal_start is not None:
                    intervals.append((signal_start, tok.location.offset))
                    signal = False
        if signal and signal_start is not None:
            intervals.append((signal_start, cursor.extent.end.offset))
        bases = [child.spelling for child in cursor.get_children()
                 if child.kind == cindex.CursorKind.CXX_BASE_SPECIFIER]
        methods: list[dict[str, Any]] = []
        fields: list[dict[str, Any]] = []
        for child in cursor.get_children():
            loc = child.location
            if not (loc.file and ntpath.basename(loc.file.name).lower() in header_lookup):
                continue
            # Protected pimpl members such as d_ptr are implementation details,
            # not public API fields; only public data belongs in the audit.
            if child.kind == cindex.CursorKind.FIELD_DECL and child.access_specifier == cindex.AccessSpecifier.PUBLIC:
                fields.append({"name": child.spelling, "type": child.type.spelling,
                               "access": child.access_specifier.name})
            if child.kind not in (cindex.CursorKind.CXX_METHOD, cindex.CursorKind.CONSTRUCTOR,
                                  cindex.CursorKind.DESTRUCTOR, cindex.CursorKind.CONVERSION_FUNCTION,
                                  cindex.CursorKind.FUNCTION_TEMPLATE):
                continue
            if child.access_specifier not in (cindex.AccessSpecifier.PUBLIC, cindex.AccessSpecifier.PROTECTED):
                continue
            if child.spelling in Q_OBJECT_NOISE:
                continue
            arguments = []
            for argument in child.get_children():
                if argument.kind != cindex.CursorKind.PARM_DECL:
                    continue
                values = [t.spelling for t in argument.get_tokens()]
                default_tokens: list[str] = []
                if "=" in values:
                    default_tokens = values[values.index("=") + 1:]
                arguments.append({"name": argument.spelling, "type": argument.type.spelling,
                                  "default": " ".join(default_tokens)})
            is_signal = child.kind == cindex.CursorKind.CXX_METHOD and any(
                lo <= child.extent.start.offset < hi for lo, hi in intervals)
            if child.kind == cindex.CursorKind.CONSTRUCTOR:
                logical = "__init__"
            elif child.kind == cindex.CursorKind.DESTRUCTOR:
                logical = "__del__"
            elif child.kind == cindex.CursorKind.CONVERSION_FUNCTION:
                logical = {"operator bool": "__bool__", "operator int": "__int__"}.get(child.spelling,
                                                                                           child.spelling)
            else:
                logical = child.spelling
            methods.append({"name": logical, "cppname": child.spelling, "kind": child.kind.name,
                            "returns": child.result_type.spelling, "args": arguments,
                            "access": child.access_specifier.name, "signal": is_signal,
                            "virtual": child.is_virtual_method(), "static": child.is_static_method(),
                            "deleted": child.is_deleted_method(), "offset": child.extent.start.offset})
        result[name] = {"header": header_lookup[ntpath.basename(cursor.location.file.name).lower()].name,
                        "bases": bases, "methods": methods, "properties": properties,
                        "fields": fields, "token_errors": token_errors}
    return {"classes": result, "diagnostic_errors": diagnostic_errors, "blocking_errors": blocked,
            "exports": sorted(exports & wanted)}


ADAPTED_METHODS: dict[tuple[str, str], str] = {
    ("ShadDataTable", "setRowDetailFactory"): "callbacks.py 将 Python 可调用对象包装为 QWidget* factory(int)",
    ("ShadTabView", "setDetachHandler"): "callbacks.py 将 Python 可调用对象包装为原生 DetachHandler",
    ("ShadDatePicker", "addPreset"): "callbacks.py 为第 3 个 resolver 重载提供 Python 日期解析回调",
}
ADAPTED_PROPERTIES: dict[tuple[str, str], str] = {
    ("ShadToastOptions", "onAction"): "callbacks.py property 以 Python 可调用对象桥接 std::function onAction",
}
# Genuine missing public capabilities belong here with an explanatory note.
# Adding a known gap requires review and never turns a failing run into a pass.
KNOWN_GAPS: dict[tuple[str, str], str] = {}
# A class-level exception is disclosed separately and never counted as bound.
# A newly unbound exported class is an unexpected failure, even with the
# --allow-known-gaps switch. Only entries reviewed here can use that switch.
KNOWN_UNBOUND_CLASSES: dict[str, str] = {
    "ShadFlowLayout": "基类 QLayout：shiboken 的布局项所有权问题；Python 侧提供 FlowLayout 替代",
}
# Classes excluded from Designer by the explicit catalogue, not binding errors.
# ShadToastOptions 是默认可见的普通结构体。可选静态库的类（没有 SHADCN_EXPORT、
# 不在安装头文件里）来自 optional_bindings.json，和普通 helper 分开登记。
HELPER_TYPES = ("ShadToastOptions",)


def _canonical_type(spelling: str) -> str:
    """Normalize shiboken Python annotations and C++ parameter spelling.

    This compares API type *spellings*, not C++ RTTI. Pointers/references are
    removed because Python arguments are objects; Qt module prefixes and
    template brackets have only syntactical meaning here.
    """
    text = re.sub(r"\b(?:const|volatile)\b", " ", spelling.strip())
    text = text.replace("::", ".")
    text = re.sub(r"\s*([*&]|\[\s*\])\s*", "", text)
    text = re.sub(r"\s*<\s*", "[", text)
    text = re.sub(r"\s*>\s*", "]", text)
    text = re.sub(r"\s+", "", text)
    for prefix in ("ShadcnWidgetTools.", "PySide6.QtCore.", "PySide6.QtGui.",
                   "PySide6.QtWidgets.", "PySide6.QtDesigner."):
        text = text.replace(prefix, "")
    aliases = {
        "qreal": "float", "float32": "float", "double": "float",
        "qint8": "int", "qint16": "int", "qint32": "int", "qint64": "int",
        "quint8": "int", "quint16": "int", "quint32": "int", "quint64": "int",
        "int8_t": "int", "int16_t": "int", "int32_t": "int", "int64_t": "int",
        "uint8_t": "int", "uint16_t": "int", "uint32_t": "int", "uint64_t": "int",
        "unsignedint": "int", "unsigned": "int", "uint": "int", "short": "int",
        "ushort": "int", "long": "int", "qlonglong": "int", "qulonglong": "int",
    }
    return aliases.get(text, text)


def _same_type(declared: str, emitted: str) -> bool:
    """Compare shiboken's Python annotation with the C++ parameter spelling.

    Handles pointer/reference decay, PySide module qualification, Qt aliases,
    and the Union/Optional accepted-input annotations emitted by shiboken.
    This is deliberately structural: a spelling match alone does not prove
    runtime behaviour, which is why actual callable exposure is checked too.
    """
    b = emitted.strip()
    if b.startswith("typing.Optional[") and b.endswith("]"):
        return _same_type(declared, b[len("typing.Optional["):-1])
    if b.startswith("typing.Union[") and b.endswith("]"):
        return any(_same_type(declared, option.strip())
                   for option in _split_params(b[len("typing.Union["):-1]))
    if b.startswith("Optional[") and b.endswith("]"):
        return _same_type(declared, b[len("Optional["):-1])
    a = _canonical_type(declared)
    b = _canonical_type(b)
    if a == b:
        return True
    # QFlags / scoped-enum aliases used by the Qt and Shadcn APIs.
    enum_aliases = {
        "Qt.Alignment": "Qt.AlignmentFlag",
        "ShadDockType.PanelFlags": "ShadDockType.PanelFlag",
        "ShadTabViewType.TabFlags": "ShadTabViewType.TabFlag",
        "ShadWindowType.ButtonFlags": "ShadWindowType.ButtonFlag",
        "ShadCalendarType.SelectionModes": "ShadCalendarType.SelectionMode",
        "ShadCodeEditorType.FindOptions": "ShadCodeEditorType.FindOption",
        "QItemSelectionModel.SelectionFlags": "QItemSelectionModel.SelectionFlag",
    }
    return enum_aliases.get(a, a) == b or enum_aliases.get(b, b) == a


def _same_return_type(declared: str, emitted: str | None) -> bool:
    """Compare the result annotation too; a C++ void result is Python None."""
    declared = declared.strip()
    if not declared or declared == "void":
        return emitted is None or emitted.strip() in ("None", "void")
    return emitted is not None and _same_type(declared, emitted)


def _normalize_fn_name(cls: str, fn: WrapperFunction) -> str:
    return "__init__" if fn.name == cls else fn.name


def _callable_params(fn: WrapperFunction) -> list[dict[str, Any]]:
    return [p for p in fn.params if not p["keyword_only"]]


def _matches_structure(cls: str, decl: dict[str, Any], fn: WrapperFunction) -> tuple[bool, list[str]]:
    if decl["kind"] == "CONSTRUCTOR":
        if _normalize_fn_name(cls, fn) != "__init__":
            return False, ["name"]
    elif decl["name"] != fn.name:
        return False, ["name"]
    actual = _callable_params(fn)
    is_static_wrapper = not (actual and actual[0]["name"] == "self")
    if bool(decl["static"]) != is_static_wrapper:
        return False, ["static"]
    if not decl["static"]:
        if not actual or actual[0]["name"] != "self":
            return False, ["instance receiver"]
        actual = actual[1:]
    expected = decl["args"]
    if len(expected) != len(actual):
        return False, [f"arity {len(expected)} != {len(actual)}"]
    differences: list[str] = []
    for pos, (want, got) in enumerate(zip(expected, actual)):
        if want["name"] != got["name"]:
            differences.append(f"arg{pos} name {want['name']} != {got['name']}")
        if bool(want["default"]) != bool(got["has_default"]):
            differences.append(f"arg{pos} default presence differs")
        if not _same_type(want["type"], got["type"]):
            differences.append(f"arg{pos} type {want['type']} != {got['type']}")
    if not _same_return_type(decl["returns"], fn.returns):
        differences.append(f"return type {decl['returns']!r} != {fn.returns!r}")
    return not differences, differences


def _choose_match(cls: str, decl: dict[str, Any], wrappers: list[WrapperFunction], used: set[int]) -> tuple[int | None, list[str]]:
    candidates: list[tuple[int, int, list[str]]] = []
    for i, fn in enumerate(wrappers):
        if i in used:
            continue
        ok, differences = _matches_structure(cls, decl, fn)
        if ok:
            candidates.append((i, 0, differences))
        else:
            # Allow exact name/arity/argument-name/default shape with a type
            # spelling difference to surface as a review error, not missing.
            if _normalize_fn_name(cls, fn) == decl["name"]:
                actual = _callable_params(fn)
                if actual and actual[0]["name"] == "self":
                    actual = actual[1:]
                elif decl["static"]:
                    actual = _callable_params(fn)
                if len(actual) == len(decl["args"]) and all(
                        a["name"] == b["name"] and bool(a["default"]) == bool(b["has_default"])
                        for a, b in zip(decl["args"], actual)):
                    candidates.append((i, 1, differences))
    if not candidates:
        return None, []
    candidates.sort(key=lambda item: (item[1], item[0]))
    i, _, differences = candidates[0]
    return i, differences


def _runtime_type_name(value: Any) -> str:
    return type(value).__name__


def _meta_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8")
    data = getattr(value, "data", None)
    if callable(data):
        data = data()
    if isinstance(data, (bytes, bytearray)):
        return data.decode("utf-8")
    return str(value)


def _signal_meta(runtime: Any) -> dict[str, Any]:
    """Inspect only own Qt meta methods/properties, not inherited Qt members."""
    result: dict[str, Any] = {"signals": {}, "properties": {}, "error": None}
    meta = getattr(runtime, "staticMetaObject", None)
    if meta is None:
        return result
    try:
        from PySide6.QtCore import QMetaMethod
        for i in range(meta.methodOffset(), meta.methodCount()):
            method = meta.method(i)
            if method.methodType() != QMetaMethod.MethodType.Signal:
                continue
            name = _meta_text(method.name())
            signature = _meta_text(method.methodSignature())
            info = result["signals"].setdefault(name, {"name": name, "signatures": [], "argument_counts": []})
            info["signatures"].append(signature)
            info["argument_counts"].append(method.parameterCount())
        for i in range(meta.propertyOffset(), meta.propertyCount()):
            prop = meta.property(i)
            result["properties"][_meta_text(prop.name())] = {
                "type": _meta_text(prop.typeName())}
    except Exception as exc:  # PySide binding itself broken: record a gate failure
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def _runtime_summary(runtime: Any) -> dict[str, Any]:
    from PySide6.QtCore import Signal
    own = dict(vars(runtime))
    methods: dict[str, str] = {}
    signals: dict[str, dict[str, Any]] = {}
    fields: dict[str, str] = {}
    for name, value in own.items():
        if isinstance(value, Signal):
            signals[name] = {"type": "Signal", "doc": str(value)}
        elif name.startswith("__") and name not in ("__init__", "__copy__"):
            continue
        elif callable(value):
            methods[name] = _runtime_type_name(value)
        elif hasattr(value, "__get__") or hasattr(value, "__set__"):
            fields[name] = _runtime_type_name(value)
            if isinstance(value, property) and value.fget is not None and value.fset is not None:
                fields[name] = "property(read/write)"
    meta = _signal_meta(runtime)
    return {"methods": methods, "signal_attributes": signals, "own_descriptors": fields, **meta}


def load_runtime(wrapper_dir: Path, use_installed_runtime: bool) -> dict[str, Any]:
    if not use_installed_runtime:
        os.environ["SHADCN_BINDING_DIR"] = str(wrapper_dir.resolve())
    else:
        os.environ.pop("SHADCN_BINDING_DIR", None)
        os.environ.pop("SHADCN_NATIVE_DIR", None)
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from shadcn.bootstrap import load
    native = load()
    application = QApplication.instance() or QApplication([])
    return {"shad": native, "application": application, "native_file": str(__import__("ShadcnWidgetTools").__file__)}


def _expected_methods(cls: str, declaration: dict[str, Any]) -> list[dict[str, Any]]:
    return [m for m in declaration["methods"] if m["kind"] != "DESTRUCTOR" and not m["signal"] and not m["deleted"]]


def audit_class(cls: str, declaration: dict[str, Any], wrapper: dict[str, Any], runtime: Any,
                exported: bool) -> dict[str, Any]:
    """Attribute every declared member to exactly one evidence-backed outcome."""
    result: dict[str, Any] = {"header": declaration["header"], "exported": exported, "runtime_bound": runtime is not None,
                              "methods": [], "properties": [], "signals": [], "fields": [],
                              "problems": [], "extra_wrappers": []}
    if runtime is None:
        result["status"] = "unbound_class"
        result["problems"].append("类不可导入（类级白名单缺口；成员不可调用）")
        return result
    if not wrapper["found"]:
        result["problems"].append("找不到生成的签名表")
    result["problems"].extend("签名表解析: " + e for e in wrapper["errors"])
    rs = _runtime_summary(runtime)
    if rs["error"]:
        result["problems"].append("Qt 元对象读取失败: " + rs["error"])
    functions = wrapper["functions"]
    used: set[int] = set()
    prop_names = {p["name"] for p in declaration["properties"]}
    prop_getters = {p["attributes"].get("READ") for p in declaration["properties"]}
    prop_setters = {p["attributes"].get("WRITE") for p in declaration["properties"]}
    for decl in declaration["methods"]:
        name = decl["name"]
        if decl["kind"] == "DESTRUCTOR":
            result["methods"].append({"name": name, "cppname": decl["cppname"], "status": "lifecycle_ignored",
                                       "detail": "析构由 shiboken 对象所有权管理，不生成可调用 __del__ 签名"})
            continue
        if decl["deleted"]:
            result["methods"].append({"name": name, "cppname": decl["cppname"], "status": "deleted_ignored",
                                       "detail": "C++ = delete，不应生成", "args": decl["args"]})
            continue
        if decl["signal"]:
            continue
        index, differences = _choose_match(cls, decl, functions, used)
        record = {"name": name, "cppname": decl["cppname"], "args": decl["args"], "returns": decl["returns"],
                  "access": decl["access"], "kind": decl["kind"]}
        if index is not None:
            used.add(index)
            fn = functions[index]
            record.update({"status": "raw_generated", "wrapper_index": index, "wrapper_arity": len(_callable_params(fn)),
                           "wrapper_params": _callable_params(fn), "wrapper_returns": fn.returns})
            if runtime is not None and name not in rs["methods"]:
                record["status"] = "runtime_missing"
                result["problems"].append(f"{name}: 生成签名表存在但运行时不可调用")
            elif differences:
                record["status"] = "signature_review"
                record["type_or_signature_differences"] = differences
                result["problems"].append(f"{name}: " + "; ".join(differences))
            result["methods"].append(record)
            continue
        # Not matched to a raw signature.  Explain by category only when the
        # evidence actually supports that category; otherwise it is a gap.
        if (cls, name) in ADAPTED_METHODS and name in rs["methods"]:
            record.update({"status": "python_adapted", "detail": ADAPTED_METHODS[(cls, name)]})
            result["methods"].append(record)
        elif name == "nativeEvent" and decl["returns"] == NATIVE_EVENT_RETURN and any(
                _normalize_fn_name(cls, f) == name for f in functions) and name in rs["methods"]:
            record.update({"status": "output_parameter_projection",
                           "detail": "shiboken 将额外输出参数并入返回值（Qt 事件过滤所必需的生成器语义）"})
            result["methods"].append(record)
        elif decl["access"] == "PROTECTED":
            record.update({"status": "protected_not_generated",
                           "detail": "受保护成员；不属于 Python 公开 API，保留记录不入发布阻断"})
            result["methods"].append(record)
        elif (cls, name) in KNOWN_GAPS:
            record.update({"status": "known_gap", "detail": KNOWN_GAPS[(cls, name)]})
            result["methods"].append(record)
        else:
            record.update({"status": "missing", "detail": "没有生成签名、没有适配且运行时不可调用"})
            result["methods"].append(record)
            result["problems"].append(f"{name}: 公开成员未生成且无适配")
    # Wrapper signatures not claimed by any declaration.  Copy helpers are
    # genuinely added by shiboken, not omissions; other extras are review info.
    for i, fn in enumerate(functions):
        if i in used:
            continue
        record = {"name": fn.name, "status": "extra_wrapper", "signature": fn.raw}
        result["extra_wrappers"].append(record)
    # Q_PROPERTY: verify the Qt meta property, accessor callability and the
    # PropertyStrings metadata.  PySide6 exposes these via property()/
    # setProperty() and getX/setX, not necessarily Python class descriptors.
    for prop in declaration["properties"]:
        pname = prop["name"]
        attrs = prop["attributes"]
        rec = {"name": pname, "type": prop["type"], "attributes": attrs, "problems": []}
        rec["qt_meta"] = rs["properties"].get(pname)
        if rec["qt_meta"] is None and hasattr(runtime, "staticMetaObject"):
            rec["problems"].append("Qt meta-object 无此属性")
        if not rs["error"] and hasattr(runtime, "staticMetaObject") and rec["qt_meta"] is None:
            result["problems"].append(f"property {pname}: Qt meta-object 缺失")
        if not any(item.split(":", 1)[0] == pname for item in wrapper["properties"]):
            rec["problems"].append("wrapper PropertyStrings 无此属性")
            result["problems"].append(f"property {pname}: wrapper PropertyStrings 缺失")
        getter = attrs.get("READ")
        setter = attrs.get("WRITE")
        if isinstance(getter, str) and getter not in rs["methods"]:
            rec["problems"].append(f"getter {getter} 不可调用")
        if isinstance(setter, str) and setter not in rs["methods"]:
            rec["problems"].append(f"setter {setter} 不可调用")
        rec["status"] = "failed" if rec["problems"] else "verified"
        result["problems"].extend(f"property {pname}: {p}" for p in rec["problems"])
        result["properties"].append(rec)
    # Signals: declaration names/arity vs runtime Signal descriptor + own Qt
    # meta-method.  (Q_SIGNALS declares methods to libclang; they are not
    # callable methods in C++/Python and are therefore checked separately.)
    for decl in declaration["methods"]:
        if not decl["signal"]:
            continue
        name = decl["name"]
        rec = {"name": name, "arity": len(decl["args"]), "args": decl["args"], "problems": []}
        attr = rs["signal_attributes"].get(name)
        meta_info = rs["signals"].get(name)
        rec["signal_attribute"] = attr
        rec["qt_meta"] = meta_info
        if attr is None:
            rec["problems"].append("运行时无 Signal 类型类属性")
        if meta_info is None:
            rec["problems"].append("Qt meta-object 无信号")
        elif len(decl["args"]) not in meta_info["argument_counts"]:
            rec["problems"].append(f"Qt 信号参数个数不匹配: {meta_info['argument_counts']}")
        if attr and str(attr).find("(") >= 0:
            # PySide Signal string is "name(args)"; verify count with commas
            inside = str(attr).split("(", 1)[1].rsplit(")", 1)[0]
            count = 0 if not inside.strip() else len(_split_params(inside))
            if count != len(decl["args"]):
                rec["problems"].append(f"Signal 描述参数个数 {count} != {len(decl['args'])}")
        rec["status"] = "failed" if rec["problems"] else "verified"
        result["problems"].extend(f"signal {name}: {p}" for p in rec["problems"])
        result["signals"].append(rec)
    declared_signal_names = {m["name"] for m in declaration["methods"] if m["signal"]}
    for name in sorted(set(rs["signals"]) - declared_signal_names):
        result["signals"].append({"name": name, "status": "extra_runtime_signal",
                                  "detail": "并未在类体 Q_SIGNALS 声明（可能是基类/Qt 自动信号）"})
    # Plain struct fields and Python property adapters.
    for decl in declaration["fields"]:
        name = decl["name"]
        rec = {"name": name, "type": decl["type"], "access": decl["access"]}
        adapter = ADAPTED_PROPERTIES.get((cls, name))
        if name in rs["own_descriptors"]:
            if adapter and rs["own_descriptors"][name] != "property(read/write)":
                rec.update(status="adapter_missing", detail="期望 Python property 适配，实际描述符不完整")
                result["problems"].append(f"field {name}: 适配描述符缺失")
            else:
                rec.update(status="python_adapted" if adapter else "verified_descriptor",
                           detail=adapter or "shiboken 字段 get/set 描述符")
        elif (name in prop_getters or name in prop_setters) and any(
                p["name"] == name for p in declaration["properties"]):
            # Q_PROPERTY(MEMBER field) exposes through accessors; handled above.
            rec.update(status="property_backed")
        else:
            rec.update(status="missing", detail="运行时无字段描述符或属性适配")
            result["problems"].append(f"field {name}: 不可访问")
        result["fields"].append(rec)
    result["status"] = "ok" if not result["problems"] else "failed"
    return result


def _class_summary(info: dict[str, Any]) -> dict[str, int]:
    methods = info.get("methods", [])
    statuses: dict[str, int] = {}
    for m in methods:
        status = m["status"]
        statuses[status] = statuses.get(status, 0) + 1
    props = info.get("properties", [])
    signals = info.get("signals", [])
    fields = info.get("fields", [])
    statuses.update({
        "properties_verified": sum(p["status"] in ("verified", "python_adapted") for p in props),
        "properties_failed": sum(p["status"] not in ("verified", "python_adapted") for p in props),
        "signals_verified": sum(s["status"] == "verified" for s in signals),
        "signals_failed": sum(s["status"] == "failed" for s in signals),
        "fields_verified": sum(f["status"] in ("verified_descriptor", "python_adapted", "property_backed") for f in fields),
        "fields_failed": sum(f["status"] not in ("verified_descriptor", "python_adapted", "property_backed") for f in fields),
    })
    return statuses


def run_audit(header_dir: Path, qt_dir: Path, wrapper_dir: Path, use_installed_runtime: bool = False,
              extra_header_dirs: tuple[Path, ...] = ()) -> dict[str, Any]:
    header_dir = header_dir.resolve()
    # 可选绑定清单同时是成员审计的输入：新增可选模块时不必再改 CLI/CI 参数。
    manifest_dirs = tuple((ROOT / "shadcnwidgettools" / entry["header_dir"]).resolve()
                          for entry in OPTIONAL_BINDINGS)
    extra_header_dirs = tuple(dict.fromkeys(
        path.resolve() for path in (*extra_header_dirs, *manifest_dirs)))
    wrapper_dir = wrapper_dir.resolve()
    if not header_dir.is_dir():
        raise RuntimeError(f"header directory not found: {header_dir}")
    for extra_dir in extra_header_dirs:
        if not extra_dir.is_dir():
            raise RuntimeError(f"extra header directory not found: {extra_dir}")
    if (qt_dir / "include").is_dir():
        qt_dir = (qt_dir / "include").resolve()
    if not qt_dir.is_dir():
        raise RuntimeError(f"Qt include directory not found: {qt_dir}")
    native_pyd = wrapper_dir / "ShadcnWidgetTools.pyd"
    if not native_pyd.is_file():
        raise RuntimeError(f"generated native extension not found: {native_pyd}")
    exports = sorted({name for p in sorted(header_dir.glob("*.h"))
                      for name, _ in CLASS_RE.findall(p.read_text(encoding="utf-8", errors="replace"))})
    runtime = load_runtime(wrapper_dir, use_installed_runtime)
    native_file = Path(runtime["native_file"]).resolve()
    wrapper_hash, runtime_hash = _sha256(native_pyd), _sha256(native_file)
    if wrapper_hash != runtime_hash:
        raise RuntimeError("runtime native extension is not the binary matching wrapper source: " +
                           f"{runtime_hash} != {wrapper_hash} (mode installed={use_installed_runtime})")
    shad = runtime["shad"]
    names = list(exports)
    for helper in (*HELPER_TYPES, *OPTIONAL_CLASSES):
        # A helper struct can be declared inside another exported widget's
        # header (ShadToastOptions lives in ShadToaster.h); the declaration
        # pass below resolves it by class name from the umbrella AST.
        if helper not in names and hasattr(shad, helper):
            names.append(helper)
    declarations = collect_declarations(header_dir, qt_dir, names, extra_header_dirs)
    if declarations["blocking_errors"]:
        raise RuntimeError("libclang errors in audited headers:\n" + "\n".join(declarations["blocking_errors"][:30]))
    wrappers: dict[str, dict[str, Any]] = {}
    wrapper_source_dir = wrapper_dir / "ShadcnWidgetTools"
    if not wrapper_source_dir.is_dir():
        wrapper_source_dir = wrapper_dir
    for name in names:
        path = wrapper_source_dir / f"{name.lower()}_wrapper.cpp"
        wrappers[name] = (parse_wrapper(path.read_text(encoding="utf-8", errors="replace"), name)
                          if path.is_file() else {"found": False, "functions": [], "properties": [], "errors": []})
    classes: dict[str, Any] = {}
    for name in sorted(set(declarations["classes"]) | set(exports)):
        decl = declarations["classes"].get(name)
        runtime_cls = getattr(shad, name, None)
        if decl is None:
            classes[name] = {"status": "missing_declaration", "runtime_bound": runtime_cls is not None,
                             "problems": ["导出类在头文件 AST 中找不到定义"], "methods": [], "properties": [],
                             "signals": [], "fields": []}
            continue
        info = audit_class(name, decl, wrappers[name], runtime_cls, name in exports)
        if runtime_cls is None and name in KNOWN_UNBOUND_CLASSES:
            info["known_gap"] = True
            info["gap_reason"] = KNOWN_UNBOUND_CLASSES[name]
        if runtime_cls is None:
            info["unbound_members"] = len(_expected_methods(name, decl))
        classes[name] = info
    totals: dict[str, int] = {"classes_audited": len(classes), "exported_classes": len(exports),
                               "runtime_bound_exports": sum(c.get("runtime_bound", False) and c.get("exported", True) for c in classes.values()),
                               "helper_types_audited": sum(not c.get("exported", True) for c in classes.values()),
                               "helper_types_bound": sum(not c.get("exported", True) and c.get("runtime_bound", False) for c in classes.values()),
                               "unbound_classes": sum(c.get("status") == "unbound_class" for c in classes.values()),
                               "known_unbound_classes": sum(c.get("status") == "unbound_class" and bool(c.get("known_gap")) for c in classes.values()),
                               "unexpected_unbound_classes": sum(c.get("status") == "unbound_class" and not c.get("known_gap") for c in classes.values()),
                               "classes_failed": sum(c.get("status") == "failed" for c in classes.values())}
    aggregate: dict[str, int] = {}
    methods_declared = 0
    for info in classes.values():
        methods_declared += len(info.get("methods", []))
        for key, value in _class_summary(info).items():
            aggregate[key] = aggregate.get(key, 0) + value
        totals["unbound_members"] = totals.get("unbound_members", 0) + info.get("unbound_members", 0)
    totals.update({"method_" + key: value for key, value in aggregate.items()
                   if not key.startswith(("properties_", "signals_", "fields_"))})
    totals.update({key: value for key, value in aggregate.items()
                   if key.startswith(("properties_", "signals_", "fields_"))})
    totals["raw_generated_total"] = totals.get("method_raw_generated", 0)
    public_statuses = ("raw_generated", "runtime_missing", "signature_review", "python_adapted",
                       "output_parameter_projection", "missing", "known_gap")
    other_statuses = ("protected_not_generated", "lifecycle_ignored", "deleted_ignored")
    totals["methods_declared"] = methods_declared
    totals["public_callables"] = sum(totals.get("method_" + status, 0) for status in public_statuses)
    totals["public_callables_covered"] = sum(totals.get("method_" + status, 0) for status in (
        "raw_generated", "python_adapted", "output_parameter_projection"))
    totals["public_callables_uncovered"] = totals["public_callables"] - totals["public_callables_covered"]
    # Every classified method must land in exactly one bucket. Protected,
    # lifecycle and deleted records are outside the public-callable numerator;
    # adding them there produced a misleading invariant failure.
    totals["invariant_ok"] = (
        sum(totals.get("method_" + s, 0) for s in public_statuses + other_statuses) == methods_declared
        and totals["public_callables_covered"] + totals["public_callables_uncovered"] == totals["public_callables"])
    # A known gap is disclosed, not treated as covered. Broken metadata or a
    # new unclassified member always blocks regardless of an override flag.
    hard_failure = bool(totals["unexpected_unbound_classes"] or totals["classes_failed"] or
                        totals.get("method_runtime_missing", 0) or totals.get("method_signature_review", 0) or
                        totals.get("method_missing", 0) or totals["properties_failed"] or totals["signals_failed"] or
                        totals["fields_failed"] or totals.get("missing_declaration", 0) or not totals["invariant_ok"])
    totals["hard_failure"] = hard_failure
    return {"format_version": 1, "headers": sorted(p.name for p in header_dir.glob("*.h")),
            "extra_headers": sorted(p.name for directory in extra_header_dirs for p in directory.glob("*.h")),
            "wrapper_native_sha256": wrapper_hash, "runtime_native_sha256": runtime_hash,
            "runtime_mode": "installed" if use_installed_runtime else "generated-wrapper-dir",
            "totals": totals, "classes": classes, "libclang_external_diagnostics": declarations["diagnostic_errors"]}


def _md_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def evaluate_gate(totals: dict[str, Any], allow_known_gaps: bool) -> dict[str, Any]:
    """Decide pass/fail from member totals; an override never hides unknown gaps."""
    known = totals.get("method_known_gap", 0)
    known_classes = totals.get("known_unbound_classes", 0)
    disclosed_known = known + known_classes
    passed = not totals["hard_failure"] and (not disclosed_known or allow_known_gaps)
    return {"passed": passed, "known_member_gaps": known, "known_unbound_classes": known_classes,
            "unexpected_unbound_classes": totals.get("unexpected_unbound_classes", 0),
            "known_gaps_disclosed": disclosed_known, "hard_failure": totals["hard_failure"]}


def render_audit_markdown(report: dict[str, Any]) -> str:
    t = report["totals"]
    lines = ["## 成员级 API 审计（方法、重载、参数、属性、信号）", "",
             "不再只检查同名类是否可导入。下表由三类证据交叉核对：C++ 声明（libclang AST）、"
             "shiboken 生成的签名/属性表、安装后运行时（Qt 元对象与实际方法/描述符）。"
             "只有静态签名结构、元数据和可访问性通过，**不等同于对每个调用路径做行为测试**。", "",
             "- 上游导出类：" + str(t["exported_classes"]) + "；运行时可在绑定找到：" +
             str(t.get("runtime_bound_exports", 0)) + "；整类未绑定：" + str(t["unbound_classes"]) +
             "（成员 " + str(t.get("unbound_members", 0)) + " 项，见类级清单）；其中已登记的类级例外 " +
             str(t.get("known_unbound_classes", 0)) + " 个，未登记 " + str(t.get("unexpected_unbound_classes", 0)) + " 个。",
             "- 额外辅助类型：" + str(t.get("helper_types_audited", 0)) + " 个，其中 " +
             str(t.get("helper_types_bound", 0)) + " 个可在绑定找到（不计入导出的控件类）。",
             "- 已绑定类内的方法/构造函数/重载声明：公开 " + str(t["public_callables"]) + " 项；已核对覆盖 " +
             str(t["public_callables_covered"]) + " 项（原始生成 " + str(t["method_raw_generated"]) + "，Python 适配 " +
             str(t["method_python_adapted"]) + "，输出参数投影 " + str(t["method_output_parameter_projection"]) +
             "）；未覆盖 " + str(t["public_callables_uncovered"]) + " 项。",
             "- 受保护且未暴露的成员：" + str(t.get("method_protected_not_generated", 0)) + " 项；" +
             "删除声明：" + str(t.get("method_deleted_ignored", 0)) + " 项；析构/对象生命周期：" +
             str(t.get("method_lifecycle_ignored", 0)) + " 项（不按普通方法计）。",
             "- Q_PROPERTY：" + str(t["properties_verified"]) + "/" + str(t["properties_verified"] + t["properties_failed"]) +
              " 个属性完成 Qt 元对象、getter/setter 与 wrapper PropertyStrings 的核对（PySide6 的原生属性用法为 "
              "QObject.property(\"name\")/setProperty(\"name\", value) 与访问器；不假设存在 stock PySide6 也没有的类描述符）。",
              "- Q_SIGNALS：" + str(t["signals_verified"]) + "/" + str(t["signals_verified"] + t["signals_failed"]) +
              " 个信号的 Signal 类属性与 Qt Signal 元方法一致。",
              "- 字段：" + str(t["fields_verified"]) + "/" + str(t["fields_verified"] + t["fields_failed"]) +
              " 个公开/受保护数据字段或 Python property 适配可访问。",
              "", "签名核对范围：声明是否存在、同名的各个重载、参数个数/参数名、默认值有无、静态性、返回类型，"
              "并比对可映射的形参类型文本；对 shiboken 的联合类型、输出参数、回调适配及对象生命周期按上述类别单独处理。", ""]
    gaps: list[str] = []
    adapted: list[str] = []
    projections: list[str] = []
    protected: list[str] = []
    for cls, info in report["classes"].items():
        for method in info.get("methods", []):
            row = cls + "." + method["name"]
            status = method["status"]
            if status == "python_adapted":
                adapted.append(f"{row}（{method.get('detail', '')}）")
            elif status == "output_parameter_projection":
                projections.append(f"{row}（{method.get('detail', '')}）")
            elif status == "protected_not_generated":
                protected.append(row)
            elif status in ("known_gap", "missing", "runtime_missing", "signature_review"):
                gaps.append(f"| {row} | {status} | {_md_cell(method.get('detail', '; '.join(method.get('type_or_signature_differences', []))))} |")
        for prop in info.get("properties", []):
            if prop["status"] not in ("verified", "python_adapted"):
                gaps.append(f"| {cls}.{prop['name']} | property | {_md_cell('; '.join(prop.get('problems', [])))} |")
        for signal in info.get("signals", []):
            if signal["status"] == "failed":
                gaps.append(f"| {cls}.{signal['name']} | signal | {_md_cell('; '.join(signal.get('problems', [])))} |")
        for plain in info.get("fields", []):
            if plain["status"] not in ("verified_descriptor", "python_adapted", "property_backed"):
                gaps.append(f"| {cls}.{plain['name']} | field | {_md_cell(plain.get('detail', ''))} |")
        if info.get("status") == "unbound_class":
            label = "known_unbound_class" if info.get("known_gap") else "unbound_class"
            reason = info.get("gap_reason", "未登记的类级缺口，阻断发布")
            gaps.append(f"| {cls}（整个类，{info.get('unbound_members', 0)} 个成员） | {label} | {_md_cell(reason)} |")
        for p in info.get("problems", []):
            if p.startswith(("签名表解析", "找不到生成", "类不可导入")) or (info.get("status") in ("failed", "missing_declaration") and "未生成且无适配" not in p):
                # Keep structural/meta failures visible without duplicating
                # ordinary member failures already rendered above.
                if info.get("status") == "unbound_class" and p.startswith("类不可导入"):
                    continue
                gaps.append(f"| {cls} | class/meta | {_md_cell(p)} |")
    lines.append("### 公开成员缺口与已登记的类级例外" if gaps else "### 公开成员缺口与已登记的类级例外\n\n无。")
    if gaps:
        lines.extend(["", "| 成员 | 状态 | 证据/原因 |", "|---|---|---|", *gaps])
    lines += ["", "### 通过绑定层适配补齐的成员", ""]
    lines += [f"- {item}" for item in adapted] if adapted else ["无。"]
    lines += ["", "### 生成器输出参数变换（已核对而非遗漏）", ""]
    lines += [f"- {item}" for item in projections] if projections else ["无。"]
    lines += ["", "### 受保护但未生成的成员（非公开 API）", ""]
    lines += [f"- {item}" for item in protected] if protected else ["无。"]
    lines += ["", "逐成员的机器可读状态、生成的签名原文与 wrapper 索引随发布提供（binding-audit.json）。"
              "本审计不证明每个重载运行时的行为正确，也不把已知缺口写成“已绑定”。", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--header-dir", type=Path, default=ROOT / "install/pyside610/include/ShadcnWidgetTools")
    parser.add_argument("--extra-header-dir", type=Path, action="append", default=[],
                        help="补充的公开头文件目录（可重复；optional_bindings.json 已自动加入其中）")
    parser.add_argument("--qt-dir", type=Path, default=Path(os.environ.get("QT_ROOT_DIR", "D:/qt/6.10.1/msvc2022_64")))
    parser.add_argument("--wrapper-dir", type=Path, default=ROOT / "build/pyside-binding",
                        help="shiboken 生成的 .cpp 与对应 native .pyd 所在目录")
    parser.add_argument("--use-installed-runtime", action="store_true", help="核对当前解释器安装的运行时（发布 CI 用）")
    parser.add_argument("--output", type=Path, default=ROOT / "build/binding-audit.json")
    parser.add_argument("--markdown", type=Path, help="将成员级覆盖报告写入此 Markdown 文件")
    parser.add_argument("--allow-known-gaps", action="store_true",
                        help="允许已登记缺口放行并继续披露；任何未知缺口/元数据错误仍失败（发布 CI 不得默认静默）")
    args = parser.parse_args()
    try:
        report = run_audit(args.header_dir, args.qt_dir, args.wrapper_dir, args.use_installed_runtime,
                           tuple(args.extra_header_dir))
    except Exception as exc:
        print(f"成员级审计失败: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    allow_known_gaps = bool(args.allow_known_gaps)
    report["policy"] = {"allow_known_gaps": allow_known_gaps}
    t = report["totals"]
    # The flag only waives reviewed, explicitly registered gaps. Any unexpected
    # unbound class, uncovered method or metadata mismatch remains fatal.
    report["gate"] = evaluate_gate(t, allow_known_gaps)
    passed = report["gate"]["passed"]
    known = report["gate"]["known_member_gaps"]
    known_classes = report["gate"]["known_unbound_classes"]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    markdown = render_audit_markdown(report)
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(markdown, encoding="utf-8")
    print(f"成员级审计：导出类 {t['exported_classes']}，运行时绑定 {t.get('runtime_bound_exports', 0)}，整类未绑定 {t['unbound_classes']}（已登记 {known_classes}，未登记 {t.get('unexpected_unbound_classes', 0)}）；"
          f"辅助类型 {t.get('helper_types_bound', 0)}/{t.get('helper_types_audited', 0)}；"
          f"已绑定类内公开可调用项 {t['public_callables']}，已覆盖 {t['public_callables_covered']}，未覆盖 {t['public_callables_uncovered']}。")
    print(f"原始生成 {t['method_raw_generated']}；适配 {t['method_python_adapted']}；输出参数投影 {t['method_output_parameter_projection']}；"
          f"说明性受保护未生成 {t.get('method_protected_not_generated', 0)}；已知公开缺口 {known}。")
    print(f"属性 {t['properties_verified']}/{t['properties_verified'] + t['properties_failed']}；"
          f"信号 {t['signals_verified']}/{t['signals_verified'] + t['signals_failed']}；"
          f"字段 {t['fields_verified']}/{t['fields_verified'] + t['fields_failed']}。")
    for cls, info in report["classes"].items():
        if info.get("status") in ("failed", "unbound_class", "missing_declaration"):
            classification = "已登记类级缺口" if info.get("known_gap") else info.get("status")
            print(f"  {cls}: {classification} — " + "; ".join(info.get("problems", [])) +
                  (f"；{info['gap_reason']}" if info.get("gap_reason") else ""))
    print("GATE:", "PASS" if passed else "FAIL", f"(known_member_gaps={known}, known_unbound_classes={known_classes}, "
          f"unexpected_unbound_classes={t.get('unexpected_unbound_classes', 0)}, allow_known_gaps={args.allow_known_gaps})")
    sys.stdout.flush()
    # libclang objects may retain native pointers until interpreter teardown;
    # avoid an intermittent exit-time crash after all files were written.
    os._exit(0 if passed else 1)


if __name__ == "__main__":
    sys.exit(main())
