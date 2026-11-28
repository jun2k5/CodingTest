# DjangoPractical — Django 백엔드 실전 정리 예제

velog 시리즈 [Django 백엔드 실전 정리](https://velog.io/@jun2k5/djprac-00-series-intro)의 예제 프로젝트다.
게시글·댓글·태그·첨부파일 API로 API 설계, 테스트, PostgreSQL 튜닝, S3 Presigned 업로드, Docker 배포를 실행해 확인했다.

## 실행

```bash
docker compose up -d db s3                      # PostgreSQL 17(54330), SeaweedFS S3(18333)
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt   # macOS·Linux는 .venv/bin/python
.venv/Scripts/python manage.py migrate
.venv/Scripts/python manage.py setup_bucket
.venv/Scripts/python -m pytest -q -m "not docker"            # 17~22편(docker 표시)은 따로
.venv/Scripts/python tools/run_coverage.py                   # outputs/10_coverage.txt
```

앱까지 컨테이너로 띄우기(18편):

```bash
docker compose --profile app build app
docker compose --profile app run --rm app python manage.py migrate
docker compose --profile app run --rm app python manage.py setup_bucket
docker compose --profile app up -d app nginx     # http://127.0.0.1:18080
```

비밀번호·키(`dprac-local-only`, `localdev-*`, `.env.compose`)는 모두 로컬 실습용 값이다.

## 구성

| 경로 | 내용 | 글 |
|---|---|---|
| `board/` | 글·댓글·태그 API, 필터, 페이지네이션, 권한 | 01~06, 13 |
| `core/` | 에러 형식, 요청 ID 미들웨어, JSON 로그, 헬스 체크 | 02, 22 |
| `uploads/` | Presigned 업로드, 검증, 저장소 연결 | 15, 16 |
| `config/settings.py` | 환경 변수 설정, 운영 보안 설정 | 19 |
| `tests/test_NN_*.py` | 편 번호별 테스트. 글의 실행 결과는 `outputs/`에 남는다 | 전체 |
| `tests/perfdata.py` | 글 20만 개 실험 데이터 | 11~12 |
| `Dockerfile`, `docker/` | 멀티 스테이지 이미지, Nginx 설정, 비교용 단일 스테이지 | 17, 18 |
| `docker-compose.yml` | db·s3(기본), app·nginx(`--profile app`) | 18 |
| `.github/workflows/` | CI·CD 예시(이 저장소 위치에서는 실행되지 않음) | 20, 21 |
| `scripts/deploy.sh` | 마이그레이션 → 교체 → 헬스 체크 → 실패 시 롤백 | 21, 22 |

## 참고

- 처음 계획한 MinIO는 공식 이미지를 받을 수 없어 S3 호환 SeaweedFS 4.55로 바꿨다.
- AWS(S3, EC2)는 실제로 쓰지 않았다. AWS 고유 설정은 글에서 문서 기준으로만 다뤘다.
- 테스트 결과: `pytest -m "not docker"` 97개, docker 표시 14개, coverage 94%(2026-11-29).
