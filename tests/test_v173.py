# -*- coding: utf-8 -*-
"""1.7.3: наблюдение за психодиагностикой, тёмная тема, папки тестов, справка, бланк ЦЭ/ЦТ."""
import os
import tempfile
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_api import ApiTest, Client  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except Exception:  # pragma: no cover
    sync_playwright = None



def skip_tour(p):
    """2.0: при первом входе открывается краткий тур — закрываем его."""
    try:
        p.wait_for_selector(".tour-bg", timeout=1500)
        p.keyboard.press("Escape")
        p.wait_for_selector(".tour-bg", state="detached", timeout=2000)
    except Exception:
        pass

class V173(ApiTest):
    def student(self, code, idx=0, extra=None):
        s = Client(self.base)
        j = s.post("/api/s/join", {"code": code})
        st = s.post("/api/s/start", {"code": code, "student_id": j["students"][idx]["id"], "extra": extra})
        return s, st["attempt_id"], j

    def login(self, p):
        p.goto(self.base + "/teacher")
        p.fill("input[type=text]", "admin")
        p.fill("input[type=password]", "Secret123")
        p.click("button.pri")
        p.wait_for_selector(".nav", state="attached")
        skip_tour(p)

    def test_psy_monitor_real_student(self):
        if not sync_playwright:
            self.skipTest("нет playwright")
        cid = self.make_class("8Б", 3)
        run = self.t.post("/api/psy/runs", {"method": "kos", "class_id": cid, "show_result": "profile"})
        errors = []
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            ps = br.new_context(viewport={"width": 390, "height": 800}).new_page()
            ps.on("pageerror", lambda e: errors.append("S:" + str(e)))
            ps.goto(self.base + "/")
            ps.fill("input", run["code"])
            ps.keyboard.press("Enter")
            ps.wait_for_timeout(800)
            ps.screenshot(path=os.path.join(tempfile.gettempdir(), "s1.png"))
            ps.click("text=Ученик1 Иван")
            ps.wait_for_timeout(800)
            body = ps.inner_text("body")
            for sel in ("text=Начать", "text=Далее", "text=Продолжить"):
                if ps.query_selector(sel):
                    ps.click(sel); ps.wait_for_timeout(500); break
            ps.wait_for_timeout(500)
            ps.click("text=Да >> nth=0")
            ps.wait_for_timeout(800)
            pt = br.new_context(viewport={"width": 1280, "height": 800}).new_page()
            pt.on("pageerror", lambda e: errors.append("T:" + str(e)))
            self.login(pt)
            pt.evaluate("location.hash='#/psyrun/%d'" % run["id"])
            pt.wait_for_selector(".monhead")
            pt.wait_for_timeout(1500)
            br.close()

    def test_dark_theme_psy_buttons(self):
        if not sync_playwright:
            self.skipTest("нет playwright")
        cid = self.make_class("8В", 2)
        run = self.t.post("/api/psy/runs", {"method": "kos", "class_id": cid, "show_result": "profile"})
        s, aid, j = self.student(run["code"], 0)
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            ctx = br.new_context(viewport={"width": 390, "height": 800}, color_scheme="dark")
            ps = ctx.new_page()
            ps.goto(self.base + "/")
            ps.fill("input", run["code"]); ps.keyboard.press("Enter")
            ps.click("text=Ученик2 Иван"); ps.wait_for_timeout(500)
            ps.click("text=Да, начать"); ps.wait_for_selector(".psy-opt")
            cs = ps.evaluate("""() => { var b = document.querySelector('.psy-opt'); var c = getComputedStyle(b);
              return [c.backgroundColor, c.color, c.borderColor]; }""")
            ps.screenshot(path=os.path.join(tempfile.gettempdir(), "dark.png"))
            br.close()

    def test_psy_monitor_no_error(self):
        if not sync_playwright:
            self.skipTest("нет playwright")
        cid = self.make_class("8А", 3)
        run = self.t.post("/api/psy/runs", {"method": "kos", "class_id": cid, "show_result": "profile"})
        s, aid, j = self.student(run["code"], 0)
        st = s.get("/api/s/a/%d" % aid)
        s.put("/api/s/a/%d/answer" % aid, {"qid": st["questions"][0]["id"], "response": {"choice": "y"}})
        s.post("/api/s/a/%d/ping" % aid, {})
        s2, aid2, _ = self.student(run["code"], 1)
        st2 = s2.get("/api/s/a/%d" % aid2)
        for q in st2["questions"]:
            s2.put("/api/s/a/%d/answer" % aid2, {"qid": q["id"], "response": {"choice": "y"}})
        s2.post("/api/s/a/%d/finish" % aid2)
        errors = []
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            p = br.new_context(viewport={"width": 1280, "height": 800}).new_page()
            p.on("pageerror", lambda e: errors.append(str(e)))
            self.login(p)
            p.evaluate("location.hash='#/psyrun/%d'" % run["id"])
            p.wait_for_selector(".monhead")
            p.wait_for_timeout(600)
            body = p.inner_text("body")
            p.wait_for_timeout(4500)
            body = p.inner_text("body")
            self.assertNotIn("appendChild", body)
            self.assertNotIn("Failed", body)
            self.assertEqual(len(p.query_selector_all("table tbody tr")), 3)
            br.close()
        self.assertEqual(errors, [])

    # ------------------------------------------------------------ папки тестов
    def test_folders_admin_rules(self):
        a = self.t   # администратор (см. ApiTest)
        fid = a.post("/api/folders", {"name": "Физика"})["id"]
        sub = a.post("/api/folders", {"name": "7 класс", "parent_id": fid})["id"]
        tid = a.post("/api/tests", {"title": "Контрольная"})["id"]
        a.post("/api/tests/%d/move" % tid, {"folder_id": fid})
        a.put("/api/folders/%d" % fid, {"name": "Физика 7-9"})
        names = [n["name"] for n in a.get("/api/folders")["tree"]]
        self.assertIn("Физика 7-9", names)
        other = a.post("/api/folders", {"name": "Архив"})["id"]
        a.put("/api/folders/%d" % sub, {"parent_id": other})
        a.put("/api/folders/%d" % sub, {"parent_id": fid})
        a.put("/api/folders/%d" % fid, {"parent_id": sub}, expect=400)   # внутрь своей подпапки нельзя
        a.call("DELETE", "/api/folders/%d" % fid)
        self.assertIsNone(a.get("/api/tests/%d" % tid)["folder_id"])      # тест остался, лежит в корне
        tree = a.get("/api/folders")["tree"]
        self.assertIn("7 класс", [n["name"] for n in tree])               # подпапка поднялась в корень
        self.assertNotIn("Физика 7-9", [n["name"] for n in tree])

    def test_folders_teacher_cannot_change(self):
        a = self.t
        fid = a.post("/api/folders", {"name": "Общая"})["id"]
        a.post("/api/users", {"login": "ftch", "password": "Teach123", "full_name": "Учитель", "role": "teacher"})
        tch = Client(self.base)
        tch.post("/api/login", {"login": "ftch", "password": "Teach123"})
        tch.post("/api/me/password", {"old": "Teach123", "new": "Teach12345"})
        tch.put("/api/folders/%d" % fid, {"name": "Взлом"}, expect=403)
        tch.call("DELETE", "/api/folders/%d" % fid, expect=403)
        tch.post("/api/folders", {"name": "Папка учителя"})      # создавать папки учитель может

    def test_folders_phone_compact(self):
        if not sync_playwright:
            self.skipTest("нет playwright")
        a = self.t
        for i in range(6):
            a.post("/api/folders", {"name": "Папка %d" % i})
        for i in range(3):
            a.post("/api/tests", {"title": "Тест %d" % i})
        errors = []
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            p = br.new_context(viewport={"width": 390, "height": 800}).new_page()
            p.on("pageerror", lambda e: errors.append(str(e)))
            self.login(p)
            p.evaluate("location.hash='#/tests'")
            p.wait_for_selector(".fside")
            p.wait_for_selector(".tcard")
            h = p.evaluate("document.querySelector('.fside').getBoundingClientRect().height")
            self.assertLess(h, 70)      # полоса, а не длинный список
            top = p.evaluate("document.querySelector('.tcard').getBoundingClientRect().top")
            self.assertLess(top, 380)
            # управление папками: переименование и удаление
            p.click(".fmanage")
            p.wait_for_selector(".fm-row")
            self.assertGreaterEqual(len(p.query_selector_all(".fm-row")), 6)
            br.close()
        self.assertEqual(errors, [])

    def test_help_tabs_icons(self):
        if not sync_playwright:
            self.skipTest("нет playwright")
        errors = []
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            p = br.new_context(viewport={"width": 1280, "height": 800}).new_page()
            p.on("pageerror", lambda e: errors.append(str(e)))
            self.login(p)
            p.evaluate("location.hash='#/help'")
            p.wait_for_selector(".tabs a")
            tabs = p.query_selector_all(".tabs a")
            self.assertGreaterEqual(len(tabs), 9)
            for a in tabs:
                self.assertIsNotNone(a.query_selector("svg, .ic"), a.inner_text())
            txt = p.inner_text(".tabs")
            self.assertNotIn("1.5", txt)
            self.assertIn("Подготовка к ЦЭ/ЦТ", txt)
            p.screenshot(path=os.path.join(tempfile.gettempdir(), "help.png"))
            for i in range(len(tabs)):      # каждая вкладка открывается и содержит текст
                p.query_selector_all(".tabs a")[i].click()
                p.wait_for_timeout(250)
                p.wait_for_selector(".card ol li")
                self.assertEqual(p.query_selector_all(".tabs a")[i].get_attribute("class"), "on")
            br.close()
        self.assertEqual(errors, [])

    def test_exam_sheet_blank(self):
        if not sync_playwright:
            self.skipTest("playwright не установлен")
        with sync_playwright() as pw:
            br = pw.chromium.launch(); pg = br.new_page(); pg.goto(self.base + "/teacher")
            pg.wait_for_function("window.ExamSheet")
            r = pg.evaluate("""() => {
              var a = ExamSheet.svg({na: 20, nb: 8, subject_num: '07', variant_no: 5});
              var b = ExamSheet.svg({na: 60, nb: 22, subject_num: '01', variant_no: 12});
              return {a: a, b: b, css: ExamSheet.PRINT_CSS};
            }""")
            br.close()
        for k in ("a", "b"):
            self.assertIn("БЛАНК ОТВЕТОВ", r[k]); self.assertIn("БЛАНК АДКАЗАЎ", r[k])
            self.assertIn("Кириллица", r[k]); self.assertNotIn("РИКЗ", r[k])
            self.assertFalse(any(ord(c) > 0x1F000 for c in r[k]))
        self.assertIn(">A20<", r["a"]); self.assertNotIn(">A21<", r["a"])
        self.assertIn(">B8<", r["a"]); self.assertNotIn(">B9<", r["a"])
        self.assertIn(">A60<", r["b"]); self.assertIn(">B22<", r["b"])
        self.assertIn(">12<", r["b"]); self.assertIn("size:A4", r["css"])


if __name__ == "__main__":
    unittest.main()
