"""启动带 shadcn 自定义控件插件的 Qt Widgets Designer。"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

_TEMP_ENV_KEYS = ("TEMP", "TMP", "TMPDIR")


def _is_writable_directory(path: Path) -> bool:
    """实际创建并删除一个探测文件；os.access 在 Windows 上不检查 ACL。"""
    probe = path / f".shadcn-designer-{os.getpid()}-{time.monotonic_ns()}.tmp"
    try:
        if not path.is_dir():
            return False
        fd = os.open(probe, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except OSError:
        return False
    try:
        os.close(fd)
    finally:
        try:
            os.unlink(probe)
        except OSError:
            pass
    return True


def _create_writable_directory(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        return False
    return _is_writable_directory(path)


def _source_checkout_root() -> Path | None:
    here = Path(__file__).resolve()
    if len(here.parents) < 3:
        return None
    root = here.parents[2]
    if (root / "designer" / "pyproject.toml").is_file() and (root / "pyproject.toml").is_file():
        return root
    return None


def _find_writable_temp_directory() -> Path:
    """Qt Designer 要在临时目录创建窗体；坏掉的系统 TEMP 不能直接交给它。"""
    override = os.environ.get("SHADCN_DESIGNER_TEMP", "").strip()
    if override:
        candidate = Path(override).expanduser()
        if _create_writable_directory(candidate):
            return candidate.resolve()
        raise RuntimeError(f"SHADCN_DESIGNER_TEMP={override!r} 不是可写目录")

    for key in _TEMP_ENV_KEYS:
        raw = os.environ.get(key, "").strip()
        if raw:
            candidate = Path(raw).expanduser()
            if _is_writable_directory(candidate):
                return candidate.resolve()

    candidates: list[Path] = []
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA", "").strip()
        if local:
            candidates.append(Path(local) / "shadcn-designer" / "temp")
    elif sys.platform == "darwin":
        candidates.append(Path.home() / "Library" / "Caches" / "shadcn-designer" / "temp")
    else:
        cache = os.environ.get("XDG_CACHE_HOME", "").strip()
        if cache:
            candidates.append(Path(cache).expanduser() / "shadcn-designer" / "temp")
        else:
            candidates.append(Path.home() / ".cache" / "shadcn-designer" / "temp")

    # 源码工作区可能位于受限沙箱：标准缓存不可写时，改放已被 .gitignore 忽略的 build/。
    root = _source_checkout_root()
    if root is not None:
        candidates.append(root / "build" / "shadcn-designer-temp")
    # 常规安装（非 editable）遇到同类环境时的最后退路；前面全部失败才会创建。
    candidates.append(Path.cwd() / "build" / "shadcn-designer-temp")

    seen: set[str] = set()
    for candidate in candidates:
        key = os.path.normcase(os.path.abspath(candidate))
        if key in seen:
            continue
        seen.add(key)
        if _create_writable_directory(candidate):
            return candidate.resolve()
    raise RuntimeError("找不到可写的临时目录；请将环境变量 SHADCN_DESIGNER_TEMP 设为可写目录")


def _prepare_designer_temp() -> Path:
    temp_dir = _find_writable_temp_directory()
    value = str(temp_dir)
    for key in _TEMP_ENV_KEYS:
        os.environ[key] = value
    return temp_dir


def _prepend_path(variable: str, path: Path) -> None:
    value = str(path)
    entries = [entry for entry in os.environ.get(variable, "").split(os.pathsep) if entry]
    if value in entries:
        entries.remove(value)
    entries.insert(0, value)
    os.environ[variable] = os.pathsep.join(entries)


def main() -> int:
    try:
        _prepare_designer_temp()
    except RuntimeError as error:
        print(f"shadcn-designer: {error}", file=sys.stderr)
        return 1

    from PySide6.scripts.pyside_tool import designer

    plugin_dir = Path(__file__).resolve().parent / "plugins"
    _prepend_path("PYSIDE_DESIGNER_PLUGINS", plugin_dir)
    # PySide6 Designer 是独立进程。把当前环境（uv 的 editable 包、src/ 与本
    # 工作区包）传给插件子进程；否则插件无法导入 shadcn_designer / shadcn。
    for import_path in reversed(sys.path):
        if import_path:
            _prepend_path("PYTHONPATH", Path(import_path))
    if sys.platform == "win32":
        os.environ["PYTHONHOME"] = sys.base_prefix
    result = designer()
    return int(result or 0)
