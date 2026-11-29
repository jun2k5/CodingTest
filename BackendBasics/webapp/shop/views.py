"""실습용 뷰. 이름에 vuln_ 이 붙은 것은 일부러 취약하게 만든 버전이고, 같은 기능의 safe_ 버전이 있다.

로컬 실습 전용이다. 취약 뷰를 배포하지 않는다.
"""
import ipaddress
import json
import logging
import socket
import urllib.parse
import urllib.request

from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.html import escape
from django.utils.safestring import mark_safe
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Order, Product

security_log = logging.getLogger("shop.security")


# ---- 07편: 쿠키와 CORS -------------------------------------------------------
def set_cookies(request):
    response = JsonResponse({"ok": True})
    response.set_cookie("theme", "dark")  # 속성 없이
    response.set_cookie("pref", "ko", httponly=True, samesite="Strict", secure=True, max_age=3600)
    request.session["visited"] = True  # 세션 쿠키(sessionid)도 함께 내려간다
    return response


def cors_data(request):
    if request.method == "PUT":
        return JsonResponse({"updated": json.loads(request.body or b"{}")})
    return JsonResponse({"data": "교차 출처 응답", "cookie_sent": "sessionid" in request.COOKIES})


# ---- 15편: 접근 통제 -----------------------------------------------------------
def _order_json(order):
    return {"id": order.id, "item": order.item, "amount": order.amount, "address": order.address}


@login_required
def vuln_order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)  # 누구의 주문인지 확인하지 않는다
    return JsonResponse(_order_json(order))


@login_required
def safe_order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, owner=request.user)  # 남의 주문은 404
    return JsonResponse(_order_json(order))


def vuln_fetch_preview(request):
    url = request.GET.get("url", "")
    with urllib.request.urlopen(url, timeout=3) as r:  # 어떤 주소든 서버가 대신 요청한다
        return JsonResponse({"status": r.status, "preview": r.read(200).decode(errors="replace")})


ALLOWED_PREVIEW_HOSTS = {"example.com", "www.example.com"}


def check_preview_url(url: str):
    """https, 허용된 호스트, 공인 IP만 통과. 실패하면 이유를 돌려준다."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https":
        return "https만 허용"
    if parts.hostname not in ALLOWED_PREVIEW_HOSTS:
        return f"허용되지 않은 호스트: {parts.hostname}"
    for info in socket.getaddrinfo(parts.hostname, 443, proto=socket.IPPROTO_TCP):
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            return f"내부 주소로 해석됨: {ip}"
    return None


def safe_fetch_preview(request):
    url = request.GET.get("url", "")
    reason = check_preview_url(url)
    if reason:
        return JsonResponse({"error": reason}, status=400)
    return JsonResponse({"allowed": url})  # 실습에서는 외부 요청을 보내지 않는다


# ---- 16편: 인젝션 ---------------------------------------------------------------
def vuln_search(request):
    q = request.GET.get("q", "")
    sql = f"SELECT name FROM shop_product WHERE name LIKE '%{q}%'"  # 문자열로 SQL을 만든다
    with connection.cursor() as cur:
        cur.execute(sql)
        rows = [r[0] for r in cur.fetchall()]
    return JsonResponse({"sql": sql, "rows": rows})


def safe_search(request):
    q = request.GET.get("q", "")
    with connection.cursor() as cur:
        cur.execute("SELECT name FROM shop_product WHERE name LIKE %s", [f"%{q}%"])  # 값은 매개변수로
        rows = [r[0] for r in cur.fetchall()]
    orm_rows = list(Product.objects.filter(name__contains=q).values_list("name", flat=True))
    return JsonResponse({"rows": rows, "orm_rows": orm_rows})


def vuln_hello(request):
    name = request.GET.get("name", "")
    return HttpResponse(mark_safe(f"<p>안녕하세요, {name}</p>"))  # 입력을 HTML로 그대로 넣는다


def safe_hello(request):
    name = request.GET.get("name", "")
    return HttpResponse(f"<p>안녕하세요, {escape(name)}</p>")


# ---- 17편: CSRF -------------------------------------------------------------------
def csrf_token(request):
    from django.middleware.csrf import get_token
    return JsonResponse({"token": get_token(request)})


@login_required
@require_POST
def change_address(request):
    request.user.order_set.update(address=request.POST.get("address", ""))
    return JsonResponse({"ok": True})


@csrf_exempt
@login_required
@require_POST
def vuln_change_address(request):
    request.user.order_set.update(address=request.POST.get("address", ""))
    return JsonResponse({"ok": True})


# ---- 18·20편: 로그인 제한과 보안 로그 ----------------------------------------------
MAX_FAILS = 5
LOCK_SECONDS = 300


@require_POST
def login_view(request):
    username = request.POST.get("username", "")
    key = f"login-fail:{username}"
    fails = cache.get(key, 0)
    if fails >= MAX_FAILS:
        security_log.warning("login_locked user=%s ip=%s", username, request.META.get("REMOTE_ADDR"))
        return JsonResponse({"error": "잠시 후 다시 시도"}, status=429)
    user = authenticate(request, username=username, password=request.POST.get("password", ""))
    if user is None:
        cache.set(key, fails + 1, LOCK_SECONDS)
        security_log.warning("login_failed user=%s ip=%s fails=%d", username, request.META.get("REMOTE_ADDR"), fails + 1)
        return JsonResponse({"error": "아이디 또는 비밀번호가 맞지 않음"}, status=401)
    cache.delete(key)
    login(request, user)  # 세션 키를 새로 만든다(세션 고정 방지)
    security_log.info("login_ok user=%s", username)
    return JsonResponse({"ok": True})


# ---- 20편: 예외 처리 ---------------------------------------------------------------
def fetch_plan(user_id):
    raise TimeoutError("요금제 서버 응답 없음")  # 외부 서비스 장애를 흉내 낸다


def vuln_can_download(user_id):
    try:
        return fetch_plan(user_id) == "premium"
    except Exception:
        return True  # 확인 실패를 "허용"으로 처리(fail-open)


def safe_can_download(user_id):
    try:
        return fetch_plan(user_id) == "premium"
    except TimeoutError:
        security_log.error("plan_check_failed user_id=%s", user_id)
        return False  # 확인 실패면 거부(fail-closed)
