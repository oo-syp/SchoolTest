# -*- coding: utf-8 -*-
"""1.7.4: общие и личные папки, надёжный запуск обновления, значки вне BMP."""
import os
import re
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_api import ApiTest, Client  # noqa: E402
from schooltest import selfupdate as U  # noqa: E402

STATIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schooltest", "static")


class Folders174(ApiTest):
    @classmethod
    def setUpClass(cls):
        ApiTest.setUpClass.__func__(cls)
        cls.users = {}
        for login in ("t1", "t2"):
            cls.t.post("/api/users", {"login": login, "password": "Pass12345", "full_name": "Учитель " + login, "role": "teacher"})
            c = Client(cls.base)
            c.post("/api/login", {"login": login, "password": "Pass12345"})
            c.post("/api/me/password", {"old": "Pass12345", "new": "Pass123456"})
            cls.users[login] = c

    def names(self, client):
        out = []

        def walk(nodes):
            for n in nodes:
                out.append(n["name"])
                walk(n["children"])
        walk(client.get("/api/folders?kind=test")["tree"])
        return out

    def test_old_folders_shared_admin_only(self):
        # папка «прежней версии»: без владельца
        fid = self.app.db.insert("folders", {"name": "Старая", "kind": "test"})
        t1 = self.users["t1"]
        self.assertIn("Старая", self.names(t1))
        t1.put("/api/folders/%d" % fid, {"name": "X"}, expect=403)
        t1.call("DELETE", "/api/folders/%d" % fid, expect=403)
        self.t.put("/api/folders/%d" % fid, {"name": "Старая2"})
        self.t.call("DELETE", "/api/folders/%d" % fid)

    def test_personal_and_shared(self):
        t1, t2 = self.users["t1"], self.users["t2"]
        p = t1.post("/api/folders", {"name": "Моя личная", "personal": True})["id"]
        s = t1.post("/api/folders", {"name": "Общая t1"})["id"]
        self.assertIn("Моя личная", self.names(t1))
        self.assertNotIn("Моя личная", self.names(t2))
        self.assertIn("Моя личная", self.names(self.t))          # администратор видит все
        self.assertIn("Общая t1", self.names(t2))
        # чужую папку изменить нельзя, свою — можно
        t2.put("/api/folders/%d" % s, {"name": "Взлом"}, expect=403)
        t2.call("DELETE", "/api/folders/%d" % p, expect=403)
        t1.put("/api/folders/%d" % s, {"name": "Общая t1 (новое)"})
        # личную нельзя вложить в общую и наоборот
        t1.put("/api/folders/%d" % p, {"parent_id": s}, expect=400)
        t1.put("/api/folders/%d" % s, {"parent_id": p}, expect=400)
        t1.post("/api/folders", {"name": "Под личной", "personal": True, "parent_id": p})
        t2.post("/api/folders", {"name": "Чужая вложенная", "personal": True, "parent_id": p}, expect=404)
        # несуществующий родитель — понятная ошибка, а не 500
        r = t1.put("/api/folders/%d" % s, {"parent_id": 999999}, expect=404)
        self.assertIn("Папка не найдена", r["error"])
        # тест второго учителя нельзя положить в личную папку первого
        tid = t2.post("/api/tests", {"title": "Т2", "subject": "Физика", "shared": 1})["id"]
        t2.post("/api/tests/%d/move" % tid, {"folder_id": p}, expect=404)
        own = t1.post("/api/tests", {"title": "Т1", "subject": "Физика"})["id"]
        t1.post("/api/tests/%d/move" % own, {"folder_id": p})
        # удаление своей папки: тесты в корень
        t1.call("DELETE", "/api/folders/%d" % p)
        self.assertIsNone(self.app.db.val("SELECT folder_id FROM tests WHERE id=?", (own,)))


class PcName174(ApiTest):
    def test_pc_recorded_and_in_results(self):
        from schooltest import pcname
        self.assertEqual(pcname.short("inf1-1.school.local."), "INF1-1")
        self.assertEqual(pcname.short("192.168.1.5"), "")
        cid = self.make_class("8Б", 2)
        tid = self.make_test()
        run = self.t.post("/api/runs", {"test_id": tid, "class_id": cid})
        s = Client(self.base)
        j = s.post("/api/s/join", {"code": run["code"]})
        aid = s.post("/api/s/start", {"code": run["code"], "student_id": j["students"][0]["id"]})["attempt_id"]
        a = self.app.db.one("SELECT pc_ip FROM attempts WHERE id=?", (aid,))
        self.assertEqual(a["pc_ip"], "127.0.0.1")
        for _ in range(50):                        # имя узнаётся в фоне
            if self.app.db.val("SELECT pc_name FROM attempts WHERE id=?", (aid,)):
                break
            time.sleep(0.1)
        name = self.app.db.val("SELECT pc_name FROM attempts WHERE id=?", (aid,))
        self.assertTrue(name)
        mon = self.t.get("/api/runs/%d" % run["id"])
        self.assertEqual([r.get("pc") for r in mon["students"] if r.get("attempt_id") == aid], [name])
        rep = self.t.get("/api/runs/%d/results" % run["id"])
        self.assertEqual(rep["headers"][-1], "Компьютер")


class Survey174(ApiTest):
    def test_template_max_other_rating(self):
        tpls = self.t.get("/api/survey_templates")["items"]
        self.assertEqual(tpls[0]["key"], "ped_profession")
        sid = self.t.post("/api/survey_templates/ped_profession")["id"]
        sv = self.t.get("/api/surveys/%d" % sid)
        types = [q["type"] for q in sv["items"]]
        self.assertIn("rating", types)
        q_succ = [q for q in sv["items"] if q["type"] == "multi" and q["params"].get("max") == 3][0]
        self.assertTrue(q_succ["params"]["other"])
        q_rate = [q for q in sv["items"] if q["type"] == "rating" and len(q["options"]) == 26][0]
        self.assertEqual((q_rate["params"]["min"], q_rate["params"]["max"]), (1, 10))
        run = self.t.post("/api/surveys/%d/runs" % sid, {})
        s = Client(self.base)
        j = s.post("/api/sv/join", {"code": run["code"]})
        ans = {}
        for q in j["items"]:
            k = str(q["id"])
            if q["type"] == "single":
                ans[k] = q["options"][0]["id"]
            elif q["type"] == "multi":
                ans[k] = [o["id"] for o in q["options"][:2]]
            elif q["type"] == "rating":
                ans[k] = dict((o["id"], 7) for o in q["options"])
            else:
                ans[k] = "текст"
        # больше трёх вариантов — отказ
        bad = dict(ans)
        bad[str(q_succ["id"])] = [o["id"] for o in q_succ["options"][:3]]
        bad[str(q_succ["id"]) + "_other"] = "Своё"
        s.post("/api/sv/%d/submit" % j["run_id"], {"respondent": "А", "answers": bad}, expect=400)
        # оценка вне шкалы — отказ
        bad = dict(ans)
        bad[str(q_rate["id"])] = dict((o["id"], 11) for o in q_rate["options"])
        s.post("/api/sv/%d/submit" % j["run_id"], {"respondent": "А", "answers": bad}, expect=400)
        # незаполненная строка обязательной таблицы — отказ
        bad = dict(ans)
        bad[str(q_rate["id"])] = {}
        s.post("/api/sv/%d/submit" % j["run_id"], {"respondent": "А", "answers": bad}, expect=400)
        ok = dict(ans)
        ok[str(q_succ["id"]) + "_other"] = "Признание родителей"
        s.post("/api/sv/%d/submit" % j["run_id"], {"respondent": "А", "answers": ok})
        rep = self.t.get("/api/survey_runs/%d" % run["id"])
        r_rate = [x for x in rep["report"] if x["question"]["id"] == q_rate["id"]][0]
        self.assertEqual(r_rate["ratings"][0]["avg"], 7)
        r_succ = [x for x in rep["report"] if x["question"]["id"] == q_succ["id"]][0]
        self.assertEqual(r_succ["texts"], ["Признание родителей"])
        self.assertEqual(r_succ["counts"][-1], {"option": "Другое", "n": 1})


class Update174(unittest.TestCase):
    def test_script_marker_and_loader(self):
        t = U.make_script(r"C:\SG\SchoolTest.exe", r"C:\SG\SchoolTest.exe.new", 4321, log=r"C:\SG\d\update.log",
                          marker=r"C:\SG\d\update_started.flag", ppid=999)
        self.assertIn('echo started> "C:\\SG\\d\\update_started.flag"', t)
        self.assertIn('PID eq 4321', t)
        self.assertIn('PID eq 999', t)
        self.assertIn("update started >> %LOG%", t)            # журнал дописывается, а не перезаписывается
        self.assertNotIn("%%date%%", t)
        self.assertLess(t.index("update_started.flag"), t.index("PID eq 4321"))
        self.assertIn("if not exist %NEW% goto done", t)       # второй запуск того же скрипта ничего не ломает
        t.encode("ascii")

    def test_launch_without_runner_needs_marker(self):
        """Без Windows запуск недоступен: проверяем, что ошибка понятная и путь к скрипту назван."""
        if os.name == "nt":
            self.skipTest("только вне Windows")
        d = tempfile.mkdtemp()
        text = U.make_script(r"C:\a.exe", r"C:\a.exe.new", 1, marker=os.path.join(d, U.MARKER))
        with self.assertRaises(U.UpdateError) as cm:
            U.launch(text, d, log=os.path.join(d, "update.log"), marker_timeout=0.2)
        self.assertIn("update_", str(cm.exception))
        with open(os.path.join(d, "update.log"), encoding="utf-8") as f:
            self.assertIn("запуск скрипта", f.read())

    def test_loader_pid_outside_frozen(self):
        self.assertIsNone(U.loader_pid())


class Icons174(unittest.TestCase):
    def test_glyph_regex_unicode(self):
        src = open(os.path.join(STATIC, "icons.js"), encoding="utf-8").read()
        m = re.search(r"var GRE = /\[(.*?)\]/(\w+);", src)
        self.assertIsNotNone(m)
        self.assertIn("u", m.group(2), "без флага u символы 🖶 📎 и т. п. превращаются в пустые значки")


if __name__ == "__main__":
    unittest.main()


import test_v13 as _v13  # noqa: E402
from schooltest import psy_174 as P174  # noqa: E402


class Methods174(unittest.TestCase):
    """Новые методики 1.7.4: каталог, подсчёт, закрытая методика Разуваевой, профиль."""

    setUpClass = classmethod(_v13.V13Test.setUpClass.__func__)
    tearDownClass = classmethod(_v13.V13Test.tearDownClass.__func__)

    def make_class(self, name, n=1):
        cid = self.t.post("/api/classes", {"name": name})["id"]
        self.t.post("/api/classes/%d/paste" % cid,
                    {"text": "\n".join("Фамилия%d Имя%d Отчество" % (i, i) for i in range(1, n + 1))})
        return cid

    def student(self, code, idx=0):
        s = Client(self.base)
        j = s.post("/api/s/join", {"code": code})
        st = s.post("/api/s/start", {"code": code, "student_id": j["students"][idx]["id"]})
        return s, st["attempt_id"]

    def pass_method(self, mid, cls_name, answer, body=None):
        cid = self.make_class(cls_name)
        d = {"method": mid, "class_id": cid}
        d.update(body or {})
        r = self.p.post("/api/psy/runs", d)
        s, aid = self.student(r["code"])
        state = s.get("/api/s/a/%d" % aid)
        for i, q in enumerate(state["questions"], start=1):
            s.put("/api/s/a/%d/answer" % aid, {"qid": q["id"], "response": {"choice": answer(i)}})
        fin = s.post("/api/s/a/%d/finish" % aid)
        res = self.p.get("/api/psy/attempts/%d" % aid)["result"]
        return res, s, aid, r, fin

    def test_1_catalog_and_keys(self):
        ms = dict((m["id"], m) for m in self.p.get("/api/psy/methods"))
        for mid, n in (("int9", 90), ("bass", 54), ("fetiskin", 32), ("hall", 30), ("thomas", 30), ("razuv", 29)):
            self.assertEqual(ms[mid]["count"], n)
            m = self.p.get("/api/psy/methods/" + mid)
            self.assertEqual(len(m["questions"]), n)
            self.assertTrue(m["key"])
        self.assertTrue(ms["razuv"].get("private"))
        # ключ Томаса: у каждого стиля 12 вариантов
        from collections import Counter
        self.assertEqual(set(Counter(c for p in P174.THOMAS_KEY for c in p).values()), {12})
        self.assertEqual(len(P174.BASS_KEY), 27)
        for k in P174.BASS_KEY:
            self.assertEqual(sorted(k), ["А", "Б", "В"])

    def test_2_hall(self):
        res = self.pass_method("hall", "9А", lambda i: "3")[0]
        self.assertEqual(res["total"], 90)
        self.assertEqual(res["level"], "высокий")
        self.assertEqual([s["value"] for s in res["scales"]], [18] * 5)

    def test_3_fetiskin(self):
        res = self.pass_method("fetiskin", "9Б", lambda i: "0")[0]
        self.assertEqual(res["total"], 0)
        self.assertEqual(res["level"], "высокий")
        res = self.pass_method("fetiskin", "9В", lambda i: "2")[0]
        self.assertEqual(res["total"], 64)
        self.assertEqual(res["level"], "низкий")

    def test_4_thomas(self):
        res = self.pass_method("thomas", "10А", lambda i: "a")[0]
        self.assertEqual(sum(s["value"] for s in res["scales"]), 30)
        # вариант «а» во всех пунктах: подсчёт по ключу
        exp = {}
        for p in P174.THOMAS_KEY:
            exp[P174._TS[p[0]]] = exp.get(P174._TS[p[0]], 0) + 1
        self.assertEqual({s["id"]: s["value"] for s in res["scales"] if s["value"]}, exp)

    def test_5_bass(self):
        # «больше всего» — вариант «Д», «меньше всего» — «Я»: направленность на дело 54, на себя 0
        let = {"А": "a", "Б": "b", "В": "c"}

        def ans(i):
            k = P174.BASS_KEY[(i - 1) // 2]
            return let[k[2]] if i % 2 else let[k[0]]
        res = self.pass_method("bass", "11А", ans)[0]
        v = {s["id"]: s["value"] for s in res["scales"]}
        self.assertEqual(v, {"self": 0, "comm": 27, "task": 54})
        self.assertEqual(res["top"], ["task"])
        # одинаковые ответы — пункт не учитывается и даёт предупреждение
        res2 = self.pass_method("bass", "11Б", lambda i: "a")[0]
        self.assertEqual(sum(s["value"] for s in res2["scales"]), 0)
        self.assertTrue(res2["warnings"])

    def test_6_int9_and_profile(self):
        res, s, aid, r, fin = self.pass_method("int9", "9Г", lambda i: "pp" if i % 15 == 2 else "m")
        sc = {x["id"]: x["value"] for x in res["scales"]}
        self.assertEqual(sc["s2"], 12)
        self.assertEqual(sc["s1"], -6)
        self.assertEqual(res["top"], ["s2"])
        # студент видит результат (show_default = profile)
        self.assertNotEqual(s.get("/api/s/a/%d" % aid)["result"]["show"], "none")
        sid = self.p.get("/api/psy/attempts/%d" % aid)["student_id"]
        prof = self.p.get("/api/psy/students/%d/profile" % sid)
        part = [x for x in prof["parts"] if x["method"] == "int9"][0]
        self.assertTrue(part["has_data"])
        self.assertEqual(part["top"][0]["name"], "Математика")
        self.assertIn("bass", [x["method"] for x in prof["parts"]])

    def test_7_razuv_private(self):
        # даже если попросить показать результат — учащийся его не видит
        res, s, aid, r, fin = self.pass_method("razuv", "10Б", lambda i: "y", {"show_result": "profile"})
        self.assertEqual(s.get("/api/s/a/%d" % aid)["result"], {"show": "none", "private": True})
        v = {x["id"]: x["value"] for x in res["scales"]}
        self.assertEqual(v["fail"], 7.5)
        self.assertEqual(v["barrier"], 6.9)
        self.assertEqual(v["demo"], 6)
        self.assertEqual(len(res["alert"]), 8)
        sid = self.p.get("/api/psy/attempts/%d" % aid)["student_id"]
        card = self.p.get("/api/psy/students/%d" % sid)
        self.assertEqual(card["alert"], 1)
        self.assertTrue(card["items"][0]["alert"])
        # учителю результаты закрыты
        self.t.post("/api/users", {"login": "tz", "password": "Pass12345", "full_name": "Учитель", "role": "teacher"})
        c = Client(self.base)
        c.post("/api/login", {"login": "tz", "password": "Pass12345"})
        c.post("/api/me/password", {"old": "Pass12345", "new": "Pass123456"})
        c.get("/api/psy/attempts/%d" % aid, expect=403)
        c.get("/api/psy/students/%d" % sid, expect=403)
        # без «+» пометки нет
        res2 = self.pass_method("razuv", "10В", lambda i: "n")[0]
        self.assertEqual(res2["alert"], [])
        rep = self.p.get("/api/psy/runs/%d/results" % r["id"])
        self.assertTrue(rep["summary"])
