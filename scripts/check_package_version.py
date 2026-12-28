"""检查 Python 包版本与固定 C++ 子模块的 CMake project 版本一致。"""
from __future__ import annotations

import ast
import re
import sys
from importlib.metadata import version as dist_version
from pathlib import Path
from tomllib import loads

ROOT = Path(__file__).resolve().parents[1]
CPP_PROJECT = ROOT / "shadcnwidgettools" / "CMakeLists.txt"
sys.path.insert(0, str(ROOT))


def cpp_version() -> str:
    match = re.search(
        r"^\s*project\s*\(\s*ShadcnFramework\s+VERSION\s+([0-9]+(?:\.[0-9]+)+)\b",
        CPP_PROJECT.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    if not match:
        raise RuntimeError(f"无法从 {CPP_PROJECT} 解析 C++ 项目版本")
    return match.group(1)


def source_version() -> str:
    tree = ast.parse((ROOT / "src" / "shadcn" / "__init__.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "__version__"
            for target in node.targets
        ):
            value = ast.literal_eval(node.value)
            if isinstance(value, str):
                return value
    raise RuntimeError("src/shadcn/__init__.py 缺少 __version__")


def lock_version(name: str = "shadcn") -> str:
    lock = loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    entries = [pkg for pkg in lock["package"] if pkg.get("name") == name]
    if len(entries) != 1:
        raise RuntimeError(f"uv.lock 中只应有一个 {name} 包条目，实际为 {len(entries)}")
    return entries[0]["version"]


def main() -> None:
    cpp = cpp_version()
    project = loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    source = source_version()
    locked = lock_version()
    installed = dist_version("shadcn")
    example_project = loads((ROOT / "example" / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    example_locked = lock_version("shadcn-example")
    example_installed = dist_version("shadcn-example")
    from example.shell import APP_VERSION

    print(f"C++ CMake project: {cpp}")
    print(f"pyproject / __version__ / uv.lock / installed: {project} / {source} / {locked} / {installed}")
    print(f"example sidebar APP_VERSION: {APP_VERSION}")
    print(f"example pyproject / uv.lock / installed: {example_project} / {example_locked} / {example_installed}")
    values = (cpp, project, source, locked, installed, example_project, example_locked, example_installed, APP_VERSION)
    assert len(set(values)) == 1, f"包版本未与 C++ {cpp} 保持一致: {values}"
    print(f"SUMMARY package version follows C++ project version {cpp}")


if __name__ == "__main__":
    main()
