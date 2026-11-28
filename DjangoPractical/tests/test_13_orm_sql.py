"""13편: ORM이 만드는 SQL 확인과 N+1."""
import pytest
from django.db import connection
from django.db.models import Count
from django.test.utils import CaptureQueriesContext

from board.models import Comment, Post
from tests.conftest import save
from tests.factories import CommentFactory, PostFactory

pytestmark = pytest.mark.django_db


def sql_of(qs) -> str:
    return str(qs.query)


def test_select_related_is_join():
    qs = Post.objects.select_related("author").only("id", "title", "author__username")
    sql = sql_of(qs)
    save("13_select_related.txt", sql)
    assert 'INNER JOIN "auth_user"' in sql


def test_prefetch_related_is_second_query():
    posts = PostFactory.create_batch(3, published=True, tags=["django"])
    with CaptureQueriesContext(connection) as ctx:
        list(Post.objects.filter(id__in=[p.id for p in posts]).prefetch_related("tags"))
    sqls = [q["sql"] for q in ctx.captured_queries]
    save("13_prefetch.txt", f"쿼리 {len(sqls)}개\n" + "\n".join(s.split(" FROM ")[1][:120] for s in sqls))
    assert len(sqls) == 2 and " IN (" in sqls[1]


def test_annotate_count():
    sql = sql_of(Post.objects.annotate(comment_count=Count("comments")).values("id", "comment_count"))
    save("13_annotate.txt", sql)
    assert "LEFT OUTER JOIN" in sql and "GROUP BY" in sql


def test_lazy_evaluation():
    """쿼리셋은 평가될 때 실행된다. 같은 쿼리셋을 두 번 평가하면 캐시를 쓴다."""
    PostFactory.create_batch(2, published=True)
    with CaptureQueriesContext(connection) as ctx:
        qs = Post.objects.filter(status="published")  # 아직 실행 안 함
        before = len(ctx.captured_queries)
        list(qs)
        list(qs)  # 결과 캐시
        qs.count()  # 결과 캐시가 있으면 COUNT 쿼리 없이 캐시 길이를 쓴다
        after_cached = len(ctx.captured_queries)
        Post.objects.filter(status="published").count()  # 새 쿼리셋 → COUNT 실행
    lines = [f"filter()만: {before}쿼리", f"list() 두 번 + count(): {after_cached}쿼리",
             f"새 쿼리셋 count(): {len(ctx.captured_queries) - after_cached}쿼리"]
    save("13_lazy.txt", "\n".join(lines))
    assert (before, after_cached) == (0, 1)


def test_exists_vs_count():
    PostFactory.create_batch(3, published=True)
    with CaptureQueriesContext(connection) as ctx:
        Post.objects.filter(status="published").exists()
        Post.objects.filter(status="published").count()
    exists_sql, count_sql = (q["sql"] for q in ctx.captured_queries)
    save("13_exists.txt", f"exists(): {exists_sql}\ncount():  {count_sql}")
    assert "LIMIT 1" in exists_sql


def test_n_plus_one_in_loop():
    post = PostFactory(published=True)
    CommentFactory.create_batch(5, post=post)
    with CaptureQueriesContext(connection) as bad:
        names = [c.author.username for c in Comment.objects.filter(post=post)]
    with CaptureQueriesContext(connection) as good:
        names2 = [c.author.username for c in Comment.objects.filter(post=post).select_related("author")]
    save("13_loop.txt", f"댓글 5개 작성자 이름: select_related 없음 {len(bad)}쿼리, 있음 {len(good)}쿼리")
    assert names == names2 and (len(bad), len(good)) == (6, 1)


def test_orm_explain(django_db_blocker):
    plan = Post.objects.filter(id=1).explain()
    assert "Index Scan" in plan or "Seq Scan" in plan


def test_count_sql_join_vs_subquery():
    """페이지네이션은 목록 쿼리셋에 count()를 부른다. 댓글 수를 어떻게 붙였는지에 따라 COUNT가 달라진다."""
    from board.views import comment_count_subquery

    base = Post.objects.filter(status="published")
    with CaptureQueriesContext(connection) as ctx:
        base.annotate(comment_count=Count("comments", distinct=True)).count()
        base.annotate(comment_count=comment_count_subquery()).count()
    join_sql, sub_sql = (q["sql"] for q in ctx.captured_queries)
    save("13_count_sql.txt", "\n".join(["[JOIN + GROUP BY 집계]", join_sql, "", "[상관 서브쿼리]", sub_sql]))
    assert "GROUP BY" in join_sql and "GROUP BY" not in sub_sql
