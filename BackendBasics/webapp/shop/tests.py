from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import Client, TestCase

from . import views
from .models import Order, Product


class SecurityTests(TestCase):
    def setUp(self):
        cache.clear()
        self.alice = User.objects.create_user("alice", password="alice-pass-1234")
        self.bob = User.objects.create_user("bob", password="bob-pass-1234")
        self.bob_order = Order.objects.create(owner=self.bob, item="필터", amount=5000, address="부산")
        Product.objects.create(name="원두")
        Product.objects.create(name="숨김")

    def test_idor_vuln_leaks_and_safe_blocks(self):
        self.client.force_login(self.alice)
        self.assertEqual(self.client.get(f"/vuln/orders/{self.bob_order.id}/").status_code, 200)
        self.assertEqual(self.client.get(f"/orders/{self.bob_order.id}/").status_code, 404)

    def test_ssrf_check(self):
        self.assertEqual(views.check_preview_url("http://127.0.0.1/"), "https만 허용")
        self.assertIn("허용되지 않은 호스트", views.check_preview_url("https://localhost/"))
        self.assertEqual(views.check_preview_url("file:///etc/passwd"), "https만 허용")

    def test_sql_injection(self):
        payload = "' OR '1'='1"
        self.assertEqual(len(self.client.get("/vuln/search/", {"q": payload}).json()["rows"]), 2)
        self.assertEqual(self.client.get("/search/", {"q": payload}).json()["rows"], [])

    def test_xss_escaped(self):
        body = self.client.get("/hello/", {"name": "<script>"}).content.decode()
        self.assertIn("&lt;script&gt;", body)

    def test_csrf_required(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.alice)
        self.assertEqual(c.post("/address/", {"address": "x"}).status_code, 403)
        token = c.get("/csrf/").json()["token"]
        self.assertEqual(c.post("/address/", {"address": "x"}, HTTP_X_CSRFTOKEN=token).status_code, 200)

    def test_login_lock_and_session_rotation(self):
        c = Client()
        c.get("/cookies/")
        before = c.session.session_key
        self.assertEqual(c.post("/login/", {"username": "alice", "password": "alice-pass-1234"}).status_code, 200)
        self.assertNotEqual(before, c.session.session_key)
        codes = [Client().post("/login/", {"username": "bob", "password": "x"}).status_code for _ in range(6)]
        self.assertEqual(codes[-1], 429)

    def test_fail_closed(self):
        with self.assertLogs("shop.security", level="ERROR"):
            self.assertFalse(views.safe_can_download(1))
        self.assertTrue(views.vuln_can_download(1))
