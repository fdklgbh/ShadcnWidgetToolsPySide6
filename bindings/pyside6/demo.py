# -*- coding: utf-8 -*-
r"""
PySide6 + ShadcnWidgetTools 示例（shiboken6 绑定的用法演示）

运行前：
    1) 用与 PySide6 相同的 Qt 版本编译安装本库（这里 Qt 6.10.1 → install/pyside610）
    2) 生成并编译绑定（bindings/pyside6 → build/pyside-binding/ShadcnWidgetTools.pyd）

运行（默认读取仓库根目录下的 install 与 build；可用同名环境变量覆盖）：
    python bindings\pyside6\demo.py
"""
import os
import sys

# --------------------------------------------------------------------------
# 路径：本库 DLL 目录 + 绑定 pyd 目录（用环境变量覆盖，方便切路径）
# --------------------------------------------------------------------------
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INSTALL_DIR = os.environ.get(
    "SHADCN_INSTALL_DIR", os.path.join(REPO_ROOT, "install", "pyside610")
)
BINDING_DIR = os.environ.get(
    "SHADCN_BINDING_DIR", os.path.join(REPO_ROOT, "build", "pyside-binding")
)

import PySide6  # noqa: E402  先让 Qt6*.dll 进入内存

for _d in (os.path.join(INSTALL_DIR, "bin"), os.path.dirname(PySide6.__file__)):
    if hasattr(os, "add_dll_directory") and os.path.isdir(_d):
        os.add_dll_directory(_d)
sys.path.insert(0, BINDING_DIR)

from PySide6.QtCore import Qt, QTimer  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QGridLayout,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)

import ShadcnWidgetTools as Shad  # noqa: E402


def build_window() -> "Shad.ShadWindow":
    theme = Shad.ShadTheme.getInstance()
    theme.setThemeMode(Shad.ShadThemeType.ThemeMode.Light)

    # ShadWindow：自带标题栏 / 圆角 / 主题背景的顶层窗口，内容用 setCentralWidget 挂载
    win = Shad.ShadWindow()
    win.setWindowTitle("ShadcnWidgetTools · PySide6 绑定示例")
    win.resize(780, 590)

    page = QWidget()
    lay = QVBoxLayout(page)
    lay.setContentsMargins(28, 20, 28, 28)
    lay.setSpacing(16)

    lay.addWidget(Shad.ShadLabel("ShadcnWidgetTools 已可在 PySide6 中使用"))
    lay.addWidget(
        Shad.ShadLabel("由 shiboken6 生成绑定，与 C++ 版共用同一套控件、主题与动画")
    )
    lay.addWidget(Shad.ShadSeparator())

    # ---- 卡片 ----
    card = Shad.ShadCard()
    card.setTitle("Card · 卡片")
    card.setDescription("setTitle / setDescription 均可从 Python 调用")
    lay.addWidget(card)

    # ---- 按钮变体 ----
    row = QHBoxLayout()
    row.setSpacing(10)
    variants = [
        ("Default", Shad.ShadButtonType.Variant.Default),
        ("Secondary", Shad.ShadButtonType.Variant.Secondary),
        ("Outline", Shad.ShadButtonType.Variant.Outline),
        ("Ghost", Shad.ShadButtonType.Variant.Ghost),
        ("Destructive", Shad.ShadButtonType.Variant.Destructive),
        ("Link", Shad.ShadButtonType.Variant.Link),
    ]
    buttons = []
    for text, variant in variants:
        btn = Shad.ShadButton(text)
        btn.setVariant(variant)
        row.addWidget(btn)
        buttons.append(btn)
    lay.addLayout(row)

    # ---- 徽章 / kbd ----
    brow = QHBoxLayout()
    brow.setSpacing(8)
    for text, variant in [
        ("Default", Shad.ShadBadgeType.Variant.Default),
        ("Secondary", Shad.ShadBadgeType.Variant.Secondary),
        ("Outline", Shad.ShadBadgeType.Variant.Outline),
        ("Destructive", Shad.ShadBadgeType.Variant.Destructive),
    ]:
        badge = Shad.ShadBadge(text)
        badge.setVariant(variant)
        brow.addWidget(badge)
    brow.addSpacing(8)
    brow.addWidget(Shad.ShadKbd("Ctrl"))
    brow.addWidget(Shad.ShadKbd("K"))
    brow.addStretch(1)
    lay.addLayout(brow)

    # ---- 输入区 ----
    grid = QGridLayout()
    grid.setHorizontalSpacing(14)
    grid.setVerticalSpacing(12)
    edit = Shad.ShadInput()
    edit.setPlaceholderText("ShadInput（QLineEdit 子类）")
    grid.addWidget(edit, 0, 0, 1, 2)
    check = Shad.ShadCheckbox("ShadCheckbox")
    check.setChecked(True)
    grid.addWidget(check, 1, 0)
    switch = Shad.ShadSwitch()  # 勾选 = 深色主题
    grid.addWidget(switch, 1, 1, Qt.AlignLeft)
    lay.addLayout(grid)

    # ---- 进度 / 加载 ----
    prow = QHBoxLayout()
    prow.setSpacing(14)
    prog = Shad.ShadProgress()
    prog.setValue(62)
    prow.addWidget(prog, 3)
    prow.addWidget(Shad.ShadSpinner(), 0)
    rating = Shad.ShadRating()
    rating.setMaximum(5)
    rating.setRating(3)
    prow.addWidget(rating, 1)
    lay.addLayout(prow)

    # ---- 交互：点击计数 + 深浅色切换 ----
    status = Shad.ShadLabel("主题：浅色")
    lay.addWidget(status)
    clicks = {"n": 0}

    def on_clicked() -> None:
        clicks["n"] += 1
        status.setText("Default 按钮被点击 %d 次" % clicks["n"])

    buttons[0].clicked.connect(on_clicked)

    def on_switch(checked: bool) -> None:
        theme.setThemeMode(
            Shad.ShadThemeType.ThemeMode.Dark
            if checked
            else Shad.ShadThemeType.ThemeMode.Light
        )
        status.setText("主题：深色" if checked else "主题：浅色")

    switch.toggled.connect(on_switch)

    lay.addStretch(1)
    win.setCentralWidget(page)
    win._demo_switch = switch  # 仅示例：把控件挂到窗口上，便于 main() 里演示信号
    return win


def main() -> int:
    app = QApplication(sys.argv)
    win = build_window()
    win.show()

    shot = os.environ.get("SHADCN_DEMO_SHOT")
    if shot:
        # 自动化截图：先抓浅色，再勾上「深色」开关（触发 Python 侧 toggled 回调），再抓深色。
        def grab_light() -> None:
            win.grab().save(shot)
            switch = getattr(win, "_demo_switch", None)
            if switch is None:
                app.quit()
                return
            switch.setChecked(True)
            QTimer.singleShot(900, grab_dark)

        def grab_dark() -> None:
            root, ext = os.path.splitext(shot)
            win.grab().save(root + "-dark" + ext)
            app.quit()

        QTimer.singleShot(1500, grab_light)

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
