#!/usr/bin/env python3
"""从实际安装的原生模块/Designer 插件生成发布说明，并校验没有静默漏项。

构建流程先安装生成的 wheel，再用该虚拟环境的 Python 运行本脚本（--require-installed）。
检查是类级覆盖：上游 SHADCN_EXPORT 公开类是否在已编译模块上实际存在，以及
实际可用的类是否都被 Designer 注册或明确排除；不等同于逐方法/逐控件 GUI 验收。
发现“已选中却没编译进去”、清单失效或版本不一致时，仍写出报告但返回非零。
上游新增且已绑定但尚无 Designer 包装的类不阻止库发布，会单独列入未生成清单。
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
import tomllib
from dataclasses import dataclass
from datetime import datetime, timezone
from importlib.metadata import distribution
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import gen_pyside_classlist as class_list


@dataclass(frozen=True)
class Artifact:
    path: Path
    size: int
    sha256: str


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect_exports(header_dir: Path) -> dict[str, str]:
    """名称 -> 头文件里声明的基类（没有显式基类时为空串）。"""
    exports: dict[str, str] = {}
    locations: dict[str, Path] = {}
    headers = sorted(header_dir.rglob("*.h"))
    if not headers:
        raise RuntimeError(f"头文件目录没有 .h 文件：{header_dir}")
    for path in headers:
        for name, base in class_list.CLASS_RE.findall(class_list.read_text(str(path))):
            if name in exports:
                raise RuntimeError(f"SHADCN_EXPORT 类 {name} 重复：{locations[name]} / {path}")
            exports[name] = base
            locations[name] = path
    if not exports:
        raise RuntimeError(f"头文件里没有扫描到 SHADCN_EXPORT 类：{header_dir}")
    return exports


def _read_planned(path: Path) -> list[str]:
    names = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(names) != len(set(names)):
        raise RuntimeError(f"{path} 含重复类名")
    return names


def _unbound_reason(name: str, base: str, planned: set[str]) -> str:
    if base in class_list.UNBINDABLE_BASES:
        return f"基类 {base}：shiboken 的布局项所有权问题；Python 侧提供 FlowLayout 替代"
    if re.search(class_list.DEFAULT_EXCLUDE, name):
        return "绑定生成器默认排除：Lua/C++ 互操作内部类型"
    if name in planned:
        return "生成器已选中但运行时缺失：检查 shiboken 编译错误"
    return "未纳入生成清单且无明确原因：请补绑定或把原因加入默认排除规则"


def collect_coverage(header_dir: Path, classes_file: Path) -> dict:
    import shadcn
    import shadcn_designer
    from shadcn import bootstrap
    from shadcn_designer import registry

    native = bootstrap.load()
    exports = collect_exports(header_dir)
    planned = _read_planned(classes_file)
    bound = sorted(name for name in exports if hasattr(native, name))
    unbound = sorted(set(exports) - set(bound))
    errors: list[str] = []
    missing_planned = sorted(set(planned) - set(bound))
    unexpected_bound = sorted(set(bound) - set(planned))
    if missing_planned:
        errors.append(f"生成清单已选中但没有绑定成功：{missing_planned}")
    if unexpected_bound:
        errors.append(f"运行时可用但不在生成清单中：{unexpected_bound}")
    for name in unbound:
        reason = _unbound_reason(name, exports[name], set(planned))
        if name in set(planned) or not (exports[name] in class_list.UNBINDABLE_BASES or re.search(class_list.DEFAULT_EXCLUDE, name)):
            errors.append(f"存在未解释的未绑定类 {name}：{reason}")

    specs = registry.WIDGET_SPECS
    registered = sorted(spec.widget_type.__name__ for spec in specs)
    excluded = dict(registry.EXCLUDED_WIDGETS)
    bound_set = set(bound)
    registered_set = set(registered)
    excluded_set = set(excluded)
    overlap = sorted(registered_set & excluded_set)
    if overlap:
        errors.append(f"Designer 同一控件同时注册并排除：{overlap}")
    unclassified = sorted(bound_set - registered_set - excluded_set)
    # 上游新增且成功绑定的类可以暂时尚未制作 Designer 包装/预览。
    # 它们不算无效状态：仍发布库，但在说明里明确列为未生成，不静默省略。
    missing_designer = [
        (name, excluded[name] if name in excluded else "尚未纳入 Designer 注册目录（新增绑定类，尚无预览包装）")
        for name in sorted(bound_set - registered_set)
    ]
    stale = sorted((registered_set | excluded_set) - bound_set)
    if stale:
        errors.append(f"Designer 清单指向不存在/未绑定的类：{stale}")
    if len(registered) != len(registered_set):
        errors.append("Designer 注册清单有重复类名")

    group_counts: dict[str, int] = {}
    for spec in specs:
        group_counts[spec.group] = group_counts.get(spec.group, 0) + 1
    version = shadcn.__version__
    if shadcn_designer.__version__ != version:
        errors.append(f"shadcn.__version__={version} 与 shadcn-designer={shadcn_designer.__version__} 不一致")
    installed_versions = {name: distribution(name).version for name in ("shadcn", "shadcn-designer")}
    if set(installed_versions.values()) != {version}:
        errors.append(f"安装元数据版本 {installed_versions} 与源码版本 {version} 不一致")

    return {
        "version": version,
        "exports": exports,
        "planned": planned,
        "bound": bound,
        "unbound": [(name, _unbound_reason(name, exports[name], set(planned))) for name in unbound],
        "registered": registered,
        "excluded": excluded,
        "missing_designer": missing_designer,
        "unclassified": unclassified,
        "group_counts": group_counts,
        "installed_versions": installed_versions,
        "native_file": str(Path(native.__file__).resolve()),
        "errors": errors,
    }


def check_isolated_install(version: str) -> list[str]:
    """在新建的发布验收 venv 中，确认导入的确实是刚安装的 wheel 而非 checkout。"""
    import shadcn
    import shadcn_designer
    from shadcn import bootstrap

    prefix = Path(sys.prefix).resolve()
    errors: list[str] = []
    for label, filename in (("shadcn", shadcn.__file__), ("shadcn_designer", shadcn_designer.__file__)):
        path = Path(filename).resolve()
        if not path.is_relative_to(prefix):
            errors.append(f"{label} 不是从验收虚拟环境导入：{path}（环境 {prefix}）")
    native_path = Path(bootstrap.load().__file__).resolve()
    native_prefix = prefix / "Lib" / "site-packages" / "shadcn" / "_native"
    if not native_path.is_relative_to(native_prefix):
        errors.append(f"原生绑定不是从已安装 shadcn 包的 _native 加载：{native_path}")
    versions = {name: distribution(name).version for name in ("shadcn", "shadcn-designer")}
    if set(versions.values()) != {version}:
        errors.append(f"验收环境安装的版本 {versions} 不是预期 {version}")
    return errors


def _artifact(path: Path) -> Artifact:
    if not path.is_file():
        raise FileNotFoundError(f"发布附件不存在：{path}")
    return Artifact(path=path, size=path.stat().st_size, sha256=sha256(path))


def _release_artifacts(root: Path, version: str) -> tuple[list[Artifact], list[str]]:
    """只收公开发布的库 wheel 与 Designer onefile；内部校验 wheel 不算附件。"""
    artifacts: list[Artifact] = []
    errors: list[str] = []
    libraries = list((root / "dist" / "pywheel").glob(f"shadcn-{version}-*.whl"))
    if len(libraries) == 1:
        artifacts.append(_artifact(libraries[0]))
    else:
        errors.append(f"应有唯一库 wheel（shadcn-{version}-*.whl），实际：{libraries!r}")
    try:
        artifacts.append(_artifact(root / "dist" / "designer" / "shadcn-designer.exe"))
    except FileNotFoundError as error:
        errors.append(str(error))
    return artifacts, errors


def _code_list(names: list[str]) -> str:
    return "、".join(f"`{name}`" for name in names) if names else "（无）"


def render_markdown(coverage: dict, artifacts: list[Artifact], *, upstream_sha: str, repo_commit: str, isolated: bool, generated_at: str | None = None) -> str:
    version = coverage["version"]
    stamp = generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = [
        f"# ShadcnWidgetTools v{version} / PySide6 绑定发布",
        "",
        f"- 上游子模块版本：`{version}`，提交 `{upstream_sha}`。",
        f"- 本仓库同步提交：`{repo_commit}`。",
        f"- 自动生成时间：{stamp}。",
        "- 本发布由 GitHub Actions 每日检查上游；只有覆盖校验、编译和回归测试通过才上传。",
        "",
        "## 发布附件",
        "",
        "| 附件 | 大小（字节） | SHA-256 |",
        "| --- | ---: | --- |",
    ]
    for item in artifacts:
        lines.append(f"| `{item.path.name}` | {item.size} | `{item.sha256}` |")
    lines += [
        "",
        "- `shadcn-*.whl`：Windows x64 / CPython 3.12 的 C++ 核心 + shiboken 绑定，内含三个原生文件。",
        "- `shadcn-designer.exe`：Windows x64 的 Nuitka onefile，内含最小 Qt Widgets Designer 与 PySide6 运行时；不要求系统再装 Python/PySide6。",
        "",
        "## Wheel：C++ 类绑定覆盖",
        "",
        f"- 安装头文件中带 `SHADCN_EXPORT` 的公开类：**{len(coverage["exports"])}** 个。",
        f"- 实际已绑定（已安装原生模块可用同名属性访问）：**{len(coverage["bound"])}** 个。",
        f"- 未绑定：**{len(coverage["unbound"])}** 个。",
        f"- 绑定生成器计划编译清单：{len(coverage["planned"])} 个；原生模块位置：`{coverage["native_file"]}`。",
        f"- 发布验收环境：`{sys.prefix}`" + ("（新建虚拟环境，从本次构建的 wheel 安装并导入；Designer wheel 只作内部验收，不发布）。" if isolated else "。"),
        "",
        "这是**类级**覆盖：只检查同名类能否被访问，没有逐项核对类里的每个成员函数、重载、参数、属性或信号是否已生成、可调用且行为一致；生成器默认跳过 `QLayout` 子类。",
        "",
        f"### 已绑定的 {len(coverage["bound"])} 个类",
        "",
        _code_list(coverage["bound"]),
        "",
        f"### 未绑定的 {len(coverage["unbound"])} 个类",
        "",
    ]
    if coverage["unbound"]:
        lines += ["| 上游类 | 原因 |", "| --- | --- |"]
        lines += [f"| `{name}` | {reason} |" for name, reason in coverage["unbound"]]
    else:
        lines.append("（无）")
    lines += [
        "",
        "## Designer：哪些类没有生成到 Qt Widgets Designer",
        "",
        f"- 已绑定且已进入 Designer 控件盒：**{len(coverage["registered"])}** 个。",
        f"- 已绑定但未生成到 Designer：**{len(coverage["missing_designer"])}** 个，原因如下。",
        f"- 其中明确不注册的现有控件：**{len(coverage["excluded"])}** 个；新增绑定但尚未登记/制作预览的控件：**{len(coverage["unclassified"])}** 个。",
        "",
        "> Designer 使用显式控件目录与包装类，不把一个已绑定类自动等同于可安全放置的预览控件。上游新增且成功绑定的类会自动进入 wheel 和此缺失清单，但不会由脚本擅自生成预览；工作流仍可发布库并如实标明尚未集成到 Designer。",
        "",
        "### 已注册分组统计",
        "",
        "| Designer 分组 | 数量 |",
        "| --- | ---: |",
    ]
    for group, count in coverage["group_counts"].items():
        lines.append(f"| {group} | {count} |")
    lines += [
        "",
        f"### 未生成到 Designer 的 {len(coverage["missing_designer"])} 个类",
        "",
        "| 已绑定类 | 未生成原因 |",
        "| --- | --- |",
    ]
    for name, reason in coverage["missing_designer"]:
        lines.append(f"| `{name}` | {reason} |")
    lines += [
        "",
        "## 发布门禁与测试边界",
        "",
        "- 构建门禁：用固定 Qt 6.10.1 / MSVC 从子模块 C++ 源码构建库与 shiboken 绑定；发布前运行自动化自检、版本一致性、顶层加载、生成绑定 API、回调适配、Designer 集成与包拆分回归，onefile 另跑隔离自检。",
        "- 产物：发布一个库 wheel 和 Designer onefile；Designer wheel 只作内部验收依赖，不随 Release 发布。在新建虚拟环境里从本次构建的 wheel 安装后生成此报告，确认不是从源码目录导入。",
        "- onefile：校验 x64 GUI PE、隔离宿主 Python/Qt/插件环境路径运行 `--shadcn-self-check`，并校验退出后清理临时解压目录。",
        "- 自动检查覆盖类和注册接口、uic 生成/实例化与打包完整性；不代替每个控件的真实 Designer 手工拖放验收或独立无 Python 机器测试。",
        "",
        f"覆盖校验：**{"通过" if not coverage["errors"] else "失败"}**。",
        "",
    ]
    if coverage["errors"]:
        lines += ["### 覆盖错误", ""] + [f"- {error}" for error in coverage["errors"]] + [""]
    return "\n".join(lines)


def _read_version(root: Path) -> str:
    with (root / "pyproject.toml").open("rb") as stream:
        return tomllib.load(stream)["project"]["version"]


def _git_head(root: Path, cwd: Path | None = None) -> str:
    import subprocess

    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cwd or root, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--header-dir", default=str(ROOT / "install" / "pyside610" / "include" / "ShadcnWidgetTools"))
    parser.add_argument("--classes-file", default=str(ROOT / "install" / "pyside610" / "classes.txt"))
    parser.add_argument("--upstream-sha", default=None, help="默认取 shadcnwidgettools 子模块 HEAD")
    parser.add_argument("--repo-commit", default=None, help="默认取当前仓库 HEAD")
    parser.add_argument("--output", default=str(ROOT / "build" / "release-info.md"))
    parser.add_argument("--require-installed", action="store_true", help="要求导入位于当前 sys.prefix 的已安装 wheel")
    parser.add_argument("--skip-artifacts", action="store_true", help="只检查覆盖并写报告，不要求 wheel/exe 已存在")
    args = parser.parse_args(argv)
    coverage = collect_coverage(Path(args.header_dir).resolve(), Path(args.classes_file).resolve())
    if args.require_installed:
        coverage["errors"] += check_isolated_install(coverage["version"])
    if args.classes_file and args.header_dir:
        planned_for_headers = set(class_list.scan([str(Path(args.header_dir).resolve())], class_list.DEFAULT_EXCLUDE))
        if planned_for_headers != set(coverage["planned"]):
            coverage["errors"].append("classes.txt 与当前头文件的生成器选择不一致；请用本次构建的类清单")

    artifacts: list[Artifact] = []
    if not args.skip_artifacts:
        version = coverage["version"]
        artifacts, artifact_errors = _release_artifacts(ROOT, version)
        coverage["errors"] += artifact_errors
    upstream_sha = args.upstream_sha or _git_head(ROOT, ROOT / "shadcnwidgettools")
    repo_commit = args.repo_commit or _git_head(ROOT)
    text = render_markdown(coverage, artifacts, upstream_sha=upstream_sha, repo_commit=repo_commit, isolated=args.require_installed)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8", newline="\n")
    print(f"发布覆盖：上游公开类 {len(coverage["exports"])}；已绑定 {len(coverage["bound"])}；未绑定 {len(coverage["unbound"])}；Designer 注册 {len(coverage["registered"])}；未生成 {len(coverage["excluded"])}")
    print(f"发布说明已写入：{output}")
    for error in coverage["errors"]:
        print(f"COVERAGE ERROR: {error}", file=sys.stderr)
    return 1 if coverage["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
