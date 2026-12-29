#!/usr/bin/env python3
"""暂存最小 Designer 便携运行时，再用 Nuitka onefile 打成单个 Windows exe。"""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "designer-onefile"
RUNTIME = BUILD / "runtime"
DIST = ROOT / "dist" / "designer"
ENTRY = ROOT / "scripts" / "designer_onefile_entry.py"
NUITKA_VERSION = "4.4.4"
PYTHON_VERSION = f"{sys.version_info.major}.{sys.version_info.minor}"

# PySide6 的完整安装有 600 MiB+（WebEngine、QML、翻译等）；Designer 只需要下面
# 的 Widgets 运行时，以及 designer.exe/PySidePlugin 依赖到的 Qt DLL。列表来自 PE
# 导入闭包，包含 Microsoft VC 运行库和 PySide6 加载时需要的插件。
PYSIDE_ROOT_FILES = (
    "designer.exe",
    "QtCore.pyd", "QtGui.pyd", "QtWidgets.pyd", "QtDesigner.pyd",
    # 原生控件绑定的 shiboken 类型表引用了 QtSvg（图标/附件等控件会用到）。
    "QtSvg.pyd",
    "pyside6.abi3.dll",
    "Qt6Core.dll", "Qt6Gui.dll", "Qt6Widgets.dll",
    "Qt6Designer.dll", "Qt6DesignerComponents.dll",
    "Qt6Network.dll", "Qt6OpenGL.dll", "Qt6OpenGLWidgets.dll",
    "Qt6PrintSupport.dll", "Qt6Svg.dll", "Qt6Xml.dll",
    "concrt140.dll", "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll",
    "msvcp140_codecvt_ids.dll", "vcamp140.dll", "vccorlib140.dll",
    "vcomp140.dll", "vcruntime140.dll", "vcruntime140_1.dll",
)
QT_PLUGIN_FILES = (
    "plugins/platforms/qwindows.dll",
    "plugins/styles/qmodernwindowsstyle.dll",
    "plugins/designer/PySidePlugin.dll",
    "plugins/iconengines/qsvgicon.dll",
    "plugins/imageformats/qgif.dll",
    "plugins/imageformats/qicns.dll",
    "plugins/imageformats/qico.dll",
    "plugins/imageformats/qjpeg.dll",
    "plugins/imageformats/qsvg.dll",
    "plugins/imageformats/qtga.dll",
    "plugins/imageformats/qtiff.dll",
    "plugins/imageformats/qwbmp.dll",
    "plugins/imageformats/qwebp.dll",
)
STDLIB_IGNORE = {
    "__pycache__", "site-packages", "test", "idlelib", "tkinter", "turtledemo",
    "ensurepip", "venv", "pydoc_data", "lib2to3",
}


def _project_version() -> str:
    with (ROOT / "pyproject.toml").open("rb") as stream:
        return tomllib.load(stream)["project"]["version"]


def _copy_file(source: Path, destination: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def _stage_python(runtime: Path) -> None:
    base = Path(sys.base_prefix).resolve()
    target = runtime / "python"
    for name in ("python.exe", "pythonw.exe", f"python{PYTHON_VERSION.replace('.', '')}.dll",
                 "python3.dll", "vcruntime140.dll", "vcruntime140_1.dll", "LICENSE.txt"):
        _copy_file(base / name, target / name)
    shutil.copytree(base / "DLLs", target / "DLLs",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    def ignore_stdlib(directory: str, names: list[str]) -> set[str]:
        ignored = {name for name in names if name in STDLIB_IGNORE or name.endswith(".pyc")}
        return ignored
    shutil.copytree(base / "Lib", target / "Lib", ignore=ignore_stdlib)


def _stage_site(runtime: Path, site_packages: Path) -> None:
    pyside = site_packages / "PySide6"
    pyside_destination = runtime / "site" / "PySide6"
    for name in PYSIDE_ROOT_FILES:
        _copy_file(pyside / name, pyside_destination / name)
    for source in pyside.glob("*.py"):
        _copy_file(source, pyside_destination / source.name)
    for name in QT_PLUGIN_FILES:
        _copy_file(pyside / name, pyside_destination / name)

    support_packages = [p for p in site_packages.iterdir()
                        if p.is_dir() and (p / "Shiboken.pyd").is_file()]
    if len(support_packages) != 1:
        raise RuntimeError(f"无法定位 shiboken 支持包：{support_packages!r}")
    shiboken = support_packages[0]
    for source in shiboken.iterdir():
        if source.is_file() and source.suffix.lower() in {".py", ".pyd", ".dll"}:
            _copy_file(source, runtime / "site" / shiboken.name / source.name)

    version = _project_version()
    wheels = sorted((ROOT / "dist" / "pywheel").glob(f"shadcn-{version}-*.whl"))
    if not wheels:
        raise RuntimeError("没有现成的 shadcn 原生绑定 wheel；先运行 uv build --package shadcn --wheel --out-dir dist/pywheel")
    with zipfile.ZipFile(wheels[-1]) as archive:
        for info in archive.infolist():
            if info.is_dir() or not info.filename.startswith("shadcn/"):
                continue
            relative = Path(*info.filename.split("/"))
            destination = runtime / "site" / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(archive.read(info))
        native = runtime / "site" / "shadcn" / "_native"
        expected = {"ShadcnWidgetTools.pyd", "ShadcnWidgetTools.dll", "_shadcn_callbacks.pyd"}
        missing = sorted(name for name in expected if not (native / name).is_file())
        if missing:
            raise RuntimeError(f"shadcn wheel 缺少原生文件：{missing!r}")

    source = ROOT / "designer" / "shadcn_designer"
    for path in source.rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        relative = path.relative_to(source)
        _copy_file(path, runtime / "site" / "shadcn_designer" / relative)


def _verify_staged_runtime(runtime: Path) -> None:
    """先用便携解释器导入绑定，避免漏掉 shiboken 间接引用的 Qt 模块。"""
    env = {
        key: value for key, value in os.environ.items()
        if not key.upper().startswith("PYTHON") and key not in {
            "VIRTUAL_ENV", "CONDA_PREFIX", "PYSIDE6_DEPLOYMENT", "PYSIDE_DESIGNER_PLUGINS",
            "SHADCN_BINDING_DIR", "SHADCN_INSTALL_DIR", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH",
        }
    }
    env["PYTHONHOME"] = str(runtime / "python")
    env["PYTHONPATH"] = str(runtime / "site")
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    probe = (
        "from shadcn_designer.registry import WIDGET_SPECS; "
        "assert len(WIDGET_SPECS) == 116; "
        "print(f'便携运行时探针通过：{len(WIDGET_SPECS)} 个控件')"
    )
    completed = subprocess.run([str(runtime / "python" / "python.exe"), "-c", probe],
                               env=env, cwd=runtime)
    if completed.returncode != 0:
        raise RuntimeError("便携运行时无法导入 Designer 注册表；检查 Qt 绑定/原生 DLL 是否齐全")


def stage_runtime() -> Path:
    if sys.platform != "win32":
        raise RuntimeError("该 onefile 构建脚本只支持 Windows x64 + CPython 3.12")
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError(f"需要 CPython 3.12，当前为 {sys.version}")
    spec = importlib.util.find_spec("PySide6")
    if spec is None or spec.origin is None:
        raise RuntimeError("当前构建环境没有 PySide6")
    site_packages = Path(spec.origin).resolve().parent.parent
    if RUNTIME.exists():
        shutil.rmtree(RUNTIME)
    RUNTIME.mkdir(parents=True)
    _stage_python(RUNTIME)
    _stage_site(RUNTIME, site_packages)
    _verify_staged_runtime(RUNTIME)
    files = [p for p in RUNTIME.rglob("*") if p.is_file()]
    print(f"Staged portable runtime: {len(files)} files, {sum(p.stat().st_size for p in files) / 1048576:.1f} MiB", flush=True)
    return RUNTIME


def build(runtime: Path) -> Path:
    DIST.mkdir(parents=True, exist_ok=True)
    output = DIST / "shadcn-designer.exe"
    command = [
        sys.executable, "-m", "nuitka", "--onefile",
        "--assume-yes-for-downloads", "--remove-output",
        "--windows-console-mode=disable",
        f"--windows-icon-from-exe={runtime / 'site' / 'PySide6' / 'designer.exe'}",
        # include-data-dir 会排除 DLL/PYD；Nuitka 的 raw 目录会保留整个便携运行时。
        f"--include-raw-dir={runtime}=runtime",
        f"--output-dir={DIST}", "--output-filename=shadcn-designer.exe",
        str(ENTRY),
    ]
    print("Running Nuitka " + NUITKA_VERSION + " ...", flush=True)
    completed = subprocess.run(command, cwd=ROOT)
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)
    if not output.is_file():
        raise RuntimeError(f"Nuitka 未生成预期的产物：{output}")
    print(f"Built {output} ({output.stat().st_size} bytes)", flush=True)
    return output


def main() -> int:
    runtime = stage_runtime()
    build(runtime)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
