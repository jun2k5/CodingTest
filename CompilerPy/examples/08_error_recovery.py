"""08편: 패닉 모드 복구로 오류 여러 개를 한 번에 보고한다."""
from mini.errors import format_error
from mini.parser import parse_with_errors

src = """\
let a = 1 +;
let b = 2;
print(b
let c = (3 * 4;
fn f(x: int) -> int {
    let y = x * ;
    return y;
}
print(f(c));
"""
prog, errors = parse_with_errors(src)
print(f"오류 {len(errors)}개")
for e in errors:
    print(format_error(src, e))
print("--- 복구 뒤에도 읽어 낸 문장 ---")
print("최상위:", [type(s).__name__ for s in prog.main])
print("함수:", [f.name for f in prog.fns])
