"""16편: 확장자·MIME·크기 검증과 CORS."""
import time
import urllib.error
import urllib.request

import pytest
from django.conf import settings

from tests.conftest import save, show
from tests.factories import PostFactory
from tests.test_15_presigned import PNG, put
from uploads import storage
from uploads.models import Attachment
from uploads.validators import check_declared

pytestmark = [pytest.mark.django_db, pytest.mark.s3]


@pytest.fixture(scope="module", autouse=True)
def bucket():
    storage.ensure_bucket(settings.UPLOAD_CORS_ORIGINS)


def test_declared_rules():
    cases = [
        ("photo.png", "image/png", 1000),
        ("photo.gif", "image/gif", 1000),
        ("photo.png", "image/jpeg", 1000),
        ("photo.PNG", "image/png", 0),
        ("big.pdf", "application/pdf", 20 * 1024 * 1024),
        ("../etc/passwd.png", "image/png", 10),
        ("script.html", "text/html", 10),
    ]
    lines = [f"{f!r:<22} {ct:<16} {size:>9} → {check_declared(f, ct, size, 10 * 1024 * 1024) or '통과'}"
             for f, ct, size in cases]
    save("16_declared.txt", "\n".join(lines))
    assert lines[0].endswith("통과")


def request_upload(client, post, filename, ctype, size):
    return client.post(f"/api/v1/posts/{post.id}/attachments/",
                       {"filename": filename, "content_type": ctype, "size": size}, format="json")


def test_request_rejected_400(auth, user):
    post = PostFactory(author=user)
    res = request_upload(auth, post, "run.exe", "application/octet-stream", 100)
    assert res.status_code == 400
    save("16_request_400.txt", show('POST /api/v1/posts/{id}/attachments/  {"filename": "run.exe", ...}', res))


def test_size_mismatch_detected_on_complete(auth, user):
    """신고한 크기는 10바이트인데 실제로 64바이트를 올렸다."""
    post = PostFactory(author=user)
    body = request_upload(auth, post, "a.png", "image/png", 10).json()
    key = Attachment.objects.get(pk=body["id"]).key
    assert put(body["upload"]["url"], PNG, "image/png") == 200
    res = auth.post(f"/api/v1/attachments/{body['id']}/complete/")
    assert res.status_code == 400
    assert not Attachment.objects.filter(pk=body["id"]).exists()
    assert storage.head(key) is None  # 검증에 실패한 파일은 저장소에서도 지운다
    save("16_size_mismatch.txt", show("POST /api/v1/attachments/{id}/complete/  (신고 10바이트, 실제 64바이트)", res))


def test_disguised_file_detected(auth, user):
    """확장자·Content-Type은 PNG인데 내용은 HTML."""
    fake = b"<html><script>alert(1)</script></html>"
    post = PostFactory(author=user)
    body = request_upload(auth, post, "cat.png", "image/png", len(fake)).json()
    key = Attachment.objects.get(pk=body["id"]).key
    assert put(body["upload"]["url"], fake, "image/png") == 200
    res = auth.post(f"/api/v1/attachments/{body['id']}/complete/")
    assert res.status_code == 400
    assert storage.head(key) is None
    save("16_disguised.txt", show("POST /api/v1/attachments/{id}/complete/  (cat.png, 내용은 HTML)", res))


def preflight(origin: str):
    url = f"{settings.S3_PUBLIC_ENDPOINT_URL}/{settings.S3_BUCKET}/posts/1/x.png"
    req = urllib.request.Request(url, method="OPTIONS", headers={
        "Origin": origin, "Access-Control-Request-Method": "PUT",
        "Access-Control-Request-Headers": "content-type"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, r.headers.get("Access-Control-Allow-Origin"), r.headers.get("Access-Control-Allow-Methods")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Access-Control-Allow-Origin"), None


def test_cors_preflight():
    rule = storage.internal_client().get_bucket_cors(Bucket=settings.S3_BUCKET)["CORSRules"][0]
    ok = preflight("http://localhost:5173")
    bad = preflight("http://evil.example")
    save("16_cors.txt", f"버킷 CORS 규칙: AllowedOrigins={rule['AllowedOrigins']} AllowedMethods={rule['AllowedMethods']}\n"
                        f"Origin http://localhost:5173 → {ok[0]}, Allow-Origin={ok[1]}\n"
                        f"Origin http://evil.example   → {bad[0]}, Allow-Origin={bad[1]}")
    assert ok[0] == 200 and ok[1] == "http://localhost:5173" and bad[0] == 403


def test_url_expires(auth, user, settings):
    settings.UPLOAD_URL_EXPIRES = 1
    post = PostFactory(author=user)
    url = request_upload(auth, post, "a.png", "image/png", len(PNG)).json()["upload"]["url"]
    time.sleep(2.5)
    code = put(url, PNG, "image/png")
    save("16_expired.txt", f"유효 시간 1초짜리 URL로 2.5초 뒤 PUT → {code}")
    assert code == 403
