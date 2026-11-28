"""14편: pg_stat_statements로 느린·잦은 쿼리 찾기.
compose의 PostgreSQL은 shared_preload_libraries=pg_stat_statements로 떠 있다."""
import pytest
from django.db import connection

from tests.conftest import save
from tests.factories import CommentFactory, PostFactory

pytestmark = [pytest.mark.django_db, pytest.mark.pgstat]


def stat_rows(limit=6):
    with connection.cursor() as cur:
        cur.execute("""
            SELECT calls, rows, regexp_replace(query, '\\s+', ' ', 'g')
            FROM pg_stat_statements
            WHERE dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
              AND query LIKE '%%board_%%' AND query NOT LIKE '%%pg_stat_statements%%'
            ORDER BY calls DESC, query
            LIMIT %s""", [limit])
        return cur.fetchall()


def test_extension_ready():
    with connection.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS pg_stat_statements")
        cur.execute("SHOW shared_preload_libraries")
        assert "pg_stat_statements" in cur.fetchone()[0]


def test_find_frequent_queries(api):
    posts = PostFactory.create_batch(3, published=True, tags=["django"])
    for p in posts:
        CommentFactory.create_batch(2, post=p)
    with connection.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS pg_stat_statements")
        cur.execute("SELECT pg_stat_statements_reset()")
    for _ in range(5):
        api.get("/api/v1/posts/")
    for p in posts:
        api.get(f"/api/v1/posts/{p.id}/")
    rows = stat_rows(8)
    text = "\n".join(f"calls={c:<2} rows={r:<3} {q[:110]}" for c, r, q in rows)
    save("14_top.txt", text)
    # 목록 5번 → COUNT·목록·태그가 각각 5번, 상세 3번 → 조회수 UPDATE 3번
    assert rows[0][0] >= 5
    assert any("UPDATE" in q and c == 3 for c, _, q in rows)


def test_parameters_are_normalized(api):
    """값만 다른 쿼리는 $1로 바뀌어 한 줄로 합쳐진다."""
    posts = PostFactory.create_batch(3, published=True)
    with connection.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS pg_stat_statements")
        cur.execute("SELECT pg_stat_statements_reset()")
    for p in posts:
        api.get(f"/api/v1/posts/{p.id}/")
    updates = [(c, q) for c, _, q in stat_rows(20) if q.startswith("UPDATE")]
    save("14_normalized.txt", "\n".join(f"calls={c} {q}" for c, q in updates))
    assert len(updates) == 1 and "$1" in updates[0][1]


def test_old_join_count_shape():
    """댓글 수를 JOIN 집계로 붙였을 때(13편에서 고치기 전) 통계에 보이던 COUNT 모양."""
    from django.db.models import Count

    from board.models import Post

    PostFactory.create_batch(3, published=True)
    with connection.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS pg_stat_statements")
        cur.execute("SELECT pg_stat_statements_reset()")
    for _ in range(5):
        Post.objects.filter(status="published").annotate(c=Count("comments", distinct=True)).count()
    rows = [r for r in stat_rows(20) if "COUNT" in r[2]]
    save("14_old_count.txt", "\n".join(f"calls={c:<2} rows={r:<3} {q[:110]}" for c, r, q in rows))
    assert rows and "LEFT OUTER JOIN" in rows[0][2]
