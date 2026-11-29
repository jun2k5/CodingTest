"""보안·쿠키 실습 데모. 테스트 DB를 만들어 Django 테스트 클라이언트로 요청하고 결과를 출력한다.

python demo.py 07   (07, 15, 16, 17, 18, 20)
로컬 실습 전용. 결과는 ../outputs/NN_demo.txt 로 저장한다(tools/save_demo.py).
"""
import http.server
import logging
import os
import sys
import tempfile
import threading
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()

from django.contrib.auth.hashers import get_hasher, make_password  # noqa: E402
from django.contrib.auth.models import User  # noqa: E402
from django.core.cache import cache  # noqa: E402
from django.db import connection  # noqa: E402
from django.test import Client  # noqa: E402
from django.test.utils import setup_test_environment  # noqa: E402

from shop.models import Order, Product  # noqa: E402
from shop import views  # noqa: E402


def show_cookies(resp):
    for c in resp.cookies.values():
        attrs = [k for k in ("httponly", "secure") if c[k]] + [f"samesite={c['samesite']}" if c["samesite"] else "samesite 없음"]
        if c["max-age"]:
            attrs.append(f"max-age={c['max-age']}")
        print(f"  {c.key}: {', '.join(attrs)}")


def demo_07():
    c = Client()
    r = c.get("/cookies/")
    print("## Set-Cookie 속성(Django 기본값 포함)")
    show_cookies(r)
    sid = r.cookies["sessionid"].value
    from django.contrib.sessions.models import Session
    s = Session.objects.get(session_key=sid)
    print("## 쿠키에는 세션 ID만, 값은 서버 DB에")
    print(f"  쿠키 sessionid 길이={len(sid)}")
    print(f"  DB에 저장된 세션 데이터={s.get_decoded()}")
    print("## CORS 응답 헤더(서버 쪽)")
    for origin in ["http://localhost:8001", "http://evil.example"]:
        r = c.get("/api/cors/data/", HTTP_ORIGIN=origin)
        print(f"  Origin={origin} → 상태 {r.status_code}, Allow-Origin={r.headers.get('Access-Control-Allow-Origin', '(없음)')}")
    r = c.options("/api/cors/data/", HTTP_ORIGIN="http://localhost:8001", HTTP_ACCESS_CONTROL_REQUEST_METHOD="PUT",
                  HTTP_ACCESS_CONTROL_REQUEST_HEADERS="content-type")
    print(f"  사전 요청(OPTIONS) → 상태 {r.status_code}, Allow-Methods={r.headers.get('Access-Control-Allow-Methods')}, Max-Age={r.headers.get('Access-Control-Max-Age')}")


def users_and_orders():
    alice = User.objects.create_user("alice", password="alice-pass-1234")
    bob = User.objects.create_user("bob", password="bob-pass-1234")
    a = Order.objects.create(owner=alice, item="원두 200g", amount=18000, address="서울 A동")
    b = Order.objects.create(owner=bob, item="드립 필터", amount=5000, address="부산 B동")
    return alice, bob, a, b


def demo_15():
    alice, bob, a, b = users_and_orders()
    c = Client()
    c.force_login(alice)
    print("## IDOR: alice로 로그인해 주문 번호만 바꿔 요청")
    for url in [f"/vuln/orders/{a.id}/", f"/vuln/orders/{b.id}/", f"/orders/{a.id}/", f"/orders/{b.id}/"]:
        r = c.get(url)
        body = r.json() if r.status_code == 200 else "-"
        print(f"  {url:<20} → {r.status_code} {body}")

    print("## SSRF: 미리보기 기능에 내부 주소를 넣는다")
    secret = Path(tempfile.gettempdir()) / "bb_internal_config.txt"
    secret.write_text("INTERNAL_TOKEN=local-practice-0000", encoding="utf-8")

    class Internal(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write("관리자 전용 내부 페이지".encode())

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Internal)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    internal = f"http://127.0.0.1:{srv.server_port}/admin"
    for url in [internal, secret.as_uri()]:
        r = c.get("/vuln/preview/", {"url": url})
        shown = url.replace(str(srv.server_port), "(포트)") if "127.0.0.1" in url else "file:///(임시폴더)/bb_internal_config.txt"
        print(f"  취약: {shown} → {r.status_code} {r.json()['preview']}")
    for url in [internal, secret.as_uri(), "https://localhost/admin", "https://example.com/"]:
        shown = url.replace(str(srv.server_port), "(포트)") if "127.0.0.1" in url else ("file:///(임시폴더)/bb_internal_config.txt" if url.startswith("file") else url)
        r = c.get("/preview/", {"url": url})
        print(f"  안전: {shown} → {r.status_code} {r.json()}")
    srv.shutdown()
    secret.unlink()


def demo_16():
    alice, *_ = users_and_orders()
    Product.objects.create(name="에티오피아 원두", description="")
    Product.objects.create(name="드립 필터", description="")
    Product.objects.create(name="숨김 상품", description="비공개")
    c = Client()
    print("## SQL 인젝션")
    for q in ["원두", "' OR '1'='1", "%' UNION SELECT username || ':' || substr(password, 1, 30) FROM auth_user --"]:
        v = c.get("/vuln/search/", {"q": q}).json()
        s = c.get("/search/", {"q": q}).json()
        print(f"  입력: {q}")
        print(f"    취약 SQL: {v['sql']}")
        print(f"    취약 결과: {v['rows']}")
        print(f"    안전 결과: {s['rows']} / ORM: {s['orm_rows']}")
    print("## XSS")
    payload = "<script>alert(document.cookie)</script>"
    print("  취약:", c.get("/vuln/hello/", {"name": payload}).content.decode())
    print("  안전:", c.get("/hello/", {"name": payload}).content.decode())
    from django.template import Context, Template
    print("  템플릿 자동 이스케이프:", Template("<p>{{ name }}</p>").render(Context({"name": payload})))
    print("  |safe 필터:", Template("<p>{{ name|safe }}</p>").render(Context({"name": payload})))


def demo_17():
    alice, *_ = users_and_orders()
    c = Client(enforce_csrf_checks=True)
    c.force_login(alice)
    print("## 기본 보안 헤더(미들웨어가 붙인다)")
    r = c.get("/hello/", {"name": "x"})
    for h in ["X-Frame-Options", "X-Content-Type-Options", "Referrer-Policy", "Cross-Origin-Opener-Policy"]:
        print(f"  {h}: {r.headers.get(h, '(없음)')}")
    print("## CSRF: 다른 사이트에서 온 것처럼 토큰 없이 POST")
    print(f"  /address/ (CSRF 보호) → {c.post('/address/', {'address': '공격자 주소'}).status_code}")
    print(f"  /vuln/address/ (csrf_exempt) → {c.post('/vuln/address/', {'address': '공격자 주소'}).status_code}")
    print(f"  alice 주문 주소: {Order.objects.get(owner=alice).address}")
    print("## 토큰을 받아 헤더에 넣으면")
    token = c.get("/csrf/").json()["token"]
    print(f"  /address/ (X-CSRFToken 포함) → {c.post('/address/', {'address': '서울 A동'}, HTTP_X_CSRFTOKEN=token).status_code}")
    print(f"  alice 주문 주소: {Order.objects.get(owner=alice).address}")


def demo_18():
    print("## 비밀번호 저장 형식")
    h = make_password("alice-pass-1234")
    algo, iterations, salt, digest = h.split("$")
    print(f"  알고리즘={algo}, 반복={iterations}, salt 길이={len(salt)}, 해시 길이={len(digest)}")
    print(f"  같은 비밀번호를 다시 해시하면 같은가? {make_password('alice-pass-1234') == h}")
    print(f"  기본 해셔 반복 횟수(Django {django.get_version()}): {get_hasher('default').iterations}")
    alice, *_ = users_and_orders()
    c = Client()
    c.get("/cookies/")
    before = c.session.session_key
    r = c.post("/login/", {"username": "alice", "password": "alice-pass-1234"})
    print("## 로그인 전후 세션 키")
    print(f"  로그인 응답 {r.status_code}, 세션 키 바뀜? {before != c.session.session_key}")
    print("## 로그인 시도 제한(5번 실패 후 잠금)")
    cache.clear()
    c2 = Client()
    codes = [c2.post("/login/", {"username": "bob", "password": f"wrong{i}"}).status_code for i in range(6)]
    codes.append(c2.post("/login/", {"username": "bob", "password": "bob-pass-1234"}).status_code)
    print(f"  틀린 비밀번호 6번 + 맞는 비밀번호 1번 → {codes}")


def demo_20():
    alice, *_ = users_and_orders()
    cache.clear()
    print("## 로그인 실패 보안 로그(비밀번호는 남기지 않는다)")
    c = Client()
    c.post("/login/", {"username": "alice", "password": "wrong"}, REMOTE_ADDR="203.0.113.7")
    c.post("/login/", {"username": "alice", "password": "alice-pass-1234"}, REMOTE_ADDR="203.0.113.7")
    print("## 예외 처리: 외부 요금제 서버가 응답하지 않을 때")
    print(f"  fail-open(취약): 다운로드 허용? {views.vuln_can_download(1)}")
    print(f"  fail-closed(안전): 다운로드 허용? {views.safe_can_download(1)}")


DEMOS = {"07": demo_07, "15": demo_15, "16": demo_16, "17": demo_17, "18": demo_18, "20": demo_20}

if __name__ == "__main__":
    nn = sys.argv[1]
    logging.getLogger("shop.security").handlers[0].stream = sys.stdout
    setup_test_environment()
    old = connection.creation.create_test_db(verbosity=0)
    try:
        DEMOS[nn]()
    finally:
        connection.creation.destroy_test_db(old, verbosity=0)
