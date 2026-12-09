# CompilerPy

velog 시리즈 "Python으로 만드는 컴파일러"(23부)의 예제다. 작은 언어 mini를 렉서부터 x86-64 어셈블리까지 Python으로 구현한다.

| 파일 | 내용 | 편 |
|---|---|---|
| `mini/lexer.py` | 렉서(손으로 짠 스캐너) | 03, 04 |
| `mini/parser.py` | 재귀 하강 + Pratt 파서, 패닉 모드 복구 | 05, 06, 08 |
| `mini/rd_expr.py` | 우선순위 단계마다 함수를 둔 식 파서(비교용) | 05 |
| `mini/ast.py` | AST 노드와 출력 | 07 |
| `mini/interp.py` | 트리 순회 인터프리터 | 09 |
| `mini/resolver.py`, `mini/typecheck.py` | 이름 해석, 타입 검사 | 10, 11 |
| `mini/bytecode.py`, `mini/vm.py` | 바이트코드 컴파일러와 스택 VM | 12~14 |
| `mini/ir.py`, `mini/cfg.py` | 3주소 코드, 기본 블록, IR 실행기 | 15, 16 |
| `mini/opt.py`, `mini/dataflow.py` | 상수 전파, 복사 전파, 생존 변수, 죽은 코드 제거 | 17, 18 |
| `mini/ssa.py` | 지배자, 지배 경계, SSA 변환과 되돌리기 | 19 |
| `mini/regalloc.py` | 선형 스캔 레지스터 할당 | 20 |
| `mini/x86.py` | x86-64 어셈블리 생성(System V, Intel 문법) | 21 |
| `mini/fuzz.py` | 차등 테스트용 무작위 프로그램 생성기 | 22 |

```bash
python run_all.py                              # 예제 실행, outputs/ 갱신
python -m pytest -q                            # 테스트
python -m mini.driver run programs/fib.mini    # 인터프리터
python -m mini.driver vm programs/fib.mini     # 바이트코드 VM
python -m mini.driver ir programs/fib.mini -O  # 최적화한 IR
python -m mini.driver asm programs/fib.mini    # x86-64 어셈블리
python -m mini.driver native programs/fib.mini # gcc로 빌드해 실행
```

- Python 3.10 이상. 외부 패키지는 pytest만 쓴다.
- 네이티브 실행은 x86-64 리눅스의 gcc가 필요하다. Windows에서는 WSL(기본 배포판 이름 `Ubuntu-24.04`, 환경 변수 `MINI_WSL_DISTRO`로 바꿈) 안의 gcc를 부른다. 확인한 환경: WSL Ubuntu 24.04, gcc 13.3, binutils 2.42.
- 교육용 구현이다. 오류 처리와 성능은 실제 컴파일러 수준이 아니다.
