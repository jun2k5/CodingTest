---
name: add-endpoint
description: orders 앱에 새 DRF 엔드포인트를 추가할 때 쓴다. 기존 뷰셋·라우터·테스트 관례를 따르고 쿼리 수 테스트까지 만든다.
---

# 엔드포인트 추가 절차

요청은 호출할 때 함께 적은 내용이다.

1. `orders/views.py`, `orders/serializers.py`, `orders/urls.py`, `orders/tests/test_orders_api.py`를 먼저 읽고 기존 패턴을 따른다.
2. 실패하는 테스트를 먼저 쓴다: 권한(비로그인 403, 남의 데이터 안 보임), 정상 응답, 쿼리 수 상한.
3. 테스트가 실패하는 것을 확인한 뒤 구현한다. 모델이 바뀌면 `makemigrations`로 마이그레이션을 만든다.
4. 전체 테스트를 실행한다.
5. 바꾼 파일 목록, 실행한 명령, 통과 수를 보고한다.
