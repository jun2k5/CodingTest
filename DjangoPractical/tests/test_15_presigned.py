"""15편: Presigned URL 업로드 흐름. SeaweedFS(S3 호환)가 떠 있어야 한다."""
import json
import urllib.error
import urllib.request

import pytest
from django.conf import settings

from tests.conftest import save, show
from tests.factories import PostFactory
from uploads import storage
from uploads.models import Attachment

pytestmark = [pytest.mark.django_db, pytest.mark.s3]

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 56  # 64바이트짜리 PNG 시그니처


@pytest.fixture(scope="module", autouse=True)
def bucket():
    storage.ensure_bucket(settings.UPLOAD_CORS_ORIGINS)


def put(url: str, data: bytes, content_type: str) -> int:
    req = urllib.request.Request(url, data=data, method="PUT", headers={"Content-Type": content_type})
    try:
        with urllib.request.urlopen(req, timeout=5) as res:
            return res.status
    except urllib.error.HTTPError as e:
        return e.code


def mask(text: str) -> str:
    """서명 값은 실행마다 바뀌므로 가린다."""
    import re

    return re.sub(r"(X-Amz-(?:Signature|Credential|Date)=)[^&\"]+", r"\1...", text)


def test_full_flow(auth, user):
    post = PostFactory(author=user, published=True)
    res = auth.post(f"/api/v1/posts/{post.id}/attachments/",
                    {"filename": "diagram.png", "content_type": "image/png", "size": len(PNG)}, format="json")
    assert res.status_code == 201
    body = res.json()
    up = body["upload"]
    shown = json.loads(json.dumps(body))
    shown["id"] = "<uuid>"
    shown["upload"]["url"] = mask(up["url"].split("?")[0].rsplit("/", 1)[0] + "/<key>.png?" + up["url"].split("?")[1])
    save("15_request.txt", "POST /api/v1/posts/{id}/attachments/\nHTTP 201\n"
                           + json.dumps(shown, ensure_ascii=False, indent=2))

    # 2. 클라이언트가 저장소에 직접 PUT(서버를 거치지 않는다)
    assert put(up["url"], PNG, up["headers"]["Content-Type"]) == 200

    # 3. 완료 알림 → 서버가 저장소의 실제 파일을 확인
    done = auth.post(f"/api/v1/attachments/{body['id']}/complete/")
    assert done.json()["status"] == "uploaded"
    save("15_complete.txt", show("POST /api/v1/attachments/{id}/complete/", done).replace(body["id"], "<uuid>"))

    # 4. 내려받기 URL
    dl = auth.get(f"/api/v1/attachments/{body['id']}/download/").json()["url"]
    with urllib.request.urlopen(dl, timeout=5) as r:
        assert r.read() == PNG
        disposition = r.headers["Content-Disposition"]
    save("15_download.txt", f"GET <내려받기 URL>\nHTTP 200\nContent-Disposition: {disposition}")


def test_key_is_chosen_by_server(auth, user):
    post = PostFactory(author=user)
    res = auth.post(f"/api/v1/posts/{post.id}/attachments/",
                    {"filename": "보고서.pdf", "content_type": "application/pdf", "size": 10}, format="json")
    key = Attachment.objects.get(pk=res.json()["id"]).key
    assert key.startswith(f"posts/{post.id}/") and key.endswith(".pdf") and "보고서" not in key


def test_only_author_can_request(bob_api, user):
    post = PostFactory(author=user, published=True)
    res = bob_api.post(f"/api/v1/posts/{post.id}/attachments/",
                       {"filename": "a.png", "content_type": "image/png", "size": 10}, format="json")
    assert res.status_code == 404


def test_complete_before_upload_is_409(auth, user):
    post = PostFactory(author=user)
    res = auth.post(f"/api/v1/posts/{post.id}/attachments/",
                    {"filename": "a.png", "content_type": "image/png", "size": 10}, format="json")
    done = auth.post(f"/api/v1/attachments/{res.json()['id']}/complete/")
    assert done.status_code == 409
    save("15_not_uploaded.txt", show("POST /api/v1/attachments/{id}/complete/  (PUT 전에)", done))


def test_signed_url_rules(auth, user):
    post = PostFactory(author=user)
    up = auth.post(f"/api/v1/posts/{post.id}/attachments/",
                   {"filename": "a.png", "content_type": "image/png", "size": len(PNG)},
                   format="json").json()["upload"]
    url = up["url"]
    rows = [
        ("다른 Content-Type으로 PUT", put(url, PNG, "text/html")),
        ("키를 바꿔 PUT", put(url.replace(".png?", "x.png?"), PNG, "image/png")),
        ("서명 없이 PUT", put(url.split("?")[0], PNG, "image/png")),
        ("정상 PUT", put(url, PNG, "image/png")),
    ]
    text = "\n".join(f"{name:<22} → {code}" for name, code in rows)
    save("15_signature.txt", text)
    assert [c for _, c in rows] == [403, 403, 403, 200]
