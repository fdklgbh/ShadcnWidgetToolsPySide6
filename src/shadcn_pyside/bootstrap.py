"""加载 ShadcnWidgetTools 的 shiboken 绑定模块。

绑定模块（ShadcnWidgetTools.pyd）依赖：
  * 同版本 Qt 6.10.1（由 PySide6 提供，PySide6 自身会注册 DLL 目录）
  * 用同一 Qt 版本编译的 ShadcnWidgetTools.dll

因此导入前必须把 ShadcnWidgetTools.dll 所在目录加入 DLL 搜索路径，否则会
报 "ImportError: DLL load failed while importing ShadcnWidgetTools"。

查找顺序（先包内、后开发期目录）：
  * pyd：SHADCN_BINDING_DIR > 包内 _native/ > 仓库 build/pyside-binding-*
  * dll：SHADCN_INSTALL_DIR/{bin,} > 包内 _native/ > 仓库 install/*
装好的 wheel 的原生模块都在 <site-packages>/shadcn_pyside/_native/，所以
pip install 之后无需任何环境变量；源码树里开发时才回退到仓库构建目录。

绑定目录还必须含 _shadcn_callbacks.pyd（绑定层 std::function 适配扩展）。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent
REPO_ROOT = PKG_DIR.parents[1]

# pyd 搜索顺序：环境变量 > 包内 _native（wheel 装好的形态）> 仓库内构建目录
BINDING_DIRS = (
    Path(os.environ["SHADCN_BINDING_DIR"]) if os.environ.get("SHADCN_BINDING_DIR") else None,
    PKG_DIR / "_native",
    REPO_ROOT / "build" / "pyside-binding-auto",
    REPO_ROOT / "build" / "pyside-binding-all",
    REPO_ROOT / "build" / "pyside-binding",
)
# ShadcnWidgetTools.dll 搜索顺序：环境变量安装前缀 > 包内 _native > 仓库 install 目录
INSTALL_DIRS = (
    Path(os.environ["SHADCN_INSTALL_DIR"]) if os.environ.get("SHADCN_INSTALL_DIR") else None,
    PKG_DIR / "_native",
    REPO_ROOT / "install" / "pyside610",
    REPO_ROOT / "install" / "msvc-release",
)

_cached = None


def _first_existing_dll_dir() -> Path:
    dirs = []
    for base in INSTALL_DIRS:
        if base is None:
            continue
        dirs.extend([base / "bin", base])
    for cand in dirs:
        if (cand / "ShadcnWidgetTools.dll").is_file():
            return cand
    raise RuntimeError(
        "找不到 ShadcnWidgetTools.dll，请先编译安装本库"
        "（cmake --install build/pyside610 --prefix install/pyside610），"
        "或设置环境变量 SHADCN_INSTALL_DIR"
    )


def _first_binding_dir() -> Path:
    for cand in BINDING_DIRS:
        if cand is not None and all(
            (cand / name).is_file()
            for name in ("ShadcnWidgetTools.pyd", "_shadcn_callbacks.pyd")
        ):
            return cand
    raise RuntimeError(
        "找不到含 _shadcn_callbacks.pyd 的绑定目录，请先编译绑定："
        "pwsh -File bindings/pyside6/build.ps1 -QtDir <Qt6.10.1> -PythonExe <python> "
        "-Classes <类名...>，或设置环境变量 SHADCN_BINDING_DIR"
    )


def load():
    """导入并返回 ShadcnWidgetTools 绑定模块（重复调用返回同一对象）。"""
    global _cached
    if _cached is not None:
        return _cached

    dll_dir = _first_existing_dll_dir()
    binding_dir = _first_binding_dir()

    os.add_dll_directory(str(dll_dir))
    if hasattr(os, "add_dll_directory"):
        # python3.dll / msvcp140.dll 等通常在解释器目录
        os.add_dll_directory(str(Path(sys.executable).parent))
    if str(binding_dir) not in sys.path:
        sys.path.insert(0, str(binding_dir))

    import PySide6
    import shiboken6

    # PySide6 / shiboken6 的 DLL 目录（shiboken6.abi3.dll 在 shiboken6 包内）
    for mod_dir in (Path(PySide6.__file__).parent, Path(shiboken6.__file__).parent):
        os.add_dll_directory(str(mod_dir))

    import ShadcnWidgetTools as shad

    from .callbacks import install as _install_callbacks

    _install_callbacks(shad)
    _cached = shad
    return shad
