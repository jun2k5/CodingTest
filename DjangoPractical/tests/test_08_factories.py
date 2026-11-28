"""08편: 팩토리로 테스트 데이터 만들기."""
import pytest

from board.models import Post, Tag
from tests.conftest import save
from tests.factories import CommentFactory, PostFactory, UserFactory

pytestmark = pytest.mark.django_db


def test_build_vs_create(django_assert_num_queries):
    with django_assert_num_queries(0):
        post = PostFactory.build()  # 저장하지 않는다(작성자도 저장 안 함)
    assert post.pk is None
    created = PostFactory()
    assert created.pk is not None and created.author.pk is not None


def test_sequence_and_subfactory():
    posts = PostFactory.create_batch(3)
    authors = {p.author.username for p in posts}
    assert len(authors) == 3  # SubFactory는 글마다 새 작성자를 만든다
    shared = UserFactory(username="alice")
    mine = PostFactory.create_batch(2, author=shared)
    assert {p.author_id for p in mine} == {shared.id}


def test_trait_and_tags():
    post = PostFactory(published=True, tags=["django", "drf"])
    assert post.status == Post.Status.PUBLISHED
    assert sorted(post.tags.values_list("name", flat=True)) == ["django", "drf"]
    PostFactory(tags=["django"])
    assert Tag.objects.filter(name="django").count() == 1  # django_get_or_create


def test_count_queries_of_factory(django_assert_num_queries):
    """팩토리 한 줄이 실제로 만드는 행 수를 확인한다."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    with CaptureQueriesContext(connection) as ctx:
        CommentFactory()
    inserts = [q["sql"].split('"')[1] for q in ctx.captured_queries if q["sql"].startswith("INSERT")]
    save("08_inserts.txt", "CommentFactory() 한 줄이 넣은 테이블:\n" + "\n".join(inserts))
    assert inserts == ["auth_user", "board_post", "auth_user", "board_comment"]


def test_api_with_factories(api):
    PostFactory.create_batch(3, published=True)
    PostFactory.create_batch(2)  # 임시 글
    assert api.get("/api/v1/posts/").json()["count"] == 3
