"""实验性 C++ 示例页 -> Python 页面转译器（仅支持受控子集）。

用途：验证示例层“迁移”里哪些部分可以由确定性脚本产出。
不做的部分：完整 C++ 解析、任意 Qt API/信号重载、Q_OBJECT/成员/头文件、
示例层辅助类，以及 Python 侧的保活/所有权/对话框生命周期处理。

2026-12-25 的实测基线：111 个示例页中 3 个可完整生成（CheckboxPage、
BadgePage、SwitchPage），生成文件与手写页逐像素一致；其余 108 个页面的
首个未覆盖构造会给出文件行列和原因。详见 docs/migration-trial.md。
当前仅接受单行构造函数签名为 ClassName::ClassName(QWidget* parent) 的页面；
if/for/while/switch/return（构造函数顶层）等未支持语法会明确报错。
输出写入指定 -o 路径或标准输出，不会覆盖页面库文件或注册表。
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path


class MigrationUnsupported(Exception):
    """源码使用了这个原型尚未覆盖的 C++/Qt 构造。"""


@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    line: int
    col: int

    def where(self) -> str:
        return f"{self.line}:{self.col} {self.text!r}"


TOKEN_RE = re.compile(
    r"""
    (?P<ws>[ \t\r\n]+)
  | (?P<linecomment>//[^\n]*)
  | (?P<blockcomment>/\*.*?\*/)
  | (?P<string>(?:u8|u|U|L)?"(?:\\.|[^"\\])*")
  | (?P<char>'(?:\\.|[^'\\])*')
  | (?P<number>0[xX][0-9A-Fa-f]+|(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?[fFlLuU]*)
  | (?P<id>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>::|->|\+\+|--|==|!=|<=|>=|&&|\|\||<<|>>|\+=|-=|\*=|/=|%=|&=|\|=|\^=)
  | (?P<punct>[{}()\[\];,.?:*&+\-/%<>!=~|^])
    """,
    re.X | re.S,
)

HEADER_RE = re.compile(
    r"\b(?P<name>[A-Za-z_][A-Za-z0-9_]*)::(?P=name)\s*\(\s*QWidget\s*\*\s*parent\s*\)"
)

# 只列出本次试点实际遇到的 Qt 枚举。未知枚举不会被猜测成 Python 名字。
QT_ENUMS = {
    "PartiallyChecked": "Qt.CheckState.PartiallyChecked",
    "Checked": "Qt.CheckState.Checked",
    "Unchecked": "Qt.CheckState.Unchecked",
    "AlignLeft": "Qt.AlignmentFlag.AlignLeft",
    "AlignRight": "Qt.AlignmentFlag.AlignRight",
    "AlignCenter": "Qt.AlignmentFlag.AlignCenter",
    "AlignTop": "Qt.AlignmentFlag.AlignTop",
    "AlignVCenter": "Qt.AlignmentFlag.AlignVCenter",
    "AlignBottom": "Qt.AlignmentFlag.AlignBottom",
}
PAGE_METHODS = {
    "addSection": "add_section",
    "addRow": "add_row",
    "addItem": "add_item",
    "addStretchItem": "add_stretch_item",
    "addDescriptionWidget": "add_description_widget",
}
CONTROL_WORDS = {"if", "for", "while", "do", "switch", "try", "throw", "break", "continue"}


def tokenize(source: str) -> list[Token]:
    tokens: list[Token] = []
    pos = 0
    line = 1
    line_start = 0
    while pos < len(source):
        m = TOKEN_RE.match(source, pos)
        if not m:
            raise MigrationUnsupported(f"{line}:{pos - line_start + 1} 无法识别 {source[pos]!r}")
        kind = m.lastgroup
        text = m.group()
        if kind in {"ws", "linecomment", "blockcomment"}:
            pass
        elif kind == "char":
            raise MigrationUnsupported(f"{line}:{pos - line_start + 1} 不支持字符字面量 {text}")
        elif kind == "punct":
            kind = "punct"
        else:
            kind = kind or "punct"
        if kind not in {"ws", "linecomment", "blockcomment"}:
            tokens.append(Token(kind, text, line, pos - line_start + 1))
        newlines = text.count("\n")
        if newlines:
            line += newlines
            line_start = pos + text.rfind("\n") + 1
        pos = m.end()
    return tokens


# ---------------- 表达式 ----------------
@dataclass
class Literal:
    value: object


@dataclass
class Name:
    value: str


@dataclass
class This:
    pass


@dataclass
class Qualified:
    scope: str
    name: str


@dataclass
class Attribute:
    obj: object
    name: str


@dataclass
class Call:
    callee: object
    args: list


@dataclass
class New:
    type_name: str
    args: list


@dataclass
class ListInit:
    items: list


@dataclass
class Unary:
    op: str
    operand: object


@dataclass
class Binary:
    op: str
    left: object
    right: object


@dataclass
class Ternary:
    cond: object
    yes: object
    no: object


@dataclass
class Lambda:
    captures: list[str]
    params: list[str]
    body: list


@dataclass
class SignalRef:
    class_name: str
    signal: str


# ---------------- 语句 ----------------
@dataclass
class Decl:
    type_name: str
    var_name: str
    expr: object


@dataclass
class ExprStmt:
    expr: object


@dataclass
class Return:
    expr: object


@dataclass
class Constructor:
    class_name: str
    title: str
    description: str
    body: list
    uses_parent: bool


PRECEDENCE = {
    "||": 1, "&&": 2, "|": 3, "^": 4, "&": 5,
    "==": 6, "!=": 6,
    "<": 7, ">": 7, "<=": 7, ">=": 7,
    "+": 8, "-": 8,
    "*": 9, "/": 9, "%": 9,
}


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset: int = 0) -> Token | None:
        at = self.pos + offset
        return self.tokens[at] if at < len(self.tokens) else None

    def next(self) -> Token:
        tok = self.peek()
        if tok is None:
            last = self.tokens[-1] if self.tokens else None
            where = f"（上一记号 {last.where()}）" if last else ""
            raise MigrationUnsupported(f"源码提前结束{where}")
        self.pos += 1
        return tok

    def text(self, offset: int = 0) -> str | None:
        tok = self.peek(offset)
        return tok.text if tok else None

    def take(self, text: str) -> Token | None:
        tok = self.peek()
        if tok is not None and tok.text == text:
            self.pos += 1
            return tok
        return None

    def expect(self, text: str) -> Token:
        tok = self.peek()
        if tok is None or tok.text != text:
            got = tok.where() if tok else "EOF"
            raise MigrationUnsupported(f"期望 {text!r}，实际 {got}")
        self.pos += 1
        return tok

    def fail(self, why: str, tok: Token | None = None) -> None:
        tok = tok or self.peek()
        at = tok.where() if tok else "EOF"
        raise MigrationUnsupported(f"{at}: {why}")

    def expect_id(self, what: str = "标识符") -> Token:
        tok = self.peek()
        if tok is None or tok.kind != "id":
            self.fail(f"期望{what}", tok)
        self.pos += 1
        return tok

    # ---- 表达式解析（Pratt）----
    def parse_expr(self, min_prec: int = 0):
        left = self.parse_unary()
        while True:
            tok = self.peek()
            if tok is None:
                break
            if tok.text == "?" and min_prec == 0:
                self.next()
                yes = self.parse_expr()
                self.expect(":")
                no = self.parse_expr()
                left = Ternary(left, yes, no)
                continue
            prec = PRECEDENCE.get(tok.text)
            if prec is None or prec < min_prec:
                break
            op = self.next().text
            right = self.parse_expr(prec + 1)
            left = Binary(op, left, right)
        return left

    def parse_unary(self):
        tok = self.peek()
        if tok is None:
            self.fail("缺少表达式")
        if tok.text in {"!", "-", "+", "~"}:
            self.next()
            return Unary(tok.text, self.parse_unary())
        if tok.text == "&":
            self.next()
            operand = self.parse_unary()
            if not isinstance(operand, Qualified):
                self.fail("只支持 &ClassName::signal 形式的信号成员指针", tok)
            return SignalRef(operand.scope, operand.name)
        if tok.text == "*":
            self.fail("未支持解引用表达式")
        if tok.text == "new":
            self.next()
            type_tok = self.expect_id("类名")
            type_name = type_tok.text
            if self.take("::"):
                # new SomeNamespace::SomeType 不是典型 Qt 控件构造，明确拒绝。
                self.fail("未支持命名空间中的 new 类型", type_tok)
            args = self.parse_args()
            return New(type_name, args)
        return self.parse_postfix()

    def parse_postfix(self):
        node = self.parse_primary()
        while True:
            tok = self.peek()
            if tok is None:
                break
            if tok.text == "(":
                node = Call(node, self.parse_args())
                continue
            if tok.text in {"->", "."}:
                self.next()
                member = self.expect_id("成员名")
                node = Attribute(node, member.text)
                continue
            if tok.text == "::" and isinstance(node, Name):
                self.next()
                member = self.expect_id("限定名成员")
                node = Qualified(node.value, member.text)
                continue
            if tok.text in {"++", "--"}:
                self.fail("未支持自增/自减表达式")
            if tok.text == "[":
                self.fail("未支持下标表达式")
            break
        return node

    def parse_primary(self):
        tok = self.next()
        if tok.kind == "string":
            return Literal(decode_string_literal(tok))
        if tok.kind == "number":
            return Literal(decode_number(tok))
        if tok.kind == "id":
            if tok.text in {"true", "false"}:
                return Literal(tok.text == "true")
            if tok.text == "nullptr":
                return Literal(None)
            if tok.text == "this":
                return This()
            if tok.text in CONTROL_WORDS or tok.text in {"return", "const", "auto", "static"}:
                self.fail("此处期待表达式，不支持该关键字", tok)
            node = Name(tok.text)
            if self.text() == "::":
                # 在 parse_postfix 处理，需要先回到这里再继续 postfix 循环。
                pass
            return node
        if tok.text == "(":
            node = self.parse_expr()
            self.expect(")")
            return node
        if tok.text == "{":
            items = self.parse_expr_list("}")
            self.expect("}")
            return ListInit(items)
        if tok.text == "[":
            return self.parse_lambda()
        self.fail("这里不是受支持的表达式开头", tok)

    def parse_args(self) -> list:
        self.expect("(")
        args = self.parse_expr_list(")")
        self.expect(")")
        return args

    def parse_expr_list(self, closing: str) -> list:
        items = []
        if self.text() == closing:
            return items
        while True:
            if self.text() == closing:
                self.fail("逗号后缺少表达式")
            items.append(self.parse_expr())
            if not self.take(","):
                break
            if self.text() == closing:
                break  # 允许尾随逗号
        return items

    def parse_lambda(self) -> Lambda:
        # parse_primary 已经消费了开头的 '['。
        captures: list[str] = []
        if self.text() != "]":
            while True:
                if self.take("&"):
                    pass
                cap = self.expect_id("lambda 捕获")
                if cap.text == "=":
                    self.fail("不支持默认捕获 =", cap)
                captures.append(cap.text)
                if not self.take(","):
                    break
        self.expect("]")
        params: list[str] = []
        if self.take("("):
            if self.text() != ")":
                while True:
                    # 试点只支持无参数 lambda；有参数就给出明确失败。
                    self.fail("原型只支持无参数 lambda")
            self.expect(")")
        if self.take("mutable"):
            self.fail("原型只支持无参数且非 mutable 的 lambda")
        self.expect("{")
        body = self.parse_block()
        self.expect("}")
        return Lambda(captures, params, body)

    # ---- 语句解析 ----
    def parse_block(self) -> list:
        stmts = []
        while True:
            tok = self.peek()
            if tok is None:
                self.fail("代码块缺少右花括号")
            if tok.text == "}":
                return stmts
            if tok.text == ";":
                self.next()
                continue
            stmts.append(self.parse_statement())

    def _try_declaration(self):
        """只识别本次试点需要的两类局部声明，返回 (类型名, 变量名) 或 None。"""
        t0, t1, t2, t3 = (self.peek(i) for i in range(4))
        if not t0 or t0.kind != "id":
            return None
        if t0.text == "const":
            if not t1 or t1.text != "auto" or not t2 or t2.kind != "id" or not t3 or t3.text != "=":
                if self.text(1) == "auto":
                    self.fail("只支持 const auto name = expr 声明")
                return None
            self.pos += 3
            self.next()  # =
            return ("auto", t2.text)
        if t0.text == "auto":
            if not t1 or t1.kind != "id" or not t2 or t2.text != "=":
                self.fail("只支持 auto name = expr 声明")
            self.pos += 2
            self.next()
            return ("auto", t1.text)
        if t1 is not None and t1.text == "*" and t2 is not None and t2.kind == "id" and t3 is not None and t3.text == "=":
            if t0.text in {"void", "int", "char", "bool", "double", "float"}:
                self.fail("未支持该局部变量声明类型", t0)
            self.pos += 3
            self.next()
            return (t0.text, t2.text)
        # 非指针普通类型声明 Type name = ...：仅当类型以大写字母开头时才猜测，避免把赋值当声明。
        if t1 is not None and t1.kind == "id" and t2 is not None and t2.text == "=" and t0.text[:1].isupper():
            self.pos += 2
            self.next()
            return (t0.text, t1.text)
        return None

    def parse_statement(self):
        tok = self.peek()
        if tok is None:
            self.fail("缺少语句")
        if tok.text in CONTROL_WORDS:
            self.fail(f"原型未实现 {tok.text} 语句（需要人工迁移）", tok)
        if tok.text in {"return"}:
            self.next()
            if self.take(";"):
                return Return(None)
            expr = self.parse_expr()
            self.expect(";")
            return Return(expr)
        if tok.text == "{":
            self.fail("未支持顶层嵌套复合语句")
        if tok.text in {"static_cast", "reinterpret_cast", "const_cast", "dynamic_cast"} or (tok.kind == "id" and self.text(1) == "<"):
            self.fail("未支持模板调用/类型转换", tok)
        decl = self._try_declaration()
        if decl is not None:
            type_name, var_name = decl
            expr = self.parse_expr()
            self.expect(";")
            return Decl(type_name, var_name, expr)
        expr = self.parse_expr()
        if self.text() == "=":
            self.fail("未支持赋值/自增等副作用语句")
        self.expect(";")
        return ExprStmt(expr)


def decode_string_literal(tok: Token) -> str:
    text = tok.text
    q = text.find('"')
    prefix = text[:q]
    if prefix not in {"", "u8", "u", "U"}:
        raise MigrationUnsupported(f"{tok.where()}: 暂不支持宽字符串字面量")
    body = text[q:]
    try:
        value = ast.literal_eval(body)
    except Exception as exc:
        raise MigrationUnsupported(f"{tok.where()}: 无法解码字符串: {exc}") from exc
    return value


def decode_number(tok: Token):
    # 十六进制里的 A-F（包括小写 f）是数字位，不是浮点后缀；不能对 0xFF
    # 使用 rstrip("f")，否则会得到无效的 "0x"。
    if tok.text.lower().startswith("0x"):
        raw = tok.text.rstrip("uUlL")
        try:
            return int(raw, 16)
        except ValueError as exc:
            raise MigrationUnsupported(f"{tok.where()}: 无法解析数字: {exc}") from exc
    raw = tok.text.rstrip("fFlLuU")
    try:
        if any(c in raw for c in ".eE"):
            return float(raw)
        return int(raw, 10)
    except ValueError as exc:
        raise MigrationUnsupported(f"{tok.where()}: 无法解析数字: {exc}") from exc


def tr_string(expr) -> str:
    """从 [] { return tr("..."); } 取出中文字符串；这一段在 Python 移植中直接写字面量。"""
    if isinstance(expr, Lambda) and expr.captures == [] and expr.params == [] and len(expr.body) == 1 and isinstance(expr.body[0], Return):
        e = expr.body[0].expr
        if isinstance(e, Call) and isinstance(e.callee, Name) and e.callee.value in {"tr", "QStringLiteral", "QCoreApplication::translate"} and len(e.args) >= 1:
            for arg in e.args:
                if isinstance(arg, Literal) and isinstance(arg.value, str):
                    return arg.value
        if isinstance(e, Literal) and isinstance(e.value, str):
            return e.value
    raise MigrationUnsupported("标题/说明只支持 [] { return tr(\"...\"); } 形式")


def parse_constructor(source: str) -> Constructor:
    m = HEADER_RE.search(source)
    if not m:
        raise MigrationUnsupported("未找到单行构造函数定义 ClassName::ClassName(QWidget* parent)")
    class_name = m.group("name")
    p = Parser(tokenize(source[m.end():]))
    title = description = None
    if p.take(":"):
        base_tok = p.expect_id("基类名")
        if base_tok.text != "ExampleBasePage":
            p.fail("只支持直接继承 ExampleBasePage 的页面", base_tok)
        base_args = p.parse_args()
        if len(base_args) not in {2, 3}:
            p.fail("ExampleBasePage 应有标题、说明、可选 parent 参数", base_tok)
        title = tr_string(base_args[0])
        description = tr_string(base_args[1])
        parent_ok = False
        if len(base_args) == 3:
            if not (isinstance(base_args[2], Name) and base_args[2].value == "parent"):
                p.fail("ExampleBasePage 的第三个参数应为 parent", base_tok)
            parent_ok = True
    else:
        p.fail("缺少 : ExampleBasePage(...) 初始化器")
    opening = p.peek()
    if opening is None or opening.text != "{":
        p.fail("初始化器后应为构造函数体 {")
    p.next()
    body = p.parse_block()
    p.expect("}")
    return Constructor(class_name, title, description, body, parent_ok)


# ---------------- Python 输出 ----------------
def to_snake(name: str) -> str:
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    s2 = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()
    s2 = re.sub(r"__+", "_", s2)
    if s2.startswith("_"):
        s2 = "v" + s2
    if s2 in {"None", "True", "False"} or __import__("keyword").iskeyword(s2):
        s2 += "_"
    return s2


class Renderer:
    def __init__(self):
        self.env = {"parent": "parent"}
        self.used_qt = False
        self.known_locals: set[str] = set()

    def render_module(self, ctor: Constructor, source_name: str) -> str:
        body_lines = self.render_block(ctor.body, 8)
        if not body_lines:
            body_lines = [" " * 8 + "pass"]
        lines = [
            '"""由 migrate_example_page.py 从 ' + source_name + ' 的受支持子集生成（实验产物）。"""',
            "",
        ]
        if self.used_qt:
            lines.append("from PySide6.QtCore import Qt")
            lines.append("")
        lines += [
            "from shadcn_pyside.bootstrap import load",
            "from shadcn_pyside.pages.example import ExamplePage",
            "",
            "Shad = load()",
            "",
            "",
            f"class {ctor.class_name}(ExamplePage):",
            "    def __init__(self, parent=None):",
            "        super().__init__(",
            "            " + json.dumps(ctor.title, ensure_ascii=False) + ",",
            "            " + json.dumps(ctor.description, ensure_ascii=False) + ",",
            "            parent,",
            "        )",
            "",
        ]
        lines += body_lines
        return "\n".join(lines) + "\n"

    def render_block(self, stmts: list, indent: int) -> list[str]:
        out: list[str] = []
        for stmt in stmts:
            out.extend(self.render_statement(stmt, indent))
        return out

    def register(self, name: str) -> str:
        if name in self.env:
            # 内层重新声明同名局部变量时，不为它胡乱改映射；本试点不覆盖作用域遮蔽。
            raise MigrationUnsupported(f"变量 {name} 重复声明，或与参数名冲突")
        py = to_snake(name)
        if py in self.env.values():
            raise MigrationUnsupported(f"变量 {name} 转成 {py} 后与已有名字冲突")
        self.env[name] = py
        self.known_locals.add(name)
        return py

    def render_statement(self, stmt, indent: int) -> list[str]:
        pad = " " * indent
        if isinstance(stmt, Decl):
            py = self.register(stmt.var_name)
            if isinstance(stmt.expr, Lambda):
                if stmt.expr.params:
                    raise MigrationUnsupported("原型只支持无参数 lambda 变量")
                lines = [f"{pad}def {py}():"]
                body = self.render_block(stmt.expr.body, indent + 4)
                return lines + (body or [pad + "    pass"])
            return [f"{pad}{py} = {self.render_expr(stmt.expr)}"]
        if isinstance(stmt, ExprStmt):
            if self.is_bind(stmt.expr):
                lam = stmt.expr.args[1]
                if not isinstance(lam, Lambda):
                    raise MigrationUnsupported("ExampleI18n::bind 第二个参数必须是 lambda")
                return self.render_block(lam.body, indent)
            return [f"{pad}{self.render_expr(stmt.expr)}"]
        if isinstance(stmt, Return):
            if stmt.expr is None:
                return [pad + "return"]
            return [pad + "return " + self.render_expr(stmt.expr)]
        raise MigrationUnsupported(f"无法渲染语句 {type(stmt).__name__}")

    @staticmethod
    def is_bind(expr) -> bool:
        return (
            isinstance(expr, Call)
            and isinstance(expr.callee, Qualified)
            and expr.callee.scope == "ExampleI18n"
            and expr.callee.name == "bind"
        )

    def render_expr(self, expr) -> str:
        if isinstance(expr, Literal):
            if isinstance(expr.value, str):
                return json.dumps(expr.value, ensure_ascii=False)
            if expr.value is None:
                return "None"
            if isinstance(expr.value, bool):
                return "True" if expr.value else "False"
            return repr(expr.value)
        if isinstance(expr, This):
            return "self"
        if isinstance(expr, Name):
            if expr.value in self.env:
                return self.env[expr.value]
            raise MigrationUnsupported(f"未解析的名字 {expr.value!r}（可能使用未支持的头文件成员/全局函数）")
        if isinstance(expr, Qualified):
            return self.render_qualified(expr)
        if isinstance(expr, New):
            if not expr.type_name.startswith("Shad"):
                raise MigrationUnsupported(f"未支持 new {expr.type_name}（原型只试点了库控件）")
            return f"Shad.{expr.type_name}({', '.join(self.render_expr(a) for a in expr.args)})"
        if isinstance(expr, ListInit):
            return "[" + ", ".join(self.render_expr(x) for x in expr.items) + "]"
        if isinstance(expr, Attribute):
            return self.render_expr(expr.obj) + "." + expr.name
        if isinstance(expr, Call):
            return self.render_call(expr)
        if isinstance(expr, Unary):
            inner = self.render_expr(expr.operand)
            if expr.op == "!":
                return f"(not {inner})"
            if expr.op == "+":
                return inner
            return f"{expr.op}{inner}"
        if isinstance(expr, Binary):
            op = {"&&": "and", "||": "or"}.get(expr.op, expr.op)
            return f"({self.render_expr(expr.left)} {op} {self.render_expr(expr.right)})"
        if isinstance(expr, Ternary):
            return f"({self.render_expr(expr.yes)} if {self.render_expr(expr.cond)} else {self.render_expr(expr.no)})"
        if isinstance(expr, Lambda):
            raise MigrationUnsupported("此处 lambda 还不能作为表达式输出")
        if isinstance(expr, SignalRef):
            raise MigrationUnsupported("信号成员指针只能用作受支持的 connect 参数")
        raise MigrationUnsupported(f"无法渲染表达式 {type(expr).__name__}")

    def render_qualified(self, q: Qualified) -> str:
        if q.scope == "Qt":
            if q.name not in QT_ENUMS:
                raise MigrationUnsupported(f"未登记的 Qt 枚举 Qt::{q.name}")
            self.used_qt = True
            return QT_ENUMS[q.name]
        if q.scope.startswith("Shad") and q.scope.endswith("Type"):
            return f"Shad.{q.scope}.{q.name}"
        raise MigrationUnsupported(f"未支持限定名 {q.scope}::{q.name}（可能涉及额外 Qt 类型或静态方法）")

    def render_call(self, call: Call) -> str:
        callee = call.callee
        args = call.args
        if isinstance(callee, Name):
            if callee.value in self.known_locals:
                # 原页里 const auto updateStatus = [...](); 后面直接调用。
                return f"{self.render_expr(callee)}({', '.join(self.render_expr(a) for a in args)})"
            if callee.value in {"tr", "QStringLiteral"}:
                if len(args) == 1 and isinstance(args[0], Literal) and isinstance(args[0].value, str):
                    return self.render_expr(args[0])
                raise MigrationUnsupported(f"{callee.value}(...) 只支持单个字符串字面量")
            if callee.value == "QString":
                if not args:
                    return '""'
                if len(args) == 1:
                    return self.render_expr(args[0])
                raise MigrationUnsupported("QString(...) 只支持零个或一个参数")
            if callee.value == "connect":
                return self.render_connect(args)
            if callee.value in PAGE_METHODS:
                # ExamplePage.add_section 等是 Python 基类方法，不是 Shad 绑定方法。
                if callee.value == "addSection":
                    # C++ 基类用 [] { return tr("..."); } 延迟取翻译；Python 版直接接收字符串。
                    if len(args) != 2:
                        raise MigrationUnsupported("addSection 只支持两个标题/说明参数")
                    return "self.add_section(" + ", ".join(
                        json.dumps(tr_string(a), ensure_ascii=False) for a in args
                    ) + ")"
                return f"self.{PAGE_METHODS[callee.value]}({', '.join(self.render_expr(a) for a in args)})"
            raise MigrationUnsupported(f"未支持的函数调用 {callee.value}(...)")
        if isinstance(callee, Qualified):
            if callee.scope == "ExampleI18n":
                raise MigrationUnsupported("ExampleI18n::bind 只能作为独立语句出现")
            raise MigrationUnsupported(f"未支持限定函数调用 {callee.scope}::{callee.name}(...)")
        if isinstance(callee, Attribute):
            # 绑定方法名/属性名保持 C++ 拼写；只把局部变量名转成 snake_case。
            return f"{self.render_expr(callee.obj)}.{callee.name}({', '.join(self.render_expr(a) for a in args)})"
        raise MigrationUnsupported("未支持复杂调用目标")

    def render_connect(self, args: list) -> str:
        if len(args) not in {3, 4}:
            raise MigrationUnsupported("connect 只支持 (sender, &Class::signal, [context,] slot)")
        sender, signal, *rest = args
        slot = rest[-1]
        if not isinstance(signal, SignalRef):
            raise MigrationUnsupported("connect 的第二个参数必须为 &Class::signal")
        slot_src = self.render_expr(slot)
        return f"{self.render_expr(sender)}.{signal.signal}.connect({slot_src})"


def translate(source: str, source_name: str = "input.cpp") -> str:
    ctor = parse_constructor(source)
    return Renderer().render_module(ctor, source_name)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="实验性 C++ 示例页子集转译器（不是通用 C++ 编译器）")
    ap.add_argument("source", type=Path)
    ap.add_argument("-o", "--output", type=Path, help="输出文件；省略则写标准输出")
    ns = ap.parse_args(argv)
    try:
        source = ns.source.read_text(encoding="utf-8-sig")
        result = translate(source, ns.source.name)
    except MigrationUnsupported as exc:
        print(f"未支持: {ns.source.name}: {exc}", file=sys.stderr)
        return 2
    if ns.output:
        ns.output.write_text(result, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
