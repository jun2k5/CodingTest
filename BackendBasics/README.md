# BackendBasics — 백엔드 기본기 정리 예제

velog 시리즈 [백엔드 기본기 정리](https://velog.io/@jun2k5/bb-00-series-intro)의 예제다.
네트워크·리눅스 실습은 Docker의 Ubuntu 24.04 + systemd 컨테이너에서, 웹 보안 실습은 로컬 Django 6.1.3 앱에서 했다.

## 실행

```bash
# 리눅스 실습 컨테이너
docker build -t bb-systemd:1 docker/systemd
docker run -d --name bblab --privileged --cgroupns=host \
  -v /sys/fs/cgroup:/sys/fs/cgroup:rw --tmpfs /run --tmpfs /run/lock bb-systemd:1
python tools/lab.py labs/02_tcp.sh          # 실행 결과 → outputs/02_tcp.txt
docker rm -f bblab

# Django 보안 실습
python -m venv .venv && .venv/Scripts/python -m pip install --upgrade pip
.venv/Scripts/python -m pip install -r webapp/requirements.txt
cd webapp
python manage.py test shop -v 2              # 7개
python demo.py 15                            # 07, 15, 16, 17, 18, 20
```

Git Bash에서 `docker run -v /sys/...`가 경로 변환으로 실패하면 `MSYS_NO_PATHCONV=1`을 붙인다.

## 구성

| 경로 | 내용 | 글 |
|---|---|---|
| `labs/` | 컨테이너에서 돌리는 실습 스크립트, 실습 앱(shopapp.py), nginx 설정 | 01~13 |
| `deploy/shopapp.service` | systemd 유닛 | 10 |
| `docker/systemd/` | 실습 컨테이너 이미지 | 전체 |
| `webapp/` | Django 예제 앱(취약 vuln_ / 안전 safe_ 뷰, demo.py, tests.py) | 07, 15~20 |
| `cors_page/` | CORS 실습 페이지(포트 8001에서 띄움) | 07 |
| `supply/` | pip-audit·해시 고정 실습 파일 | 19 |
| `outputs/` | 글에 실린 실행 결과 | 전체 |

## 주의

- `webapp`의 `vuln_` 뷰는 일부러 취약하게 만든 로컬 실습 코드다. 배포하지 않는다.
- `SECRET_KEY` 기본값은 로컬 실습용이다. 운영에서는 환경 변수 `DJANGO_SECRET_KEY`로 넣는다.
- 실습 컨테이너는 `--privileged`로 띄운다. 실습이 끝나면 지운다.
