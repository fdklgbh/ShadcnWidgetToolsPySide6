"""ShadcnWidgetTools 的 Qt Widgets Designer 插件。"""
from __future__ import annotations

__version__ = "1.8.6"


def main() -> int:
    from .launcher import main as _main

    return _main()


__all__ = ["main", "__version__"]
