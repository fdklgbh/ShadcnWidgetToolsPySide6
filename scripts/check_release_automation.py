#!/usr/bin/env python3
"""发布自动化脚本的无网络回归：版本同步、覆盖分类和报告门禁。"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import gen_release_notes as notes
import plan_upstream_update as planner
import sync_upstream_version as sync


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _fixture(root: Path) -> None:
    package_paths = {"shadcn": root, "shadcn-designer": root / "designer", "shadcn-example": root / "example"}
    for name, base in package_paths.items():
        _write(base / "pyproject.toml", f'[project]\nname = "{name}"\nversion = "1.2.3"\n')
    _write(root / "src/shadcn/__init__.py", '__version__ = "1.2.3"\n')
    _write(root / "designer/shadcn_designer/__init__.py", '__version__ = "1.2.3"\n')
    lock = 'version = 1\n' + ''.join(
        f'[[package]]\nname = "{name}"\nversion = "1.2.3"\n' for name in (*package_paths, "pyside6")
    )
    _write(root / "uv.lock", lock)
    _write(root / "shadcnwidgettools/CMakeLists.txt", "project(ShadcnFramework VERSION 1.2.3 LANGUAGES CXX)\n")


def check_sync() -> None:
    sync.VERSION_RE.fullmatch("1.9.0") or (_ for _ in ()).throw(AssertionError("合法版本号被拒绝"))
    for bad in ("v1.9.0", "1", "1.9.0-rc1", "1.9.0;echo"):
        assert not sync.VERSION_RE.fullmatch(bad), bad
    with tempfile.TemporaryDirectory(prefix="release-sync-") as directory:
        root = Path(directory)
        _fixture(root)
        assert sync.cmake_version(root) == "1.2.3"
        changed = sync.sync_version("1.9.0", root)
        assert len(changed) == 6, changed
        assert sync.cmake_version(root) == "1.2.3", "CMake 子模块由上游切提交，不应被同步脚本改写"
        for name in ("shadcn", "shadcn-designer", "shadcn-example"):
            base = {"shadcn": root, "shadcn-designer": root / "designer", "shadcn-example": root / "example"}[name]
            assert 'version = "1.9.0"' in (base / "pyproject.toml").read_text(encoding="utf-8")
            assert f'name = "{name}"\nversion = "1.9.0"' in (root / "uv.lock").read_text(encoding="utf-8")
        assert '__version__ = "1.9.0"' in (root / "src/shadcn/__init__.py").read_text(encoding="utf-8")
        assert '__version__ = "1.9.0"' in (root / "designer/shadcn_designer/__init__.py").read_text(encoding="utf-8")
        assert 'name = "pyside6"\nversion = "1.2.3"' in (root / "uv.lock").read_text(encoding="utf-8")
        assert sync.sync_version("1.9.0", root) == [], "重复同步必须幂等"
        snapshot = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
        try:
            sync.sync_version("2.0.0-beta", root)
        except ValueError:
            pass
        else:
            raise AssertionError("非法版本应被拒绝")
        assert snapshot == {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
        _write(root / "example/pyproject.toml", '[project]\nname = "shadcn-example"\n')
        try:
            sync.sync_version("2.0.0", root)
        except RuntimeError:
            pass
        else:
            raise AssertionError("格式错误应报错")
        assert 'version = "1.9.0"' in (root / "pyproject.toml").read_text(encoding="utf-8"), "失败时不得留下半套更新"
        _write(root / "shadcnwidgettools/CMakeLists.txt", "project(Other VERSION 2.0.0)\n")
        try:
            sync.cmake_version(root)
        except RuntimeError:
            pass
        else:
            raise AssertionError("无法识别的项目版本格式应报错")
    print("PASS sync_version 更新六个文件的八处版本字段、幂等、校验失败无部分写入")


def check_upstream_plan() -> None:
    pinned, updated = "a" * 40, "b" * 40
    newer = planner.plan_upstream_update("1.8.5", "1.10.0", pinned, updated)
    assert (newer.mode, newer.build, newer.update_version, newer.update_submodule) == ("build-new-version", True, True, False)
    newer_same_sha = planner.plan_upstream_update("1.8.5", "1.8.6", pinned, pinned)
    assert newer_same_sha.build and newer_same_sha.update_version, "升版本即使 gitlink 未变也要同步版本并编译"
    assert planner.plan_upstream_update("1.10.0", "1.9.9", pinned, updated).mode == "skip-local-newer"
    same = planner.plan_upstream_update("1.8.5", "1.8.5", pinned, updated)
    assert (same.mode, same.build, same.update_version, same.update_submodule) == ("update-submodule-only", False, False, True), "同版本上游新提交只能更新子模块"
    up_to_date = planner.plan_upstream_update("1.8.5", "1.8.5", pinned, pinned)
    assert (up_to_date.mode, up_to_date.build, up_to_date.update_submodule) == ("up-to-date", False, False)
    for value in ("v1.9.0", "1.9.0-rc1", "1"):
        try:
            planner.plan_upstream_update("1.8.5", value, pinned, updated)
        except ValueError:
            pass
        else:
            raise AssertionError(f"非法版本应被拒绝：{value}")
    with tempfile.TemporaryDirectory(prefix="release-plan-") as directory:
        base = Path(directory)
        output, summary = base / "output.txt", base / "summary.md"
        assert planner.main(["--current", "1.8.5", "--upstream", "1.8.5", "--pinned-sha", pinned, "--upstream-sha", updated, "--github-output", str(output), "--summary", str(summary)]) == 0
        values = dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines())
        assert values["build"] == "false" and values["update_version"] == "false" and values["update_submodule"] == "true", values
        assert "update-submodule-only" in summary.read_text(encoding="utf-8")
    print("PASS upstream plan 新版本才编译、同版本只更新子模块、本地版本更高或无变化结束")


def _coverage_fixture(root: Path) -> tuple[Path, Path]:
    headers = root / "include"
    _write(headers / "widgets.h", "class SHADCN_EXPORT GoodWidget {};\nclass SHADCN_EXPORT ExcludedWidget {};\n")
    classes = root / "classes.txt"
    _write(classes, "GoodWidget\nExcludedWidget\n")
    return headers, classes


def _collect(headers: Path, classes: Path, native_names: list[str], registered: list[tuple[str, str]], excluded: dict[str, str], versions: tuple[str, str, str] | None = None):
    class GoodWidget:
        pass

    class ExcludedWidget:
        pass

    class OrphanWidget:
        pass

    types_by_name = {"GoodWidget": GoodWidget, "ExcludedWidget": ExcludedWidget, "OrphanWidget": OrphanWidget}
    specs = [SimpleNamespace(widget_type=types_by_name[name], group=group, width=40, height=30) for name, group in registered]
    native = SimpleNamespace(__file__=str(headers / "native.pyd"), **{name: object() for name in native_names})
    shadcn = SimpleNamespace(__version__=versions[0] if versions else "9.9.9", bootstrap=SimpleNamespace(load=lambda: native))
    designer = SimpleNamespace(__version__=versions[1] if versions else "9.9.9", registry=SimpleNamespace(WIDGET_SPECS=specs, EXCLUDED_WIDGETS=excluded))
    installed = {name: SimpleNamespace(version=versions[2] if versions else "9.9.9") for name in ("shadcn", "shadcn-designer")}
    fake_modules = {"shadcn": shadcn, "shadcn.bootstrap": shadcn.bootstrap, "shadcn_designer": designer, "shadcn_designer.registry": designer.registry}
    with patch.dict(sys.modules, fake_modules), patch.object(notes, "distribution", lambda name: installed[name]):
        return notes.collect_coverage(headers, classes)


def check_coverage_gate() -> None:
    with tempfile.TemporaryDirectory(prefix="release-coverage-") as directory:
        root = Path(directory)
        headers, classes = _coverage_fixture(root)
        baseline = _collect(headers, classes, ["GoodWidget", "ExcludedWidget"], [("GoodWidget", "Shadcn - 测试")], {"ExcludedWidget": "仅供测试的排除原因"})
        assert baseline["errors"] == [], baseline["errors"]
        assert baseline["bound"] == ["ExcludedWidget", "GoodWidget"]
        assert baseline["registered"] == ["GoodWidget"] and baseline["unbound"] == []
        assert baseline["missing_designer"] == [("ExcludedWidget", "仅供测试的排除原因")]
        artifact = notes.Artifact(Path("sample.whl"), 123, "0" * 64)
        text = notes.render_markdown(baseline, [artifact], upstream_sha="a" * 40, repo_commit="b" * 40, isolated=True)
        for expected in ("`GoodWidget`", "`ExcludedWidget`", "仅供测试的排除原因", "覆盖校验：**通过**", "`sample.whl`"):
            assert expected in text, expected
        assert "shadcn_designer-*.whl" not in text and "shadcn_designer wheel" not in text
        assert "`shadcn-designer.exe`" in text
        # 发布只挑库 wheel 和 onefile；遗留的 Designer wheel 即使在 dist 里也不能进入说明。
        with tempfile.TemporaryDirectory(prefix="release-assets-") as directory:
            root = Path(directory)
            wheel = root / "dist/pywheel"
            _write(wheel / "shadcn-9.9.9-cp312-cp312-win_amd64.whl", "library")
            _write(wheel / "shadcn_designer-9.9.9-py3-none-any.whl", "internal-only")
            partial, missing = notes._release_artifacts(root, "9.9.9")
            assert [item.path.name for item in partial] == ["shadcn-9.9.9-cp312-cp312-win_amd64.whl"]
            assert missing == ["发布附件不存在：" + str(root / "dist/designer/shadcn-designer.exe")], missing
            _write(root / "dist/designer/shadcn-designer.exe", "onefile")
            selected, errors = notes._release_artifacts(root, "9.9.9")
            assert errors == [] and [item.path.name for item in selected] == ["shadcn-9.9.9-cp312-cp312-win_amd64.whl", "shadcn-designer.exe"], selected

        # 上游新增可绑定类但尚无 Designer 包装：发布库仍可继续，报告必须明确点名未生成。
        _write(headers / "extra.h", "class SHADCN_EXPORT OrphanWidget {};\n")
        _write(classes, "GoodWidget\nExcludedWidget\nOrphanWidget\n")
        orphan = _collect(headers, classes, ["GoodWidget", "ExcludedWidget", "OrphanWidget"], [("GoodWidget", "Shadcn - 测试")], {"ExcludedWidget": "仅供测试的排除原因"})
        assert orphan["errors"] == [], orphan["errors"]
        assert orphan["unclassified"] == ["OrphanWidget"]
        orphan_text = notes.render_markdown(orphan, [], upstream_sha="a" * 40, repo_commit="b" * 40, isolated=False)
        assert "覆盖校验：**通过**" in orphan_text and "新增绑定但尚未登记/制作预览的控件：**1**" in orphan_text
        assert "| `OrphanWidget` | 尚未纳入 Designer 注册目录" in orphan_text

        # 已选入 classes.txt 却不在原生模块中：必须报“已选中却没有绑定”。
        missing = _collect(headers, classes, ["GoodWidget", "ExcludedWidget"], [("GoodWidget", "Shadcn - 测试")], {"ExcludedWidget": "仅供测试的排除原因"})
        assert any("已选中但没有绑定成功" in error and "OrphanWidget" in error for error in missing["errors"]), missing["errors"]
        assert any("OrphanWidget" in name for name, _ in missing["unbound"])
        failed_text = notes.render_markdown(missing, [], upstream_sha="a" * 40, repo_commit="b" * 40, isolated=False)
        assert "覆盖校验：**失败**" in failed_text and "### 覆盖错误" in failed_text and "`OrphanWidget`" in failed_text

        # 即使类都覆盖，版本不一致也阻止发布。
        mismatched = _collect(headers, classes, ["GoodWidget", "ExcludedWidget"], [("GoodWidget", "Shadcn - 测试")], {"ExcludedWidget": "仅供测试的排除原因"}, ("9.9.9", "9.9.8", "9.9.9"))
        assert any("shadcn.__version__=9.9.9" in error for error in mismatched["errors"]), mismatched["errors"]
    print("PASS 覆盖报告：新增未包装类明列且不误拦库；计划遗漏/版本不一致仍阻止发布")


def check_fresh_build_script() -> None:
    script = SCRIPTS.parent / "bindings/pyside6/build.ps1"
    raw = script.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf"), "build.ps1 需保留 UTF-8 BOM，Windows PowerShell 5.1 才能正确解析中文注释后的赋值"
    text = raw.decode("utf-8-sig")
    library = text.index('cmd /c ($libSteps -join " && ")')
    classlist = text.index('& $pyExePath (Join-Path $root "scripts\\gen_pyside_classlist.py")')
    binding = text.index('cmd /c ($bindConfigure -join " && ")')
    assert library < classlist < binding, "auto 类清单必须在 C++ 库安装后、绑定构建前生成"
    assert '$classesFlag = "-DSHADCN_PY_CLASSES_FILE=" + $classesFile' in text
    print("PASS build.ps1 先安装 C++ 库再生成类清单，最后构建绑定；保留 Windows PowerShell BOM")


def main() -> int:
    check_sync()
    check_upstream_plan()
    check_coverage_gate()
    check_fresh_build_script()
    print("SUMMARY 4 / 4 passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
