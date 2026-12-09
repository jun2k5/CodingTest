"""03편: 렉서가 문자열을 토큰으로 자르는 모습."""
from mini.lexer import tokenize

src = "let total = price*3; // 주석은 버린다\nif total >= 100 && !done { }"
for t in tokenize(src):
    print(f"{t.line}:{t.col:<3} {t.kind:<6} {t.text!r}")

print("--- 최장 일치 ---")
for s in ["a<=b", "a<-b", "x->y", "a!=b", "a! =b"]:
    print(f"{s:<8} → {[t.text for t in tokenize(s)][:-1]}")

print("--- 키워드와 식별자 ---")
print([(t.kind, t.text) for t in tokenize("if iffy while_ int1 true")][:-1])
