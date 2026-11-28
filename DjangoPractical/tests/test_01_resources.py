"""01편: 리소스와 URL 설계."""
import pytest
from django.urls import get_resolver

from board.models import Post
from tests.conftest import save, show

pytestmark = pytest.mark.django_db


def test_url_map():
    """라우터가 만든 URL과 직접 만든 하위 리소스 URL을 모은다."""
    rows = []

    def walk(patterns, prefix):
        for p in patterns:
            route = prefix + str(p.pattern)
            if hasattr(p, "url_patterns"):
                walk(p.url_patterns, route)
            elif route.startswith("^api/(") and "format" not in route and p.name != "api-root":
                clean = route.replace("^api/(?P<version>v1|v2)/", "/api/<version>/")
                clean = clean.replace("(?P<pk>[^/.]+)", "<pk>").replace("^", "").replace("$", "")
                rows.append(f"{clean}  [{p.name}]")

    walk(get_resolver().url_patterns, "")
    text = "\n".join(sorted(set(rows)))
    save("01_urls.txt", text)
    assert "/api/<version>/posts/<int:post_id>/comments/  [post-comments]" in text


def test_create_returns_201_with_location(auth):
    res = auth.post("/api/v1/posts/", {"title": "첫 글", "content": "본문입니다"}, format="json")
    assert res.status_code == 201
    assert res["Location"] == f"/api/v1/posts/{res.json()['id']}/"
    save("01_create.txt", show("POST /api/v1/posts/", res, ("Location",)))


def test_subresource_comment(auth, user):
    post = Post.objects.create(author=user, title="댓글 달 글", status="published")
    res = auth.post(f"/api/v1/posts/{post.id}/comments/", {"content": "좋은 글"}, format="json")
    assert res.status_code == 201
    res2 = auth.get(f"/api/v1/posts/{post.id}/comments/")
    save("01_comments.txt", show("GET /api/v1/posts/{id}/comments/", res2))
    assert res2.json()["count"] == 1


def test_action_instead_of_status_field(auth, user):
    """상태 변경은 PATCH status 대신 동작 URL로: status는 읽기 전용이다."""
    post = Post.objects.create(author=user, title="발행할 글", content="열 글자가 넘는 본문입니다")
    res = auth.patch(f"/api/v1/posts/{post.id}/", {"status": "published"}, format="json")
    post.refresh_from_db()
    assert res.status_code == 200 and post.status == "draft"
    res = auth.post(f"/api/v1/posts/{post.id}/publish/")
    assert res.status_code == 200 and res.json()["status"] == "published"
    save("01_publish.txt", show("POST /api/v1/posts/{id}/publish/", res))


def test_delete_returns_204(auth, user):
    post = Post.objects.create(author=user, title="지울 글")
    res = auth.delete(f"/api/v1/posts/{post.id}/")
    assert res.status_code == 204 and res.content == b""
