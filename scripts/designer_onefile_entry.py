"""Nuitka onefile 入口：启动随包附带的 Qt Widgets Designer 和 shadcn 插件。"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path


def _show_error(message: str) -> None:
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, message, "shadcn-designer", 0x10)
    except Exception:
        pass
    try:
        print(f"shadcn-designer: {message}", file=sys.stderr)
    except Exception:
        pass


SELF_CHECK_ARG = "--shadcn-self-check"
SELF_CHECK_PROBE = (
    "from PySide6.QtCore import QCoreApplication; "
    "app = QCoreApplication(['shadcn-designer-self-check']); "
    "from shadcn_designer.registry import WIDGET_SPECS, CATEGORY_LABELS, EXCLUDED_WIDGETS, register_all; "
    "from shadcn import ShadSingleInstance; "
    "assert ShadSingleInstance.__module__ == 'ShadcnWidgetTools'; "
    "assert all(hasattr(ShadSingleInstance, name) for name in ('isPrimary', 'sendMessage', 'messageReceived')); "
    "names = {spec.widget_type.__name__ for spec in WIDGET_SPECS}; "
    "assert len(names) == len(WIDGET_SPECS) > 0 and len(CATEGORY_LABELS) > 0; "
    "assert not (names & set(EXCLUDED_WIDGETS)); "
    "assert register_all() == len(WIDGET_SPECS)"
)


def _portable_environment(runtime: Path) -> dict[str, str]:
    site = runtime / "site"
    pyside = site / "PySide6"
    python_home = runtime / "python"
    plugin_dir = site / "shadcn_designer" / "plugins"
    env = os.environ.copy()
    # 不继承宿主 venv、源码工作区或不相容的 Qt 路径；成品只用压缩包内运行时。
    for key in (
        "VIRTUAL_ENV", "CONDA_PREFIX", "PYSIDE6_DEPLOYMENT",
        "SHADCN_BINDING_DIR", "SHADCN_INSTALL_DIR",
        "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH",
    ):
        env.pop(key, None)
    for key in list(env):
        if key.upper().startswith("PYTHON") or key == "PYSIDE_DESIGNER_PLUGINS":
            env.pop(key, None)
    env["PYTHONHOME"] = str(python_home)
    env["PYTHONPATH"] = str(site)
    env["PYTHONUTF8"] = "1"
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYSIDE_DESIGNER_PLUGINS"] = str(plugin_dir)
    env["QT_PLUGIN_PATH"] = str(pyside / "plugins")
    env["PATH"] = os.pathsep.join((str(pyside), str(python_home), env.get("PATH", "")))
    return env


def _self_check(runtime: Path) -> int:
    """无窗口装载随包解释器，验证便携 Qt/原生绑定与全部已声明插件注册。"""
    probe = [str(runtime / "python" / "python.exe"), "-c", SELF_CHECK_PROBE]
    try:
        return int(subprocess.call(probe, env=_portable_environment(runtime), timeout=60))
    except (OSError, subprocess.TimeoutExpired):
        return 1


def main() -> int:
    runtime = Path(__file__).resolve().parent / "runtime"
    site = runtime / "site"
    pyside = site / "PySide6"
    designer = pyside / "designer.exe"
    launcher_path = site / "shadcn_designer" / "launcher.py"
    if not designer.is_file() or not launcher_path.is_file():
        _show_error("便携运行时缺少 designer.exe 或插件；请重新运行 scripts/build_designer_onefile.py。")
        return 1

    # 复用开发版的临时目录探测。只执行纯标准库 launcher.py，不调用它的 main()。
    spec = importlib.util.spec_from_file_location("_shadcn_designer_temp_launcher", launcher_path)
    if spec is None or spec.loader is None:
        _show_error("无法加载便携运行时中的临时目录检查器。")
        return 1
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    try:
        launcher._prepare_designer_temp()
    except RuntimeError as error:
        _show_error(str(error))
        return 1

    if len(sys.argv) == 2 and sys.argv[1] == SELF_CHECK_ARG:
        return _self_check(runtime)

    env = _portable_environment(runtime)
    try:
        return int(subprocess.call([str(designer), *sys.argv[1:]], env=env))
    except OSError as error:
        _show_error(f"无法启动随包附带的 Qt Widgets Designer：{error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
