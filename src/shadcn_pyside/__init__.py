"""ShadcnWidgetTools 的 PySide6 示例应用（uv 管理依赖）。

运行：
    uv run shadcn-pyside
"""
from __future__ import annotations

__version__ = "0.1.0"


def main() -> int:
    from .app import run

    return run()


__all__ = ["main", "__version__"]
