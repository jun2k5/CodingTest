"""11~14편용 대량 데이터. 무작위 값 없이 만들어 실행할 때마다 같은 데이터가 생긴다.

사용자 1,000명, 글 200,000개(10개 중 9개 발행), 5분 간격 작성 시각.
모듈 범위로 한 번 넣고 모듈이 끝나면 지운다. 다른 테스트는 빈 DB를 본다.
"""
import pytest
from django.db import connection

USERS = 1000
POSTS = 200_000

SEED_SQL = f"""
INSERT INTO auth_user (id, password, is_superuser, username, first_name, last_name, email,
                       is_staff, is_active, date_joined)
SELECT 100000 + i, '!', false, 'perf' || i, '', '', '', false, true, now()
FROM generate_series(1, {USERS}) AS i;

INSERT INTO board_post (author_id, title, content, status, view_count, created_at, updated_at)
SELECT 100000 + 1 + (i % {USERS}),
       '글 ' || i,
       '본문 ' || i,
       CASE WHEN i % 10 = 0 THEN 'draft' ELSE 'published' END,
       (i * 7919) % 10000,
       timestamptz '2025-01-01 00:00:00+09' + (i * interval '5 minutes'),
       timestamptz '2025-01-01 00:00:00+09' + (i * interval '5 minutes')
FROM generate_series(1, {POSTS}) AS i;

"""

CLEAN_SQL = "DELETE FROM board_post WHERE author_id > 100000; DELETE FROM auth_user WHERE id > 100000;"


@pytest.fixture(scope="module")
def perf_data(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        with connection.cursor() as cur:
            cur.execute(SEED_SQL)
            # 방문 맵(visibility map)을 채워 Heap Fetches가 실행마다 같게 한다. VACUUM은 트랜잭션 밖에서만 된다.
            cur.execute("VACUUM ANALYZE auth_user")
            cur.execute("VACUUM ANALYZE board_post")
        yield
        with connection.cursor() as cur:
            cur.execute(CLEAN_SQL)


def explain(sql: str, params=None) -> str:
    """시간·비용을 뺀 EXPLAIN ANALYZE. 실제 행 수와 노드 모양만 남겨 실행마다 같게 한다.
    병렬 실행은 작업자마다 행 수가 달라지므로 끈다."""
    with connection.cursor() as cur:
        cur.execute("SET LOCAL max_parallel_workers_per_gather = 0")
        cur.execute("EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF, BUFFERS OFF) " + sql, params)
        return "\n".join(r[0] for r in cur.fetchall())


def explain_full(sql: str, params=None) -> str:
    """비용·시간까지 포함한 EXPLAIN ANALYZE(실행마다 다르다)."""
    with connection.cursor() as cur:
        cur.execute("EXPLAIN (ANALYZE, BUFFERS) " + sql, params)
        return "\n".join(r[0] for r in cur.fetchall())


def run_sql(sql: str):
    with connection.cursor() as cur:
        cur.execute(sql)
