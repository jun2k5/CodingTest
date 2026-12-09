#!/bin/bash
# 식 하나·짧은 프로그램을 컴파일해 종료 코드로 결과를 확인한다.
# 종료 코드는 0~255만 표현하므로 기대값도 그 범위로 쓴다.
cat <<EOC | gcc -xc -c -o tmp_helper.o -
int ret3() { return 3; }
int ret5() { return 5; }
int add(int x, int y) { return x + y; }
int sub(int x, int y) { return x - y; }
int add6(int a, int b, int c, int d, int e, int f) { return a + b + c + d + e + f; }
EOC

pass=0
assert() {
  expected="$1"
  input="$2"
  echo "$input" > tmp.c
  ./mycc $MYCC_FLAGS -o tmp.s tmp.c || exit 1
  gcc -o tmp tmp.s tmp_helper.o
  ./tmp
  actual="$?"
  if [ "$actual" = "$expected" ]; then
    pass=$((pass + 1))
  else
    echo "실패: $input => $expected 기대, $actual 받음"
    exit 1
  fi
}

# 02 정수 하나
assert 0 'int main() { return 0; }'
assert 42 'int main() { return 42; }'
# 03~04 사칙연산
assert 21 'int main() { return 5+20-4; }'
assert 41 'int main() { return  12 + 34 - 5 ; }'
assert 47 'int main() { return 5+6*7; }'
assert 15 'int main() { return 5*(9-6); }'
assert 4 'int main() { return (3+5)/2; }'
assert 2 'int main() { return 17%5; }'
# 05 단항·비교
assert 10 'int main() { return -10+20; }'
assert 10 'int main() { return - -10; }'
assert 10 'int main() { return - - +10; }'
assert 0 'int main() { return 0==1; }'
assert 1 'int main() { return 42==42; }'
assert 1 'int main() { return 0!=1; }'
assert 1 'int main() { return 0<1; }'
assert 0 'int main() { return 1<1; }'
assert 1 'int main() { return 1<=1; }'
assert 1 'int main() { return 1>0; }'
assert 0 'int main() { return 1>1; }'
assert 1 'int main() { return 1>=1; }'
assert 0 'int main() { return 2>=3; }'
assert 1 'int main() { return !0; }'
assert 0 'int main() { return !3; }'
# 07 지역 변수
assert 3 'int main() { int a; a=3; return a; }'
assert 8 'int main() { int a=3; int z=5; return a+z; }'
assert 6 'int main() { int a; int b; a=b=3; return a+b; }'
assert 3 'int main() { int foo=3; return foo; }'
assert 8 'int main() { int foo123=3; int bar=5; return foo123+bar; }'
# 08 return, 블록
assert 1 'int main() { return 1; 2; 3; }'
assert 3 'int main() { {1; {2;} return 3;} }'
assert 5 'int main() { ;;; return 5; }'
assert 2 'int main() { int x=1; { int x=2; return x; } }'
# 09 if, while, for
assert 3 'int main() { if (0) return 2; return 3; }'
assert 2 'int main() { if (2-1) return 2; return 3; }'
assert 4 'int main() { if (0) { 1; 2; return 3; } else { return 4; } }'
assert 55 'int main() { int i=0; int j=0; for (i=0; i<=10; i=i+1) j=i+j; return j; }'
assert 3 'int main() { for (;;) {return 3;} return 5; }'
assert 10 'int main() { int i=0; while(i<10) { i=i+1; } return i; }'
assert 45 'int main() { int s=0; for (int i=0; i<10; i=i+1) s=s+i; return s; }'
assert 3 'int main() { int i=0; for (;;) { i=i+1; if (i==3) break; } return i; }'
assert 25 'int main() { int s=0; for (int i=0; i<10; i=i+1) { if (i%2==0) continue; s=s+i; } return s; }'
assert 6 'int main() { int i=0; int n=0; while (i<10) { i=i+1; if (i>6) break; n=n+1; } return n; }'
assert 9 'int main() { int k=0; for (int i=0; i<3; i=i+1) for (int j=0; j<5; j=j+1) { if (j==3) break; k=k+1; } return k; }'
# 10 함수 호출
assert 3 'int main() { return ret3(); }'
assert 8 'int main() { return add(3, 5); }'
assert 2 'int main() { return sub(5, 3); }'
assert 21 'int main() { return add6(1,2,3,4,5,6); }'
assert 66 'int main() { return add6(1,2,add6(3,4,5,6,7,8),9,10,11); }'
# 11 함수 정의
assert 32 'int main() { return ret32(); } int ret32() { return 32; }'
assert 7 'int main() { return add2(3,4); } int add2(int x, int y) { return x+y; }'
assert 1 'int main() { return sub2(4,3); } int sub2(int x, int y) { return x-y; }'
assert 55 'int main() { return fib(9); } int fib(int x) { if (x<=1) return 1; return fib(x-1) + fib(x-2); }'
# 12 포인터
assert 3 'int main() { int x=3; return *&x; }'
assert 3 'int main() { int x=3; int *y=&x; int **z=&y; return **z; }'
assert 5 'int main() { int x=3; int *y=&x; *y=5; return x; }'
# 13 포인터 산술
assert 5 'int main() { int a[3]; a[1]=5; int *p=&a[2]; return *(p-1); }'
assert 4 'int main() { int a[3]; a[2]=4; int *p=a; return *(1+p+1); }'
assert 2 'int main() { int a[3]; return &a[2] - &a[0]; }'
# 14 배열과 sizeof
assert 3 'int main() { int x[2]; int *y=&x; *y=3; return *x; }'
assert 3 'int main() { int x[3]; *x=3; *(x+1)=4; *(x+2)=5; return *x; }'
assert 5 'int main() { int x[3]; *x=3; *(x+1)=4; *(x+2)=5; return *(x+2); }'
assert 5 'int main() { int x[2][3]; int *y=x; y[5]=5; return x[1][2]; }'
assert 3 'int main() { int x[3]; x[0]=3; x[1]=4; x[2]=5; return x[0]; }'
assert 4 'int main() { int x; return sizeof(x); }'
assert 8 'int main() { int *x; return sizeof(x); }'
assert 12 'int main() { int x[3]; return sizeof(x); }'
assert 24 'int main() { int x[2][3]; return sizeof(x); }'
assert 12 'int main() { int x[2][3]; return sizeof(*x); }'
assert 4 'int main() { int x[2][3]; return sizeof(**x); }'
assert 8 'int main() { return sizeof(long); }'
assert 8 'int main() { return sizeof(int *); }'
# 15 전역 변수
assert 0 'int x; int main() { return x; }'
assert 3 'int x; int main() { x=3; return x; }'
assert 7 'int x; int y; int main() { x=3; y=4; return x+y; }'
assert 5 'int x[4]; int main() { x[0]=0; x[1]=1; x[2]=2; x[3]=3; return x[2]+x[3]; }'
assert 16 'int x[4]; int main() { return sizeof(x); }'
assert 12 'int g = 3 * 4; int main() { return g; }'
# 16 char와 문자열
assert 1 'int main() { char x=1; return x; }'
assert 1 'int main() { char x=1; char y=2; return x; }'
assert 1 'int main() { char x; return sizeof(x); }'
assert 10 'int main() { char x[10]; return sizeof(x); }'
assert 97 'int main() { return "abc"[0]; }'
assert 99 'int main() { return "abc"[2]; }'
assert 0 'int main() { return "abc"[3]; }'
assert 4 'int main() { return sizeof("abc"); }'
assert 10 'int main() { return "\n"[0]; }'
assert 97 "int main() { return 'a'; }"
assert 10 "int main() { return '\\n'; }"
# 17 구조체
assert 8 'int main() { struct {int a; int b;} x; return sizeof(x); }'
assert 16 'int main() { struct {char a; long b;} x; return sizeof(x); }'
assert 8 'int main() { struct {char a; int b;} x; return sizeof(x); }'
assert 3 'int main() { struct {int a; int b;} x; x.a=1; x.b=2; return x.a+x.b; }'
assert 7 'int main() { struct P {int x; int y;}; struct P p; struct P *q=&p; q->x=3; q->y=4; return p.x+p.y; }'
assert 6 'int main() { struct {int a[3];} x; x.a[0]=1; x.a[1]=2; x.a[2]=3; return x.a[0]+x.a[1]+x.a[2]; }'
# 18 논리 연산자
assert 1 'int main() { return 1 && 2; }'
assert 0 'int main() { return 1 && 0; }'
assert 1 'int main() { return 0 || 3; }'
assert 0 'int main() { return 0 || 0; }'
assert 0 'int main() { int x=0; 0 && (x=1); return x; }'
assert 0 'int main() { int x=0; 1 || (x=1); return x; }'
# 주석
assert 2 'int main() { /* 블록 주석 */ return 2; // 줄 주석
}'

echo "통과 $pass개 ${MYCC_FLAGS:+($MYCC_FLAGS)}"
