# 주문 API (Django 5.2 + DRF)

## 명령
- 테스트: `.venv/Scripts/python -m pytest -q` (특정 파일: `-q orders/tests/test_orders_api.py`)
- 마이그레이션 생성: `.venv/Scripts/python manage.py makemigrations orders`
- 마이그레이션 SQL 확인: `.venv/Scripts/python manage.py sqlmigrate orders <번호>`

## 구조
- 앱은 `orders` 하나. 모델 `orders/models.py`, 시리얼라이저 `orders/serializers.py`, 뷰셋 `orders/views.py`, 라우터 `orders/urls.py`
- 테스트는 `orders/tests/`에 pytest 함수로 쓴다. 픽스처 `user`, `api`와 `make_order()`를 재사용한다

## 규칙
- 목록 조회는 `select_related`/`prefetch_related`로 쿼리 수를 고정하고 `django_assert_max_num_queries`로 테스트한다
- 사용자 데이터는 `get_queryset()`에서 `owner=self.request.user`로 거른다
- 마이그레이션 파일은 손으로 쓰지 않고 `makemigrations`로 만든다. 이미 적용된 마이그레이션은 고치지 않는다
- 비밀값은 코드에 넣지 않고 환경 변수로 읽는다
- 테스트를 통과시키려고 기존 테스트의 기대값을 바꾸지 않는다. 바꿔야 하면 이유를 먼저 말한다

## Code Review Rules
- 권한 검사 없는 queryset, N+1 쿼리, 손으로 쓴 마이그레이션을 P1로 본다

## 완료 조건
- 작업이 끝나면 전체 테스트를 실행하고 명령과 결과(통과 수)를 보고한다
