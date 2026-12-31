"""验证示例 onefile 成品：PE 架构、隔离宿主环境的全部页面自检，以及实际离屏截图冒烟。

自检会核对回退后的短侧栏品牌、保留的完整窗口标题、109 页均未跳过；截图冒烟不代替真实显示器的字体/视觉复验。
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
EXE = ROOT / "dist" / "example" / "shadcn-example.exe"
APP_NAME = "ShadcnWidgetTools"
CHECK_ARG = "--shadcn-self-check"
CHECK_MARKER = f"EXAMPLE_SELF_CHECK_OK pages=109 brand={APP_NAME}"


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
    assert len(data) > 20 * 1024 * 1024, "成品过小，可能未带入完整的 Qt/Widgets 便携运行时"
    print(f"  PE x64 GUI, {len(data)} bytes, SHA256 {hashlib.sha256(data).hexdigest()}")


def _isolated_env(temp_dir: Path) -> dict[str, str]:
    env = os.environ.copy()
    # Nuitka 在入口代码前解包；给测试一个独立可写 TEMP，退出后应自行清理。
    env["TEMP"] = str(temp_dir)
    env["TMP"] = str(temp_dir)
    env["TMPDIR"] = str(temp_dir)
    for key in ("VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE",
                "PYSIDE_DESIGNER_PLUGINS", "PYSIDE6_DEPLOYMENT", "QT_PLUGIN_PATH",
                "QT_QPA_PLATFORM_PLUGIN_PATH", "SHADCN_BINDING_DIR", "SHADCN_INSTALL_DIR",
                "SHADCN_SHOT", "SHADCN_SHOT_PAGES"):
        env[key] = str(temp_dir / ("missing-" + key.lower()))
    return env


def _temp_dir():
    build_dir = ROOT / "build"
    build_dir.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="example-onefile-check-", dir=build_dir))


def check_self_contained_boot(path: Path) -> None:
    assert path == EXE
    temp_dir = _temp_dir()
    env = _isolated_env(temp_dir)
    try:
        started = time.monotonic()
        completed = subprocess.run([str(EXE), CHECK_ARG], cwd=temp_dir, env=env,
                                   capture_output=True, timeout=120)
        elapsed = time.monotonic() - started
        stdout = completed.stdout.decode("utf-8", errors="replace").strip()
        stderr = completed.stderr.decode("utf-8", errors="replace").strip()
        assert completed.returncode == 0, f"随包运行时探针失败 rc={completed.returncode}: {stdout[-400:]} {stderr[-1200:]}"
        assert CHECK_MARKER in stdout, f"自检缺少成功标记：{stdout[-600:]}"
        remaining = [p.name for p in temp_dir.iterdir()]
        # 「附件」演示页按设计在系统 TEMP 中生成这一个样例文档；它不是 onefile 解包残留。
        assert remaining == ["ShadcnWidgetTools-readme.txt"], f"onefile 退出后残留了未知文件或解包目录：{remaining}"
        print(f"  隔离启动 + 随包 Qt/原生绑定 + 全部 109 页 + 短品牌/保留标题: PASS ({elapsed:.1f}s)")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def check_offscreen_launch(path: Path) -> None:
    assert path == EXE
    temp_dir = _temp_dir()
    env = _isolated_env(temp_dir)
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["SHADCN_SHOT"] = str(temp_dir / "shot.png")
    env["SHADCN_SHOT_PAGES"] = "0"
    try:
        started = time.monotonic()
        completed = subprocess.run([str(EXE)], cwd=temp_dir, env=env, capture_output=True, timeout=120)
        elapsed = time.monotonic() - started
        stderr = completed.stderr.decode("utf-8", errors="replace").strip()
        assert completed.returncode == 0, f"离屏启动失败 rc={completed.returncode}: {stderr[-1200:]}"
        shot = temp_dir / "shot-0.png"
        assert shot.is_file(), f"截图未生成；目录内容：{[p.name for p in temp_dir.iterdir()]}"
        data = shot.read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR", "截图不是有效 PNG"
        width, height = struct.unpack(">II", data[16:24])
        assert (width, height) == (1200, 820), f"主窗口截图尺寸异常：{width}x{height}"
        assert len(data) > 10000, f"截图内容过少：{len(data)} bytes"
        # 只应留有应用主动生成的截图与「附件」演示文档；onefile 的解包目录必须自行消失。
        expected = {"shot-0.png", "ShadcnWidgetTools-readme.txt"}
        assert {p.name for p in temp_dir.iterdir()} == expected, [p.name for p in temp_dir.iterdir()]
        print(f"  实际启动 example + 离屏整窗截图 {width}x{height} / {len(data)} bytes: PASS ({elapsed:.1f}s)")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def main() -> int:
    if not EXE.is_file():
        print(f"FAIL: 成品不存在：{EXE}")
        print("先构建示例 wheel 并运行 scripts/build_example_onefile.py（见 README 第 12 节）。")
        return 1
    failures = 0
    checks = (check_pe, check_self_contained_boot, check_offscreen_launch)
    for check in checks:
        try:
            check(EXE)
            print(f"PASS {check.__name__}")
        except Exception as error:
            failures += 1
            print(f"FAIL {check.__name__}: {type(error).__name__}: {error}")
    print(f"SUMMARY: {len(checks) - failures} / {len(checks)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
