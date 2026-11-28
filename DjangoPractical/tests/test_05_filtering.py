"""05편: 필터·정렬·검색."""
import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from board.models import Post, Tag
from tests.conftest import save, show

pytestmark = pytest.mark.django_db


@pytest.fixture
def data(user, other):
    django = Tag.objects.create(name="django")
    sql = Tag.objects.create(name="sql")
    p1 = Post.objects.create(author=user, title="Django ORM 정리", content="쿼리셋", status="published",
                             view_count=30)
    p2 = Post.objects.create(author=user, title="인덱스 설계", content="B-tree와 Django", status="published",
                             view_count=10)
    p3 = Post.objects.create(author=other, title="SQL 조인", content="조인 종류", status="published",
                             view_count=20)
    p1.tags.add(django)
    p2.tags.add(django, sql)
    p3.tags.add(sql)


def titles(res):
    return [r["title"] for r in res.json()["results"]]


def test_filters(api, data):
    lines = []
    for q in ["author=alice", "tag=SQL", "tag=django&author=bob", "search=django",
              "ordering=-view_count", "ordering=title"]:
        res = api.get(f"/api/v1/posts/?{q}")
        lines.append(f"?{q:<24} → {titles(res)}")
    text = "\n".join(lines)
    save("05_filters.txt", text)
    assert "?search=django" in text


def test_invalid_filter_value_400(api, data):
    res = api.get("/api/v1/posts/?created_after=어제")
    assert res.status_code == 400
    save("05_invalid.txt", show("GET /api/v1/posts/?created_after=어제", res))


def test_unknown_ordering_ignored(api, data):
    """허용 목록에 없는 정렬 필드는 무시된다(에러가 아니라 기본 정렬)."""
    default = titles(api.get("/api/v1/posts/"))
    assert titles(api.get("/api/v1/posts/?ordering=author__password")) == default


def test_search_sql(api, data):
    with CaptureQueriesContext(connection) as ctx:
        api.get("/api/v1/posts/?search=django")
    sql = next(q["sql"] for q in ctx.captured_queries if "UPPER" in q["sql"] and "LIMIT" in q["sql"])
    where = sql[sql.index('WHERE ("board_post"."status"'):sql.index(" ORDER BY")]
    save("05_search_sql.txt", where)
    assert "LIKE UPPER" in where
