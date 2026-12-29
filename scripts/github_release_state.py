#!/usr/bin/env python3
"""查询当前版本对应的 GitHub Release 是否已发布，供发布自动化决策。"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


class GitHubReleaseError(RuntimeError):
    """无法确认 Release 状态；不能把这个错误当作缺失并触发重编。"""


def release_exists(
    repository: str,
    tag: str,
    token: str,
    *,
    api_url: str = "https://api.github.com",
    opener=urlopen,
    timeout: float = 30,
) -> bool:
    """已发布的同 tag Release 返回 True，明确 HTTP 404 才返回 False。"""
    if not repository or repository.count("/") != 1:
        raise GitHubReleaseError(f"无效的 GitHub 仓库名：{repository!r}")
    if not tag:
        raise GitHubReleaseError("Release tag 不能为空")
    if not token:
        raise GitHubReleaseError("缺少 GitHub token，无法查询 Release")
    url = f"{api_url.rstrip('/')}/repos/{repository}/releases/tags/{quote(tag, safe='')}"
    request = Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "shadcn-release-automation",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with opener(request, timeout=timeout) as response:
            payload = json.loads(response.read())
    except HTTPError as exc:
        if exc.code == 404:
            return False
        raise GitHubReleaseError(f"查询 GitHub Release {tag} 失败：HTTP {exc.code} {exc.reason}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise GitHubReleaseError(f"查询 GitHub Release {tag} 失败：{exc}") from exc
    except (ValueError, UnicodeDecodeError) as exc:
        raise GitHubReleaseError(f"GitHub Release {tag} 的响应不是有效 JSON：{exc}") from exc
    if not isinstance(payload, dict) or payload.get("tag_name") != tag:
        raise GitHubReleaseError(f"GitHub Release 查询响应与请求的 tag 不一致：期望 {tag!r}")
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True, help="owner/name")
    parser.add_argument("--tag", required=True, help="例如 v1.8.6")
    parser.add_argument("--token", help="GitHub token；也可通过 GH_TOKEN 或 GITHUB_TOKEN 传入")
    parser.add_argument("--github-output", type=Path, help="将 exists=true/false 追加到 GITHUB_OUTPUT")
    args = parser.parse_args(argv)
    token = args.token or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    api_url = os.environ.get("GITHUB_API_URL") or "https://api.github.com"
    try:
        exists = release_exists(args.repository, args.tag, token or "", api_url=api_url)
    except GitHubReleaseError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.github_output is not None:
        with args.github_output.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(f"exists={str(exists).lower()}\n")
    print(f"GitHub Release {args.tag}：{'已存在' if exists else '不存在'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
