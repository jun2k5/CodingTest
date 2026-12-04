# Prompting

velog 시리즈 "Claude 프롬프트 작성법"의 예제다. **실제 Claude API를 호출하지 않는다.** `examples/fake_claude.py`가 anthropic SDK의 HTTP 요청을 로컬에서 가로채 기록하고, 미리 정한 "가상 응답"을 돌려준다. 그래서 출력에 나오는 응답 문장은 Claude가 실제로 쓴 것이 아니다. 예제가 확인하는 것은 요청 본문의 모양과 응답을 처리하는 코드다. API 키는 필요 없다(가짜 키 `local-test-key`만 쓴다).

- `examples/NN_*.py`: 편 번호별 예제. `python -m examples.05_thinking_effort`처럼 실행한다.
- `outputs/`: `python run_all.py` 실행 결과
- `tests/`: `python -m pytest -q`

환경: Python 3.14, anthropic 2.17.0, pydantic 2.14, pytest 9.
