"""13편: 제어문을 점프로. 앞으로 가는 점프는 나중에 목적지를 채운다(백패칭)."""
from mini.bytecode import Code, BytecodeCompiler, compile_program, disassemble
from mini.driver import front

src = """\
let i = 0;
while i < 3 {
    if i == 1 && true {
        print(100);
    } else {
        print(i);
    }
    i = i + 1;
}
"""
patches = []
orig = Code.patch


def logged(self, at, target):
    patches.append((at, self.instrs[at][0], target))
    orig(self, at, target)


Code.patch = logged
codes = compile_program(front(src))
Code.patch = orig
print(disassemble(codes[0]))
print("--- 백패칭 기록 (위치, 명령, 채운 목적지) ---")
for p in patches:
    print(p)
from mini import vm
print("출력:", vm.run(codes)[0])
