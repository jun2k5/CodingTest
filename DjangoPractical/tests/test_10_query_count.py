"""10편: 쿼리 수 테스트. coverage 측정 결과는 tools/run_coverage.py가 outputs/10_coverage.txt에 남긴다."""
import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from board.models import Post
from board.views import with_list_relations
from tests.conftest import save
from tests.factories import CommentFactory, PostFactory

pytestmark = pytest.mark.django_db


def make(n):
    for _ in range(n):
        post = PostFactory(published=True, tags=["django", "drf"])
        CommentFactory.create_batch(2, post=post)


@pytest.mark.parametrize("n", [1, 5, 20])
def test_list_query_count_is_constant(api, n, django_assert_num_queries):
    make(n)
    with django_assert_num_queries(3):  # COUNT + 목록(작성자 JOIN, 댓글 수 집계) + 태그 프리페치
        res = api.get("/api/v1/posts/")
    assert res.json()["count"] == n


def test_naive_queryset_grows(api):
    """select_related·prefetch_related·annotate 없이 직렬화하면 글 수에 비례해 늘어난다."""
    from board.serializers import PostSerializer

    lines = []
    for n in (1, 5, 20):
        Post.objects.all().delete()
        make(n)
        with CaptureQueriesContext(connection) as naive:
            data = [PostSerializer(p).data | {"comments": p.comments.count()} for p in Post.objects.all()]
        with CaptureQueriesContext(connection) as tuned:
            data2 = PostSerializer(with_list_relations(Post.objects.all()), many=True).data
        assert len(data) == len(data2) == n
        lines.append(f"글 {n:>2}개: 최적화 전 {len(naive):>2}쿼리, 후 {len(tuned)}쿼리")
    save("10_naive.txt", "\n".join(lines))
    assert lines[-1].endswith("후 2쿼리")
