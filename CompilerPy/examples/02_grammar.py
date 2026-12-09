"""02편: mini 문법과 문법에 맞는/맞지 않는 예."""
from mini.driver import CompileFailed, front
from mini.errors import CompileError

GRAMMAR = """\
program   = { fn_decl | stmt } EOF
fn_decl   = "fn" IDENT "(" [ param { "," param } ] ")" [ "->" type ] block
param     = IDENT ":" type
type      = "int" | "bool"
block     = "{" { stmt } "}"
stmt      = "let" IDENT [ ":" type ] "=" expr ";"
          | IDENT "=" expr ";"
          | "if" expr block [ "else" ( if_stmt | block ) ]
          | "while" expr block
          | "return" [ expr ] ";"
          | "print" "(" expr ")" ";"
          | block
          | expr ";"
expr      = 연산자 우선순위 표를 따른다(06편)
primary   = INT | "true" | "false" | IDENT | IDENT "(" [ expr { "," expr } ] ")" | "(" expr ")"
"""
print(GRAMMAR)

cases = [
    "let x = 1 + 2;",
    "let ok: bool = 1 < 2 && true;",
    "if 1 < 2 { print(1); } else if 2 < 3 { print(2); } else { print(3); }",
    "let x = 1",
    "if (1 < 2) print(1);",
    "fn f() { fn g() {} }",
]
for c in cases:
    try:
        front(c)
        print(f"통과   {c}")
    except CompileFailed as e:
        print(f"거부   {c}\n       {e.errors[0]}")
    except CompileError as e:
        print(f"거부   {c}\n       {e}")
