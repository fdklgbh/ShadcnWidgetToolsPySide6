"""回归检查：ShadSingleInstance 已绑定且跨进程单实例行为可用。

在仓库根目录运行（真实 Qt、真实独立子进程，不访问网络）：
    PYTHONUTF8=1 .venv/Scripts/python.exe scripts/check_single_instance.py

检查构造/方法/信号/枚举、主次实例判定、激活窗口往返、两次独立次实例的
消息（含 UTF-8 和 NUL 字节）、激活窗口在信号前恢复、释放锁后可重新成为主实例。
测试自行准备可写的 TEMP/TMP，隔离宿主环境里的锁文件；不修改原生库行为。
"""
from __future__ import annotations

import gc
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if os.environ.get("SHADCN_CHECK_INSTALLED") != "1":
    sys.path.insert(0, str(ROOT / "src"))

# Qt 的 QLockFile 用 QDir::tempPath()；宿主的 TEMP 可能不是 Windows 可用的目录。
_OWN_TEMP = not os.environ.get("SHADCN_SI_TEST_TEMP")
_TEST_TEMP = (
    Path(tempfile.mkdtemp(prefix="single-instance-", dir=ROOT / "build"))
    if _OWN_TEMP
    else Path(os.environ["SHADCN_SI_TEST_TEMP"])
)
for _key in ("TEMP", "TMP", "TMPDIR"):
    os.environ[_key] = str(_TEST_TEMP)
os.environ["SHADCN_SI_TEST_TEMP"] = str(_TEST_TEMP)


def child_main(kind: str, name: str, payload_hex: str | None) -> int:
    """在独立进程中构造实例；主进程用 processEvents 同时处理本机 socket。"""
    import shadcn
    from PySide6.QtCore import QCoreApplication
    from PySide6.QtWidgets import QApplication

    # 消息发送和激活窗口不创建窗口，QCoreApplication 足够。
    app = QApplication.instance() or QCoreApplication.instance() or QCoreApplication([])
    assert app is not None
    instance = shadcn.ShadSingleInstance(name)
    result = {"kind": kind, "isPrimary": instance.isPrimary(), "name": instance.getName()}
    if payload_hex is not None and not result["isPrimary"]:
        result["sent"] = instance.sendMessage(bytes.fromhex(payload_hex), 3000)
    print(json.dumps(result, ensure_ascii=True), flush=True)
    return 0


def main() -> int:
    import shadcn
    from PySide6.QtCore import QObject
    from PySide6.QtWidgets import QApplication, QWidget

    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    name = f"shadcn-single-instance-check-{os.getpid()}-{uuid.uuid4().hex}"
    instance = None
    window = None
    messages: list[bytes] = []
    visible_at_delivery: list[bool] = []
    passed = 0

    def passed_check(label: str) -> None:
        nonlocal passed
        passed += 1
        print(f"PASS {label}", flush=True)

    def run_child(kind: str, payload: bytes | None = None) -> dict:
        command = [sys.executable, str(Path(__file__).resolve()), "--child", kind, name]
        if payload is not None:
            command.append(payload.hex())
        child = subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace", env=os.environ.copy(),
        )
        deadline = time.monotonic() + 10.0
        # 等待子进程 sendMessage() 的阻塞握手时，主实例必须持续处理 Qt 事件。
        while child.poll() is None:
            app.processEvents()
            if time.monotonic() > deadline:
                child.kill()
                child.communicate(timeout=2)
                raise TimeoutError(f"单实例子进程超时：{kind}")
            time.sleep(0.005)
        out, err = child.communicate(timeout=2)
        lines = [line for line in out.splitlines() if line.strip()]
        if child.returncode != 0 or err.strip() or not lines:
            raise RuntimeError(f"单实例子进程失败 rc={child.returncode} stdout={out!r} stderr={err!r}")
        return json.loads(lines[-1])

    def on_message(message) -> None:
        messages.append(bytes(message))
        assert window is not None
        visible_at_delivery.append(window.isVisible())

    try:
        # 1. 公开 API 由顶层按需加载提供，真实类是 QObject 子类。
        assert shadcn.__version__ == "1.8.6"
        assert shadcn.ShadSingleInstance is shadcn.load().ShadSingleInstance
        assert issubclass(shadcn.ShadSingleInstance, QObject)
        for method in ("getName", "isPrimary", "setActivationWindow", "getActivationWindow", "sendMessage"):
            assert callable(getattr(shadcn.ShadSingleInstance, method))
        instance = shadcn.ShadSingleInstance(name)
        assert isinstance(instance, QObject)
        for signal_name in ("messageReceived", "destroyed"):
            assert hasattr(instance, signal_name)
        passed_check("顶层 API、QObject 基类、方法、信号可用")

        # 2. 首实例持锁并报告原样名称；没有设置窗口时返回 None。
        assert instance.isPrimary() is True
        assert instance.getName() == name
        assert instance.getActivationWindow() is None
        passed_check("首实例成为主实例并保留名称")

        # 3. setActivationWindow 只保存指针；None 清除后可重新设置。
        window = QWidget()
        window.resize(320, 120)
        window.setWindowTitle("shadcn single-instance check")
        window.show()
        app.processEvents()
        instance.setActivationWindow(window)
        assert instance.getActivationWindow() is window
        instance.setActivationWindow(None)
        assert instance.getActivationWindow() is None
        instance.setActivationWindow(window)
        window.hide()
        app.processEvents()
        assert not window.isVisible()
        instance.messageReceived.connect(on_message)
        passed_check("激活窗口 set/get 与清除；已连接 messageReceived")

        # 4. 真正的次实例发送含 UTF-8/NUL 的消息；信号到达前窗口恢复可见。
        payload = "第一条消息 / hello".encode("utf-8") + b"\x00" + bytes(range(256))
        reply = run_child("send", payload)
        assert reply == {"kind": "send", "isPrimary": False, "name": name, "sent": True}, reply
        for _ in range(12):
            app.processEvents()
            time.sleep(0.005)
        assert messages == [payload], messages
        assert visible_at_delivery == [True], visible_at_delivery
        assert window.isVisible() and not window.isMinimized()
        passed_check("次实例为 False 并成功发送；主实例收到完整消息并恢复隐藏窗口")

        # 5. 再启动一个独立次实例；锁仍属于主进程，消息按顺序一一到达。
        second = b"\xff\x00second"
        reply = run_child("send", second)
        assert reply == {"kind": "send", "isPrimary": False, "name": name, "sent": True}, reply
        for _ in range(12):
            app.processEvents()
            time.sleep(0.005)
        assert messages == [payload, second], messages
        assert visible_at_delivery == [True, True], visible_at_delivery
        passed_check("第二个独立次实例也发送成功，消息没有合并或丢失")

        # 6. 主实例显式释放后锁清掉，新进程可重新成为主实例并退出清理。
        window.hide()
        instance.messageReceived.disconnect(on_message)
        instance.setActivationWindow(None)
        app.processEvents()
        del instance
        instance = None  # 避免 finally 再次访问已释放的包装对象
        gc.collect()
        app.processEvents()
        assert not list(_TEST_TEMP.glob("shad-*.lock")), list(_TEST_TEMP.iterdir())
        reply = run_child("acquire")
        assert reply == {"kind": "acquire", "isPrimary": True, "name": name}, reply
        assert not list(_TEST_TEMP.glob("shad-*.lock")), list(_TEST_TEMP.iterdir())
        passed_check("释放主实例后锁和本机服务清理；下一进程可重新获锁")
        print(f"SUMMARY {passed} / {passed} passed", flush=True)
        return 0
    finally:
        if instance is not None:
            try:
                instance.messageReceived.disconnect(on_message)
            except (RuntimeError, TypeError):
                pass
            try:
                instance.setActivationWindow(None)
            except RuntimeError:
                pass
        if window is not None:
            window.close()
            window.deleteLater()
        for _ in range(4):
            app.processEvents()
        if _OWN_TEMP:
            shutil.rmtree(_TEST_TEMP, ignore_errors=True)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--child":
        raise SystemExit(child_main(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None))
    raise SystemExit(main())
