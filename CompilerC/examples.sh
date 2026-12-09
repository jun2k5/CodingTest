#!/bin/bash
# 24부 편별 실행 결과를 outputs/NN_*.txt에 저장한다. 사용: ./examples.sh (x86-64 리눅스)
set -e
cd "$(dirname "$0")"
make -s mycc 2>/dev/null
mkdir -p outputs
T=$(mktemp -d)

# 코드 조각을 mycc로 컴파일해 어셈블리를 보여 준다(마지막 섹션 줄은 뺀다).
asm() {
  printf '%s\n' "$1" > "$T/a.c"
  ./mycc ${2:-} -o "$T/a.s" "$T/a.c"
  grep -v 'note.GNU-stack' "$T/a.s"
}
# 코드 조각을 컴파일·실행해 종료 코드를 보여 준다.
run() {
  printf '%s\n' "$1" > "$T/a.c"
  ./mycc -o "$T/a.s" "$T/a.c"
  gcc -o "$T/a" "$T/a.s"
  set +e
  out=$("$T/a")
  code=$?
  set -e
  [ -n "$out" ] && echo "$out"
  echo "종료 코드: $code"
}
# 컴파일 오류 메시지를 보여 준다.
err() {
  printf '%s\n' "$1" > "$T/err.c"
  (cd "$T" && /proc/$$/cwd/mycc err.c 2>&1 >/dev/null) || true
}
ast() {
  printf '%s\n' "$1" > "$T/a.c"
  ./mycc ${2:-} --ast "$T/a.c"
}

{
  echo '$ uname -m'; uname -m
  echo '$ gcc --version | head -1'; gcc --version | head -1
  echo '$ as --version | head -1'; as --version | head -1
  echo '$ make test'
  make -s test 2>&1 | grep -E '통과|일치'
} > outputs/00_env.txt

{
  printf 'long add(long a, long b) { return a + b; }\nint main(void) { return add(40, 2); }\n' > "$T/g.c"
  echo '$ gcc -O0 -S -masm=intel -fno-asynchronous-unwind-tables -o - g.c (주요 부분)'
  gcc -O0 -S -masm=intel -fno-asynchronous-unwind-tables -fcf-protection=none -o - "$T/g.c" | grep -vE '^\s*\.(file|ident|section|text$)|^\s*\.note'
  gcc -o "$T/g" "$T/g.c"; set +e; "$T/g"; echo "종료 코드: $?"; set -e
} > outputs/01_gcc_asm.txt

{
  gcc -o "$T/s02" steps/02_return_int.c
  echo '$ ./s02 42'; "$T/s02" 42 | tee "$T/r.s"
  gcc -Wl,-z,noexecstack -o "$T/r" "$T/r.s"; echo '$ ./r; echo $?'; set +e; "$T/r"; echo $?; set -e
  echo '$ ./s02 300 (종료 코드는 0~255만 남는다)'
  "$T/s02" 300 > "$T/r.s"; gcc -Wl,-z,noexecstack -o "$T/r" "$T/r.s"; set +e; "$T/r"; echo $?; set -e
} > outputs/02_return_int.txt

{
  gcc -o "$T/s03" steps/03_add_sub.c
  echo "\$ ./s03 ' 12 + 34 - 5 '"; "$T/s03" ' 12 + 34 - 5 ' | tee "$T/r.s"
  gcc -Wl,-z,noexecstack -o "$T/r" "$T/r.s"; set +e; "$T/r"; echo "종료 코드: $?"; set -e
  echo "\$ ./s03 '1 + foo + 5'"; "$T/s03" '1 + foo + 5' 2>&1 >/dev/null || true
  echo "\$ ./s03 '1 + + 5'"; "$T/s03" '1 + + 5' 2>&1 >/dev/null || true
} > outputs/03_tokenizer.txt

{
  gcc -o "$T/s04" steps/04_calc.c
  echo "\$ ./s04 '1+2*3'"; "$T/s04" '1+2*3' | tee "$T/r.s"
  gcc -Wl,-z,noexecstack -o "$T/r" "$T/r.s"; set +e; "$T/r"; echo "종료 코드: $?"; set -e
  for e in '(3+5)/2' '2*(3+4)*5' '100/7'; do
    "$T/s04" "$e" > "$T/r.s"; gcc -Wl,-z,noexecstack -o "$T/r" "$T/r.s"; set +e; "$T/r"; echo "$e => $?"; set -e
  done
} > outputs/04_calc.txt

{
  echo '[-x와 비교 연산]'
  asm 'int main() { return -3 < 2 == 1; }' -fno-fold
  run 'int main() { return -3 < 2 == 1; }'
  echo '[a > b 는 b < a 로 바뀐다]'
  ast 'int main() { return 5 > 3; }' -fno-fold
} > outputs/05_unary_cmp.txt

{
  echo '$ wc -l src/*.h src/*.c'; wc -l src/*.h src/*.c | sed 's/^ *//'
  echo '[오류 표시]'
  err 'int main() { return 1 +; }'
  err 'int main() {
  int x = 3;
  return y;
}'
  err 'int main() { int a; int a; return 0; }'
  err 'int main() { return 1 $ 2; }'
  err 'int main() { 1 = 2; }'
} > outputs/06_files_errors.txt

{
  asm 'int main() { int a = 3; int b = 5; return a * b; }'
  run 'int main() { int a = 3; int b = 5; return a * b; }'
} > outputs/07_locals.txt

{
  ast 'int main() { int x = 1; { int x = 2; x = x + 1; } return x; }' -fno-fold
  run 'int main() { int x = 1; { int x = 2; x = x + 1; } return x; }'
  echo '[return 뒤의 코드]'
  asm 'int main() { return 7; return 8; }'
} > outputs/08_return_block.txt

{
  asm 'int main() { int s = 0; for (int i = 0; i < 10; i = i + 1) { if (i == 5) continue; s = s + i; } return s; }'
  run 'int main() { int s = 0; for (int i = 0; i < 10; i = i + 1) { if (i == 5) continue; s = s + i; } return s; }'
} > outputs/09_control.txt

{
  printf 'int add6(int a, int b, int c, int d, int e, int f) { return a + b + c + d + e + f; }\n' | gcc -xc -c -o "$T/h.o" -
  printf 'int add6(int a, int b, int c, int d, int e, int f);\nint main() { int x = 10; return add6(1, 2, 3, 4, 5, 6) + x; }\n' > "$T/a.c"
  ./mycc -o "$T/a.s" "$T/a.c"; grep -v note.GNU "$T/a.s" | sed -n '/^main:/,$p'
  gcc -o "$T/a" "$T/a.s" "$T/h.o"; set +e; "$T/a"; echo "종료 코드: $?"; set -e
  echo '[printf 호출]'
  run 'int printf(char *fmt, ...); int main() { printf("%d + %d = %d\n", 2, 3, 2 + 3); return 0; }'
} > outputs/10_call.txt

{
  asm 'int add(int x, int y) { return x + y; }'
  run 'int fib(int n) { if (n < 2) return n; return fib(n - 1) + fib(n - 2); } int main() { return fib(10); }'
  echo '[char 매개변수는 dil에서 1바이트만 저장한다]'
  asm 'int f(char c, long l) { return c + l; }' | sed -n '/^f:/,/mov rax, QWORD/p'
} > outputs/11_funcdef.txt

{
  ast 'int main() { int x = 3; int *p = &x; *p = 5; return x; }'
  asm 'int main() { int x = 3; int *p = &x; *p = 5; return x; }'
  run 'int main() { int x = 3; int *p = &x; *p = 5; return x; }'
} > outputs/12_pointer.txt

{
  echo '[포인터 + 정수는 원소 크기만큼 곱한다]'
  ast 'int main() { long a[4]; long *p = a; return *(p + 3); }' -fno-fold
  echo '[-fno-fold로 본 int *p + 1]'
  asm 'int *next_int(int *p) { return p + 1; }' -fno-fold | sed -n '/^next_int:/,/jmp/p'
  echo '[포인터 - 포인터는 원소 개수]'
  run 'int main() { int a[10]; int *p = &a[2]; int *q = &a[9]; return q - p; }'
  echo '[타입 오류]'
  err 'int main() { int *p; int *q; return p + q; }'
  err 'int main() { int x; return *x; }'
  err 'int main() { int a[3]; int b[3]; a = b; return 0; }'
} > outputs/13_types.txt

{
  run 'int main() { int a[2][3]; int k = 0; for (int i = 0; i < 2; i = i + 1) for (int j = 0; j < 3; j = j + 1) { a[i][j] = k; k = k + 1; } return a[1][2] * 10 + sizeof(a) / sizeof(a[0]); }'
  echo '[3[a] 도 a[3] 과 같다]'
  run 'int main() { int a[5]; a[3] = 42; return 3[a]; }'
  echo '[sizeof는 실행되지 않는다]'
  run 'int main() { int x = 1; int n = sizeof(x = 99); return x * 10 + n; }'
} > outputs/14_array_sizeof.txt

{
  asm 'int counter; long big = 3000000000; int arr[4]; int main() { counter = counter + 1; arr[2] = 7; return counter + arr[2]; }'
  run 'int counter; long big = 3000000000; int arr[4]; int main() { counter = counter + 1; arr[2] = 7; return counter + arr[2]; }'
} > outputs/15_globals.txt

{
  asm 'int printf(char *fmt, ...); int main() { char *s = "hi\n"; printf(s); return s[1]; }'
  run 'int printf(char *fmt, ...); int main() { char *s = "hi\n"; printf(s); return s[1]; }'
  echo '$ ./mycc tests/strings.c 로 만든 실행 파일'
  ./mycc -o "$T/s.s" tests/strings.c; gcc -o "$T/s" "$T/s.s"; "$T/s"
} > outputs/16_char_string.txt

{
  echo '$ tests/structs.c: mycc와 gcc 결과'
  ./mycc -o "$T/s.s" tests/structs.c; gcc -o "$T/s1" "$T/s.s"; gcc -w -o "$T/s2" tests/structs.c
  echo '[mycc]'; "$T/s1"; echo '[gcc]'; "$T/s2"
  echo '[멤버 접근: 주소 + 오프셋]'
  asm 'struct P { char c; int x; long y; }; long get(struct P *p) { return p->y; }' | sed -n '/^get:/,$p'
} > outputs/17_struct.txt

{
  asm 'int f(int a, int b) { return a && b; }' | sed -n '/^f:/,$p'
  run 'int g(int *p) { *p = *p + 1; return 1; } int main() { int n = 0; 0 && g(&n); 1 || g(&n); 1 && g(&n); return n; }'
} > outputs/18_logical.txt

{
  src='int main() { int x = 2 * 3 + 4; if (1 < 0) return 99; return x * (10 - 8); }'
  echo '[-fno-fold]'; ast "$src" -fno-fold
  echo '[상수 접기]'; ast "$src"
  printf '%s\n' "$src" > "$T/a.c"
  echo "어셈블리 줄 수: 접기 전 $(./mycc -fno-fold "$T/a.c" | wc -l), 접은 뒤 $(./mycc "$T/a.c" | wc -l)"
  echo '[0으로 나누기는 접지 않는다]'
  ast 'int main() { return 1 / 0; }'
  echo '[int 범위로 자른다]'
  run 'int printf(char *fmt, ...); int main() { printf("%d\n", 2147483647 + 1 > 0); return 0; }'
} > outputs/19_fold.txt

{
  printf 'int f(int x) { return x * 2 + 1; } int main() { return f(20); }\n' > "$T/d.c"
  ./mycc -o "$T/d.s" "$T/d.c"; gcc -c -o "$T/d.o" "$T/d.s"
  echo '$ objdump -d -M intel --no-show-raw-insn d.o'
  objdump -d -M intel --no-show-raw-insn "$T/d.o" | sed -n '/<f>:/,$p'
  echo '$ nm d.o'; nm "$T/d.o"
  echo '[20편 버그 재현: 첨자식의 곱셈 노드에 타입이 없다]'
  gcc -std=c11 -g -fsanitize=address,undefined -DREPRODUCE_BUG_20 -o "$T/mycc_bug" src/*.c
  printf 'int main() { int a[3]; int i = 2; a[i] = 5; return a[i]; }\n' > "$T/b.c"
  echo '$ ./mycc_bug b.c'
  set +e
  ASAN_OPTIONS=detect_leaks=0 "$T/mycc_bug" -o "$T/b.s" "$T/b.c" 2>&1 | grep -E 'runtime error|SEGV|#[0-3] ' | sed -E 's/ \(\/[^)]*\)//; s/0x[0-9a-f]+/0x.../g; s/^ +//; s/==[0-9]+==/==PID==/'
  printf 'int main() { int a[3]; a[2] = 5; return a[2]; }\n' > "$T/c.c"
  echo '$ ./mycc_bug c.c   (첨자가 상수)'
  ASAN_OPTIONS=detect_leaks=0 "$T/mycc_bug" -o "$T/c.s" "$T/c.c" 2>&1 | grep -cE 'runtime error' | sed 's/^/runtime error 줄 수: /'
  echo '$ ./mycc_bug -fno-fold c.c'
  ASAN_OPTIONS=detect_leaks=0 "$T/mycc_bug" -fno-fold -o "$T/c.s" "$T/c.c" 2>&1 | grep -E 'runtime error' | sed -E 's/0x[0-9a-f]+/0x.../g'
  set -e
} > outputs/20_debug.txt

{
  echo '$ ASAN_OPTIONS=detect_leaks=1 ./mycc_asan tests/fib.c (요약)'
  gcc -std=c11 -g -fsanitize=address -o "$T/mycc_asan" src/*.c
  set +e
  ASAN_OPTIONS=detect_leaks=1 "$T/mycc_asan" -o "$T/x.s" tests/fib.c 2>&1 | grep -E 'SUMMARY'
  set -e
  echo '$ grep -c calloc src/*.c'; grep -c calloc src/*.c
  echo '$ grep -c "free(" src/*.c'; grep -c 'free(' src/*.c || true
} > outputs/21_memory.txt

rm -rf "$T"
ls outputs
