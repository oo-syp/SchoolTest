# -*- coding: utf-8 -*-
"""Версия 1.7: оформление в стиле Apple, PWA, значки без эмодзи."""
import json
import os
import re
import sys
import unittest
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_api import ApiTest  # noqa: E402

STATIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schooltest", "static")



def skip_tour(p):
    """2.0: при первом входе открывается краткий тур — закрываем его."""
    try:
        p.wait_for_selector(".tour-bg", timeout=1500)
        p.keyboard.press("Escape")
        p.wait_for_selector(".tour-bg", state="detached", timeout=2000)
    except Exception:
        pass

class V17Test(ApiTest):
    def fetch(self, path):
        with urllib.request.urlopen(self.base + path) as r:
            return r.status, r.headers, r.read()

    def test_pwa_files(self):
        for p, ct in (("/manifest.webmanifest", "application/manifest+json"), ("/manifest-student.webmanifest", "application/manifest+json"),
                      ("/sw.js", "application/javascript"), ("/ios.css", "text/css"), ("/icon-192.png", "image/png"),
                      ("/icon-512.png", "image/png"), ("/apple-touch-icon.png", "image/png")):
            st, hd, body = self.fetch(p)
            self.assertEqual(st, 200, p)
            self.assertTrue(hd["Content-Type"].startswith(ct), (p, hd["Content-Type"]))
            self.assertTrue(body)
        st, hd, body = self.fetch("/sw.js")
        self.assertEqual(hd["Service-Worker-Allowed"], "/")
        m = json.loads(self.fetch("/manifest.webmanifest")[2].decode("utf-8"))
        self.assertEqual(m["display"], "standalone")
        self.assertEqual(m["start_url"], "/teacher")
        self.assertEqual(json.loads(self.fetch("/manifest-student.webmanifest")[2].decode("utf-8"))["start_url"], "/")

    def test_pages_link_design(self):
        for page in ("/teacher", "/"):
            html = self.fetch(page)[2].decode("utf-8")
            self.assertIn("/ios.css", html)
            self.assertIn("viewport-fit=cover", html)
            self.assertIn("rel=\"manifest\"", html)

    def test_no_emoji_rendered(self):
        """Эмодзи в исходниках заменяются значками при отображении: на экране их быть не должно."""
        try:
            from playwright.sync_api import sync_playwright
        except Exception:
            self.skipTest("нет playwright")
        cid = self.make_class("9А", 3)
        tid = self.make_test()
        self.t.post("/api/runs", {"test_id": tid, "class_id": cid})
        pat = re.compile("[\U0001F300-\U0001FAFF\u2600-\u26FF\u2700-\u27BF]")
        found = []
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            p = br.new_page(viewport={"width": 1280, "height": 800})
            p.goto(self.base + "/teacher")
            p.fill("input[type=text]", "admin")
            p.fill("input[type=password]", "Secret123")
            p.click("button.pri")
            p.wait_for_selector(".nav")
            skip_tour(p)
            for h in ("#/tests", "#/runs", "#/classes", "#/surveys", "#/exam", "#/psy", "#/admin"):
                p.evaluate("location.hash=%r" % h)
                p.wait_for_timeout(500)
                for m in pat.finditer(p.inner_text("body")):
                    if m.group(0) not in ("\u2605", "\u2606"):
                        found.append((h, m.group(0)))
            br.close()
        self.assertEqual(found, [])


    def test_more_sheet_keeps_session_and_design_switch(self):
        """Пункт листа «Ещё» открывает раздел без повторного входа; «Классическое» отключает ios.css."""
        try:
            from playwright.sync_api import sync_playwright
        except Exception:
            self.skipTest("нет playwright")
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            ctx = br.new_context(viewport={"width": 390, "height": 800}, is_mobile=True, has_touch=True)
            p = ctx.new_page()
            p.goto(self.base + "/teacher")
            p.fill("input[type=text]", "admin")
            p.fill("input[type=password]", "Secret123")
            p.click("button.pri")
            p.wait_for_selector(".tabbar")
            skip_tour(p)
            p.click(".tabbar button")
            p.wait_for_selector(".more-sheet a.mi")
            p.click(".more-sheet a.mi[href=\"#/classes\"]")
            p.wait_for_timeout(600)
            self.assertTrue(p.query_selector(".tabbar"), "после выбора пункта пользователь вышел из программы")
            self.assertFalse(p.query_selector("input[type=password]"))
            self.assertEqual(p.evaluate("location.hash"), "#/classes")
            p.evaluate("location.hash='#/appearance'")
            p.wait_for_selector(".apr-seg")
            p.click(".apr-seg button >> nth=1")
            self.assertTrue(p.evaluate("document.querySelector('link[data-ios]').disabled"))
            p.reload()
            p.wait_for_timeout(500)
            self.assertTrue(p.evaluate("document.querySelector('link[data-ios]').disabled"))
            br.close()


if __name__ == "__main__":
    unittest.main()
