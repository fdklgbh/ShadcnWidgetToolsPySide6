#!/usr/bin/env python3
"""决定上游每日检查应做什么：新版本才编译；同版本只跟踪子模块；无变化结束。"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from sync_upstream_version import VERSION_RE


@dataclass(frozen=True)
class UpstreamPlan:
    mode: str
    build: bool
    update_version: bool
    update_submodule: bool
    reason: str


def _version_tuple(value: str) -> tuple[int, ...]:
    if not VERSION_RE.fullmatch(value):
        raise ValueError(f"版本号必须是点分数字：{value!r}")
    return tuple(int(part) for part in value.split("."))


def plan_upstream_update(
    current_version: str,
    upstream_version: str,
    pinned_sha: str,
    upstream_sha: str,
) -> UpstreamPlan:
    """只按已同步的版本判断编译；同版本 SHA 变化不重新编译。"""
    current = _version_tuple(current_version)
    upstream = _version_tuple(upstream_version)
    if upstream > current:
        return UpstreamPlan("build-new-version", True, True, False, "上游新版本：同步版本与 gitlink，然后编译并发布")
    if upstream == current:
        if pinned_sha.strip().lower() != upstream_sha.strip().lower():
            return UpstreamPlan("update-submodule-only", False, False, True, "版本未变但子模块上游有新提交：只更新子模块，不编译")
        return UpstreamPlan("up-to-date", False, False, False, "版本和子模块均无更新：结束")
    return UpstreamPlan("skip-local-newer", False, False, False, "本地版本高于上游：不降级、不更新、不编译")


def _write_lines(path: Path, lines: list[str]) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.writelines(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", required=True)
    parser.add_argument("--upstream", required=True)
    parser.add_argument("--pinned-sha", required=True, help="当前默认分支固定的子模块 gitlink")
    parser.add_argument("--upstream-sha", required=True, help="刚刚从上游 main 取到的提交")
    parser.add_argument("--github-output", type=Path, help="将步骤输出追加到 GITHUB_OUTPUT")
    parser.add_argument("--summary", type=Path, help="将决策摘要追加到 GITHUB_STEP_SUMMARY")
    args = parser.parse_args(argv)
    plan = plan_upstream_update(
        args.current,
        args.upstream,
        args.pinned_sha,
        args.upstream_sha,
    )
    if args.github_output is not None:
        _write_lines(args.github_output, [
            f"mode={plan.mode}\n",
            f"reason={plan.reason}\n",
            f"build={str(plan.build).lower()}\n",
            f"update_version={str(plan.update_version).lower()}\n",
            f"update_submodule={str(plan.update_submodule).lower()}\n",
        ])
    if args.summary is not None:
        _write_lines(args.summary, [
            "### Upstream release check\n",
            "\n",
            "| 项目 | 值 |\n",
            "| --- | --- |\n",
            f"| 当前版本 | `{args.current}` |\n",
            f"| 上游版本 | `{args.upstream}` |\n",
            f"| 当前子模块 SHA | `{args.pinned_sha}` |\n",
            f"| 上游 main SHA | `{args.upstream_sha}` |\n",
            f"| 决策 | `{plan.mode}` |\n",
            "\n",
            f"{plan.reason}。\n",
        ])
    print(f"mode={plan.mode}; build={str(plan.build).lower()}; update_version={str(plan.update_version).lower()}; update_submodule={str(plan.update_submodule).lower()}; {plan.reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
