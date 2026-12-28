"""从示例的 .ts 译文生成 Python 侧翻译表。

C++ 示例用 qt_add_translations 把 ShadcnWidgetToolsExample_*.ts 编译成 .qm 并嵌入资源，再用
ShadI18n 安装；.qm 只在 tr() 上下文精确匹配时生效，而 Python 版页面里都是普通字符串字面量，
所以这里把「源串 → 译文」抽成 JSON 表，运行时由 shadcn_pyside/i18n.py 做替换。

用法：
    python scripts/gen_translations.py [--ts-dir DIR] [--out FILE]
默认读取 shadcnwidgettools/ShadcnWidgetToolsExample/i18n 下的 4 个 .ts，写到 src/shadcn_pyside/data/translations.json.gz
"""

from __future__ import annotations

import argparse
import gzip
import io
import json
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TS_DIR = os.path.normpath(os.path.join(HERE, "..", "shadcnwidgettools", "ShadcnWidgetToolsExample", "i18n"))
DEFAULT_OUT = os.path.normpath(os.path.join(HERE, "..", "src", "shadcn_pyside", "data", "translations.json.gz"))
PREFIX = "ShadcnWidgetToolsExample_"
LANGUAGES = ("en", "zh_TW", "ja", "ko")


def load_ts(path):
    """返回 {源串: 译文}，跳过 unfinished（未翻译）条目。"""
    table = {}
    for context in ET.parse(path).getroot().iter("context"):
        for message in context.iter("message"):
            source = message.find("source")
            translation = message.find("translation")
            if source is None or translation is None or source.text is None:
                continue
            text = "".join(translation.itertext())
            if translation.get("type") == "unfinished" or not text:
                continue
            table[source.text] = text
    return table


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成 PySide6 版界面的翻译表")
    parser.add_argument("--ts-dir", default=DEFAULT_TS_DIR)
    parser.add_argument("--out", default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    data = {}
    for language in LANGUAGES:
        path = os.path.join(args.ts_dir, PREFIX + language + ".ts")
        if not os.path.exists(path):
            print("missing:", path, file=sys.stderr)
            return 1
        data[language] = load_ts(path)

    payload = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    if args.out.endswith(".gz"):
        with gzip.GzipFile(args.out, "wb", mtime=0) as handle:
            handle.write(payload)
    else:
        with io.open(args.out, "wb") as handle:
            handle.write(payload)
    print("wrote %s: %d bytes (raw %d)" % (args.out, os.path.getsize(args.out), len(payload)))
    for language in LANGUAGES:
        print("  %s: %d entries" % (language, len(data[language])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
