"""应用入口：QApplication + 主窗口 + 可选截图模式（1:1 对应 ShadcnWidgetToolsExample/main.cpp）。"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import QLocale, QTimer

from . import APP_NAME, WINDOW_TITLE, i18n
from .shell import MainWindow
from shadcn.bootstrap import load

Shad = load()


def run() -> int:
    from PySide6.QtWidgets import QApplication

    argv = sys.argv[:1] + [a for a in sys.argv[1:] if not a.startswith("-")]
    app = QApplication(argv)
    app.setApplicationName(f"{APP_NAME} 示例")
    app.setApplicationDisplayName(WINDOW_TITLE)
    _configure_application(app)

    window = MainWindow()
    window.show()
    if window.skipped_pages:
        print("skipped pages (%d):" % len(window.skipped_pages), ", ".join(window.skipped_pages))

    shot = os.environ.get("SHADCN_SHOT")
    if shot:
        pages = [int(item) for item in os.environ.get("SHADCN_SHOT_PAGES", "0").split(",") if item.strip()]
        _schedule_shots(app, window, Path(shot), pages)

    code = app.exec()
    return _finish(code)


def _finish(code: int) -> int:
    """退出时跳过 Python 解释器收尾。

    PySide6 / shiboken 在解释器收尾阶段销毁「只被信号连接持有的 Python 可调用对象」时会访问违例
    （故障模块 python312.dll，异常代码 0xC0000005，Windows 事件日志里是 Application Error 1000）。
    窗口与 Qt 对象此时已经销毁，收尾是多余的：直接结束进程，退出立刻完成，也不会拉起
    Windows 错误报告（否则关掉窗口后进程会多停留一会儿，有的机器上还会弹崩溃对话框）。
    """
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:  # noqa: BLE001 - 退出路径上不再抛异常
        pass
    os._exit(code)


# 退出时 Qt 会打的几条无害噪音，默认屏蔽（设 SHADCN_KEEP_QT_NOISE=1 可放开）
_BENIGN_SHUTDOWN_NOISE = (
    # 图表用 D3D11 渲染时，Qt 的 DXGI VSync 服务没能赶在应用收尾前销毁（库侧释放顺序问题）
    "QDxgiVSyncService not destroyed in time",
    # Qt 线程结束时仍有线程局部存储在，属于 Qt/PySide 自身的线程清理提示
    "QThreadStorage: entry ",
)


def _install_qt_message_filter() -> None:
    """屏蔽退出时的无害 Qt 提示，其余 Qt 消息照常打印到 stderr。"""
    if os.environ.get("SHADCN_KEEP_QT_NOISE"):
        return

    from PySide6.QtCore import qInstallMessageHandler

    def handler(_mode, _context, message):
        if message.startswith(_BENIGN_SHUTDOWN_NOISE):
            return
        try:
            sys.stderr.write(message + "\n")
            sys.stderr.flush()
        except Exception:  # noqa: BLE001 - 打印失败不该影响程序
            pass

    # 保住引用：Qt 只存裸函数指针，Python 侧对象被回收后回调就会悬空
    global _qt_message_handler
    _qt_message_handler = handler
    qInstallMessageHandler(handler)


def _configure_application(app) -> None:
    """对应 main.cpp 里创建主窗口之前的三件事：字体、默认区域、安装 ShadTooltip。"""
    _install_qt_message_filter()
    if sys.platform == "win32":
        # 西文使用 Segoe UI，中文回退到微软雅黑
        app_font = app.font()
        app_font.setFamilies(["Segoe UI", "Microsoft YaHei UI"])
        app.setFont(app_font)
    # 示例界面为中文：日历的月名、星期名与日期格式使用简体中文，不随系统语言变化；需在创建组件之前设置
    QLocale.setDefault(QLocale("zh_CN"))
    # 接管所有组件的 toolTip（对应 main.cpp 的 shadTooltip->install()）：
    # 不安装时 Qt 用系统原生提示（方角、浅底），安装后是 shadcn 样式的深色气泡（带箭头、圆角）
    Shad.ShadTooltip.getInstance().install()
    # 给文字设置函数打补丁，让设置对话框里的语言切换真正生效（对应 main.cpp 的 shadI18n）
    i18n.install(Shad)


def _schedule_shots(app, window, base: Path, pages) -> None:
    """无人值守截图：依次激活页面、抓图、退出（用于文档与自动化验证）。"""
    state = {"index": 0}

    def step() -> None:
        if state["index"] >= len(pages):
            app.quit()
            return
        page_index = pages[state["index"]]
        state["index"] += 1
        try:
            window.activate_index(page_index)
        except Exception as exc:  # noqa: BLE001 - 截图模式要保证一定退出
            print("activate failed:", exc)
            app.quit()
            return

        def grab() -> None:
            target = base.with_name("%s-%d%s" % (base.stem, page_index, base.suffix))
            target.parent.mkdir(parents=True, exist_ok=True)
            if window.grab().save(str(target)):
                print("saved", target)
            else:
                print("save failed:", target)
            QTimer.singleShot(250, step)

        QTimer.singleShot(900, grab)

    QTimer.singleShot(600, step)
