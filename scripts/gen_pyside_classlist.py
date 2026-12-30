#!/usr/bin/env python3
"""扫描安装后的头文件目录，导出可绑定的类名清单（替代手写白名单，供 CI 使用）。

用法：
    python scripts/gen_pyside_classlist.py \
        --header-dir install/pyside610/include/ShadcnWidgetTools \
        --out install/pyside610/classes.txt \
        [--exclude-regex 'ShadLuaBinder|ShadLuaStack']

输出一行一个类名，可直接传给 shiboken 绑定工程：
    -DSHADCN_PY_CLASSES_FILE=<文件>
"""
import argparse
import json
import os
import re
import sys

CLASS_RE = re.compile(r"(?:class|struct)\s+SHADCN_(?:LUA_|MAP_)?EXPORT\s+(\w+)(?:\s*:\s*public\s+([\w:]+))?")

# 上游少数可选 API 是独立静态库，没有 SHADCN_EXPORT，也不会被 CMake 安装。
# 它们的启用选项、源码目录、库名和要绑定的类只在 optional_bindings.json 登记一次；
# 构建脚本和生成/审计脚本共用这份清单。仍只按清单里的类名识别，避免把私有
# 实现类或前向声明扫进来。
OPTIONAL_MANIFEST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                 "bindings", "pyside6", "optional_bindings.json")


def load_optional_bindings(path=OPTIONAL_MANIFEST):
    """Return validated optional-module entries from the shared manifest."""
    with open(path, encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data, dict) or data.get("schema") != 1 or not isinstance(data.get("modules"), list):
        raise ValueError("optional_bindings.json: expected schema 1 with a modules array")
    entries = []
    seen = set()
    for raw in data["modules"]:
        if not isinstance(raw, dict):
            raise ValueError("optional_bindings.json: each module must be an object")
        for key in ("cmake_option", "header_dir", "library"):
            if not isinstance(raw.get(key), str) or not raw[key]:
                raise ValueError("optional_bindings.json: missing string field %s" % key)
        if not re.fullmatch(r"[A-Za-z0-9_]+", raw["cmake_option"]):
            raise ValueError("optional_bindings.json: invalid cmake_option %r" % raw["cmake_option"])
        normalized = os.path.normpath(raw["header_dir"])
        if os.path.isabs(normalized) or normalized == ".." or normalized.startswith(".." + os.sep):
            raise ValueError("optional_bindings.json: header_dir must stay inside the upstream source tree")
        classes = raw.get("classes")
        if not isinstance(classes, list) or not classes or not all(isinstance(c, str) and re.fullmatch(r"\w+", c) for c in classes):
            raise ValueError("optional_bindings.json: classes must be a non-empty list of class names")
        duplicate = next((c for c in classes if c in seen), None)
        if duplicate:
            raise ValueError("optional_bindings.json: duplicate optional class %s" % duplicate)
        seen.update(classes)
        entries.append({**raw, "header_dir": normalized, "classes": tuple(classes)})
    return tuple(entries)


OPTIONAL_BINDINGS = load_optional_bindings()
OPTIONAL_CLASSES = tuple(name for entry in OPTIONAL_BINDINGS for name in entry["classes"])

# QLayout 子类自动跳过：shiboken 会为 addItem(QLayoutItem*)/itemAt()/takeAt() 生成
# addLayoutOwnership(...) 调用，而该助手只存在于 PySide6 自己的构建树（不随 SDK 分发），
# 编译失败；把它们 reject 掉又会让类变成「抽象类不可实例化」。
# Python 侧已有等价实现：src/shadcn/flow_layout.py
UNBINDABLE_BASES = {"QLayout"}

# 默认排除：只做 Lua/C++ 互操作内部细节，或对 Python 侧没有意义的类
DEFAULT_EXCLUDE = r"ShadLuaBinder|ShadLuaStack|ShadLuaRegistry|ShadMapVectorStyle"


def read_text(path):
    for enc in ("utf-8", "gb18030", "latin-1"):
        try:
            return open(path, encoding=enc).read()
        except UnicodeDecodeError:
            continue
    return ""


def scan(header_dirs, exclude):
    names = {}
    skipped = {}
    for header_dir in header_dirs:
        if not os.path.isdir(header_dir):
            sys.exit("头文件目录不存在: %s" % header_dir)
        for current, dirs, files in os.walk(header_dir):
            dirs.sort()
            for entry in sorted(files):
                if not entry.endswith(".h"):
                    continue
                text = read_text(os.path.join(current, entry))
                for name, base in CLASS_RE.findall(text):
                    if exclude and re.search(exclude, name):
                        continue
                    if base in UNBINDABLE_BASES:
                        skipped[name] = base
                        continue
                    names[name] = os.path.relpath(os.path.join(current, entry), header_dir)
                for name in OPTIONAL_CLASSES:
                    match = re.search(r"\bclass\s+" + re.escape(name) + r"\s*:\s*public\s+(\w+)", text)
                    if match and not (exclude and re.search(exclude, name)):
                        names[name] = os.path.relpath(os.path.join(current, entry), header_dir)
    if skipped:
        print("跳过 %d 个无法绑定的类（基类 %s）: %s"
              % (len(skipped), "/".join(sorted(UNBINDABLE_BASES)), ", ".join(sorted(skipped))),
              file=sys.stderr)
    return sorted(names)


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--header-dir", nargs="+", required=True, help="一个或多个头文件目录")
    parser.add_argument("--out", required=True, help="输出的类名清单文件")
    parser.add_argument("--exclude-regex", default=DEFAULT_EXCLUDE, help="按类名正则排除")
    parser.add_argument("--format", choices=("lines", "semicolon"), default="lines")
    args = parser.parse_args(argv)

    names = scan(args.header_dir, args.exclude_regex)
    if not names:
        sys.exit("没有扫描到任何 SHADCN_EXPORT 类，请检查 --header-dir")
    sep = "\n" if args.format == "lines" else ";"
    out_dir = os.path.dirname(os.path.abspath(args.out))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(sep.join(names) + ("\n" if args.format == "lines" else ""))
    print("扫描到 %d 个类 -> %s" % (len(names), args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
