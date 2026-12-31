"""ShadcnWidgetTools 的 PySide6 参考示例应用。

示例是独立于 shadcn 的工作区发行包 shadcn-example，不属于 shadcn 发行包；
在仓库根目录运行（也可用 python -m example）：
    uv run example

它依赖开发环境中安装的 shadcn 库及其原生绑定。
"""
from __future__ import annotations

# 侧栏用短品牌，避免导航栏截断名称；完整长名只保留在窗口标题里。
APP_NAME = "ShadcnWidgetTools"
WINDOW_TITLE = "ShadcnWidgetToolsPySide6 示例"


def main() -> int:
    from .app import run

    return run()


__all__ = ["APP_NAME", "WINDOW_TITLE", "main"]
