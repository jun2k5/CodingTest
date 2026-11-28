"""헬스 체크(22편). healthz는 프로세스가 살아 있는지만, readyz는 의존(DB, 저장소)까지 본다."""
import os

from django.db import connection
from django.http import JsonResponse

from uploads.storage import storage_ready


def healthz(request):
    if os.environ.get("APP_FORCE_UNHEALTHY") == "1":  # 롤백 실습용(22편)
        return JsonResponse({"status": "fail"}, status=500)
    return JsonResponse({"status": "ok", "version": os.environ.get("APP_VERSION", "dev")})


def readyz(request):
    checks = {}
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT 1")
        checks["db"] = "ok"
    except Exception:  # noqa: BLE001 - 어떤 DB 오류든 준비 안 됨으로 본다
        checks["db"] = "fail"
    checks["storage"] = "ok" if storage_ready() else "fail"
    ok = all(v == "ok" for v in checks.values())
    return JsonResponse({"status": "ok" if ok else "fail", "checks": checks}, status=200 if ok else 503)
