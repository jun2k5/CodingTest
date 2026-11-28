"""04편: 오프셋 vs 커서 페이지네이션."""
from datetime import timedelta

import pytest
from django.utils import timezone

from board.models import Post
from tests.conftest import save

pytestmark = pytest.mark.django_db


def make_posts(user, n):
    base = timezone.now() - timedelta(hours=1)
    posts = Post.objects.bulk_create(
        [Post(author=user, title=f"글 {i:02d}", status="published") for i in range(1, n + 1)])
    for i, p in enumerate(posts, start=1):  # auto_now_add를 덮어 시간 순서를 고정한다
        Post.objects.filter(pk=p.pk).update(created_at=base + timedelta(minutes=i))
    return posts


def titles(res):
    return [r["title"] for r in res.json()["results"]]


def test_page_number_shape(api, user):
    make_posts(user, 25)
    res = api.get("/api/v1/posts/?page=2&page_size=10")
    body = res.json()
    assert body["count"] == 25 and len(body["results"]) == 10
    assert body["next"].endswith("page=3&page_size=10")
    save("04_page_shape.txt", f"count={body['count']}\nnext={body['next']}\nprevious={body['previous']}\n"
                              f"titles={titles(res)}")


def test_page_size_capped(api, user):
    make_posts(user, 3)
    res = api.get("/api/v1/posts/?page_size=1000")
    assert res.status_code == 200  # max_page_size(100)로 잘린다


def test_offset_duplicates_when_new_post_arrives(api, user):
    make_posts(user, 6)
    p1 = titles(api.get("/api/v1/posts/?page_size=3"))
    Post.objects.create(author=user, title="새 글", status="published")  # 1쪽을 본 뒤 새 글이 생김
    p2 = titles(api.get("/api/v1/posts/?page=2&page_size=3"))
    dup = sorted(set(p1) & set(p2))
    save("04_offset_dup.txt", f"1쪽: {p1}\n(새 글 추가)\n2쪽: {p2}\n겹친 글: {dup}")
    assert dup == ["글 04"]


def test_cursor_no_duplicates(api, user):
    make_posts(user, 6)
    r1 = api.get("/api/v1/feed/?page_size=3").json()
    Post.objects.create(author=user, title="새 글", status="published")
    nxt = r1["next"].split("/api/v1/feed/")[1]
    r2 = api.get(f"/api/v1/feed/{nxt}").json()
    t1 = [r["title"] for r in r1["results"]]
    t2 = [r["title"] for r in r2["results"]]
    save("04_cursor.txt", f"1쪽: {t1}\n(새 글 추가)\n2쪽: {t2}\n겹친 글: {sorted(set(t1) & set(t2))}\n"
                          f"next 예: {r1['next'].split('?')[1][:20]}...")
    assert not set(t1) & set(t2)
    assert "count" not in r1  # 커서 방식은 전체 개수를 세지 않는다


def test_offset_count_query(api, user, django_assert_num_queries):
    make_posts(user, 5)
    # 오프셋 방식은 COUNT 1번 + 목록 1번 + 태그 프리페치 1번
    with django_assert_num_queries(3):
        api.get("/api/v1/posts/?page_size=2")
