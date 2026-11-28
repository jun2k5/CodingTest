"""06편: 권한·인증, 버전 관리, OpenAPI."""
import pytest
import yaml
from django.core.management import call_command
from rest_framework.test import APIClient

from board.models import Post
from tests.conftest import save

pytestmark = pytest.mark.django_db


def test_permission_matrix(auth, bob_api, user):
    pub = Post.objects.create(author=user, title="alice 발행 글", status="published")
    draft = Post.objects.create(author=user, title="alice 임시 글")
    who = {"익명": APIClient(), "alice(작성자)": auth, "bob": bob_api}
    rows = []
    for name, c in who.items():
        r = [c.get(f"/api/v1/posts/{pub.id}/").status_code,
             c.get(f"/api/v1/posts/{draft.id}/").status_code,
             c.patch(f"/api/v1/posts/{pub.id}/", {"title": "수정 시도"}, format="json").status_code]
        rows.append(f"{name:<12} 발행글 조회 {r[0]}  임시글 조회 {r[1]}  발행글 수정 {r[2]}")
    text = "\n".join(rows)
    save("06_matrix.txt", text)
    assert rows[0].endswith("발행글 수정 401") and rows[2].endswith("발행글 수정 403")


def test_versions_differ(api, user):
    Post.objects.create(author=user, title="버전 비교", status="published")
    v1 = api.get("/api/v1/posts/").json()["results"][0]["author"]
    v2 = api.get("/api/v2/posts/").json()["results"][0]["author"]
    save("06_versions.txt", f"v1 author: {v1!r}\nv2 author: {v2!r}")
    assert v1 == "alice" and v2 == {"id": user.id, "username": "alice"}


def test_openapi_schema(tmp_path):
    out = tmp_path / "schema.yml"
    call_command("spectacular", "--file", str(out), "--validate")
    schema = yaml.safe_load(out.read_text(encoding="utf-8"))
    paths = sorted(schema["paths"])
    ops = schema["paths"]["/api/v1/posts/"]["get"]
    params = sorted(p["name"] for p in ops["parameters"])
    save("06_schema.txt", "paths:\n" + "\n".join(f"  {p}" for p in paths) + f"\nGET posts 파라미터: {params}")
    assert "search" in params and "tag" in params
