# -*- coding: utf-8 -*-
"""1.7.2: подготовка к ЦЭ/ЦТ — подсчёт по схеме РИКЗ, проведение по коду, ввод с бумажных бланков."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_api import ApiTest, Client  # noqa: E402
from schooltest import exam as E  # noqa: E402



def skip_tour(p):
    """2.0: при первом входе открывается краткий тур — закрываем его."""
    try:
        p.wait_for_selector(".tour-bg", timeout=1500)
        p.keyboard.press("Escape")
        p.wait_for_selector(".tour-bg", state="detached", timeout=2000)
    except Exception:
        pass

class ScoringTest(unittest.TestCase):
    def test_single_a(self):
        it = {"key": [3], "pts": 1, "mode": "01"}
        self.assertEqual(E.score_a(it, {3})[0], 1)
        self.assertEqual(E.score_a(it, {3, 4})[0], 0)       # две отметки — неверно
        self.assertEqual(E.score_a(it, set())[0], 0)
        self.assertEqual(E.score_a(it, {2})[0], 0)

    def test_multi_a_modes(self):
        it01 = {"key": [1, 2, 4], "pts": 1, "mode": "01"}
        self.assertEqual(E.score_a(it01, {1, 2, 4})[0], 1)
        self.assertEqual(E.score_a(it01, {1, 2})[0], 0)
        it012 = {"key": [1, 2, 4], "pts": 2, "mode": "012"}
        self.assertEqual(E.score_a(it012, {1, 2, 4})[0], 2)
        self.assertEqual(E.score_a(it012, {1, 2})[0], 1)        # не указан один верный
        self.assertEqual(E.score_a(it012, {1, 2, 4, 5})[0], 1)  # один лишний
        self.assertEqual(E.score_a(it012, {1, 2, 5})[0], 0)     # лишний и пропущенный — две ошибки
        self.assertEqual(E.score_a(it012, {1})[0], 0)
        self.assertEqual(E.score_a(it012, {1, 3, 5})[0], 0)

    def test_b_free(self):
        it = {"key": "праздности/впраздности", "pts": 2, "kind": "free"}
        self.assertEqual(E.score_b(it, "Праздности")[0], 2)
        self.assertEqual(E.score_b(it, " в празд ности ")[0], 2)
        self.assertEqual(E.score_b(it, "праздности.")[0], 0)
        self.assertEqual(E.score_b({"key": "0,5", "pts": 2}, "0.5")[0], 2)
        self.assertEqual(E.score_b({"key": "10 290", "pts": 2}, "10290")[0], 2)
        self.assertEqual(E.score_b(it, "")[0], 0)

    def test_b_match(self):
        it = {"key": "А4Б2В5", "pts": 2, "kind": "match", "partial": True}
        self.assertEqual(E.score_b(it, "А4Б2В5")[0], 2)
        self.assertEqual(E.score_b(it, "A4Б2B5")[0], 2)          # латинские буквы
        self.assertEqual(E.score_b(it, "А4Б2В1")[0], 1)          # одна ошибка
        self.assertEqual(E.score_b(it, "А1Б1В5")[0], 0)          # две ошибки
        self.assertEqual(E.score_b(it, "А4Б2")[0], 0)            # неверная длина
        self.assertEqual(E.score_b(dict(it, partial=False), "А4Б2В1")[0], 0)

    def test_b_set(self):
        it = {"key": "2, 5", "pts": 2, "kind": "set", "partial": True}
        self.assertEqual(E.score_b(it, "52")[0], 2)              # порядок не важен
        self.assertEqual(E.score_b(it, "25")[0], 2)
        self.assertEqual(E.score_b(it, "251")[0], 1)             # лишняя цифра
        self.assertEqual(E.score_b(it, "2")[0], 1)               # не хватает одной
        self.assertEqual(E.score_b(it, "21")[0], 0)              # и лишняя, и пропущенная
        self.assertEqual(E.score_b(it, "255")[0], 0)             # повтор цифры

    def test_cancel_and_replace(self):
        spec = {"a": [{"key": [2], "pts": 1, "mode": "01"}, {"key": [1, 3], "pts": 1, "mode": "01"}],
                "b": [{"key": "42", "pts": 2, "kind": "free"}]}
        blank = {"a": {"1": [1, 2], "2": [1, 3]}, "cancel": [[1, 1]], "b": {"1": "41"}, "replace": [[1, "42"]]}
        r = E.grade(spec, blank)
        self.assertEqual((r["a"], r["b"], r["primary"], r["max"]), (2, 2, 4, 4))
        r2 = E.grade(spec, {"a": {"1": [1, 2]}, "b": {"1": "41"}})
        self.assertEqual(r2["primary"], 0)

    def test_templates_max(self):
        want = {"РУС": 80, "БЕЛ": 80, "ФИЗ": 50, "МАТ": 50, "ХИМ": 60, "БИО": 60, "АНГ": 62, "ИБВ": 60, "ОБЩ": 60, "ГЕО": 60}
        for code, mx in want.items():
            t = E.template_for(code)
            self.assertEqual(t["a"] * t["a_pts"] + t["b"] * 2, mx, code)
            self.assertTrue(all(1 <= n <= t["b"] for n in t["partial"]), code)

    def test_conv(self):
        c = E.parse_conv("0=0\n1 - 3\n2;5\nмусор\n3\t8")
        self.assertEqual(c, {0: 0, 1: 3, 2: 5, 3: 8})
        self.assertEqual(E.grade({"a": [{"key": [1], "pts": 1, "mode": "01"}], "b": []}, {"a": {"1": [1]}}, c)["test"], 3)

    def test_clean_blank_limits(self):
        b = E.clean_blank({"a": {"1": [1, 9, "x"], "99": [1]}, "cancel": [[1, 1]] * 10, "replace": [[1, "q"]] * 9, "b": {"1": "z" * 200}}, 3, 2)
        self.assertEqual(b["a"], {"1": [1]})
        self.assertEqual(len(b["cancel"]), E.MAX_CANCEL)
        self.assertEqual(len(b["replace"]), E.MAX_REPLACE)
        self.assertEqual(len(b["b"]["1"]), 60)


class ExamApiTest(ApiTest):
    def make_variant(self):
        v = self.t.post("/api/exam/variants", {"subject": "ФИЗ", "variant_no": "1", "title": "Физика, демо"})
        vid = v["id"]
        data = self.t.get("/api/exam/variants/%d" % vid)
        self.assertEqual((data["a_count"], data["b_count"]), (10, 20))
        spec = data["spec"]
        spec["a"][0]["key"] = [2]
        spec["a"][1]["key"] = [1]
        spec["b"][0]["key"] = "12,5"
        spec["b"][1]["key"] = "А3Б1"
        spec["b"][1]["kind"] = "match"
        self.t.put("/api/exam/variants/%d" % vid, {"spec": spec, "conv_text": "0=0\n2=10\n4=20\n6=33"})
        return vid

    def test_templates(self):
        subs = self.t.get("/api/exam/templates")["subjects"]
        self.assertEqual(len(subs), 14)
        self.assertEqual(next(s for s in subs if s["code"] == "РУС")["max"], 80)

    def test_online_flow(self):
        cid = self.make_class("11Э", 3)
        vid = self.make_variant()
        self.assertEqual(self.t.get("/api/exam/variants/%d" % vid)["keyed"], 4)
        run = self.t.post("/api/exam/variants/%d/runs" % vid, {"class_id": cid, "show": "full"})
        anon = Client(self.base)
        j = anon.post("/api/ex/join", {"code": run["code"]})
        self.assertEqual((j["a_count"], j["b_count"], len(j["students"])), (10, 20, 3))
        self.assertNotIn("spec", j)
        self.assertNotIn("key", str(j).lower().replace("keyboard", ""))
        sid = j["students"][0]["id"]
        blank = {"a": {"1": [2], "2": [1, 5]}, "cancel": [[2, 5]], "b": {"1": "12.5", "2": "А3Б2"}}
        res = anon.post("/api/ex/%d/submit" % run["id"], {"student_id": sid, "blank": blank})
        self.assertEqual((res["primary"], res["max"], res["test"]), (1 + 1 + 2 + 0, 1 + 1 + 2 + 2, 20))
        self.assertEqual(len(res["items"]), 30)
        anon.post("/api/ex/%d/submit" % run["id"], {"student_id": sid, "blank": blank}, expect=409)
        anon.post("/api/ex/%d/submit" % run["id"], {"blank": blank}, expect=400)
        rep = self.t.get("/api/exam_runs/%d" % run["id"])
        self.assertEqual(rep["analysis"]["n"], 1)
        self.assertEqual(rep["students"][0]["done"], True)
        x = self.t.get("/api/exam_runs/%d/xlsx" % run["id"], raw=True)
        self.assertEqual(x[:2], b"PK")
        self.t.post("/api/exam_runs/%d/close" % run["id"])
        anon.post("/api/ex/join", {"code": run["code"]}, expect=404)

    def test_show_none_and_free_name(self):
        vid = self.make_variant()
        run = self.t.post("/api/exam/variants/%d/runs" % vid, {"show": "none"})
        anon = Client(self.base)
        j = anon.post("/api/ex/join", {"code": run["code"]})
        self.assertEqual(j["students"], [])
        res = anon.post("/api/ex/%d/submit" % run["id"], {"name": "Гость Иван", "blank": {"a": {"1": [2]}}})
        self.assertEqual(res, {"ok": True, "show": "none"})

    def test_paper_entry_and_delete(self):
        cid = self.make_class("11П", 2)
        vid = self.make_variant()
        run = self.t.post("/api/exam/variants/%d/runs" % vid, {"class_id": cid})
        rep = self.t.get("/api/exam_runs/%d" % run["id"])
        sid = rep["students"][0]["id"]
        r1 = self.t.put("/api/exam_runs/%d/paper" % run["id"], {"student_id": sid, "blank": {"a": {"1": [2]}}})
        self.assertEqual(r1["primary"], 1)
        r2 = self.t.put("/api/exam_runs/%d/paper" % run["id"], {"student_id": sid, "blank": {"a": {"1": [2], "2": [1]}}})
        self.assertEqual(r2["primary"], 2)                       # повторный ввод заменяет результат
        rep = self.t.get("/api/exam_runs/%d" % run["id"])
        self.assertEqual(len(rep["results"]), 1)
        self.assertEqual(rep["results"][0]["source"], "paper")
        self.t.call("DELETE", "/api/exam_results/%d" % rep["results"][0]["id"])
        self.assertEqual(len(self.t.get("/api/exam_runs/%d" % run["id"])["results"]), 0)
        self.t.put("/api/exam_runs/%d/paper" % run["id"], {"blank": {}}, expect=400)

    def test_run_needs_keys(self):
        v = self.t.post("/api/exam/variants", {"subject": "МАТ", "variant_no": "2"})["id"]
        self.t.post("/api/exam/variants/%d/runs" % v, {}, expect=400)
        self.t.post("/api/exam/variants", {"subject": "нет"}, expect=400)

    def test_leaver_not_listed(self):
        cid = self.make_class("11Л", 2)
        from schooltest import api_classes
        studs = self.t.get("/api/classes/%d/students" % cid)
        studs = studs["items"] if isinstance(studs, dict) else studs
        api_classes.mark_left(studs[0]["id"], "переезд", "2026-12-01")
        vid = self.make_variant()
        run = self.t.post("/api/exam/variants/%d/runs" % vid, {"class_id": cid})
        j = Client(self.base).post("/api/ex/join", {"code": run["code"]})
        self.assertEqual(len(j["students"]), 1)


class ExamUiTest(ExamApiTest):
    """Браузерная проверка: редактор ключей, ввод с бланка, онлайн-бланк ученика, печать пустого бланка."""
    SHOTS = os.environ.get("EXAM_SHOTS")

    def test_ui_flow(self):
        try:
            from playwright.sync_api import sync_playwright
        except Exception:
            self.skipTest("нет playwright")
        cid = self.make_class("11У", 3)
        vid = self.make_variant()
        run = self.t.post("/api/exam/variants/%d/runs" % vid, {"class_id": cid, "show": "full"})
        errors = []
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            ctx = br.new_context(viewport={"width": 1280, "height": 900})
            p = ctx.new_page()
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.goto(self.base + "/teacher")
            p.fill("input[type=text]", "admin")
            p.fill("input[type=password]", "Secret123")
            p.click("button.pri")
            p.wait_for_selector(".nav")
            skip_tour(p)
            p.evaluate("location.hash='#/exam'")
            p.wait_for_selector(".tcard")
            self.assertIn("Физика", p.inner_text(".tcard"))
            p.evaluate("location.hash='#/examvar/%d'" % vid)
            p.wait_for_selector(".xk-row")
            self.assertEqual(len(p.query_selector_all(".xk-row")), 30)
            if self.SHOTS:
                p.screenshot(path=self.SHOTS + "/exam_editor.png", full_page=False)
            # ввод с бумажного бланка
            p.evaluate("location.hash='#/examrun/%d'" % run["id"])
            p.wait_for_selector(".xb-opt")
            p.select_option(".card select >> nth=0", index=1)
            p.click(".xb-arow >> nth=0 >> .xb-opt >> nth=1")        # A1 -> 2
            p.fill(".xb-brow >> nth=0 >> input", "12,5")
            p.click("text=Сохранить результат")
            p.wait_for_selector("table tbody tr")
            self.assertIn("бланк", p.inner_text("table"))
            if self.SHOTS:
                p.evaluate("window.scrollTo(0,0)")
                p.screenshot(path=self.SHOTS + "/exam_run.png", full_page=False)
            # печать чистого бланка
            html = p.evaluate("ExamBlank.printHtml({na:10, nb:20, subject_num:'03', subject_name:'Физика', variant_no:'1', fio:'Иванов Иван'})")
            self.assertIn("БЛАНК ОТВЕТОВ", html)
            self.assertEqual(html.count("class='circ'"), 50)
            # экран ученика (телефон)
            m = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            sp = m.new_page()
            sp.on("pageerror", lambda e: errors.append(str(e)))
            sp.goto(self.base + "/")
            sp.fill(".codebox input", run["code"])
            sp.click("button.pri")
            sp.wait_for_selector(".studs button")
            names = [b.inner_text() for b in sp.query_selector_all(".studs button")]
            self.assertEqual(len(names), 3)
            self.assertTrue(any("сдано" in n for n in names))
            sp.click(".studs button:not([disabled]) >> nth=0")
            sp.wait_for_selector(".xb-opt")
            sp.click(".xb-arow >> nth=0 >> .xb-opt >> nth=1")
            sp.fill(".xb-brow >> nth=0 >> input", "12.5")
            if self.SHOTS:
                sp.screenshot(path=self.SHOTS + "/exam_student.png")
            sp.click("text=Отправить ответы")
            sp.click(".modal button.pri")
            sp.wait_for_selector(".xr-score")
            self.assertIn("/", sp.inner_text(".xr-score"))
            if self.SHOTS:
                sp.screenshot(path=self.SHOTS + "/exam_done.png")
            br.close()
        self.assertEqual(errors, [])


for _n in ("test_templates", "test_online_flow", "test_show_none_and_free_name", "test_paper_entry_and_delete",
           "test_run_needs_keys", "test_leaver_not_listed"):
    setattr(ExamUiTest, _n, None)


if __name__ == "__main__":
    unittest.main()
