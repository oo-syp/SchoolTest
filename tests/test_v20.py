# -*- coding: utf-8 -*-
"""2.0: единое «Администрирование», страна, справочники СЮП со своими пунктами."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_api import ApiTest  # noqa: E402

STATIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schooltest", "static")


class Refs20(ApiTest):
    def test_country_setting(self):
        self.t.put("/api/settings", {"country": "RU"})
        self.assertEqual(self.t.get("/api/me")["settings"]["country"], "RU")
        self.t.put("/api/settings", {"country": "XX"}, expect=400)
        self.t.put("/api/settings", {"country": "BY"})

    def test_subjects_and_custom_replace(self):
        t = self.t
        me = t.get("/api/me")
        self.assertIn("Математика", me["refs"]["subjects"])
        code = t.post("/api/refs/custom", {"list": "subjects", "name": "Робототехника для малышей"})["code"]
        self.assertIn("Робототехника для малышей", t.get("/api/me")["refs"]["subjects"])
        tid = t.post("/api/tests", {"title": "Тест", "subject": "Робототехника для малышей"})["id"]
        t.call("DELETE", "/api/refs/custom/" + code, expect=400)
        lst = t.get("/api/refs/list/subjects")
        math = [x for x in lst["items"] if x["name"] == "Математика"][0]
        self.assertEqual([x for x in lst["items"] if x["code"] == code][0]["used"], 1)
        self.assertEqual(t.post("/api/refs/custom/%s/replace" % code, {"target": math["code"]})["moved"], 1)
        self.assertEqual(t.get("/api/tests/%d" % tid)["subject"], "Математика")
        t.put("/api/refs/hidden", {"list": "subjects", "code": math["code"], "hidden": True})
        self.assertNotIn("Математика", t.get("/api/me")["refs"]["subjects"])
        t.put("/api/refs/hidden", {"list": "subjects", "code": math["code"], "hidden": False})

    def test_teacher_cannot_edit_refs(self):
        from test_api import Client
        self.t.post("/api/users", {"login": "tt", "password": "Pass12345", "full_name": "У", "role": "teacher"})
        c = Client(self.base)
        c.post("/api/login", {"login": "tt", "password": "Pass12345"})
        c.post("/api/me/password", {"old": "Pass12345", "new": "Pass123456"})
        c.post("/api/refs/custom", {"list": "subjects", "name": "X"}, expect=403)
        self.assertTrue(c.get("/api/me")["refs"]["subjects"])

    def test_admin_menu_single_item(self):
        js = open(os.path.join(STATIC, "app_core.js"), encoding="utf-8").read()
        self.assertIn("ADMIN_TABS", js)
        self.assertIn('"refs", "Справочники"', js)
        html = open(os.path.join(STATIC, "index.html"), encoding="utf-8").read()
        for f in ("/ui.js", "/ui.css", "/app_refs.js"):
            self.assertIn(f, html)


if __name__ == "__main__":
    unittest.main()
