"""09편: 외부 의존 모킹. 발행 알림 웹훅을 실제로 보내지 않고 확인한다."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

import pytest

from board import notify
from tests.conftest import save
from tests.factories import PostFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def draft(user):
    return PostFactory(author=user, content="열 글자가 넘는 본문입니다")


def test_publish_calls_webhook_after_commit(auth, draft, django_capture_on_commit_callbacks):
    with mock.patch("board.notify.send_publish_webhook", return_value=True) as fake:
        with django_capture_on_commit_callbacks(execute=True) as callbacks:
            res = auth.post(f"/api/v1/posts/{draft.id}/publish/")
    assert res.status_code == 200
    assert len(callbacks) == 1
    fake.assert_called_once_with(draft.id, draft.title)


def test_webhook_not_called_without_commit(auth, draft):
    """테스트 트랜잭션은 커밋되지 않으므로 on_commit 콜백도 실행되지 않는다."""
    with mock.patch("board.notify.send_publish_webhook") as fake:
        auth.post(f"/api/v1/posts/{draft.id}/publish/")
    fake.assert_not_called()


def test_webhook_failure_does_not_fail_publish(settings, caplog):
    settings.PUBLISH_WEBHOOK_URL = "http://127.0.0.1:9/hook"
    with mock.patch("urllib.request.urlopen", side_effect=OSError("connection refused")):
        assert notify.send_publish_webhook(1, "제목") is False
    assert "webhook failed" in caplog.text


def test_webhook_payload_with_monkeypatch(settings, monkeypatch):
    settings.PUBLISH_WEBHOOK_URL = "http://hooks.example/publish"
    sent = {}

    class FakeRes:
        status = 204

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout):
        sent.update(url=req.full_url, body=json.loads(req.data), timeout=timeout)
        return FakeRes()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    assert notify.send_publish_webhook(7, "발행 글") is True
    save("09_payload.txt", json.dumps(sent, ensure_ascii=False))
    assert sent["body"] == {"event": "post.published", "post_id": 7, "title": "발행 글"}


def test_real_http_with_local_server(settings):
    """모킹 대신 진짜 HTTP 서버를 잠깐 띄워 보내는 방법(통합 테스트에 가깝다)."""
    received = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            received.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.end_headers()

        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.handle_request, daemon=True).start()
    settings.PUBLISH_WEBHOOK_URL = f"http://127.0.0.1:{server.server_port}/hook"
    assert notify.send_publish_webhook(3, "실제 전송") is True
    server.server_close()
    assert received == [{"event": "post.published", "post_id": 3, "title": "실제 전송"}]


def test_mock_wrong_target_does_nothing(auth, draft, django_capture_on_commit_callbacks):
    """views가 notify 모듈을 통해 부르므로 'board.views.send_publish_webhook'은 없는 이름이다."""
    with pytest.raises(AttributeError):
        with mock.patch("board.views.send_publish_webhook"):
            pass
