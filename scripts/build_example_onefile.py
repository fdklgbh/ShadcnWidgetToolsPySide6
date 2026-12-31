#!/usr/bin/env python3
"""暂存最小示例便携运行时，再用 Nuitka onefile 打成单个 Windows exe。

前置：dist/pywheel 中应有同版本的 shadcn 库 wheel，以及
`uv build --package shadcn-example --wheel --out-dir dist/pywheel` 产生的示例 wheel。
后者和 Designer wheel 一样只作内部输入，不是公开发布附件。
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

from example_onefile_entry import SELF_CHECK_PROBE, _portable_environment

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "example-onefile"
RUNTIME = BUILD / "runtime"
DIST = ROOT / "dist" / "example"
ENTRY = ROOT / "scripts" / "example_onefile_entry.py"
NUITKA_VERSION = "4.4.4"
PYTHON_VERSION = f"{sys.version_info.major}.{sys.version_info.minor}"

# 示例只导入 QtCore/Gui/Widgets/Network；其余是绑定与 Widgets 运行时的传递依赖。
# 不从完整的 600 MiB+ PySide6 安装复制 WebEngine/QML 等无关模块。
PYSIDE_ROOT_FILES = (
    "QtCore.pyd", "QtGui.pyd", "QtWidgets.pyd", "QtNetwork.pyd", "QtSvg.pyd",
    "QtOpenGL.pyd", "QtOpenGLWidgets.pyd", "QtPrintSupport.pyd", "QtXml.pyd",
    "pyside6.abi3.dll",
    "Qt6Core.dll", "Qt6Gui.dll", "Qt6Widgets.dll", "Qt6Network.dll",
    "Qt6Svg.dll", "Qt6OpenGL.dll", "Qt6OpenGLWidgets.dll",
    "Qt6PrintSupport.dll", "Qt6Xml.dll",
    "concrt140.dll", "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll",
    "msvcp140_codecvt_ids.dll", "vcamp140.dll", "vccorlib140.dll",
    "vcomp140.dll", "vcruntime140.dll", "vcruntime140_1.dll",
)
QT_PLUGIN_FILES = (
    "plugins/platforms/qwindows.dll",
    "plugins/platforms/qoffscreen.dll",  # 仅随包离线自检；正常窗口仍使用 qwindows
    "plugins/styles/qmodernwindowsstyle.dll",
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
    # Windows 上的 Qt Network：HTTPS（AI 助手）经 Schannel，不依赖外部 OpenSSL。
    "plugins/tls/qschannelbackend.dll",
    "plugins/networkinformation/qnetworklistmanager.dll",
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
    shutil.copytree(base / "Lib", target / "Lib",
                    ignore=lambda _dir, names: {n for n in names if n in STDLIB_IGNORE or n.endswith(".pyc")})


def _extract_wheel(wheel: Path, prefix: str, destination: Path) -> list[str]:
    names: list[str] = []
    with zipfile.ZipFile(wheel) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f"wheel 校验失败：{wheel.name}: {bad}")
        for info in archive.infolist():
            if info.is_dir() or not info.filename.startswith(prefix):
                continue
            relative = Path(*info.filename.split("/"))
            if relative.is_absolute() or ".." in relative.parts:
                raise RuntimeError(f"wheel 含非法路径：{info.filename!r}")
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(info))
            names.append(info.filename)
    return names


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
    _extract_wheel(wheels[-1], "shadcn/", runtime / "site")
    native = runtime / "site" / "shadcn" / "_native"
    expected = {"ShadcnWidgetTools.pyd", "ShadcnWidgetTools.dll", "_shadcn_callbacks.pyd"}
    missing = sorted(name for name in expected if not (native / name).is_file())
    if missing:
        raise RuntimeError(f"shadcn wheel 缺少原生文件：{missing!r}")

    example_wheel = ROOT / "dist" / "pywheel" / f"shadcn_example-{version}-py3-none-any.whl"
    if not example_wheel.is_file():
        raise RuntimeError("没有现成的示例 wheel；先运行 uv build --package shadcn-example --wheel --out-dir dist/pywheel")
    names = _extract_wheel(example_wheel, "example/", runtime / "site")
    if not any(name.startswith("example/data/translations.json.gz") for name in names):
        raise RuntimeError("示例 wheel 缺少 i18n 词表数据")


def _verify_staged_runtime(runtime: Path) -> None:
    env = _portable_environment(runtime)
    env["QT_QPA_PLATFORM"] = "offscreen"
    completed = subprocess.run([str(runtime / "python" / "python.exe"), "-c", SELF_CHECK_PROBE],
                               env=env, cwd=runtime, capture_output=True, timeout=120)
    stdout = completed.stdout.decode("utf-8", errors="replace")
    stderr = completed.stderr.decode("utf-8", errors="replace")
    if completed.returncode != 0 or "EXAMPLE_SELF_CHECK_OK pages=109 brand=ShadcnWidgetTools" not in stdout:
        print(stdout, end="")
        print(stderr, end="", file=sys.stderr)
        raise RuntimeError("便携运行时无法构建全部 109 页或品牌校验失败；检查 Qt 绑定/原生 DLL/插件是否齐全")
    print(stdout.strip(), flush=True)


def stage_runtime() -> Path:
    if sys.platform != "win32" or sys.version_info[:2] != (3, 12):
        raise RuntimeError("该 onefile 构建脚本只支持 Windows x64 + CPython 3.12")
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
    print(f"Staged example runtime: {len(files)} files, {sum(p.stat().st_size for p in files) / 1048576:.1f} MiB", flush=True)
    return RUNTIME


def build(runtime: Path) -> Path:
    DIST.mkdir(parents=True, exist_ok=True)
    output = DIST / "shadcn-example.exe"
    command = [
        sys.executable, "-m", "nuitka", "--onefile",
        "--assume-yes-for-downloads", "--remove-output",
        "--windows-console-mode=disable",
        # include-data-dir 会排除 DLL/PYD；Nuitka 的 raw 目录会保留整个便携运行时。
        f"--include-raw-dir={runtime}=runtime",
        f"--output-dir={DIST}", "--output-filename=shadcn-example.exe",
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
