
"""shadcn-designer 独立工作区包的纯 Python PEP 517 后端。

只服务于 designer/pyproject.toml。它是可选工具，不属于 shadcn wheel。
editable 安装放一个指向 designer/ 的 .pth 和 shadcn-designer 控制台入口，
因此 `uv run shadcn-designer` 直接从仓库启动 Qt Widgets Designer。
"""
from __future__ import annotations

import base64
import hashlib
import tarfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
GENERATOR = "shadcn-designer-build-backend 1.0"
SKIP_TOP_LEVEL = {"pyproject.toml", "build_backend.py"}


def _project() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]


def _dist_name() -> str:
    return _project()["name"].replace("-", "_")


def _dist_info() -> str:
    return f"{_dist_name()}-{_project()['version']}.dist-info"


def _metadata_text() -> str:
    proj = _project()
    lines = ["Metadata-Version: 2.3", f"Name: {proj['name']}", f"Version: {proj['version']}"]
    if proj.get("description"):
        lines.append(f"Summary: {proj['description']}")
    if proj.get("requires-python"):
        lines.append(f"Requires-Python: {proj['requires-python']}")
    lines.extend(f"Requires-Dist: {dep}" for dep in proj.get("dependencies") or [])
    return "\n".join(lines) + "\n"


def _entry_points_text() -> str:
    scripts = _project().get("scripts") or {}
    if not scripts:
        return ""
    return "[console_scripts]\n" + "".join(f"{name} = {target}\n" for name, target in scripts.items())


def _metadata_entries(tag: str) -> list:
    entries = [
        (f"{_dist_info()}/METADATA", _metadata_text().encode("utf-8")),
        (
            f"{_dist_info()}/WHEEL",
            (
                "Wheel-Version: 1.0\n"
                f"Generator: {GENERATOR}\n"
                "Root-Is-Purelib: true\n"
                f"Tag: {tag}\n"
            ).encode("utf-8"),
        ),
    ]
    points = _entry_points_text()
    if points:
        entries.append((f"{_dist_info()}/entry_points.txt", points.encode("utf-8")))
    return entries


def _source_files() -> list:
    files = []
    for path in sorted(ROOT.rglob("*")):
        if path.is_dir():
            continue
        rel = path.relative_to(ROOT)
        if "__pycache__" in rel.parts or path.suffix == ".pyc":
            continue
        if len(rel.parts) == 1 and rel.name in SKIP_TOP_LEVEL:
            continue
        files.append((rel, path))
    return files


def _write_wheel(wheel_directory, entries: list) -> str:
    version = _project()["version"]
    filename = f"{_dist_name()}-{version}-py3-none-any.whl"
    out_dir = Path(wheel_directory)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    with zipfile.ZipFile(out_dir / filename, "w", zipfile.ZIP_DEFLATED) as zf:
        for arcname, data in entries:
            zf.writestr(arcname, data)
            digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
            rows.append(f"{arcname},sha256={digest},{len(data)}")
        rows.append(f"{_dist_info()}/RECORD,,")
        zf.writestr(f"{_dist_info()}/RECORD", "\n".join(rows) + "\n")
    return filename


def get_requires_for_build_wheel(config_settings=None):
    return []


def get_requires_for_build_editable(config_settings=None):
    return []


def get_requires_for_build_sdist(config_settings=None):
    return []


def prepare_metadata_for_build_wheel(metadata_directory, config_settings=None):
    target = Path(metadata_directory) / _dist_info()
    target.mkdir(parents=True, exist_ok=True)
    for arcname, data in _metadata_entries("py3-none-any"):
        (target / arcname.split("/")[-1]).write_bytes(data)
    return _dist_info()


def prepare_metadata_for_build_editable(metadata_directory, config_settings=None):
    return prepare_metadata_for_build_wheel(metadata_directory, config_settings)


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    entries = [
        (rel.as_posix(), path.read_bytes())
        for rel, path in _source_files()
    ]
    entries.extend(_metadata_entries("py3-none-any"))
    return _write_wheel(wheel_directory, entries)


def build_editable(wheel_directory, config_settings=None, metadata_directory=None):
    entries = [(f"{_dist_name()}_editable.pth", f"{ROOT.as_posix()}\n".encode("utf-8"))]
    entries.extend(_metadata_entries("py3-none-any"))
    return _write_wheel(wheel_directory, entries)


def build_sdist(sdist_directory, config_settings=None):
    base = f"{_dist_name()}-{_project()['version']}"
    filename = f"{base}.tar.gz"
    out_dir = Path(sdist_directory)
    out_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out_dir / filename, "w:gz") as tf:
        tf.add(ROOT / "pyproject.toml", arcname=f"{base}/pyproject.toml", recursive=False)
        tf.add(ROOT / "build_backend.py", arcname=f"{base}/build_backend.py", recursive=False)
        for rel, path in _source_files():
            tf.add(path, arcname=f"{base}/{rel.as_posix()}", recursive=False)
    return filename
