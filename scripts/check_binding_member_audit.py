#!/usr/bin/env python3
"""成员级绑定审计的离线回归：解析、重载匹配、缺口分类、门禁与报告一致性。"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import audit_binding_members as audit
import gen_release_notes as notes


def check_wrapper_parsing() -> None:
    source = r'''
// 注释里的大括号和引号不能结束字符串表： { " }
static const char *Sample_SignatureStrings[] = {
    R"signature(2:ShadcnWidgetTools.Sample.apply(self,text:const QString &,enabled:bool=true)->typing.Optional[int])signature",
    "1:ShadcnWidgetTools.Sample.apply(self,mode:ShadcnWidgetTools.SampleType.Mode=ShadcnWidgetTools.SampleType.Mode.Auto)->bool",
    "1:ShadcnWidgetTools.Sample(self,parent:PySide6.QtWidgets.QWidget=None,*:KeywordOnly=None,variant:ShadcnWidgetTools.SampleType.Mode=None)->None",
    nullptr };
// 后续压缩字节表不属于 SignatureStrings。
static const unsigned char compressed[] = { 123, 125, 34 };
static const char *Sbk_Sample_PropertyStrings[] = { "value:getValue:setValue:", nullptr };
'''
    signatures = audit._string_array(source, "Sample_SignatureStrings")
    assert signatures is not None and len(signatures) == 3, signatures
    wrapped = audit.parse_wrapper(source, "Sample")
    assert wrapped["found"] and not wrapped["errors"], wrapped
    assert wrapped["properties"] == ["value:getValue:setValue:"], wrapped["properties"]
    assert len(wrapped["functions"]) == 3
    constructor = wrapped["functions"][2]
    assert constructor.name == "Sample" and constructor.arity == 2, constructor
    assert [p["name"] for p in constructor.params] == ["self", "parent", "variant"], constructor.params
    assert constructor.params[2]["keyword_only"] and not constructor.params[1]["keyword_only"]
    apply_default = wrapped["functions"][0]
    assert apply_default.overload == 2 and apply_default.arity == 3, apply_default
    assert apply_default.returns == "typing.Optional[int]"
    assert apply_default.params[2]["default"] == "true"
    nested = audit._split_params("self, fn:typing.Callable[[int, str], bool]=None, pair:tuple[int, str]=(1, 2)")
    assert len(nested) == 3 and nested[1] == "fn:typing.Callable[[int, str], bool]=None", nested
    assert audit._string_array(source, "Missing_SignatureStrings") is None
    assert audit._string_array("const char *X[] = { MACRO };", "X") is None, "未知 token 必须失败而不是部分解析"
    tokens = "Q_PROPERTY ( int value READ getValue WRITE setValue NOTIFY changed )".split()
    prop = audit._property([SimpleNamespace(spelling=t) for t in tokens])
    assert prop["type"] == "int" and prop["name"] == "value", prop
    assert prop["attributes"] == {"READ": "getValue", "WRITE": "setValue", "NOTIFY": "changed"}, prop
    print("PASS wrapper 签名/属性表：raw 字面量、嵌套类型、默认值、关键字参数与畸形表拒绝")


def _function(cls: str, raw: str) -> audit.WrapperFunction:
    return audit.parse_wrapper_function(cls, raw)


def _decl(name: str, args: list[dict] | None = None, **changes) -> dict:
    value = {"name": name, "cppname": name, "kind": "CXX_METHOD", "returns": "void",
             "args": args or [], "static": False, "default": None, "deleted": False,
             "signal": False, "access": "PUBLIC", "virtual": False}
    value.update(changes)
    return value


def check_matching() -> None:
    assert audit._same_type("const QString &", "typing.Optional[QString]")
    assert audit._same_type("Qt::Alignment", "PySide6.QtCore.Qt.AlignmentFlag")
    assert audit._same_type("QItemSelectionModel::SelectionFlags", "PySide6.QtCore.QItemSelectionModel.SelectionFlag")
    assert audit._same_type("const QList<ShadButton *>&", "QList[ShadcnWidgetTools.ShadButton]")
    assert audit._same_type("qint64", "int") and not audit._same_type("int", "QString")
    assert audit._same_return_type("void", None) and audit._same_return_type("ShadButton *", "ShadcnWidgetTools.ShadButton")
    assert not audit._same_return_type("int", "bool") and not audit._same_return_type("void", "QString")
    wrappers = [
        _function("Sample", "1:ShadcnWidgetTools.Sample.apply(self,label:const QString&)->void"),
        _function("Sample", "1:ShadcnWidgetTools.Sample.apply(self,count:int)->void"),
        _function("Sample", "1:ShadcnWidgetTools.Sample.create(label:const QString&)->ShadcnWidgetTools.Sample"),
        _function("Sample", "1:ShadcnWidgetTools.Sample(self,parent:PySide6.QtWidgets.QWidget=None,*:KeywordOnly=None)->None"),
    ]
    label = _decl("apply", [{"name": "label", "type": "const QString &", "default": None}])
    count = _decl("apply", [{"name": "count", "type": "int", "default": None}])
    used: set[int] = set()
    first, differences = audit._choose_match("Sample", label, wrappers, used)
    assert first == 0 and differences == [], (first, differences)
    used.add(first)
    assert audit._choose_match("Sample", label, wrappers, used)[0] is None, "一个生成签名不能顶替两个同名声明"
    second, differences = audit._choose_match("Sample", count, wrappers, {0})
    assert second == 1 and differences == [], (second, differences)
    wrong_type = _decl("apply", [{"name": "count", "type": "QString", "default": None}])
    chosen, differences = audit._choose_match("Sample", wrong_type, wrappers, {0})
    assert chosen == 1 and any("arg0 type QString != int" in item for item in differences), differences
    missing = _decl("apply", [{"name": "count", "type": "int", "default": "0"}])
    assert audit._choose_match("Sample", missing, wrappers, {0}) == (None, []), "默认值有无不同不能算同一重载"
    static = _decl("create", [{"name": "label", "type": "const QString &", "default": None}], static=True, returns="Sample *")
    assert audit._matches_structure("Sample", static, wrappers[2]) == (True, [])
    assert not audit._matches_structure("Sample", dict(static, static=False), wrappers[2])[0]
    constructor = _decl("__init__", [{"name": "parent", "type": "QWidget *", "default": "nullptr"}], kind="CONSTRUCTOR")
    assert audit._matches_structure("Sample", constructor, wrappers[3]) == (True, [])
    changed_return = dict(label, returns="bool")
    differences = audit._matches_structure("Sample", changed_return, wrappers[0])[1]
    assert any("return type" in item for item in differences), differences
    renamed = dict(label, args=[{"name": "text", "type": "const QString &", "default": None}])
    assert any("arg0 name" in item for item in audit._matches_structure("Sample", renamed, wrappers[0])[1])
    print("PASS 签名匹配：同名重载按参数类型/参数名/默认值/静态性/返回类型区分，错型进入待审")


def _sample_fixture():
    from PySide6.QtCore import QMetaMethod, Signal

    class FakeSignalMethod:
        def methodType(self):
            return QMetaMethod.MethodType.Signal

        def name(self):
            return b"changed"

        def methodSignature(self):
            return b"changed(QString)"

        def parameterCount(self):
            return 1

    class FakeProperty:
        def name(self):
            return b"value"

        def typeName(self):
            return "int"

    class FakeMeta:
        def methodOffset(self):
            return 0

        def methodCount(self):
            return 1

        def method(self, index):
            assert index == 0
            return FakeSignalMethod()

        def propertyOffset(self):
            return 0

        def propertyCount(self):
            return 1

        def property(self, index):
            assert index == 0
            return FakeProperty()

    class SampleRuntime:
        changed = Signal(str)
        value = property(lambda self: 0, lambda self, value: None)
        count = property(lambda self: 0, lambda self, value: None)
        staticMetaObject = FakeMeta()

        def __init__(self, parent=None, **kwargs):
            pass

        def getValue(self):
            return 0

        def setValue(self, value):
            return None

        def create(self, label):
            return None

    raw_signatures = [
        "1:ShadcnWidgetTools.Sample(self,parent:PySide6.QtWidgets.QWidget=None,*:KeywordOnly=None)->None",
        "1:ShadcnWidgetTools.Sample.getValue(self)->int",
        "1:ShadcnWidgetTools.Sample.setValue(self,value:int)->None",
        "1:ShadcnWidgetTools.Sample.create(label:const QString&)->ShadcnWidgetTools.Sample",
    ]
    functions = [_function("Sample", raw) for raw in raw_signatures]
    wrapper = {"found": True, "functions": functions, "properties": ["value:getValue:setValue:"], "errors": []}
    no_default = {"name": "value", "type": "int", "default": None}
    method = lambda name, **kw: _decl(name, **kw)
    declaration = {
        "header": "sample.h",
        "methods": [
            method("__init__", cppname="Sample", kind="CONSTRUCTOR", args=[{"name": "parent", "type": "QWidget *", "default": "nullptr"}]),
            method("getValue", returns="int"),
            method("setValue", args=[dict(no_default)]),
            method("create", args=[{"name": "label", "type": "const QString &", "default": None}], returns="Sample *", static=True),
            method("changed", args=[{"name": "text", "type": "QString", "default": None}], signal=True),
            method("protectedThing", access="PROTECTED"),
            method("deletedApi", deleted=True),
            method("__del__", cppname="~Sample", kind="DESTRUCTOR"),
        ],
        "properties": [{"name": "value", "type": "int", "attributes": {"READ": "getValue", "WRITE": "setValue", "NOTIFY": "changed"}, "raw": ""}],
        "fields": [{"name": "count", "type": "int", "access": "PUBLIC"}],
    }
    return declaration, wrapper, SampleRuntime


def _method_info(info: dict, name: str) -> dict:
    return next(item for item in info["methods"] if item["name"] == name)


def check_member_classification() -> None:
    declaration, wrapper, runtime = _sample_fixture()
    info = audit.audit_class("Sample", declaration, wrapper, runtime, True)
    assert info["status"] == "ok" and info["problems"] == [], info["problems"]
    statuses = {item["name"]: item["status"] for item in info["methods"]}
    assert statuses == {"__init__": "raw_generated", "getValue": "raw_generated", "setValue": "raw_generated",
                        "create": "raw_generated", "protectedThing": "protected_not_generated",
                        "deletedApi": "deleted_ignored", "__del__": "lifecycle_ignored"}, statuses
    assert [p["status"] for p in info["properties"]] == ["verified"], info["properties"]
    assert [s["status"] for s in info["signals"]] == ["verified"], info["signals"]
    assert [f["status"] for f in info["fields"]] == ["verified_descriptor"], info["fields"]
    summary = audit._class_summary(info)
    assert summary["raw_generated"] == 4 and summary["properties_verified"] == 1, summary
    assert summary["signals_verified"] == 1 and summary["fields_verified"] == 1, summary

    # 生成签名在、运行时 getattr 不在：不能按类存在或只按签名表判绿。
    saved = runtime.setValue
    del runtime.setValue
    try:
        missing_runtime = audit.audit_class("Sample", declaration, wrapper, runtime, True)
    finally:
        runtime.setValue = saved
    assert _method_info(missing_runtime, "setValue")["status"] == "runtime_missing"
    assert missing_runtime["properties"][0]["status"] == "failed"
    assert any("运行时不可调用" in problem for problem in missing_runtime["problems"])
    assert missing_runtime["status"] == "failed"

    bad_wrapper = copy.deepcopy(wrapper)
    next(f for f in bad_wrapper["functions"] if f.name == "setValue").params[-1]["type"] = "str"
    wrong_param = audit.audit_class("Sample", declaration, bad_wrapper, runtime, True)
    assert _method_info(wrong_param, "setValue")["status"] == "signature_review"
    assert any("arg0 type int != str" in item for item in _method_info(wrong_param, "setValue")["type_or_signature_differences"])
    assert wrong_param["status"] == "failed"

    bad_wrapper = copy.deepcopy(wrapper)
    next(f for f in bad_wrapper["functions"] if f.name == "getValue").returns = "QString"
    wrong_return = audit.audit_class("Sample", declaration, bad_wrapper, runtime, True)
    assert _method_info(wrong_return, "getValue")["status"] == "signature_review"
    assert any("return type" in item for item in _method_info(wrong_return, "getValue")["type_or_signature_differences"])

    no_meta = copy.deepcopy(declaration)
    next(m for m in no_meta["methods"] if m["signal"])["args"].append({"name": "extra", "type": "int", "default": None})
    bad_signal = audit.audit_class("Sample", no_meta, wrapper, runtime, True)
    assert bad_signal["signals"][0]["status"] == "failed" and any("参数个数不匹配" in p for p in bad_signal["problems"])

    bad_wrapper = copy.deepcopy(wrapper)
    bad_wrapper["properties"] = []
    bad_property = audit.audit_class("Sample", declaration, bad_wrapper, runtime, True)
    assert bad_property["properties"][0]["status"] == "failed" and any("PropertyStrings 缺失" in p for p in bad_property["problems"])

    added = copy.deepcopy(declaration)
    added["methods"].append(_decl("newApi"))
    unreviewed = audit.audit_class("Sample", added, wrapper, runtime, True)
    assert _method_info(unreviewed, "newApi")["status"] == "missing"
    assert any("公开成员未生成且无适配" in p for p in unreviewed["problems"])
    print("PASS 成员分类：运行时缺失、形参/返回类型偏差、信号 arity、属性元数据和新公开方法均失败")


def check_gate_policy() -> None:
    clean = {"hard_failure": False, "known_unbound_classes": 0, "unexpected_unbound_classes": 0}
    assert audit.evaluate_gate(clean, False)["passed"] is True
    known_class = dict(clean, known_unbound_classes=1)
    assert audit.evaluate_gate(known_class, False)["passed"] is False
    allowed = audit.evaluate_gate(known_class, True)
    assert allowed["passed"] is True and allowed["known_unbound_classes"] == 1 and allowed["known_gaps_disclosed"] == 1
    known_member = dict(clean, method_known_gap=2)
    assert audit.evaluate_gate(known_member, False)["passed"] is False
    assert audit.evaluate_gate(known_member, True)["passed"] is True
    unknown = dict(clean, unexpected_unbound_classes=1, hard_failure=True)
    assert audit.evaluate_gate(unknown, True)["passed"] is False
    broken = dict(clean, hard_failure=True)
    assert audit.evaluate_gate(broken, True)["passed"] is False
    hidden = audit.evaluate_gate(unknown, False)
    assert hidden["unexpected_unbound_classes"] == 1 and hidden["hard_failure"] is True
    print("PASS 门禁策略：默认已知缺口失败；显式 allow 仅放行已登记缺口，未知缺口/硬失败始终失败")


def _report_fixture(root: Path, coverage: dict) -> dict:
    headers = root / "include"
    headers.mkdir(exist_ok=True)
    (headers / "one.h").write_text("class SHADCN_EXPORT GoodWidget {};\nclass SHADCN_EXPORT KnownLayout {};\n", encoding="utf-8")
    digest = hashlib.sha256(Path(coverage["native_file"]).read_bytes()).hexdigest()
    totals = {key: 0 for key in notes.MEMBER_AUDIT_TOTAL_KEYS}
    totals.update({"exported_classes": 2, "runtime_bound_exports": 1, "unbound_classes": 1, "unbound_members": 2,
                   "known_unbound_classes": 1, "invariant_ok": True, "hard_failure": False})
    return {"format_version": 1, "runtime_mode": "installed", "headers": ["one.h"],
            "runtime_native_sha256": digest, "wrapper_native_sha256": digest, "totals": totals,
            "policy": {"allow_known_gaps": True},
            "gate": {"passed": True, "known_member_gaps": 0, "known_unbound_classes": 1,
                     "unexpected_unbound_classes": 0, "known_gaps_disclosed": 1, "hard_failure": False},
            "classes": {
                "GoodWidget": {"exported": True, "runtime_bound": True, "status": "ok", "problems": [],
                               "methods": [], "properties": [], "signals": [], "fields": []},
                "KnownLayout": {"exported": True, "runtime_bound": False, "status": "unbound_class", "known_gap": True,
                                "unbound_members": 2, "gap_reason": "已登记：由 Python 布局替代", "problems": ["类不可导入（类级白名单缺口；成员不可调用）"],
                                "methods": [], "properties": [], "signals": [], "fields": []},
            }}


def check_release_report_integration() -> None:
    with tempfile.TemporaryDirectory(prefix="member-audit-report-") as directory:
        root = Path(directory)
        native_file = root / "native.pyd"
        native_file.write_bytes(b"installed-native-fixture")
        coverage = {"version": "9.9.9", "exports": {"GoodWidget": "QWidget", "KnownLayout": "QLayout"},
                    "planned": ["GoodWidget"], "bound": ["GoodWidget"], "unbound": [("KnownLayout", "已登记：由 Python 布局替代")],
                    "registered": ["GoodWidget"], "excluded": {}, "missing_designer": [],
                    "unclassified": [], "group_counts": {"测试": 1}, "native_file": str(native_file), "errors": []}
        report = _report_fixture(root, coverage)
        report_path = root / "audit.json"
        report_path.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
        loaded, errors = notes.load_member_audit(report_path, coverage, root / "include")
        assert loaded is not None
        assert errors == [], errors
        text = notes.render_markdown(coverage, [], upstream_sha="a" * 40, repo_commit="b" * 40,
                                     isolated=True, completed_member_audit=loaded)
        for expected in ("## 成员级 API 审计", "不再只检查同名类", "已登记的类级例外",
                         "KnownLayout（整个类，2 个成员）", "已登记：由 Python 布局替代", "随发布提供（binding-audit.json）",
                         "\x60binding-audit.json\x60：另一份机器可读的逐成员审计附件"):
            assert expected in text, expected
        assert "这是**类级**覆盖：" not in text, "有成员证据时不应继续显示过时的仅类级免责声明"
        old_text = notes.render_markdown(coverage, [], upstream_sha="a" * 40, repo_commit="b" * 40, isolated=False)
        assert "这是**类级**覆盖：" in old_text and "成员级 API 审计" not in old_text

        def rejected(mutate, expected: str) -> None:
            bad = copy.deepcopy(report)
            mutate(bad)
            report_path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
            _, problems = notes.load_member_audit(report_path, coverage, root / "include")
            assert any(expected in problem for problem in problems), (expected, problems)

        rejected(lambda r: r.update(runtime_mode="generated-wrapper-dir"), "不是从已安装")
        rejected(lambda r: r.update(runtime_native_sha256="0" * 64), "runtime_native_sha256")
        rejected(lambda r: r.update(wrapper_native_sha256="0" * 64), "wrapper_native_sha256")
        rejected(lambda r: r["gate"].update(passed=False), "gate.passed")
        rejected(lambda r: r["totals"].update(hard_failure=True), "硬失败")
        rejected(lambda r: r["totals"].update(invariant_ok=False), "不守恒")
        rejected(lambda r: (r["totals"].update(known_unbound_classes=0), r["gate"].update(known_unbound_classes=0)), "不一致")
        rejected(lambda r: r["gate"].update(known_member_gaps=True, known_gaps_disclosed=2), "非法")
        rejected(lambda r: r.update(policy={"allow_known_gaps": False}), "显式 allow_known_gaps")
        rejected(lambda r: r.update(headers=["stale.h"]), "头文件清单")
        rejected(lambda r: r["classes"].pop("GoodWidget"), "导出类清单")
        rejected(lambda r: r["classes"].update(Ghost={"exported": True, "runtime_bound": False, "status": "unbound_class"}), "导出类清单")
        rejected(lambda r: r["classes"]["GoodWidget"].update(status="failed"), "标为失败/未绑定")
        rejected(lambda r: r["totals"].update(runtime_bound_exports=2), "运行时绑定类数")
        rejected(lambda r: r["totals"].update(public_callables_uncovered=1), "未覆盖公开可调用项")
        rejected(lambda r: r["totals"].update(properties_failed=1), "Q_PROPERTY")
        rejected(lambda r: r["totals"].pop("properties_verified"), "字段不完整")
        report_path.write_text("{ broken", encoding="utf-8")
        partial, problems = notes.load_member_audit(report_path, coverage, root / "include")
        assert partial is None and any("无法读取" in item for item in problems)
        report_path.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
        native_file.write_bytes(b"replaced-after-audit")
        _, problems = notes.load_member_audit(report_path, coverage, root / "include")
        assert any("runtime_native_sha256" in item for item in problems)

    workflow = (SCRIPTS.parent / ".github/workflows/upstream-release.yml").read_text(encoding="utf-8")
    for expected in (
        "python scripts/audit_binding_members.py \\",
        "--allow-known-gaps --output build/binding-audit.json --markdown build/binding-audit.md",
        "for check in check_release_automation.py check_binding_member_audit.py check_package_version.py",
        '"libclang==18.1.1" $libraryWheel $designerWheel',
        '& $venvPython scripts/audit_binding_members.py --use-installed-runtime --allow-known-gaps --qt-dir "$env:QT_ROOT_DIR" --wrapper-dir build/pyside-binding --output build/binding-audit-installed.json --markdown build/binding-audit-installed.md',
        "--member-audit build/binding-audit-installed.json",
        'Copy-Item -LiteralPath "build/binding-audit-installed.json" -Destination (Join-Path $staging.FullName "binding-audit.json")',
        'if ($files.Count -ne 5)',
        "release-assets/shadcn-designer.exe release-assets/shadcn-example.exe release-assets/binding-audit.json \\",
    ):
        assert expected in workflow, "工作流缺少成员审计衔接：" + expected
    powershell_blocks = re.findall(r"^        shell: pwsh\n        run: \|\n((?: {10,}.*\n)+)", workflow, flags=re.MULTILINE)
    assert len(powershell_blocks) == 3, len(powershell_blocks)
    for block in powershell_blocks:
        assert not any(line.rstrip().endswith("\\") for line in block.splitlines()), "PowerShell 续行不能使用 bash 反斜杠：" + block
    assert workflow.index("Audit binding members against generated wrappers") < workflow.index("Run library, API, callback and Designer regressions")
    assert workflow.index("$venvPython scripts/audit_binding_members.py --use-installed-runtime") < workflow.index("--member-audit build/binding-audit-installed.json")
    print("PASS 发布报告：已安装/同哈希/同清单的成员 JSON 才可渲染；篡改、未知缺口、缺项和损坏文件均阻断")


def main() -> int:
    check_wrapper_parsing()
    check_matching()
    check_member_classification()
    check_gate_policy()
    check_release_report_integration()
    print("SUMMARY 5 / 5 passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
