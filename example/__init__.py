"""ShadcnWidgetTools 的 PySide6 参考示例应用。

示例是独立于 shadcn 的工作区发行包 shadcn-example，不属于 shadcn 发行包；
在仓库根目录运行（也可用 python -m example）：
    uv run example

它依赖开发环境中安装的 shadcn 库及其原生绑定。
"""
from __future__ import annotations


def main() -> int:
    from .app import run

    return run()


__all__ = ["main"]
