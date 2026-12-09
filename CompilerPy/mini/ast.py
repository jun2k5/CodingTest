"""AST 노드. 모든 노드는 오류 메시지를 위해 line·col을 갖는다.

의미 분석 단계가 채우는 필드(ty, slot 등)는 field(default=None)로 두었다.
"""
from dataclasses import dataclass, field


@dataclass
class Node:
    line: int
    col: int


# ---- 식 ----
@dataclass
class IntLit(Node):
    value: int
    ty: str = field(default=None, compare=False)


@dataclass
class BoolLit(Node):
    value: bool
    ty: str = field(default=None, compare=False)


@dataclass
class Name(Node):
    name: str
    ty: str = field(default=None, compare=False)
    slot: int = field(default=None, compare=False)   # resolver가 채운다


@dataclass
class Unary(Node):
    op: str
    operand: Node
    ty: str = field(default=None, compare=False)


@dataclass
class Binary(Node):
    op: str
    left: Node
    right: Node
    ty: str = field(default=None, compare=False)


@dataclass
class Call(Node):
    callee: str
    args: list
    ty: str = field(default=None, compare=False)


# ---- 문 ----
@dataclass
class Let(Node):
    name: str
    declared: str          # "int", "bool" 또는 None(초기값에서 추론)
    init: Node
    slot: int = field(default=None, compare=False)


@dataclass
class Assign(Node):
    name: str
    value: Node
    slot: int = field(default=None, compare=False)


@dataclass
class If(Node):
    cond: Node
    then: "Block"
    else_: Node = None     # Block, If 또는 None


@dataclass
class While(Node):
    cond: Node
    body: "Block"


@dataclass
class Return(Node):
    value: Node = None


@dataclass
class Print(Node):
    value: Node


@dataclass
class ExprStmt(Node):
    expr: Node


@dataclass
class Block(Node):
    stmts: list


# ---- 최상위 ----
@dataclass
class Param:
    name: str
    ty: str
    line: int = 0
    col: int = 0


@dataclass
class FnDecl(Node):
    name: str
    params: list
    ret: str               # "int", "bool" 또는 None(값 없음)
    body: Block
    nslots: int = field(default=None, compare=False)


@dataclass
class Program(Node):
    fns: list
    main: list             # 최상위 문장. main 함수 본문이 된다.
    main_slots: int = field(default=None, compare=False)


def dump(node, indent=0):
    """AST를 들여쓴 S식으로 보여 준다."""
    pad = "  " * indent
    if isinstance(node, Program):
        out = [pad + "(program"]
        out += [dump(f, indent + 1) for f in node.fns]
        out.append(pad + "  (main")
        out += [dump(s, indent + 2) for s in node.main]
        return "\n".join(out) + ")" + ")"
    if isinstance(node, FnDecl):
        ps = " ".join(f"{p.name}:{p.ty}" for p in node.params)
        head = f"{pad}(fn {node.name} ({ps}) -> {node.ret or 'void'}"
        return "\n".join([head] + [dump(s, indent + 1) for s in node.body.stmts]) + ")"
    if isinstance(node, Block):
        return "\n".join([pad + "(block"] + [dump(s, indent + 1) for s in node.stmts]) + ")"
    if isinstance(node, Let):
        t = f":{node.declared}" if node.declared else ""
        return f"{pad}(let {node.name}{t} {sexpr(node.init)})"
    if isinstance(node, Assign):
        return f"{pad}(set {node.name} {sexpr(node.value)})"
    if isinstance(node, If):
        parts = [f"{pad}(if {sexpr(node.cond)}", dump(node.then, indent + 1)]
        if node.else_ is not None:
            parts.append(dump(node.else_, indent + 1))
        return "\n".join(parts) + ")"
    if isinstance(node, While):
        return f"{pad}(while {sexpr(node.cond)}\n{dump(node.body, indent + 1)})"
    if isinstance(node, Return):
        return f"{pad}(return{'' if node.value is None else ' ' + sexpr(node.value)})"
    if isinstance(node, Print):
        return f"{pad}(print {sexpr(node.value)})"
    if isinstance(node, ExprStmt):
        return f"{pad}(expr {sexpr(node.expr)})"
    raise TypeError(node)


def sexpr(e):
    """식 하나를 한 줄 S식으로. 괄호가 우선순위를 그대로 드러낸다."""
    if isinstance(e, IntLit):
        return str(e.value)
    if isinstance(e, BoolLit):
        return "true" if e.value else "false"
    if isinstance(e, Name):
        return e.name
    if isinstance(e, Unary):
        return f"({e.op} {sexpr(e.operand)})"
    if isinstance(e, Binary):
        return f"({e.op} {sexpr(e.left)} {sexpr(e.right)})"
    if isinstance(e, Call):
        return "(call " + " ".join([e.callee] + [sexpr(a) for a in e.args]) + ")"
    raise TypeError(e)
