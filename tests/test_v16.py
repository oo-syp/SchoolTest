# -*- coding: utf-8 -*-
"""Версия 1.6: архив оценок выбывших учеников, значки Font Awesome вместо символов и эмодзи."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_api import ApiTest, Client  # noqa: E402


class V16Test(ApiTest):
    def finish_test(self, cid, tid, idx):
        run = self.t.post("/api/runs", {"test_id": tid, "class_id": cid})
        s = Client(self.base)
        j = s.post("/api/s/join", {"code": run["code"]})
        sid = j["students"][idx]["id"]
        aid = s.post("/api/s/start", {"code": run["code"], "student_id": sid})["attempt_id"]
        s.post("/api/s/a/%d/finish" % aid)
        return run, sid

    def test_leaver_archive(self):
        cid = self.make_class("8Б", 3)
        tid = self.t.post("/api/tests", {"title": "Короткий", "subject": "Физика"})["id"]
        self.t.post("/api/tests/%d/questions" % tid, {"type": "single", "points": 1, "body": {"text": "2+2?", "options": [
            {"id": "a", "text": "4"}, {"id": "b", "text": "5"}]}, "answer": {"correct": ["a"]}})
        run, sid = self.finish_test(cid, tid, 0)
        # ученик выбывает: пропадает из списка класса, оценка остаётся в результатах и в архиве
        self.t.put("/api/students/%d" % sid, {"active": 0, "date": "2026-12-01", "reason": "переведён в другую школу"})
        act = self.t.get("/api/classes/%d/students" % cid)
        self.assertEqual(len(act), 2)
        allst = self.t.get("/api/classes/%d/students?all=1" % cid)
        gone = [x for x in allst if not x["active"]]
        self.assertEqual(len(gone), 1)
        self.assertEqual(gone[0]["left_date"], "2026-12-01")
        mon = self.t.get("/api/runs/%d" % run["id"])
        row = [x for x in mon["students"] if x["student_id"] == sid][0]
        self.assertTrue(row["left"])
        self.assertIn("выбыл", row["name"])
        self.assertEqual(len(mon["students"]), 3)            # выбывший остаётся в результатах
        # новый тест выбывшему уже не доступен
        run2 = self.t.post("/api/runs", {"test_id": tid, "class_id": cid})
        self.assertEqual(len(Client(self.base).post("/api/s/join", {"code": run2["code"]})["students"]), 2)
        mon2 = self.t.get("/api/runs/%d" % run2["id"])
        self.assertEqual(len(mon2["students"]), 2)
        # архив
        arch = self.t.get("/api/archive/leavers")["leavers"]
        mine = [x for x in arch if x["student_id"] == sid][0]
        self.assertEqual(mine["class_name"], "8Б")
        self.assertEqual(mine["reason"], "переведён в другую школу")
        self.assertEqual(mine["tests"], 1)
        self.assertEqual(mine["grades"][0]["test"], "Короткий")
        data = self.t.get("/api/archive/leavers?format=xlsx", raw=True)
        self.assertTrue(data.startswith(b"PK"))
        # возвращение в список убирает ученика из архива
        self.t.put("/api/students/%d" % sid, {"active": 1})
        self.assertEqual(len(self.t.get("/api/classes/%d/students" % cid)), 3)
        self.assertFalse([x for x in self.t.get("/api/archive/leavers")["leavers"] if x["student_id"] == sid])

    def test_delete_with_results_goes_to_archive(self):
        cid = self.make_class("8В", 2)
        tid = self.t.post("/api/tests", {"title": "Т2", "subject": "Физика"})["id"]
        self.t.post("/api/tests/%d/questions" % tid, {"type": "single", "points": 1, "body": {"text": "?", "options": [
            {"id": "a", "text": "1"}, {"id": "b", "text": "2"}]}, "answer": {"correct": ["a"]}})
        _run, sid = self.finish_test(cid, tid, 0)
        self.assertTrue(self.t.call("DELETE", "/api/students/%d" % sid)["archived"])
        arch = self.t.get("/api/archive/leavers")["leavers"]
        self.assertTrue([x for x in arch if x["student_id"] == sid and x["tests"] == 1])

    def test_leavers_admin_only(self):
        self.t.post("/api/users", {"login": "teach", "password": "Teacher123", "full_name": "Учитель", "role": "teacher"})
        c = Client(self.base)
        c.post("/api/login", {"login": "teach", "password": "Teacher123"})
        c.call("GET", "/api/archive/leavers", expect=403)

    def test_icons_referenced_exist(self):
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schooltest", "static")

        def read(n):
            with open(os.path.join(root, n), encoding="utf-8") as f:
                return f.read()
        names = set(re.findall(r'"([a-z0-9-]+)":\[', read("icons_data.js")))
        icons = read("icons.js")
        used = set(re.findall(r'\], "([a-z0-9-]+)"\]', icons))                       # RULES, HEADS
        used |= set(re.findall(r'(?:: |, )"([a-z0-9-]+)"[,}\s]', icons.split("var NAV")[1].split("// правила")[0]))   # NAV
        used |= set(x.split(":")[0] for x in re.findall(r'"[^\w"]+": "([a-z0-9:-]+)"', icons))     # GLYPHS
        used.discard("")
        self.assertGreater(len(used), 30)
        self.assertEqual(sorted(used - names), [])
        for page in ("index.html", "student.html"):
            html = read(page)
            self.assertIn("/icons.js", html)
            self.assertIn("/icons_data.js", html)


if __name__ == "__main__":
    unittest.main()
