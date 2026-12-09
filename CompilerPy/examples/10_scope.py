"""10편: 이름 해석. 스코프 규칙 위반을 찾고 슬롯 번호를 준다."""
from mini.errors import format_error
from mini.parser import parse
from mini.resolver import Resolver

src = """\
let total = 0;
fn add(a: int, b: int) -> int {
    let a = 1;
    return a + b + total;
}
{
    let total = 5;
    let k = 1;
}
print(k);
print(add(1));
print(sum(1, 2));
let add2 = add;
"""
prog = parse(src)
for e in Resolver().resolve(prog):
    print(format_error(src, e))

print("--- 슬롯 번호 ---")
src2 = """\
let x = 1;
{
    let x = 2;
    let y = x;
}
let z = x;
"""
p2 = parse(src2)
Resolver().resolve(p2)
inner = p2.main[1].stmts
print(f"바깥 x → 슬롯 {p2.main[0].slot}")
print(f"안쪽 x → 슬롯 {inner[0].slot}, y의 초기값 x → 슬롯 {inner[1].init.slot}")
print(f"블록 뒤 z의 초기값 x → 슬롯 {p2.main[2].init.slot}")
print(f"main이 쓰는 슬롯 수: {p2.main_slots}")
