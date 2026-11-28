"""03편: 시리얼라이저 검증."""
import json

import pytest

from board.models import Post, Tag
from board.serializers import PostSerializer
from tests.conftest import save, show

pytestmark = pytest.mark.django_db


def test_field_level_strip_and_length():
    s = PostSerializer(data={"title": "  제목  "})
    assert s.is_valid(), s.errors
    assert s.validated_data["title"] == "제목"
    s = PostSerializer(data={"title": " a "})
    assert not s.is_valid()
    assert s.errors["title"] == ["제목은 공백을 빼고 2자 이상이다."]


def test_tags_rules():
    cases = {
        "중복(대소문자)": ["django", "Django"],
        "형식": ["공백 있음"],
        "개수 초과": ["a", "b", "c", "d", "e", "f"],
    }
    lines = []
    for name, tags in cases.items():
        s = PostSerializer(data={"title": "태그 검사", "tags": tags})
        assert not s.is_valid()
        lines.append(f"{name}: {json.dumps(s.errors['tags'], ensure_ascii=False)}")
    text = "\n".join(lines)
    save("03_tags.txt", text)
    assert "같은 태그를 두 번 넣을 수 없다." in text


def test_read_only_fields_ignored(auth, user):
    res = auth.post("/api/v1/posts/", {"title": "읽기 전용 필드", "status": "published",
                                       "view_count": 999, "author": "bob"}, format="json")
    body = res.json()
    assert res.status_code == 201
    assert (body["status"], body["view_count"], body["author"]) == ("draft", 0, "alice")
    save("03_read_only.txt", show('POST /api/v1/posts/  {"status": "published", "view_count": 999, '
                                  '"author": "bob", ...}', res))


def test_tags_created_once(auth):
    auth.post("/api/v1/posts/", {"title": "글 하나", "tags": ["django", "drf"]}, format="json")
    auth.post("/api/v1/posts/", {"title": "글 둘", "tags": ["DRF", "test"]}, format="json")
    assert sorted(Tag.objects.values_list("name", flat=True)) == ["django", "drf", "test"]


def test_object_level_publish_rule(auth, user):
    post = Post.objects.create(author=user, title="짧은 글", content="짧다")
    res = auth.post(f"/api/v1/posts/{post.id}/publish/")
    assert res.status_code == 400
    save("03_publish_rule.txt", show("POST /api/v1/posts/{id}/publish/  (본문 3자)", res))
