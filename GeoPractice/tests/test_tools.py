"""도구 단위 테스트: python -m unittest discover -s tests -v"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "measure")]

import jsonld_check  # noqa: E402
import log_check  # noqa: E402
import make_llms_txt  # noqa: E402
import measure  # noqa: E402
import page_audit  # noqa: E402
from robots_check import rfc_can_fetch  # noqa: E402

SITE = ROOT / "site"


class RobotsTest(unittest.TestCase):
    def test_longest_match_wins(self):
        txt = "User-agent: *\nDisallow: /guides/\nAllow: /guides/a.html\n"
        self.assertTrue(rfc_can_fetch(txt, "x", "/guides/a.html"))
        self.assertFalse(rfc_can_fetch(txt, "x", "/guides/b.html"))

    def test_specific_group_replaces_star(self):
        txt = "User-agent: *\nDisallow: /cart/\n\nUser-agent: OAI-SearchBot\nAllow: /\n"
        self.assertTrue(rfc_can_fetch(txt, "OAI-SearchBot", "/cart/x"))
        self.assertFalse(rfc_can_fetch(txt, "OtherBot", "/cart/x"))

    def test_wildcard_and_end(self):
        txt = "User-agent: *\nDisallow: /*.pdf$\n"
        self.assertFalse(rfc_can_fetch(txt, "x", "/a/menu.pdf"))
        self.assertTrue(rfc_can_fetch(txt, "x", "/a/menu.pdf.html"))

    def test_site_policy(self):
        txt = (SITE / "robots.txt").read_text(encoding="utf-8")
        self.assertFalse(rfc_can_fetch(txt, "GPTBot", "/"))
        self.assertTrue(rfc_can_fetch(txt, "OAI-SearchBot", "/faq.html"))
        self.assertFalse(rfc_can_fetch(txt, "OAI-SearchBot", "/cart/checkout"))


class JsonLdTest(unittest.TestCase):
    def levels(self, path):
        return [lv for _, msgs in jsonld_check.check_html(path.read_text(encoding="utf-8")) for lv, _ in msgs]

    def test_site_pages_have_no_errors(self):
        for p in ["index.html", "beans/ethiopia-yirgacheffe.html", "guides/hand-drip-ratio.html", "about.html"]:
            self.assertNotIn("오류", self.levels(SITE / p), p)

    def test_broken_example(self):
        msgs = [m for _, ms in jsonld_check.check_html((ROOT / "examples/broken-product.html").read_text(encoding="utf-8")) for _, m in ms]
        self.assertTrue(any("ratingValue" in m for m in msgs))
        self.assertTrue(any("JSON 문법 오류" in m for m in msgs))

    def test_product_needs_offer_or_rating(self):
        html = '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"A"}</script><p>A</p>'
        msgs = [m for _, ms in jsonld_check.check_html(html) for _, m in ms]
        self.assertTrue(any("하나가 필요" in m for m in msgs))


class LlmsTxtTest(unittest.TestCase):
    def test_generated_is_valid(self):
        self.assertEqual(make_llms_txt.validate(make_llms_txt.build(SITE)), [])

    def test_validate_catches_missing_h1(self):
        self.assertIn("첫 줄이 H1(# 이름)이 아니다", make_llms_txt.validate("## 섹션\n- [a](b)"))


class AuditTest(unittest.TestCase):
    def test_after_has_answer_first(self):
        result = dict(page_audit.audit((SITE / "guides/hand-drip-ratio.html").read_text(encoding="utf-8")))
        self.assertEqual(result["첫 문단에 수치"], "있음")


class LogTest(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(log_check.classify("Mozilla/5.0 ...; compatible; GPTBot/1.4; +https://openai.com/gptbot"), "GPTBot")
        self.assertEqual(log_check.classify("Mozilla/5.0 ... ChatGPT-User/1.0"), "ChatGPT-User")
        self.assertIsNone(log_check.classify("Mozilla/5.0 (Windows NT 10.0) Chrome/131"))


class MeasureTest(unittest.TestCase):
    def test_wilson_bounds(self):
        lo, hi = measure.wilson(5, 10)
        self.assertLess(lo, 0.5)
        self.assertGreater(hi, 0.5)

    def test_evaluate(self):
        q = [{"id": "q1", "target": "faq"}]
        r = [{"engine": "e", "query_id": "q1", "run": 1, "answer": "숲길커피 안내", "citations": ["https://x.example", "https://forest-coffee.example/faq.html"]}]
        s = measure.evaluate(q, r, {"brand": ["숲길커피"], "domain": "forest-coffee.example"})["e"]
        self.assertEqual((s["cite"], s["target"], s["mention"], s["pos"]), (1, 1, 1, [2]))


if __name__ == "__main__":
    unittest.main()
