"""발행 알림 웹훅(09편). 외부 서비스라 실패해도 발행은 성공으로 둔다."""
import json
import logging
import urllib.request

from django.conf import settings

logger = logging.getLogger("app.notify")


def send_publish_webhook(post_id: int, title: str) -> bool:
    url = settings.PUBLISH_WEBHOOK_URL
    if not url:
        return False
    body = json.dumps({"event": "post.published", "post_id": post_id, "title": title}).encode()
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=3) as res:
            return 200 <= res.status < 300
    except OSError as exc:
        logger.warning("webhook failed", extra={"post_id": post_id, "error": str(exc)})
        return False
