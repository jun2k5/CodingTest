"""예제 모듈 테스트."""
import importlib
from datetime import date, datetime

import pytest


def m(name):
    return importlib.import_module(f"cases.{name}")


def test_01():
    x = m("01_integrity"); f = {"a": b"1"}; man = x.make_manifest(f, b"k")
    assert x.verify(f, man, b"k") == []
    assert x.verify({"a": b"2"}, man, b"k") and x.verify({}, man, b"k")
    assert x.verify(f | {"b": b"3"}, man, b"k") == ["b: 목록에 없음"]
    assert x.verify({"a": b"2"}, x.make_manifest({"a": b"2"}, b"z"), b"k") == ["목록 서명 불일치"]


def test_02():
    x = m("02_sri"); v = x.sri(b"a")
    assert x.allowed(b"a", v) and not x.allowed(b"b", v)


def test_03():
    x = m("03_rebuild"); s = {"a": "1"}
    assert x.same_build(x.build(s), x.build(s)) and not x.same_build(x.build(s), x.build(s, "x"))


def test_04():
    d = m("04_release_diff").diff({"a": b"1"}, {"a": b"2", "b": b"3", "g": b""}, {"g"})
    assert d == {"압축본에만 있음": ["b"], "생성 파일(따로 검토)": ["g"], "내용 다름": ["a"]}


def test_05():
    p = [{"name": "a", "published": datetime(2026, 12, 1), "script": True}]
    assert len(m("05_release_age").review(p, datetime(2026, 12, 2), 7, set())) == 2


def test_06():
    t = {"name": "a", "version": "1", "deps": [{"name": "l", "version": "2.9.0"}, {"name": "l", "version": "2.17.1"}]}
    assert m("06_inventory").find(t, "l", "2.17.1") == ["a 1 > l 2.9.0"]


def test_07():
    assert m("07_volume").alerts([("a", 301), ("b", 1)], {"a": 100}, 3, 10) == ["a: 301MB > 기준 300MB"]


def test_08():
    assert m("08_webroot").compare({"a": "1", "b": "1"}, {"a": "2", "c": "1"}) == {"추가": ["c"], "삭제": ["b"], "변경": ["a"]}


def test_09():
    assert m("09_patch_gap").gaps({"a": ""}, {"a": 1, "b": 5}, 5) == {"목록에 없는 서버": ["b"], "패치 안 됨": ["a"], "담당자 없음": ["a"]}


def test_10():
    x = m("10_sql"); c = x.db()
    assert x.safe(c, "O'Neil") == [(2,)]
    with pytest.raises(Exception):
        x.unsafe(c, "O'Neil")


@pytest.mark.parametrize("url,ip,ok", [("https://images.example.com/a", "93.184.215.14", True), ("https://images.example.com/a", "127.0.0.1", False),
    ("https://images.example.com/a", "::1", False), ("http://images.example.com/a", "93.184.215.14", False), ("https://images.example.com@evil.test/a", "93.184.215.14", False)])
def test_11(url, ip, ok):
    assert (m("11_url_guard").check(url, lambda h: [ip]) == "허용") is ok


def test_12():
    assert m("12_blast_radius").reachable("a", {"a": {"b"}, "b": {"a", "c"}}) == {"b", "c"}


def test_13():
    assert len(m("13_backup_policy").check([], date(2026, 1, 1), 90)) == 5


def test_14():
    r = m("14_secret_scan").scan("password = abc")
    assert len(r) == 1 and "abc" not in r[0]
    assert m("14_secret_scan").scan("password = ${DB_PASSWORD}") == []


def test_15():
    x = m("15_device_auth")
    assert not x.per_device_login({"a": b"1"}, {"a"}, "a", b"n", x.proof(b"1", b"n"))
    assert not x.per_device_login({"a": b"1"}, set(), "b", b"n", x.proof(b"1", b"n"))


def test_16():
    x = m("16_key_rotation").Signer(); x.keys["k"] = b"1"; t = x.issue("k", "s", "u")
    assert x.verify(t) == "허용"
    assert x.verify(x.sign(b"1", "k", "z", "u")) == "거부: 발급 기록 없음"
    assert x.verify(x.sign(b"2", "k", "s", "u")) == "거부: 서명"


def test_17():
    r = m("17_oauth_scope").Refresh()
    assert r.rotate("r1") == "r2" and r.rotate("r1").startswith("재사용") and r.rotate("r2").startswith("거부")


def test_18():
    d = m("18_mfa_fatigue").decide
    assert d([(0, "deny")] * 3, 1, 300, 3).startswith("잠금") and d([(0, "approve")] * 3, 1, 300, 3) == "푸시 허용"


def test_19():
    a = dict(id="a", mfa=True, last_login=date(2026, 12, 1), leaked=date(2026, 1, 1), changed=date(2026, 2, 1))
    assert m("19_account_audit").audit([a], date(2026, 12, 2)) == []


def test_20():
    p = m("20_sign_policy").policy; t = dict(op="transfer", to="c", amount=1, approvers=["a", "b"])
    assert p(t, {"c"}, 10, 0) == "서명" and p(t | {"op": "delegate"}, {"c"}, 10, 0) != "서명"
    assert p(t | {"approvers": ["a", "a"]}, {"c"}, 10, 0) != "서명"
