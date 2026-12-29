#!/usr/bin/env python3
"""把 C++ 子模块的版本号同步到三个 Python 工作区包和锁文件（不提交/推送）。

用法（在仓库根目录）：
    uv run --no-sync python scripts/sync_upstream_version.py
    uv run --no-sync python scripts/sync_upstream_version.py --version 1.9.0

版本源只有 shadcnwidgettools/CMakeLists.txt 的 project(... VERSION ...)。
README / 历史文档里描述过去某次构建的版本不在此脚本中改写。
"""
from __future__ import annotations

import argparse
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_RE = re.compile(r"^[0-9]+(?:\.[0-9]+)+$")
CMAKE_RE = re.compile(r"^\s*project\s*\(\s*ShadcnFramework\s+VERSION\s+([0-9]+(?:\.[0-9]+)+)\b", re.MULTILINE)
LOCK_PACKAGES = ("shadcn", "shadcn-designer", "shadcn-example")


def cmake_version(root: Path = ROOT) -> str:
    path = root / "shadcnwidgettools" / "CMakeLists.txt"
    match = CMAKE_RE.search(path.read_text(encoding="utf-8"))
    if not match:
        raise RuntimeError(f"无法从 {path} 解析 project(... VERSION ...)")
    return match.group(1)


def _replace_one(text: str, pattern: str, replacement: str, label: str, flags: int = 0) -> str:
    updated, count = re.subn(pattern, replacement, text, flags=flags)
    if count != 1:
        raise RuntimeError(f"{label}：预期恰好替换 1 处，实际 {count} 处；请检查文件格式")
    return updated


def sync_version(version: str, root: Path = ROOT) -> list[Path]:
    """只修改版本字段；先算好全部文本，格式不对时不会留下半套更新。"""
    if not VERSION_RE.fullmatch(version):
        raise ValueError(f"版本号应为点分数字：{version!r}")
    root = Path(root)
    pyprojects = [root / "pyproject.toml", root / "example" / "pyproject.toml", root / "designer" / "pyproject.toml"]
    inits = [root / "src" / "shadcn" / "__init__.py", root / "designer" / "shadcn_designer" / "__init__.py"]
    lock_path = root / "uv.lock"
    pending: dict[Path, str] = {}

    for path in pyprojects:
        text = path.read_text(encoding="utf-8")
        updated = _replace_one(text, r'^version = "[^"]*"', f'version = "{version}"', str(path), flags=re.MULTILINE)
        if tomllib.loads(updated)["project"]["version"] != version:
            raise RuntimeError(f"{path} 的 [project].version 未更新")
        pending[path] = updated
    for path in inits:
        text = path.read_text(encoding="utf-8")
        pending[path] = _replace_one(text, r'^__version__ = "[^"]*"', f'__version__ = "{version}"', str(path), flags=re.MULTILINE)

    lock_text = lock_path.read_text(encoding="utf-8")
    for name in LOCK_PACKAGES:
        pattern = rf'(\[\[package\]\]\nname = "{name}"\nversion = ")[^"]*(")'
        lock_text = _replace_one(lock_text, pattern, rf'\g<1>{version}\g<2>', f"{lock_path} [{name}]", flags=re.MULTILINE)
    package_versions = {pkg["name"]: pkg.get("version") for pkg in tomllib.loads(lock_text)["package"] if pkg.get("name") in LOCK_PACKAGES}
    if package_versions != {name: version for name in LOCK_PACKAGES}:
        raise RuntimeError(f"uv.lock 工作区版本更新不完整：{package_versions}")
    pending[lock_path] = lock_text

    changed = []
    for path, updated in pending.items():
        if updated != path.read_text(encoding="utf-8"):
            path.write_text(updated, encoding="utf-8", newline="\n")
            changed.append(path)
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="默认取 shadcnwidgettools/CMakeLists.txt 的版本")
    args = parser.parse_args()
    version = args.version or cmake_version()
    changed = sync_version(version)
    print(f"同步版本 {version}：{len(changed)} 个文件实际变化")
    for path in changed:
        print(f"  {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
