#!/usr/bin/env python3
"""发布自动化脚本的无网络回归：版本同步、覆盖分类和报告门禁。"""
from __future__ import annotations

import json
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
    local_newer = planner.plan_upstream_update("1.10.0", "1.9.9", pinned, updated, release_exists=False)
    assert (local_newer.mode, local_newer.build) == ("skip-local-newer", False), "本地更高不因缺少 Release 自动发布"
    try:
        planner.plan_upstream_update("1.8.5", "1.8.5", pinned, pinned)
    except ValueError:
        pass
    else:
        raise AssertionError("同版本未核对 Release 不应静默跳过或重建")
    # 同版本已经同步版本但尚未发布：无论子模块是否更新都要补构建。
    missing_same = planner.plan_upstream_update("1.8.5", "1.8.5", pinned, pinned, release_exists=False)
    assert (missing_same.mode, missing_same.build, missing_same.update_version, missing_same.update_submodule) == ("publish-missing-release", True, False, False)
    missing_new_sha = planner.plan_upstream_update("1.8.5", "1.8.5", pinned, updated, release_exists=False)
    assert (missing_new_sha.mode, missing_new_sha.build, missing_new_sha.update_version, missing_new_sha.update_submodule) == ("publish-missing-release", True, False, True)
    # 已有 Release 才沿用“同版本新提交只更新子模块”。
    same = planner.plan_upstream_update("1.8.5", "1.8.5", pinned, updated, release_exists=True)
    assert (same.mode, same.build, same.update_version, same.update_submodule) == ("update-submodule-only", False, False, True), "已有 Release 时同版本上游新提交只更新子模块"
    up_to_date = planner.plan_upstream_update("1.8.5", "1.8.5", pinned, pinned, release_exists=True)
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
        common = ["--current", "1.8.5", "--upstream", "1.8.5", "--pinned-sha", pinned, "--upstream-sha", pinned, "--summary", str(summary), "--github-output", str(output)]
        assert planner.main([*common, "--release-exists", "false"]) == 0
        values = dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines())
        assert values["build"] == "true" and values["update_version"] == "false" and values["update_submodule"] == "false" and values["mode"] == "publish-missing-release", values
        assert "当前版本 GitHub Release | 不存在" in summary.read_text(encoding="utf-8")
        output.unlink()
        summary.unlink()
        assert planner.main([*common[:8], "--summary", str(summary), "--github-output", str(output), "--release-exists", "true"]) == 0
        values = dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines())
        assert values["build"] == "false" and values["update_version"] == "false" and values["update_submodule"] == "false", values
        assert "up-to-date" in summary.read_text(encoding="utf-8")
    print("PASS upstream plan 新版本或同版本缺 Release 才编译；已有 Release 时只跟踪子模块，本地更高或无变化结束")


def check_release_lookup() -> None:
    import io
    import json
    import os
    from unittest.mock import Mock
    from urllib.error import HTTPError, URLError

    import github_release_state as release_state

    url = "https://api.github.com/repos/owner/repo/releases/tags/v1.8.6"
    opener = Mock(return_value=io.BytesIO(json.dumps({"tag_name": "v1.8.6"}).encode()))
    assert release_state.release_exists("owner/repo", "v1.8.6", "test-token", opener=opener, timeout=7) is True
    request = opener.call_args.args[0]
    assert request.full_url == url and request.get_header("Authorization") == "Bearer test-token", request.headers
    assert opener.call_args.kwargs == {"timeout": 7}

    def expect_failure(opener: Mock, message: str) -> None:
        try:
            release_state.release_exists("owner/repo", "v1.8.6", "test-token", opener=opener)
        except release_state.GitHubReleaseError as exc:
            assert message in str(exc), str(exc)
        else:
            raise AssertionError(f"查询异常应报错：{message}")

    assert release_state.release_exists("owner/repo", "v1.8.6", "test-token", opener=Mock(side_effect=HTTPError(url, 404, "Not Found", {}, None))) is False
    expect_failure(Mock(side_effect=HTTPError(url, 403, "Forbidden", {}, None)), "HTTP 403")
    expect_failure(Mock(side_effect=HTTPError(url, 500, "Server Error", {}, None)), "HTTP 500")
    expect_failure(Mock(side_effect=URLError("offline")), "offline")
    expect_failure(Mock(return_value=io.BytesIO(json.dumps({"tag_name": "v0.0.0"}).encode())), "不一致")
    try:
        release_state.release_exists("owner/repo", "v1.8.6", "", opener=Mock())
    except release_state.GitHubReleaseError:
        pass
    else:
        raise AssertionError("缺少 token 应报错")

    with tempfile.TemporaryDirectory(prefix="release-lookup-") as directory:
        output = Path(directory) / "output.txt"
        environment = {"GH_TOKEN": "test-token", "GITHUB_API_URL": "https://api.example.test"}
        with patch.dict(os.environ, environment, clear=False), patch.object(release_state, "release_exists", return_value=False) as lookup:
            assert release_state.main(["--repository", "owner/repo", "--tag", "v1.8.6", "--github-output", str(output)]) == 0
            lookup.assert_called_once_with("owner/repo", "v1.8.6", "test-token", api_url="https://api.example.test")
            assert output.read_text(encoding="utf-8") == "exists=false\n"
        with patch.dict(os.environ, environment, clear=False), patch.object(release_state, "release_exists", side_effect=release_state.GitHubReleaseError("HTTP 500")):
            assert release_state.main(["--repository", "owner/repo", "--tag", "v1.8.6", "--github-output", str(output)]) == 1
            assert output.read_text(encoding="utf-8") == "exists=false\n", "查询失败不能写出缺失或存在的结果"
    print("PASS GitHub Release 查询 404 才视为缺失，权限/服务/网络异常报错且不写 exists")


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
        assert baseline["standalone_bound"] == []
        optional_classes = root / "classes-optional.txt"
        _write(optional_classes, classes.read_text(encoding="utf-8") + "ShadSingleInstance\n")
        optional = _collect(headers, optional_classes, ["GoodWidget", "ExcludedWidget", "ShadSingleInstance"],
                            [("GoodWidget", "Shadcn - 测试")], {"ExcludedWidget": "仅供测试的排除原因"})
        assert optional["errors"] == [], optional["errors"]
        assert optional["standalone_bound"] == ["ShadSingleInstance"]
        assert optional["bound"] == baseline["bound"], "非导出独立类不得混进导出绑定的分母"
        optional_text = notes.render_markdown(optional, [], upstream_sha="a" * 40, repo_commit="b" * 40, isolated=False)
        assert "另显式绑定的非 `SHADCN_EXPORT` 独立类：**1** 个" in optional_text
        assert optional_text.count("`ShadSingleInstance`") >= 1
        missing_optional = _collect(headers, optional_classes, ["GoodWidget", "ExcludedWidget"],
                                    [("GoodWidget", "Shadcn - 测试")], {"ExcludedWidget": "仅供测试的排除原因"})
        assert any("ShadSingleInstance" in error for error in missing_optional["errors"]), "清单选了可选类但二进制没有时必须失败"
        unexpected_optional = _collect(headers, classes, ["GoodWidget", "ExcludedWidget", "ShadSingleInstance"],
                                       [("GoodWidget", "Shadcn - 测试")], {"ExcludedWidget": "仅供测试的排除原因"})
        assert any("ShadSingleInstance" in error for error in unexpected_optional["errors"]), "二进制含可选类但清单未选时必须失败"
        assert "shadcn_designer-*.whl" not in text and "shadcn_designer wheel" not in text
        assert "`shadcn-designer.exe`" in text
        assert "`shadcn-example.exe`" in text
        # 发布只挑库 wheel 和两个 onefile；内部 Designer/示例 wheel 即使在 dist 里也不能进入说明。
        with tempfile.TemporaryDirectory(prefix="release-assets-") as directory:
            root = Path(directory)
            wheel = root / "dist/pywheel"
            _write(wheel / "shadcn-9.9.9-cp312-cp312-win_amd64.whl", "library")
            _write(wheel / "shadcn_designer-9.9.9-py3-none-any.whl", "internal-only")
            _write(wheel / "shadcn_example-9.9.9-py3-none-any.whl", "internal-only")
            partial, missing = notes._release_artifacts(root, "9.9.9")
            assert [item.path.name for item in partial] == ["shadcn-9.9.9-cp312-cp312-win_amd64.whl"]
            assert missing == ["发布附件不存在：" + str(root / "dist/designer/shadcn-designer.exe"),
                               "发布附件不存在：" + str(root / "dist/example/shadcn-example.exe")], missing
            _write(root / "dist/designer/shadcn-designer.exe", "onefile")
            partial, missing = notes._release_artifacts(root, "9.9.9")
            assert [item.path.name for item in partial] == ["shadcn-9.9.9-cp312-cp312-win_amd64.whl", "shadcn-designer.exe"]
            assert missing == ["发布附件不存在：" + str(root / "dist/example/shadcn-example.exe")], missing
            _write(root / "dist/example/shadcn-example.exe", "onefile")
            selected, errors = notes._release_artifacts(root, "9.9.9")
            assert errors == [] and [item.path.name for item in selected] == [
                "shadcn-9.9.9-cp312-cp312-win_amd64.whl", "shadcn-designer.exe", "shadcn-example.exe"], selected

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
    text = raw.decode("utf-8-sig").replace("\r\n", "\n")
    assert "cmd /c ($libSteps" not in text and "cmd /c ($bindConfigure" not in text, "不能用 cmd /c 拼接带引号和 && 的整条命令"
    library = text.index("& $libBatch")
    classlist = text.index('& $pyExePath (Join-Path $root "scripts\\gen_pyside_classlist.py")')
    binding = text.index("& $bindingBatch")
    assert library < classlist < binding, "auto 类清单必须在 C++ 库安装后、绑定构建前生成"
    assert '$classesFlag = "-DSHADCN_PY_CLASSES_FILE=" + $classesFile' in text
    # 单实例只是 optional_bindings.json 的一项数据；构建脚本和 CMake 都只处理列表。
    assert "optional_bindings.json" in text and "ConvertFrom-Json" in text
    assert '"-D" + $optionalModule.cmake_option + "=ON"' in text
    assert "__OPTIONAL_CMAKE_FLAGS__" in text
    assert '"-DSHADCN_PY_OPTIONAL_HEADER_DIRS=__OPTIONAL_HEADER_DIRS__"' in text
    assert '"-DSHADCN_PY_OPTIONAL_LIBRARIES=__OPTIONAL_LIBRARIES__"' in text
    assert text.count("$optionalHeaderDirs") >= 3 and text.count("$optionalLibraries") >= 3
    for hardcoded in ("SHADCN_BUILD_SINGLE_INSTANCE", "ShadSingleInstance", "ShadcnWidgetToolsSingleInstance"):
        assert hardcoded not in text, "build.ps1 不应为单个可选类写死 " + hardcoded
    cmake = (SCRIPTS.parent / "bindings/pyside6/CMakeLists.txt").read_text(encoding="utf-8")
    assert "SHADCN_PY_OPTIONAL_HEADER_DIRS" in cmake and "SHADCN_PY_OPTIONAL_LIBRARIES" in cmake
    assert "SINGLE_INSTANCE" not in cmake and "SingleInstance" not in cmake, "CMake 应按可选绑定列表展开"
    manifest = json.loads((SCRIPTS.parent / "bindings/pyside6/optional_bindings.json").read_text(encoding="utf-8"))
    entry = manifest["modules"][0]
    assert entry["cmake_option"] == "SHADCN_BUILD_SINGLE_INSTANCE"
    assert entry["header_dir"] == "ShadcnWidgetTools/SingleInstance"
    assert entry["library"] == "ShadcnWidgetToolsSingleInstance" and entry["debug_postfix"] == "d"
    assert entry["classes"] == ["ShadSingleInstance"]
    for variable in ("$libBatchText", "$bindingBatchText"):
        template = text.split(variable + " = @'\n", 1)[1].split("\n'@", 1)[0]
        assert 'call "__VCVARS__" >nul' in template and "if errorlevel 1 exit /b %errorlevel%" in template, variable
        assert "-DCMAKE_C_COMPILER=cl.exe" in template and "-DCMAKE_CXX_COMPILER=cl.exe" in template, variable
        assert "cmake --build" in template and template.count("if errorlevel 1 exit /b %errorlevel%") >= 2, variable
        assert "if errorlevel 1 exit /b %errorlevel%" in template.split("cmake --build", 1)[1], variable
    print("PASS build.ps1 在批处理中加载 MSVC 并强制 cl.exe；先安装 C++ 库再生成类清单，最后构建绑定；保留 BOM")


def main() -> int:
    check_sync()
    check_upstream_plan()
    check_release_lookup()
    check_coverage_gate()
    check_fresh_build_script()
    print("SUMMARY 5 / 5 passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
