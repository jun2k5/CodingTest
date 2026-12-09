"""09편: 트리 순회 인터프리터."""
from mini.interp import Interpreter
from mini.parser import parse
from examples._common import load

for name in ["fib", "gcd"]:
    it = Interpreter(parse(load(name)))
    out = it.run()
    print(f"{name}: {' '.join(out)}  (방문한 노드 {it.steps}개)")

print("--- 블록 스코프와 가리기 ---")
src = """
let x = 1;
{
    let x = 2;
    print(x);
    x = 3;
    print(x);
}
print(x);
"""
print(Interpreter(parse(src)).run())

print("--- 나눗셈: 0 쪽으로 버린다 ---")
print(Interpreter(parse("print(7 / 2); print(-7 / 2); print(7 % -2); print(-7 % 2);")).run())
print("파이썬 //, %:", -7 // 2, -7 % 2)

print("--- 64비트 넘침은 감싼다 ---")
print(Interpreter(parse("print(9223372036854775807 + 1);")).run())

print("--- 단락 평가 ---")
src = """
fn boom() -> bool { print(999); return true; }
if false && boom() { print(1); }
if true || boom() { print(2); }
"""
print(Interpreter(parse(src)).run())
