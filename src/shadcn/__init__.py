"""ShadcnWidgetTools 的 PySide6 原生绑定与可复用控件。

本发行包只包含库；参考示例应用在仓库根目录的 example/ 中，不随 wheel 分发。
运行示例（在仓库根目录）：
    uv run example

使用原生控件时，可以直接从顶层导入，不必手动调用 load()：

    from shadcn import ShadButton, ShadCard

首次访问原生名称时，会按需调用 bootstrap.load() 并安装回调适配。
"""
from __future__ import annotations

__version__ = "1.8.6"

from .bootstrap import load


def __getattr__(name: str):
    """把原生绑定中的公开名称按需暴露到 shadcn 顶层。"""
    if name.startswith("__") and name.endswith("__"):
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    try:
        return getattr(load(), name)
    except AttributeError:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from None


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(dir(load())))


__all__ = ["__version__", "load"]
