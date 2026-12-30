"""验证 Nuitka onefile 成品：PE 架构、随包运行时与单实例绑定导入、全部插件注册。

不代替真实 GUI 验收：脚本用成品自带的 --shadcn-self-check 参数启动无窗口探针，
不给宿主 .venv / 源码 PYTHONPATH 留入口；真实拖放步骤见 docs/designer.md。
"""
from __future__ import annotations

import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "dist" / "designer" / "shadcn-designer.exe"
CHECK_ARG = "--shadcn-self-check"


def check_pe(path: Path) -> None:
    data = path.read_bytes()
    assert data[:2] == b"MZ", "不是 Windows PE 成品"
    offset = struct.unpack_from("<I", data, 0x3C)[0]
    assert data[offset:offset + 4] == b"PE\0\0", "缺少 PE 签名"
    machine = struct.unpack_from("<H", data, offset + 4)[0]
    assert machine == 0x8664, f"预期 x64 PE，实际 machine=0x{machine:04X}"
    optional = offset + 24
    assert struct.unpack_from("<H", data, optional)[0] == 0x20B, "不是 PE32+ x64 可执行文件"
    subsystem = struct.unpack_from("<H", data, optional + 68)[0]
    assert subsystem == 2, f"预期 Windows GUI 子系统，实际 subsystem={subsystem}"
    assert len(data) > 25 * 1024 * 1024, "成品过小，可能未带入完整的 Qt/Widgets 便携运行时"
    print(f"  PE x64 GUI, {len(data)} bytes, SHA256 {hashlib.sha256(data).hexdigest()}")


def check_self_contained_boot(path: Path) -> None:
    assert path == EXE
    build_dir = ROOT / "build"
    build_dir.mkdir(exist_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix="onefile-check-", dir=build_dir))
    env = os.environ.copy()
    # Nuitka 的解包发生在入口代码运行之前，所以测试给 onefile 一个可写 TEMP。
    env["TEMP"] = str(temp_dir)
    env["TMP"] = str(temp_dir)
    env["TMPDIR"] = str(temp_dir)
    # 故意放入无效的宿主路径；成品入口必须清掉它们，只读自带运行时和插件。
    for key in ("VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE",
                "PYSIDE_DESIGNER_PLUGINS", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH",
                "SHADCN_BINDING_DIR", "SHADCN_INSTALL_DIR"):
        env[key] = str(temp_dir / ("missing-" + key.lower()))
    try:
        started = time.monotonic()
        completed = subprocess.run(
            [str(EXE), CHECK_ARG], cwd=temp_dir, env=env,
            capture_output=True, timeout=90,
        )
        elapsed = time.monotonic() - started
        detail = completed.stderr.decode("utf-8", errors="replace").strip()
        assert completed.returncode == 0, f"随包运行时探针失败 rc={completed.returncode}: {detail[-1200:]}"
        remaining = [p.name for p in temp_dir.iterdir()]
        # 探针的宿主无效路径指向本目录内部但不会创建；Nuitka 解包目录应已自行清理。
        assert not remaining, f"onefile 退出后残留了解包文件：{remaining}"
        print(f"  隔离启动 + 随包 PySide6/原生控件/ShadSingleInstance + 全部插件注册: PASS ({elapsed:.1f}s)")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def main() -> int:
    if not EXE.is_file():
        print(f"FAIL: 成品不存在：{EXE}")
        print("先运行 scripts/build_designer_onefile.py（见 docs/designer.md 第 6 节）。")
        return 1
    failures = 0
    for check in (check_pe, check_self_contained_boot):
        try:
            check(EXE)
            print(f"PASS {check.__name__}")
        except Exception as error:
            failures += 1
            print(f"FAIL {check.__name__}: {type(error).__name__}: {error}")
    print(f"SUMMARY: {2 - failures} / 2 passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
