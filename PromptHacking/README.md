# PromptHacking

velog 시리즈 "프롬프트 해킹 공격 유형"(20부), "프롬프트 해킹 사례"(21부), "프롬프트 해킹 방어 구현"(22부)의 예제다.

- 실제 LLM API를 호출하지 않는다. 외부 패키지는 pytest만 쓴다.
- `lab/toyllm.py`의 ToyLLM은 인젝션의 **구조**를 보여 주는 규칙 기반 시뮬레이터다. 실제 모델의 반응이나 성공률을 재현하지 않는다.
- 공격 예시는 무해한 목표(정해진 문장 말하기, 시험용 비밀 단어)와 예약 도메인(`example.invalid`)만 쓴다. 실제 모델을 뚫는 탈옥 문구나 최적화된 문자열은 없다.

| 폴더 | 내용 |
|---|---|
| `attacks/` | 20부 편별 예제(공격 구조와 그에 맞선 검사) |
| `cases/` | 21부 일부 편의 방어 예제 |
| `defenses/` | 22부 편별 방어 구현 |
| `outputs/` | `run_all.py`가 저장한 실행 결과 |

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt   # macOS/Linux: .venv/bin/pip
python run_all.py          # 모든 예제 실행, outputs/ 갱신
python -m pytest -q        # 테스트
python -m attacks.04_indirect_injection   # 한 편만 실행
```

Python 3.10 이상.
