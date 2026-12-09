"""무작위 mini 프로그램 생성기. 실행기끼리 결과를 비교하는 차등 테스트에 쓴다.

항상 끝나고(반복 횟수 고정) 0으로 나누지 않는(나누는 수는 0이 아닌 상수) 프로그램만 만든다.
"""
import random

OPS = ["+", "-", "*", "/", "%"]
CMP = ["<", "<=", ">", ">=", "==", "!="]


class Gen:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.nloop = 0

    def expr(self, vars_, depth=0):
        r = self.r
        if depth > 3 or r.random() < 0.3:
            if vars_ and r.random() < 0.6:
                return r.choice(vars_)
            return str(r.randint(-20, 20)) if r.random() < 0.8 else str(r.randint(-2**40, 2**40))
        op = r.choice(OPS)
        left = self.expr(vars_, depth + 1)
        if op in ("/", "%"):
            d = r.choice([1, 2, 3, 7, -3, 1000])
            return f"({left} {op} {d})"
        if r.random() < 0.1:
            return f"(-{left})"
        return f"({left} {op} {self.expr(vars_, depth + 1)})"

    def cond(self, vars_):
        c = f"{self.expr(vars_, 2)} {self.r.choice(CMP)} {self.expr(vars_, 2)}"
        if self.r.random() < 0.3:
            c = f"{c} {self.r.choice(['&&', '||'])} {self.expr(vars_, 2)} {self.r.choice(CMP)} 0"
        return c

    def block(self, vars_, depth, indent):
        r = self.r
        pad = "    " * indent
        lines = []
        local = list(vars_)
        for _ in range(r.randint(1, 4)):
            k = r.random()
            if k < 0.3 or not local:
                name = f"v{len(local)}_{indent}"
                lines.append(f"{pad}let {name} = {self.expr(local)};")
                local.append(name)
            elif k < 0.55:
                lines.append(f"{pad}{r.choice(local)} = {self.expr(local)};")
            elif k < 0.7:
                lines.append(f"{pad}print({self.expr(local)});")
            elif k < 0.85 and depth < 2:
                lines.append(f"{pad}if {self.cond(local)} {{")
                lines += self.block(local, depth + 1, indent + 1)
                if r.random() < 0.5:
                    lines.append(f"{pad}}} else {{")
                    lines += self.block(local, depth + 1, indent + 1)
                lines.append(f"{pad}}}")
            elif depth < 2:
                self.nloop += 1
                c = f"i{self.nloop}"
                lines.append(f"{pad}let {c} = 0;")
                lines.append(f"{pad}while {c} < {r.randint(0, 4)} {{")
                lines += self.block(local, depth + 1, indent + 1)
                lines.append(f"{pad}    {c} = {c} + 1;")
                lines.append(f"{pad}}}")
            else:
                lines.append(f"{pad}print(f({self.expr(local)}, {self.expr(local)}));")
        lines.append(f"{pad}print({self.expr(local)});")
        return lines

    def program(self):
        fn = ["fn f(a: int, b: int) -> int {",
              f"    if a > b {{ return a - b * {self.r.randint(1, 5)}; }}",
              f"    return (a * {self.r.randint(-5, 5)} + b) % 1000;",
              "}"]
        return "\n".join(fn + self.block([], 0, 0)) + "\n"


def random_program(seed):
    return Gen(seed).program()
