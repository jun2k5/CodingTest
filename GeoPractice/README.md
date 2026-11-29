# GeoPractice — GEO 정리 예제

velog 시리즈 [GEO 정리](https://velog.io/@jun2k5/geo-00-series-intro)의 예제다.
가상의 로스터리 "숲길 커피"(`forest-coffee.example`, 예시용 예약 도메인) 사이트와,
Python 표준 라이브러리로 만든 GEO 점검 도구가 들어 있다. 실제 회사·상품이 아니다.

## 실행

```bash
python -m unittest discover -s tests -v                       # 단위 테스트 13개
python tools/robots_check.py site/robots.txt                   # 05 크롤러별 허용·차단
cd tools && python robots_experiments.py && cd ..              # 05 robotparser vs RFC 9309
python tools/jsonld_extract.py site/beans/ethiopia-yirgacheffe.html   # 06
python tools/jsonld_check.py site/*.html examples/*.html        # 07
python tools/make_llms_txt.py site                             # 08 llms.txt, *.html.md 생성
docker compose up -d                                           # nginx, http://localhost:8088
python tools/crawler_view.py http://localhost:8088/js-only.html # 09
python tools/page_audit.py site/guides/hand-drip-ratio-before.html site/guides/hand-drip-ratio.html  # 11
python measure/measure.py measure/queries.csv measure/sample/responses.jsonl   # 13 (예시 데이터)
python tools/log_check.py logs/geo_access.log --verify          # 14 (공식 IP 목록 내려받음)
docker compose down
python tools/pawc.py                                           # 03 GEO 논문 지표 예
```

## 구성

| 경로 | 내용 | 글 |
|---|---|---|
| `site/` | 예제 사이트(HTML, robots.txt, sitemap.xml, llms.txt, *.html.md) | 05~11 |
| `examples/` | 일부러 틀린 구조화 데이터 | 07 |
| `tools/` | 점검·생성 도구 | 03, 05~11, 14 |
| `measure/` | 질의셋, 별칭 사전, 측정 도구, 예시 응답 | 12~13 |
| `nginx/`, `docker-compose.yml` | 예제 사이트 서버와 접근 로그 | 09, 14 |
| `outputs/` | 글에 실린 실행 결과 | 전체 |

## 주의

- `measure/sample/responses.jsonl`은 도구 시연용으로 직접 만든 가짜 응답이다. 실제 AI 서비스의 결과가 아니다.
- 크롤러 이름, 규칙, 각 서비스의 동작은 2026-11-29 공식 문서 기준이다. 문서가 바뀌면 다시 확인한다.
- `jsonld_check.py`는 연습용 규칙이다. 최종 확인은 Google Rich Results Test로 한다.
