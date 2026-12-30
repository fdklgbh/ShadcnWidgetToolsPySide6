#!/usr/bin/env python3
"""为 ShadcnWidgetTools 生成 shiboken6 绑定所需的 global.h 与 typesystem XML。

用法示例：
    python scripts/gen_pyside_typesystem.py \
        --header-dir install/pyside610/include/ShadcnWidgetTools \
        --classes ShadTheme ShadButton ShadCard ShadBadge ShadLabel ShadSwitch \
        --out-dir build/pyside-binding/gen

脚本会：
 1. 扫描头文件目录，建立「类名 -> 头文件」索引；
 2. 从 ShadDef.h 中抽取所有 Q_NAMESPACE_EXPORT 命名空间及其枚举（Python 侧以 enum 形式暴露）；
 3. 为「参数是 QWidget* 的 set 方法」（setCentralWidget / setTitleBarWidget / setHeaderAction 等）
    生成 parent owner="true" 规则，避免 Python 对象被 GC 后控件从界面上消失；
 4. 输出 global.h（shiboken 解析入口）与 typesystem_shadcnwidgettools.xml。
"""
import argparse
import io
import os
import re
import sys

from gen_pyside_classlist import OPTIONAL_CLASSES

ENCODINGS = ("utf-8", "gb18030", "latin-1")

CLASS_RE = re.compile(r"(?:class|struct)\s+SHADCN_EXPORT\s+(\w+)\s*(?::\s*public\s+([\w:]+))?")
NAMESPACE_RE = re.compile(r"namespace\s+(\w+)\s*\{\s*Q_NAMESPACE_EXPORT")
ENUM_RE = re.compile(r"enum\s+(\w+)\s*\{")
FLAGS_RE = re.compile(r"Q_DECLARE_FLAGS")
METHOD_RE = re.compile(r"void\s+(set\w+)\s*\(([^;{]*)\)\s*(?:override\s*)?;")
# 普通结构体（没有 SHADCN_EXPORT）：作为参数/返回值/信号参数出现的 POD，需声明为 value-type
STRUCT_RE = re.compile(r"^struct\s+(\w+)\s*(?=\{|\n\s*\{)", re.M)

# ShadIconType.h 是脚本生成的普通命名空间（没有 Q_NAMESPACE_EXPORT），含 2000+ Lucide 图标。
# 全部绑进 Python 会让 shiboken 生成巨大的 wrapper，这里只暴露常用子集。
ICON_NS_FILE = "ShadIconType.h"
ICON_SUBSET = """None Home House LayoutDashboard LayoutGrid Layers Component Puzzle Boxes Grid2x2 List Table Table2
Columns3 Rows3 SidebarPanel Square SquareDashed Circle CircleDot CircleCheck CircleAlert CircleHelp CircleX
Check CheckCheck X Plus Minus Trash Trash2 Pencil PenLine Eraser Copy Clipboard ClipboardPaste Download Upload
Share2 ExternalLink Link Link2 Search Filter ListFilter SlidersHorizontal Settings Settings2 Wrench Hammer Cog
User Users UserPlus UserRound Contacts IdCard Mail MessageSquare MessageCircle Send Inbox Bell BellRing
ChevronDown ChevronRight ChevronLeft ChevronUp ChevronsUpDown ChevronsRight ChevronsLeft ArrowRight ArrowLeft
ArrowUp ArrowDown ArrowUpRight ArrowDownRight CornerDownRight MoveRight
Moon Sun Monitor Smartphone Palette Paintbrush Brush Type Bold Italic Underline AlignLeft AlignCenter
Star StarHalf Heart Bookmark Flag Tag Tags Sparkles Zap Flame Rocket Award Trophy Medal Target
Calendar CalendarDays Clock History Timer AlarmClock Hourglass
File FileText FileCode FileJson Folder FolderOpen FolderPlus Archive Save Printer Paperclip
Image Images Camera Video Music Mic Play Pause SkipForward Volume2 Headphones
ChartLine ChartArea ChartBar ChartColumn ChartColumnBig ChartPie ChartNoAxesColumn TrendingUp TrendingDown
Activity Gauge Radar Sigma Percent Calculator Infininity Infinity
Lock Unlock LockKeyhole KeyRound Shield ShieldCheck ShieldAlert Eye EyeOff Fingerprint ScanFace
Power LogOut LogIn RefreshCw RefreshCcw LoaderCircle Loader Ellipsis EllipsisVertical EllipsisHorizontal
Globe Languages Map MapPin Navigation Phone Wifi Bluetooth BatteryFull Cpu HardDrive Database Server Cloud
Code CodeXml Braces Terminal Command Keyboard Hash Bug GitBranch GitCommit Github Sparkle Wand2 Wand
Bot Brain CircuitBoard Microchip ScanLine QrCode Barcode
ShoppingCart ShoppingBag CreditCard Wallet Banknote Receipt PiggyBank Landmark Coins DollarSign Euro
Package PackageCheck Box Truck Car Plane Train Bike Map
Building Building2 Store Factory Warehouse Briefcase Presentation GraduationCap School BookOpen Library
NotebookPen NotebookText Newspaper Rss AtSign Hash Lock2 Hourglass Timer2
CircleSlash Ban Info TriangleAlert AlertCircle AlertTriangle AlertOctagon OctagonAlert LoaderPinwheel
Sunrise Sunset CloudSun CloudRain Umbrella Snowflake Wind Droplet Waves
Coffee Beer Utensils Pizza Cake Cookie Apple Cherry Grape
Lightbulb LightbulbOff Lamp FanAir AirVent Recycle Leaf TreePine Flower2 Sprout
Hand HeartHandshake HelpingHand ThumbsUp ThumbsDown Smile Frown Meh Angry Laugh Annoyed
BadgeCheck BadgeAlert BadgeInfo BadgeX Award2 Ribbon Rosette Footprints"""
PLAIN_NS_RE = re.compile(r"namespace\s+(\w+)\s*\{\s*enum\s+(\w+)\s*:\s*unsigned\s+int\s*\{")


def read_text(path: str) -> str:
    raw = open(path, "rb").read()
    for enc in ENCODINGS:
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", "replace")


def _header_path(header_dirs, filename):
    """定位公共头文件；--header-dir 可以带一个或多个可选的额外源码目录。"""
    dirs = [header_dirs] if isinstance(header_dirs, str) else header_dirs
    for directory in dirs:
        path = os.path.join(directory, filename)
        if os.path.isfile(path):
            return path
    return os.path.join(dirs[0], filename)


def index_headers(header_dirs):
    classes = {}
    dirs = [header_dirs] if isinstance(header_dirs, str) else header_dirs
    for header_dir in dirs:
        for name in sorted(os.listdir(header_dir)):
            if not name.endswith(".h"):
                continue
            text = read_text(os.path.join(header_dir, name))
            for cls, base in CLASS_RE.findall(text):
                classes[cls] = (name, base)
            # optional_bindings.json 登记的可选类没有 SHADCN_EXPORT；只识别清单里的真实定义。
            for cls in OPTIONAL_CLASSES:
                match = re.search(r"\bclass\s+" + re.escape(cls) + r"\s*:\s*public\s+(\w+)", text)
                if match:
                    classes[cls] = (name, match.group(1))
    return classes


def parse_namespaces(shaddef_path: str):
    """返回 [(namespace, [(enum, flags 或 None), ...]), ...]。

    带 Q_DECLARE_FLAGS(Flags, Enum) 的枚举标记出对应的 QFlags 类型名，
    输出时写成 <enum-type name="Enum" flags="Flags"/> —— 这样 shiboken 才能转换
    QFlags<Enum> 参数（如 setButtonFlags），否则用这些类型的函数会被整体跳过。
    """
    text = read_text(shaddef_path)
    result = []
    for match in NAMESPACE_RE.finditer(text):
        ns = match.group(1)
        start = match.end()
        nxt = text.find("namespace ", start)
        block = text[start:] if nxt == -1 else text[start:nxt]
        enums = []
        for enum_match in ENUM_RE.finditer(block):
            enum_name = enum_match.group(1)
            body_start = enum_match.end()
            body_end = block.find("};", body_start)
            tail = block[body_end:body_end + 300] if body_end != -1 else ""
            flags_match = re.search(
                r"Q_DECLARE_FLAGS\s*\(\s*(\w+)\s*,\s*" + re.escape(enum_name) + r"\s*\)", tail
            )
            enums.append((enum_name, flags_match.group(1) if flags_match else None))
        if enums:
            result.append((ns, enums))
    return result


def parse_icon_namespace(header_dir):
    """解析 ShadIconType.h（普通命名空间 + enum IconName : unsigned int），返回只含常用图标的子集。"""
    path = os.path.join(header_dir, ICON_NS_FILE)
    if not os.path.exists(path):
        return None
    text = read_text(path)
    match = PLAIN_NS_RE.search(text)
    if not match:
        return None
    ns, enum_name = match.group(1), match.group(2)
    members = re.findall(r"^\s*(\w+)\s*=\s*0x", text[match.end():], re.M)
    # shiboken 6 的 typesystem 不支持 <enum-value>（会报 Unknown tag name），只能整枚举绑定，
    # 所以这里只返回命名空间/枚举名与该枚举的成员数量（2191 个 Lucide 图标）。
    return ns, enum_name, len(members)


def discover_structs(header_dir, class_names, classes):
    """收集被绑定类的头文件里声明的普通结构体（POD），它们要作为 value-type 绑定。

    否则 shiboken 会直接跳过使用这些类型的函数（如 ShadCandlestickChart::setCandles、
    ShadPasskey::registerCredential）以及带这类参数的信号，Python 侧表现为「点了没反应」。
    """
    found = set()
    for cls in class_names:
        header = classes[cls][0]
        text = read_text(_header_path(header_dir, header))
        found.update(STRUCT_RE.findall(text))
    return sorted(found)


def widget_class_set(classes):
    """由「类名 -> 基类」索引推导出全部 QWidget 派生类（含 Qt 自带 *Widget）。"""
    widgets = {"QWidget"}
    changed = True
    while changed:
        changed = False
        for cls, (_hdr, base) in classes.items():
            if cls in widgets or not base:
                continue
            base_last = base.split("::")[-1]
            if base_last in widgets or re.match(r"^Q\w*Widget$", base_last):
                widgets.add(cls)
                changed = True
    return widgets


def _is_widget_type(param_text, widgets):
    """判断一个参数声明（可能带参数名，如 'QWidget* widget'）是否为指向控件的裸指针。"""
    star = param_text.rfind("*")
    if star == -1:
        return False
    base = param_text[:star].replace("const", " ").strip()
    last = base.split("::")[-1].strip()
    return last in widgets or bool(re.match(r"^Q\w*Widget$", last))


def _strip_param_name(param):
    """去掉声明里的参数名：'QWidget* widget' -> 'QWidget*'，'int height' -> 'int'。"""
    m = re.match(r"^(.*?)(\w+)$", param)
    if not m:
        return param
    head = m.group(1)
    if head and head[-1] in " *&":
        return head.strip()
    return param


def _xml_attr(value: str) -> str:
    """转义 XML 属性值（'&' 必须写成 '&amp;'，否则 shiboken 解析签名报错）"""
    return (value.replace("&", "&amp;")
                 .replace("<", "&lt;")
                 .replace(">", "&gt;")
                 .replace('"', "&quot;"))


def _normalize_signature(name, params_text):
    parts = []
    for raw in params_text.split(","):
        p = re.sub(r"\s+", " ", raw).strip()
        if not p or p == "void":
            continue
        p = p.replace(" &", "&").replace(" *", "*").replace("* ", "*")
        parts.append(_strip_param_name(p))
    return "%s(%s)" % (name, ",".join(parts))


def parse_ownership_rules(header_dir, class_names, classes, widgets):
    """找出「参数指向 QWidget 的 set 方法」，这些参数由 C++ 侧接管所有权（Qt 惯例）。

    返回 {类名: [(签名, [参数序号, ...]), ...]}。不声明 define-ownership owner="c++" 时，
    shiboken 认为 Python 拥有该对象，Python 变量离开作用域就被析构 —— 表现为
    setCentralWidget 之后内容区空白、getCentralWidget() 返回 None。
    """
    rules = {}
    for cls in class_names:
        header = classes[cls][0]
        text = read_text(_header_path(header_dir, header))
        decl = re.search(r"class\s+SHADCN_EXPORT\s+%s\b" % re.escape(cls), text)
        if not decl:
            continue
        body = text[decl.end():]
        nxt = body.find("class SHADCN_EXPORT")
        if nxt != -1:
            body = body[:nxt]
        for match in METHOD_RE.finditer(body):
            name, params_text = match.group(1), match.group(2)
            indexes = []
            for i, raw in enumerate(params_text.split(","), start=1):
                p = raw.strip()
                if _is_widget_type(p, widgets):
                    indexes.append(i)
            if indexes:
                rules.setdefault(cls, []).append((_normalize_signature(name, params_text), indexes))
    return rules


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--header-dir", required=True, help="安装后的头文件目录")
    parser.add_argument("--extra-header-dir", action="append", default=[],
                        help="可选的头文件源码目录（例如未安装的 ShadSingleInstance.h）；可重复")
    parser.add_argument("--classes", nargs="*", default=[], help="要暴露的类名")
    parser.add_argument("--classes-file", default=None,
                        help="从文件读类名（每行一个或分号分隔），由 gen_pyside_classlist.py 生成")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--package", default="ShadcnWidgetTools")
    args = parser.parse_args(argv)

    if args.classes_file:
        raw = io.open(args.classes_file, encoding="utf-8").read()
        args.classes = [c.strip() for c in raw.replace(";", "\n").splitlines() if c.strip()]
    if not args.classes:
        sys.exit("必须给出 --classes 或 --classes-file")
    args.classes = sorted(set(args.classes))

    header_dirs = [args.header_dir, *args.extra_header_dir]
    classes = index_headers(header_dirs)
    missing = [c for c in args.classes if c not in classes]
    if missing:
        sys.exit("未在头文件中找到这些类: %s" % ", ".join(missing))

    shaddef = os.path.join(args.header_dir, "ShadDef.h")
    namespaces = parse_namespaces(shaddef) if os.path.exists(shaddef) else []
    icons = parse_icon_namespace(args.header_dir)
    if icons:
        print("图标: %s::%s 绑定 %d 个枚举值" % (icons[0], icons[1], icons[2]))
    widgets = widget_class_set(classes)
    structs = discover_structs(header_dirs, args.classes, classes)
    ownership = parse_ownership_rules(header_dirs, args.classes, classes, widgets)

    os.makedirs(args.out_dir, exist_ok=True)

    # --- global.h ---
    headers = sorted({classes[c][0] for c in args.classes})
    lines = [
        "#ifndef SHADCN_PYSIDE_GLOBAL_H",
        "#define SHADCN_PYSIDE_GLOBAL_H",
        "",
        "// 由 scripts/gen_pyside_typesystem.py 自动生成，请勿手工修改。",
        "#include <QtCore/QObject>",
        "#include <QtCore/QString>",
        "#include <QtGui/QColor>",
        "#include <QtWidgets/QWidget>",
        "",
        '#include "ShadDef.h"',
    ]
    if icons:
        lines.append('#include "%s"' % ICON_NS_FILE)
    lines += ['#include "%s"' % h for h in headers if h not in ("ShadDef.h", ICON_NS_FILE)]
    lines += ["", "#endif // SHADCN_PYSIDE_GLOBAL_H", ""]
    global_h = os.path.join(args.out_dir, "global.h")
    with open(global_h, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    # --- typesystem ---
    ts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<typesystem package="%s">' % args.package,
        '    <load-typesystem name="typesystem_core.xml" generate="no"/>',
        '    <load-typesystem name="typesystem_gui.xml" generate="no"/>',
        '    <load-typesystem name="typesystem_widgets.xml" generate="no"/>',
        '    <load-typesystem name="typesystem_svg.xml" generate="no"/>',
        "",
        "    <!-- 枚举命名空间（Q_NAMESPACE_EXPORT + Q_ENUM_NS） -->",
    ]
    for ns, enums in namespaces:
        ts.append('    <namespace-type name="%s">' % ns)
        for enum_name, flags_name in enums:
            if flags_name:
                ts.append(
                    '        <enum-type name="%s" python-type="IntFlag" flags="%s"/>'
                    % (enum_name, flags_name)
                )
            else:
                ts.append('        <enum-type name="%s"/>' % enum_name)
        ts.append("    </namespace-type>")
    if icons:
        ts.append("")
        ts.append("    <!-- 图标枚举（ShadIconType.h 里是普通命名空间，没有 Q_NAMESPACE_EXPORT） -->")
        ts.append('    <namespace-type name="%s">' % icons[0])
        ts.append('        <enum-type name="%s"/>' % icons[1])
        ts.append("    </namespace-type>")
    if structs:
        ts.append("")
        ts.append("    <!-- 值类型（头文件里声明的 POD 结构体） -->")
        for struct in structs:
            ts.append('    <value-type name="%s"/>' % struct)
    ts += ["", "    <!-- 控件 -->"]
    for cls in args.classes:
        if not classes[cls][1]:
            # 没有基类的纯静态工具类（如 ShadIcon）：QObject 层没法表达，按 value-type 暴露静态方法
            ts.append('    <value-type name="%s"/>' % cls)
            continue
        cls_rules = ownership.get(cls, [])
        if not cls_rules:
            ts.append('    <object-type name="%s"/>' % cls)
            continue
        ts.append('    <object-type name="%s">' % cls)
        for signature, indexes in cls_rules:
            ts.append('        <modify-function signature="%s">' % _xml_attr(signature))
            for idx in indexes:
                ts.append('            <modify-argument index="%d">' % idx)
                ts.append('                <define-ownership owner="c++"/>')
                ts.append("            </modify-argument>")
            ts.append("        </modify-function>")
        ts.append("    </object-type>")
    ts += ["</typesystem>", ""]
    ts_path = os.path.join(args.out_dir, "typesystem_%s.xml" % args.package.lower())
    with open(ts_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(ts))

    print("写入: %s" % global_h)
    print("写入: %s" % ts_path)
    print("值类型: %d (%s)" % (len(structs), " ".join(structs)))
    print("类: %d，枚举命名空间: %d，所有权规则: %d 个类"
          % (len(args.classes), len(namespaces), len(ownership)))


if __name__ == "__main__":
    main(sys.argv[1:])
