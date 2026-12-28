"""PEP 517 构建后端：打「带原生二进制」的平台专属 wheel。

只用标准库（zipfile / tarfile / tomllib），没有第三方构建依赖，
所以 uv build / pip wheel 在离线环境也能出包。

ShadcnWidgetTools 的 PySide6 可复用库 shadcn 与参考示例 example/ 分开：
发行包只收集 src/shadcn 下的库模块，不包含 example/ 的窗口、页面与译文表。
打出来的 wheel 把 shiboken 绑定模块 ShadcnWidgetTools.pyd、
ShadcnWidgetTools.dll 与 std::function 适配扩展 _shadcn_callbacks.pyd 放进
shadcn/_native/，装完即可导入库：
不再需要 SHADCN_BINDING_DIR / SHADCN_INSTALL_DIR 环境变量，也不依赖仓库目录。

原生文件来源（按顺序）：
  1. 环境变量 SHADCN_NATIVE_DIR 指向的目录（必须同时含三个原生文件）
  2. src/shadcn/_native/
  3. 仓库 build/pyside-binding-*/ShadcnWidgetTools.pyd + install/pyside610/bin/ShadcnWidgetTools.dll
缺文件时若设了 SHADCN_AUTO_BUILD=1 且给了 SHADCN_QT_DIR，会先调 bindings/pyside6/build.ps1 现场编译。
"""
from __future__ import annotations

import base64
import hashlib
import os
import re
import subprocess
import sys
import sysconfig
import tarfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
PKG = SRC / "shadcn"
REPO = ROOT
DIST_NAME = "shadcn"
NATIVE_DIRNAME = "_native"
NATIVE_FILES = ("ShadcnWidgetTools.pyd", "ShadcnWidgetTools.dll", "_shadcn_callbacks.pyd")
GENERATOR = "shadcn-build-backend 1.0"
PYD_SEARCH = (
    REPO / "build" / "pyside-binding-auto",
    REPO / "build" / "pyside-binding-all",
    REPO / "build" / "pyside-binding",
)
DLL_SEARCH = (
    REPO / "install" / "pyside610" / "bin",
    REPO / "install" / "msvc-release" / "bin",
)


def _project() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]


def _version() -> str:
    version = _project()["version"]
    cpp_version = _cpp_version()
    if cpp_version is not None and cpp_version != version:
        raise RuntimeError(
            f"Python 包版本 {version} 必须与 C++ 子模块的 project VERSION {cpp_version} 一致；"
            "请同步修改 pyproject.toml 的 project.version。"
        )
    return version


def _cpp_version() -> str | None:
    """读取仓库内 C++ 子模块的 CMake project 版本；从 sdist 构建时子模块不存在。"""
    path = ROOT / "shadcnwidgettools" / "CMakeLists.txt"
    if not path.is_file():
        return None
    match = re.search(
        r"^\s*project\s*\(\s*ShadcnFramework\s+VERSION\s+([0-9]+(?:\.[0-9]+)+)\b",
        path.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    if not match:
        raise RuntimeError(f"无法从 {path} 解析 C++ 项目版本")
    return match.group(1)


def _dist_info() -> str:
    return f"{DIST_NAME}-{_version()}.dist-info"


def _binary_tag() -> str:
    impl = f"cp{sys.version_info[0]}{sys.version_info[1]}"
    if sys.platform == "win32":
        plat = "win_amd64" if sys.maxsize > 2 ** 32 else "win32"
    elif sys.platform == "darwin":
        plat = f"macosx_11_0_{os.uname().machine}"
    else:
        plat = sysconfig.get_platform().replace("-", "_").replace(".", "_")
    return f"{impl}-{impl}-{plat}"


def _native_ok(path: Path) -> bool:
    return all((path / name).is_file() for name in NATIVE_FILES)


def _auto_build() -> None:
    if os.environ.get("SHADCN_AUTO_BUILD") != "1":
        return
    qt_dir = os.environ.get("SHADCN_QT_DIR")
    if not qt_dir:
        raise RuntimeError(
            "SHADCN_AUTO_BUILD=1 需要同时设置 SHADCN_QT_DIR（例如 D:/Qt/6.10.1/msvc2022_64）"
        )
    script = REPO / "bindings" / "pyside6" / "build.ps1"
    if not script.is_file():
        raise RuntimeError(f"找不到编译脚本 {script}")
    cmd = [
        "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
        "-QtDir", qt_dir, "-PythonExe", sys.executable,
    ]
    print("SHADCN_AUTO_BUILD=1：先编译原生库与绑定…", file=sys.stderr)
    subprocess.run(cmd, check=True, cwd=str(REPO))


def _first_file(dirs, name: str):
    return next((d / name for d in dirs if (d / name).is_file()), None)


def _native_sources() -> dict:
    """返回 {文件名: 路径}；找不到就抛 RuntimeError。"""
    explicit = os.environ.get("SHADCN_NATIVE_DIR")
    if explicit:
        path = Path(explicit)
        if not _native_ok(path):
            raise RuntimeError(f"SHADCN_NATIVE_DIR={path} 里缺少 {NATIVE_FILES}")
        return {name: path / name for name in NATIVE_FILES}
    for path in (PKG / NATIVE_DIRNAME, REPO / "dist" / "native"):
        if _native_ok(path):
            return {name: path / name for name in NATIVE_FILES}
    _auto_build()
    binding_dir = next(
        (d for d in PYD_SEARCH if (d / NATIVE_FILES[0]).is_file() and (d / NATIVE_FILES[2]).is_file()),
        None,
    )
    dll = _first_file(DLL_SEARCH, NATIVE_FILES[1])
    if binding_dir is None or dll is None:
        pyd_dirs = ", ".join(str(d) for d in PYD_SEARCH)
        dll_dirs = ", ".join(str(d) for d in DLL_SEARCH)
        raise RuntimeError(
            "找不到原生二进制，无法打平台 wheel：\n"
            f"  绑定模块（两者须在同一目录）: {pyd_dirs}\n"
            f"  库 DLL  : {dll_dirs}\n"
            "先运行 bindings/pyside6/build.ps1 编译，或用 SHADCN_NATIVE_DIR 指定目录，"
            "或设 SHADCN_AUTO_BUILD=1 + SHADCN_QT_DIR 让构建期自动编译。"
        )
    return {NATIVE_FILES[0]: binding_dir / NATIVE_FILES[0],
            NATIVE_FILES[1]: dll,
            NATIVE_FILES[2]: binding_dir / NATIVE_FILES[2]}


def _package_entries() -> list:
    entries = []
    native_prefix = f"shadcn/{NATIVE_DIRNAME}/"
    for path in sorted(PKG.rglob("*")):
        if path.is_dir() or "__pycache__" in path.parts:
            continue
        rel = path.relative_to(SRC).as_posix()
        if rel.startswith(native_prefix):
            continue  # 统一由 _native_sources() 放置
        entries.append((rel, path))
    return entries


def _metadata_text() -> str:
    proj = _project()
    name = proj["name"]
    version = proj["version"]
    lines = ["Metadata-Version: 2.3", f"Name: {name}", f"Version: {version}"]
    summary = proj.get("description")
    if summary:
        lines.append(f"Summary: {summary}")
    for author in proj.get("authors") or []:
        author_name = author.get("name")
        mail = author.get("email")
        if author_name:
            lines.append(f"Author: {author_name}")
        if mail:
            lines.append(f"Author-email: {author_name} <{mail}>" if author_name else f"Author-email: {mail}")
    requires_python = proj.get("requires-python")
    if requires_python:
        lines.append(f"Requires-Python: {requires_python}")
    for dep in proj.get("dependencies") or []:
        lines.append(f"Requires-Dist: {dep}")
    readme = proj.get("readme")
    body = ""
    if readme:
        lines.append("Description-Content-Type: text/markdown")
        body = "\n" + (ROOT / readme).read_text(encoding="utf-8")
    return "\n".join(lines) + "\n" + body


def _wheel_text(tag: str, pure: bool) -> str:
    pure_text = "true" if pure else "false"
    return (
        "Wheel-Version: 1.0\n"
        f"Generator: {GENERATOR}\n"
        f"Root-Is-Purelib: {pure_text}\n"
        f"Tag: {tag}\n"
    )


def _entry_points_text() -> str:
    scripts = _project().get("scripts") or {}
    if not scripts:
        return ""
    rows = "".join(f"{key} = {value}\n" for key, value in scripts.items())
    return "[console_scripts]\n" + rows


def _record(entries) -> str:
    rows = []
    for arcname, data in entries:
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
        rows.append(f"{arcname},sha256={digest},{len(data)}")
    rows.append(f"{_dist_info()}/RECORD,,")
    return "\n".join(rows) + "\n"


def _write_wheel(wheel_directory, filename: str, entries) -> str:
    out_dir = Path(wheel_directory)
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_dir / filename, "w", zipfile.ZIP_DEFLATED) as zf:
        for arcname, data in entries:
            zf.writestr(arcname, data)
        zf.writestr(f"{_dist_info()}/RECORD", _record(entries))
    return filename


def _metadata_entries(tag: str, pure: bool) -> list:
    entries = [
        (f"{_dist_info()}/METADATA", _metadata_text().encode("utf-8")),
        (f"{_dist_info()}/WHEEL", _wheel_text(tag, pure).encode("utf-8")),
    ]
    eps = _entry_points_text()
    if eps:
        entries.append((f"{_dist_info()}/entry_points.txt", eps.encode("utf-8")))
    return entries


def get_requires_for_build_wheel(config_settings=None):
    return []


def get_requires_for_build_editable(config_settings=None):
    return []


def get_requires_for_build_sdist(config_settings=None):
    return []


def prepare_metadata_for_build_wheel(metadata_directory, config_settings=None):
    info = _dist_info()
    target = Path(metadata_directory) / info
    target.mkdir(parents=True, exist_ok=True)
    for arcname, data in _metadata_entries(_binary_tag(), pure=False):
        (target / arcname.split("/")[-1]).write_bytes(data)
    return info


def prepare_metadata_for_build_editable(metadata_directory, config_settings=None):
    info = _dist_info()
    target = Path(metadata_directory) / info
    target.mkdir(parents=True, exist_ok=True)
    for arcname, data in _metadata_entries("py3-none-any", pure=True):
        (target / arcname.split("/")[-1]).write_bytes(data)
    return info


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    tag = _binary_tag()
    entries = [(arcname, path.read_bytes()) for arcname, path in _package_entries()]
    for name, path in _native_sources().items():
        entries.append((f"shadcn/{NATIVE_DIRNAME}/{name}", path.read_bytes()))
    entries.extend(_metadata_entries(tag, pure=False))
    filename = f"{DIST_NAME}-{_version()}-{tag}.whl"
    return _write_wheel(wheel_directory, filename, entries)


def build_editable(wheel_directory, config_settings=None, metadata_directory=None):
    tag = "py3-none-any"
    entries = [(f"{DIST_NAME}_editable.pth", f"{SRC.as_posix()}\n".encode("utf-8"))]
    entries.extend(_metadata_entries(tag, pure=True))
    filename = f"{DIST_NAME}-{_version()}-{tag}.whl"
    return _write_wheel(wheel_directory, filename, entries)


def build_sdist(sdist_directory, config_settings=None):
    base = f"{DIST_NAME}-{_version()}"
    filename = f"{base}.tar.gz"
    targets = [
        ROOT / "pyproject.toml",
        ROOT / "build_backend.py",
        ROOT / "README.md",
        ROOT / "PORTING.md",
    ]
    targets += [p for p in sorted(SRC.rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
    out_dir = Path(sdist_directory)
    out_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out_dir / filename, "w:gz") as tf:
        for path in targets:
            if path.is_file():
                tf.add(path, arcname=f"{base}/{path.relative_to(ROOT).as_posix()}")
    return filename
