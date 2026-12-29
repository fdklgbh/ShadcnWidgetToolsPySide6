"""验证 shadcn 库、example 示例和 shadcn-designer 插件是三个独立发行包。

在仓库根目录运行（只需标准库；wheel 测试会读取本机已有原生产物）：
    .venv/Scripts/python.exe scripts/check_package_split.py

检查库源码树、已安装元数据、wheel 清单和 sdist 清单：shadcn 发行包只含
可复用库及原生绑定；example 是独立工作区包 shadcn-example，自带 example
控制台入口和纯 Python 构建后端；designer 是可选工作区包 shadcn-designer，
自带 shadcn-designer 入口，wheel 的模块顶层必须是 shadcn_designer/，不含
示例、页面数据或原生绑定，且 RECORD 的哈希和大小必须一致。
"""
from __future__ import annotations

import ast
import base64
import hashlib
import importlib.util
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from importlib.metadata import distribution
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import build_backend as backend

LIBRARY_MODULES = {"__init__.py", "bootstrap.py", "callbacks.py", "flow_layout.py", "navigation.py"}
SAMPLE_ONLY = ("pages", "data", "app.py", "shell.py", "i18n.py", "__main__.py")
DESIGNER_SOURCES = frozenset({
    "shadcn_designer/__init__.py", "shadcn_designer/__main__.py", "shadcn_designer/launcher.py",
    "shadcn_designer/registry.py", "shadcn_designer/wrappers.py",
    "shadcn_designer/plugins/register_shadcn_widgets.py",
})
RESULTS: list[str] = []


def check_tree():
    library = ROOT / "src" / "shadcn"
    actual = {p.relative_to(library).as_posix() for p in library.rglob("*.py") if "__pycache__" not in p.parts}
    assert actual == LIBRARY_MODULES, (sorted(actual), sorted(LIBRARY_MODULES))
    for name in SAMPLE_ONLY:
        assert not (library / name).exists(), f"示例路径混入库: {name}"
    for path in library.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                roots = [(node.module or "").split(".")[0]]
            else:
                continue
            assert "example" not in roots, f"库模块 {path.name} 导入了示例: {roots}"
    for rel in ("__init__.py", "pages/registry.py", "pages/ai_chat_page.py", "pages/settings_dialog.py"):
        assert (ROOT / "example" / rel).is_file(), f"缺少独立示例文件: example/{rel}"
    for rel in ("pyproject.toml", "build_backend.py"):
        assert (ROOT / "example" / rel).is_file(), f"缺少独立工作区示例文件: example/{rel}"
    actual_designer = {p.relative_to(ROOT / "designer").as_posix() for p in (ROOT / "designer").rglob("*.py") if "__pycache__" not in p.parts}
    assert actual_designer == DESIGNER_SOURCES | {"build_backend.py"}, (sorted(actual_designer), sorted(DESIGNER_SOURCES))
    for rel in ("pyproject.toml", "build_backend.py"):
        assert (ROOT / "designer" / rel).is_file(), f"缺少独立 Designer 工作区文件: designer/{rel}"
    RESULTS.append("PASS library tree has 5 modules; example/ and designer/ are separate workspace sources")


def check_installed_metadata():
    dist = distribution("shadcn")
    console = [ep.name for ep in dist.entry_points if ep.group == "console_scripts"]
    assert console == [], f"shadcn 安装元数据仍有控制台入口: {console}"
    assert not any(req.lower().startswith(("shadcn-example", "shadcn-designer")) for req in dist.requires or []), dist.requires
    assert dist.version == backend._version()
    RESULTS.append("PASS installed shadcn metadata has no console entry point")


def _verify_record(zf: zipfile.ZipFile, record_name: str) -> None:
    rows = zf.read(record_name).decode("utf-8").splitlines()
    seen = set()
    for row in rows:
        arcname, digest, size = row.rsplit(",", 2)
        seen.add(arcname)
        if not digest:
            continue
        data = zf.read(arcname)
        actual = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
        assert digest == f"sha256={actual}", f"RECORD hash mismatch: {arcname}"
        assert int(size) == len(data), f"RECORD size mismatch: {arcname}"
    assert seen == set(zf.namelist()), "RECORD 与 wheel 清单不一致"


def check_wheel():
    with tempfile.TemporaryDirectory(prefix="shadcn-split-wheel-") as temp:
        filename = backend.build_wheel(temp)
        with zipfile.ZipFile(Path(temp) / filename) as zf:
            names = set(zf.namelist())
            pyfiles = {n.removeprefix("shadcn/") for n in names if n.startswith("shadcn/") and n.endswith(".py")}
            assert pyfiles == LIBRARY_MODULES, sorted(pyfiles)
            for name in backend.NATIVE_FILES:
                assert f"shadcn/_native/{name}" in names, name
            forbidden = [n for n in names if "example" in n.lower() or "designer" in n.lower() or "translations" in n or n.endswith("entry_points.txt") or n.startswith("shadcn/pages/") or n.startswith("shadcn/data/")]
            assert forbidden == [], forbidden
            info = next(n.split("/")[0] for n in names if n.endswith(".dist-info/METADATA"))
            assert _mem_name(zf, f"{info}/entry_points.txt") is None
            assert "Name: shadcn" in zf.read(f"{info}/METADATA").decode("utf-8")
            _verify_record(zf, f"{info}/RECORD")
    RESULTS.append("PASS shadcn wheel has only 5 library modules + 3 native files; no example/designer/translations/entry point; RECORD verified")


def _mem_name(zf: zipfile.ZipFile, name: str):
    try:
        return zf.read(name)
    except KeyError:
        return None


def check_sdist():
    with tempfile.TemporaryDirectory(prefix="shadcn-split-sdist-") as temp:
        filename = backend.build_sdist(temp)
        with tarfile.open(Path(temp) / filename) as tf:
            names = set(tf.getnames())
    prefix = f"shadcn-{backend._version()}/"
    assert all(n.startswith(prefix) for n in names)
    assert {n.removeprefix(prefix + "src/shadcn/") for n in names if n.startswith(prefix + "src/shadcn/") and n.endswith(".py")} == LIBRARY_MODULES
    forbidden = [n for n in names if "example" in n or "designer" in n or "translations" in n or "shadcn/pages" in n]
    assert forbidden == [], forbidden
    RESULTS.append("PASS shadcn sdist contains library sources only; no example/designer/pages/translations")


def check_example_workspace():
    dist = distribution("shadcn-example")
    points = [(ep.name, ep.value) for ep in dist.entry_points if ep.group == "console_scripts"]
    assert points == [("example", "example:main")], f"example 安装元数据入口不对: {points}"
    assert dist.version == backend._version()
    spec = importlib.util.spec_from_file_location("shadcn_example_backend", ROOT / "example" / "build_backend.py")
    assert spec is not None and spec.loader is not None
    sample_backend = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sample_backend)
    with tempfile.TemporaryDirectory(prefix="shadcn-example-wheel-") as temp:
        filename = sample_backend.build_wheel(temp)
        with zipfile.ZipFile(Path(temp) / filename) as zf:
            names = set(zf.namelist())
            info = next(n.split("/")[0] for n in names if n.endswith(".dist-info/METADATA"))
            payload = {n for n in names if not n.startswith(info + "/")}
            assert {"example/__init__.py", "example/app.py", "example/pages/ai_chat_page.py", "example/data/translations.json.gz"} <= payload
            assert all(n.startswith("example/") for n in payload), sorted(payload)
            assert not any(n.endswith((".pyd", ".dll")) for n in payload), "example wheel 不应带原生绑定"
            assert zf.read(f"{info}/entry_points.txt").decode("utf-8") == "[console_scripts]\nexample = example:main\n"
            _verify_record(zf, f"{info}/RECORD")
    with tempfile.TemporaryDirectory(prefix="shadcn-example-editable-") as temp:
        filename = sample_backend.build_editable(temp)
        with zipfile.ZipFile(Path(temp) / filename) as zf:
            names = set(zf.namelist())
            info = next(n.split("/")[0] for n in names if n.endswith(".dist-info/METADATA"))
            assert zf.read("shadcn_example_editable.pth").decode("utf-8").strip() == ROOT.as_posix()
            assert zf.read(f"{info}/entry_points.txt").decode("utf-8") == "[console_scripts]\nexample = example:main\n"
            _verify_record(zf, f"{info}/RECORD")
    RESULTS.append("PASS example is separate shadcn-example distribution with own example entry and pure-Python wheel")


def check_designer_workspace():
    dist = distribution("shadcn-designer")
    points = [(ep.name, ep.value) for ep in dist.entry_points if ep.group == "console_scripts"]
    assert points == [("shadcn-designer", "shadcn_designer:main")], f"designer 安装元数据入口不对: {points}"
    assert dist.version == backend._version()
    requires = {req.split(" ")[0].split(";")[0].lower().split("==")[0] for req in dist.requires or []}
    assert requires == {"shadcn", "pyside6"}, dist.requires
    spec = importlib.util.spec_from_file_location("shadcn_designer_backend", ROOT / "designer" / "build_backend.py")
    assert spec is not None and spec.loader is not None
    plugin_backend = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plugin_backend)
    with tempfile.TemporaryDirectory(prefix="shadcn-designer-wheel-") as temp:
        filename = plugin_backend.build_wheel(temp)
        assert filename == f"shadcn_designer-{backend._version()}-py3-none-any.whl", filename
        wheel_path = Path(temp) / filename
        with zipfile.ZipFile(wheel_path) as zf:
            names = set(zf.namelist())
            info = next(n.split("/")[0] for n in names if n.endswith(".dist-info/METADATA"))
            payload = {n for n in names if not n.startswith(info + "/")}
            assert payload == DESIGNER_SOURCES, (sorted(payload), sorted(DESIGNER_SOURCES))
            assert not any(n.endswith((".so", ".pyd", ".dll")) for n in payload), "designer wheel 应为纯 Python"
            assert zf.read(f"{info}/entry_points.txt").decode("utf-8") == "[console_scripts]\nshadcn-designer = shadcn_designer:main\n"
            metadata = zf.read(f"{info}/METADATA").decode("utf-8")
            assert "Name: shadcn-designer\n" in metadata and f"Version: {backend._version()}\n" in metadata
            assert "Requires-Dist: shadcn\n" in metadata and "Requires-Dist: pyside6==6.10.1\n" in metadata, metadata
            assert "Root-Is-Purelib: true\n" in zf.read(f"{info}/WHEEL").decode("utf-8")
            _verify_record(zf, f"{info}/RECORD")
        # Import from the wheel itself, not the editable checkout. This catches a
        # duplicated shadcn_designer/shadcn_designer package prefix that still
        # passes a filename-only check.
        probe = (
            "import sys; sys.path.insert(0, r'" + str(wheel_path) + "'); "
            "import shadcn_designer; from shadcn_designer import registry, wrappers; "
            "assert 'shadcn_designer/__init__.py' in shadcn_designer.__file__.replace(chr(92), '/'); "
            "assert len(registry.WIDGET_SPECS) == 116; "
            "assert str(wrappers.__file__).replace(chr(92), '/').endswith('shadcn_designer/wrappers.py'); "
            "print('DESIGNER_WHEEL_IMPORT_OK')"
        )
        result = subprocess.run([sys.executable, "-c", probe], cwd=temp, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        assert result.returncode == 0 and "DESIGNER_WHEEL_IMPORT_OK" in result.stdout, (result.returncode, result.stdout, result.stderr)
    with tempfile.TemporaryDirectory(prefix="shadcn-designer-editable-") as temp:
        filename = plugin_backend.build_editable(temp)
        with zipfile.ZipFile(Path(temp) / filename) as zf:
            names = set(zf.namelist())
            info = next(n.split("/")[0] for n in names if n.endswith(".dist-info/METADATA"))
            assert zf.read("shadcn_designer_editable.pth").decode("utf-8").strip() == (ROOT / "designer").as_posix()
            assert zf.read(f"{info}/entry_points.txt").decode("utf-8") == "[console_scripts]\nshadcn-designer = shadcn_designer:main\n"
            _verify_record(zf, f"{info}/RECORD")
    with tempfile.TemporaryDirectory(prefix="shadcn-designer-sdist-") as temp:
        filename = plugin_backend.build_sdist(temp)
        with tarfile.open(Path(temp) / filename) as tf:
            names = set(tf.getnames())
        prefix = f"shadcn_designer-{backend._version()}/"
        assert names == {prefix + rel for rel in ({"pyproject.toml", "build_backend.py"} | DESIGNER_SOURCES)}, sorted(names)
    RESULTS.append("PASS designer is separate shadcn-designer distribution; wheel imports as shadcn_designer from zip, purelib RECORD/entry/deps verified; editable and sdist layouts verified")


def main() -> int:
    failures = []
    for name, fn in (("library tree", check_tree), ("installed metadata", check_installed_metadata), ("wheel", check_wheel), ("sdist", check_sdist), ("example workspace", check_example_workspace), ("designer workspace", check_designer_workspace)):
        try:
            fn()
        except Exception as exc:
            import traceback
            traceback.print_exc()
            failures.append(f"{name}: {type(exc).__name__}: {exc}")
    for line in RESULTS:
        print(line)
    print(f"SUMMARY {len(RESULTS)} / {len(RESULTS) + len(failures)} passed; failures: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
