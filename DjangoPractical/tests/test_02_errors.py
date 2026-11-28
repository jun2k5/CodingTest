"""02편: 상태 코드와 에러 응답 형식."""
import pytest

from board.models import Post
from tests.conftest import save, show

pytestmark = pytest.mark.django_db


def test_401_without_token(api):
    res = api.post("/api/v1/posts/", {"title": "제목"}, format="json")
    assert res.status_code == 401
    assert res["WWW-Authenticate"] == "Token"
    save("02_401.txt", show("POST /api/v1/posts/  (토큰 없음)", res, ("WWW-Authenticate",)))


def test_403_not_author(bob_api, user):
    post = Post.objects.create(author=user, title="alice 글", status="published")
    res = bob_api.patch(f"/api/v1/posts/{post.id}/", {"title": "바꿈"}, format="json")
    assert res.status_code == 403
    save("02_403.txt", show("PATCH /api/v1/posts/{id}/  (bob)", res))


def test_404_and_draft_hidden(bob_api, user):
    """남의 임시 글은 403이 아니라 404: 있다는 사실도 알려 주지 않는다."""
    draft = Post.objects.create(author=user, title="alice 임시 글")
    res = bob_api.get(f"/api/v1/posts/{draft.id}/")
    assert res.status_code == 404
    save("02_404.txt", show("GET /api/v1/posts/{id}/  (bob, 남의 임시 글)", res))


def test_400_validation_shape(auth):
    res = auth.post("/api/v1/posts/", {"title": " ", "tags": ["a", "A"]}, format="json")
    assert res.status_code == 400
    body = res.json()["error"]
    assert body["code"] == "validation_error" and set(body["details"]) == {"title", "tags"}
    save("02_400.txt", show("POST /api/v1/posts/  {\"title\": \" \", \"tags\": [\"a\", \"A\"]}", res))


def test_405_and_allow_header(auth):
    res = auth.put("/api/v1/feed/", {}, format="json")
    assert res.status_code == 405
    save("02_405.txt", show("PUT /api/v1/feed/", res, ("Allow",)))


def test_409_conflict(auth, user):
    post = Post.objects.create(author=user, title="이미 발행", content="열 글자가 넘는 본문입니다",
                               status="published")
    res = auth.post(f"/api/v1/posts/{post.id}/publish/")
    assert res.status_code == 409
    save("02_409.txt", show("POST /api/v1/posts/{id}/publish/  (이미 발행)", res))


def test_415_unsupported_media(auth):
    res = auth.post("/api/v1/posts/", "title=x", content_type="text/plain")
    assert res.status_code == 415
    save("02_415.txt", show("POST /api/v1/posts/  (Content-Type: text/plain)", res))


def test_unknown_version_is_404(api):
    res = api.get("/api/v3/posts/")
    assert res.status_code == 404
