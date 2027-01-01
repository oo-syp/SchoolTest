# -*- coding: utf-8 -*-
"""2.1: социометрия — вопросы видны в окне «Провести» прямо из списка методик; адрес каталога тестов."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_api import ApiTest  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except Exception:  # pragma: no cover
    sync_playwright = None


def skip_tour(p):
    try:
        p.wait_for_selector(".tour-bg", timeout=1500)
        p.keyboard.press("Escape")
        p.wait_for_selector(".tour-bg", state="detached", timeout=2000)
    except Exception:
        pass


class Socio21(ApiTest):
    def test_methods_list_has_criteria(self):
        ms = self.t.get("/api/psy/methods")
        so = [m for m in ms if m["id"] == "socio"][0]
        self.assertEqual(so["kind"], "group")
        self.assertGreaterEqual(len(so["criteria"]), 3)
        self.assertTrue(so["default_criteria"])
        for c in so["criteria"]:
            self.assertTrue(c["text"])
            self.assertIn(c["sign"], ("pos", "neg"))
        # то же, что отдаёт описание методики
        full = self.t.get("/api/psy/methods/socio")
        self.assertEqual(so["criteria"], full["criteria"])

    def test_start_from_list_shows_questions(self):
        if not sync_playwright:
            self.skipTest("нет playwright")
        self.make_class("7А", 4)
        errors = []
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            p = br.new_context(viewport={"width": 1280, "height": 900}).new_page()
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.goto(self.base + "/teacher")
            p.fill("input[type=text]", "admin")
            p.fill("input[type=password]", "Secret123")
            p.click("button.pri")
            p.wait_for_selector(".nav", state="attached")
            skip_tour(p)
            p.evaluate("location.hash='#/psy'")
            p.wait_for_selector(".mcard")
            card = p.locator(".mcard", has_text="Социометрия").first
            card.locator("button.pri").click()           # сразу «Провести», описание не открывали
            p.wait_for_selector(".crit-row")
            rows = p.locator(".crit-row").count()
            self.assertGreaterEqual(rows, 3)
            self.assertGreaterEqual(p.locator(".crit-row input:checked").count(), 1)
            # причина ошибки 2.0: список отдавал критерии массивами, и строки были пустыми — текст вопроса не виден
            self.assertIn("день рождения", p.locator(".crit-row").first.inner_text())
            self.assertIn("положительный", p.locator(".crit-row").first.inner_text())
            br.close()
        self.assertEqual(errors, [])


class Catalog21(ApiTest):
    def test_default_and_old_domain(self):
        from schooltest import catalog
        from schooltest.web import APP
        self.assertEqual(catalog.DEFAULT_URL, "https://media.syp.by/programs/tests")
        db = APP["app"].db
        db.set_setting("catalog_url", None)
        self.assertEqual(catalog.base_url(), "https://media.syp.by/programs/tests")          # из справочника
        # прежний сохранённый адрес не считается выбором администратора
        db.set_setting("catalog_url", "https://media.oo-syp.ru/programs/tests")
        self.assertEqual(catalog.base_url(), "https://media.syp.by/programs/tests")
        self.assertFalse(db.get_setting("catalog_url"))

    def test_manual_address_has_priority(self):
        from schooltest import catalog
        from schooltest.web import APP
        db = APP["app"].db
        db.set_setting("catalog_url", "https://my.school.example/tests/")
        try:
            self.assertEqual(catalog.base_url(), "https://my.school.example/tests")
        finally:
            db.set_setting("catalog_url", None)

    def test_address_from_refs_list_and_fallback(self):
        from schooltest import catalog
        from schooltest.web import APP
        from schooltest.api_refs import refs
        db = APP["app"].db
        db.set_setting("catalog_url", None)
        R = refs()
        orig = R.data
        try:
            d = dict(orig())
            import copy
            d = copy.deepcopy(d)
            d["lists"]["links"]["items"][1]["url"] = "https://tests.syp.by/catalog"
            R.data = lambda: d
            self.assertEqual(catalog.base_url(), "https://tests.syp.by/catalog")
            d["lists"]["links"]["items"][1]["url"] = "https://evil.example.com/catalog"     # чужой домен
            self.assertEqual(catalog.base_url(), "https://media.syp.by/programs/tests")
            R.data = lambda: {"lists": {}}                                                 # списка нет
            self.assertEqual(catalog.base_url(), "https://media.syp.by/programs/tests")
        finally:
            R.data = orig

    def test_support_url_in_me(self):
        me = self.t.get("/api/me")
        self.assertEqual(me["refs"]["support_url"], "https://id.syp.by/support.php")

    def test_refs_settings_api(self):
        st = self.t.get("/api/refs")
        self.assertTrue(st["auto_install"])
        self.t.put("/api/refs/settings", {"auto_install": False})
        self.assertFalse(self.t.get("/api/refs")["auto_install"])
        self.assertTrue(self.t.get("/api/refs")["auto_check"])           # другой переключатель не тронут
        self.t.put("/api/refs/settings", {"auto_install": True})
        self.assertEqual(self.t.get("/api/refs/merge")["merge"], [])
        self.t.post("/api/refs/notice/dismiss", {})


if __name__ == "__main__":
    unittest.main()
