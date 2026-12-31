"""Nuitka onefile 的轻量入口：清掉宿主 Python/Qt 搜索路径，再用随包解释器启动示例。"""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
from pathlib import Path

SELF_CHECK_FLAG = "--shadcn-self-check"
SELF_CHECK_PROBE = r"""
import os
import traceback
code = 1
try:
    from PySide6.QtWidgets import QApplication
    app = QApplication([])
    from example import APP_NAME, WINDOW_TITLE
    assert APP_NAME == "ShadcnWidgetTools", APP_NAME
    assert WINDOW_TITLE == "ShadcnWidgetToolsPySide6 示例", WINDOW_TITLE
    from example.app import _configure_application
    app.setApplicationName(APP_NAME + " 示例")
    app.setApplicationDisplayName(WINDOW_TITLE)
    _configure_application(app)
    from example.pages.registry import all_page_specs
    from example.shell import MainWindow
    assert len(all_page_specs()) == 109, len(all_page_specs())
    window = MainWindow()
    window.show()
    app.processEvents()
    assert not window.skipped_pages, window.skipped_pages
    assert window.windowTitle() == WINDOW_TITLE, window.windowTitle()
    assert app.applicationDisplayName() == WINDOW_TITLE, app.applicationDisplayName()
    button = window._navigation.brand_button
    assert button is not None and button.text() == APP_NAME, button.text() if button is not None else None
    assert button.getDescription() == "v1.8.6", button.getDescription()
    print("EXAMPLE_SELF_CHECK_OK pages=" + str(len(all_page_specs())) + " brand=" + button.text(), flush=True)
    code = 0
except BaseException:
    traceback.print_exc()
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
os._exit(code)
"""


def _show_error(message: str) -> None:
    """GUI 子系统没有控制台；启动失败时明确告诉用户，而不是闪退无提示。"""
    try:
        ctypes.windll.user32.MessageBoxW(None, message, "shadcn-example", 0x10)
    except Exception:
        pass
    try:
        if sys.stderr is not None:
            print(message, file=sys.stderr, flush=True)
    except Exception:
        pass


def _portable_environment(runtime: Path) -> dict[str, str]:
    """仅保留宿主 OS 环境，移除 venv/源码/插件覆盖，设置随包解释器与 Qt 目录。"""
    env = os.environ.copy()
    ignored = {
        "VIRTUAL_ENV", "CONDA_PREFIX", "PYSIDE6_DEPLOYMENT", "PYSIDE_DESIGNER_PLUGINS",
        "SHADCN_BINDING_DIR", "SHADCN_INSTALL_DIR", "SHADCN_DESIGNER_TEMP",
        "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH",
    }
    for key in tuple(env):
        if key.upper().startswith("PYTHON") or key.upper() in ignored:
            env.pop(key, None)
    pyside = runtime / "site" / "PySide6"
    python_home = runtime / "python"
    env["PYTHONHOME"] = str(python_home)
    env["PYTHONPATH"] = str(runtime / "site")
    env["PYTHONUTF8"] = "1"
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["QT_PLUGIN_PATH"] = str(pyside / "plugins")
    env["PATH"] = os.pathsep.join((str(pyside), str(python_home), env.get("PATH", "")))
    return env


def _run_self_check(runtime: Path) -> int:
    env = _portable_environment(runtime)
    env["QT_QPA_PLATFORM"] = "offscreen"
    try:
        completed = subprocess.run(
            [str(runtime / "python" / "python.exe"), "-c", SELF_CHECK_PROBE],
            cwd=runtime, env=env, capture_output=True, timeout=120,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception as error:
        print(f"EXAMPLE_SELF_CHECK_FAILED: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    stdout = completed.stdout.decode("utf-8", errors="replace")
    stderr = completed.stderr.decode("utf-8", errors="replace")
    if completed.returncode != 0 or "EXAMPLE_SELF_CHECK_OK pages=109 brand=" not in stdout:
        if sys.stderr is not None:
            print("EXAMPLE_SELF_CHECK_FAILED rc=%d\n%s\n%s" % (completed.returncode, stdout, stderr), file=sys.stderr)
        return completed.returncode or 1
    if sys.stdout is not None:
        print(stdout.strip())
    return 0


def main() -> int:
    runtime = Path(__file__).resolve().parent / "runtime"
    python_exe = runtime / "python" / "python.exe"
    if not python_exe.is_file() or not (runtime / "site" / "example" / "__init__.py").is_file():
        _show_error("随包示例运行时缺失，请重新下载完整的 shadcn-example.exe。")
        return 1
    if len(sys.argv) > 1 and sys.argv[1] == SELF_CHECK_FLAG:
        return _run_self_check(runtime)
    env = _portable_environment(runtime)
    try:
        # python.exe 支持重定向 stdout/stderr；CREATE_NO_WINDOW 避免为 GUI 弹控制台。
        completed = subprocess.run(
            # 保留调用者的工作目录（相对截图路径等参数按正常应用语义解析）；
            [str(python_exe), "-m", "example", *sys.argv[1:]], cwd=os.getcwd(), env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except OSError as error:
        _show_error(f"无法启动随包示例：{error}")
        return 1
    return int(completed.returncode)


if __name__ == "__main__":
    sys.exit(main())
