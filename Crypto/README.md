# Crypto

velog 시리즈 "암호화 기법 정리"의 예제다. 원리를 보여 주는 학습용 구현(AES 한 블록, SHA-256, ECDSA, Paillier 등)과 실제 라이브러리 사용 예가 섞여 있다. 학습용 구현은 부채널 방어가 없으므로 운영 환경에 쓰지 않는다. 공격 예제(패딩 오라클, nonce 재사용, 길이 확장)는 로컬 장난감 데이터에만 동작한다. 키와 비밀번호는 모두 시험값이다.

- `examples/NN_*.py`: 편 번호별 예제. `python -m examples.04_aes_toy`처럼 실행한다.
- `outputs/`: `python run_all.py` 실행 결과
- `tests/`: `python -m pytest -q`

환경: Python 3.14, cryptography 51(ML-KEM·ML-DSA·Argon2id 포함), pytest 9.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python run_all.py
.venv/Scripts/python -m pytest -q
```
