"""验证 shadcn 顶层原生导出按需加载，并已安装回调适配。"""
from __future__ import annotations

import sys
from importlib.metadata import version as dist_version

import shadcn


def main() -> None:
    # 仅导入包和读取版本时，不应提前加载原生扩展。
    assert shadcn.__version__ == dist_version("shadcn")
    assert callable(shadcn.load)
    assert "main" not in shadcn.__all__ and "main" not in vars(shadcn)
    assert "ShadcnWidgetTools" not in sys.modules, "import shadcn eagerly loaded native bindings"
    print("PASS import shadcn stays lightweight")

    # from-import 与属性访问同样触发按需加载；不需要显式调用 load()。
    from shadcn import ShadButton, ShadCard, ShadIconType, ShadTheme

    assert "ShadcnWidgetTools" in sys.modules
    assert ShadCard is shadcn.load().ShadCard
    assert ShadButton is shadcn.load().ShadButton
    assert "ShadCard" in dir(shadcn)
    print("PASS direct top-level imports resolve native widgets")

    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    card = ShadCard()
    button = ShadButton("确定")
    theme = ShadTheme.getInstance()
    assert isinstance(card, ShadCard) and card.__class__.__name__ == "ShadCard"
    assert button.text() == "确定"
    assert isinstance(theme, ShadTheme)
    assert ShadIconType.IconName.House is not None
    assert app is not None
    print("PASS native widgets construct from top-level names")

    # 回调适配由同一次内部 load 安装，无需再手工调用 callbacks.install。
    table = shadcn.ShadDataTable()
    assert table.setRowDetailFactory(None) is None
    print("PASS automatic callback adapter installation")

    try:
        shadcn.NotARealShadWidget
    except AttributeError as exc:
        assert "shadcn" in str(exc) and "NotARealShadWidget" in str(exc)
    else:
        raise AssertionError("unknown native export should raise AttributeError")
    print("PASS unknown top-level names are rejected")
    print("SUMMARY 4 / 4 passed")


if __name__ == "__main__":
    main()
