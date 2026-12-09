# CompilerC

velog 시리즈 "C로 만드는 C 컴파일러"(24부)의 예제다. C 부분집합을 x86-64 어셈블리(GNU as, Intel 문법)로 바꾸는 컴파일러 `mycc`를 C로 구현한다.

| 경로 | 내용 | 편 |
|---|---|---|
| `steps/02_return_int.c` | 정수 하나를 돌려주는 어셈블리 출력 | 02 |
| `steps/03_add_sub.c` | 토크나이저와 덧셈·뺄셈 | 03 |
| `steps/04_calc.c` | 사칙연산 재귀 하강 + 스택 머신 | 04 |
| `src/tokenize.c` | 토크나이저, 오류 위치 표시 | 03, 06, 16 |
| `src/parse.c` | 재귀 하강 파서, 스코프, 포인터 연산, 구조체 배치 | 04~18 |
| `src/type.c` | 타입과 add_type | 13 |
| `src/codegen.c` | 스택 머신 방식 코드 생성, System V 호출 규약 | 05~18 |
| `src/fold.c` | 상수 접기 | 19 |
| `test.sh` | 식·짧은 프로그램을 종료 코드로 확인(101개) | 02~ |
| `run_c_tests.sh` | `tests/*.c`를 mycc와 gcc로 빌드해 출력 비교 | 16~ |
| `examples.sh` | 편별 실행 결과를 `outputs/`에 저장 | 전체 |

```bash
make            # mycc 빌드
make test       # test.sh(상수 접기 켬/끔) + run_c_tests.sh
./examples.sh   # outputs/ 갱신
./mycc -o out.s prog.c && gcc -o prog out.s && ./prog
./mycc --tokens prog.c     # 토큰 목록
./mycc --ast prog.c        # 타입이 붙은 AST
./mycc -fno-fold prog.c    # 상수 접기 끄기
```

- x86-64 리눅스(System V AMD64 ABI)에서만 동작한다. 확인한 환경: WSL Ubuntu 24.04, gcc 13.3, binutils 2.42.
- 지원: char·int·long·포인터·배열·구조체, 지역·전역 변수, if/while/for/break/continue, 함수 정의와 호출(인자 6개까지), 문자열·문자 리터럴, sizeof, 캐스트, &&·||, 상수 접기.
- 지원하지 않음: 전처리기, unsigned, 부동소수점, ++·+= 같은 복합 연산자, switch, 초기값 목록, 구조체 대입·값 전달, void 반환형 등. 교육용 구현이다.
- 메모리는 해제하지 않는다(컴파일러는 짧게 실행되고 끝나기 때문, 21편).
