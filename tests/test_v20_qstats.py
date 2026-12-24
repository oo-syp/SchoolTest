# -*- coding: utf-8 -*-
"""2.0: качество вопросов, сравнение классов, «Кто за каким ПК» со сверкой рассадки SchoolGrade."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_api import ApiTest, Client  # noqa: E402


class QStats20(ApiTest):
    def _test(self):
        tid = self.t.post("/api/tests", {"title": "Качество", "subject": "Математика"})["id"]
        q = lambda d: self.t.post("/api/tests/%d/questions" % tid, d)   # noqa: E731
        q({"type": "single", "points": 1, "body": {"text": "Лёгкий", "options": [{"id": "a", "text": "да"}, {"id": "b", "text": "нет"}]},
           "answer": {"correct": ["a"]}})
        q({"type": "single", "points": 1, "body": {"text": "Ключ", "options": [{"id": "a", "text": "верный"}, {"id": "b", "text": "ловушка"},
                                                                                {"id": "c", "text": "мёртвый"}]}, "answer": {"correct": ["a"]}})
        q({"type": "single", "points": 1, "body": {"text": "Хороший", "options": [{"id": "a", "text": "1"}, {"id": "b", "text": "2"}]},
           "answer": {"correct": ["a"]}})
        return tid

    def _pass(self, code, n, plan):
        s = Client(self.base)
        studs = s.post("/api/s/join", {"code": code})["students"]
        for i, st in enumerate(studs[:n]):
            c = Client(self.base)
            aid = c.post("/api/s/start", {"code": code, "student_id": st["id"]})["attempt_id"]
            state = c.get("/api/s/a/%d" % aid)
            for qq in state["questions"]:
                want = plan(i, qq["text"] if "text" in qq else "")
                opt = [o["id"] for o in qq["options"] if o["text"] == want]
                c.put("/api/s/a/%d/answer" % aid, {"qid": qq["id"], "response": {"choice": opt[0] if opt else None}})
            c.post("/api/s/a/%d/finish" % aid)

    def test_quality_and_compare(self):
        tid = self._test()
        c1 = self.make_class("9А", 24)
        c2 = self.make_class("9Б", 5)

        def plan(i, text):
            if "Лёгкий" in text:
                return "да"
            if "Ключ" in text:
                return "верный" if i % 3 == 0 else "ловушка"
            return "1" if i >= 12 else "2"       # сильные (с верхней половины) отвечают верно
        r1 = self.t.post("/api/runs", {"test_id": tid, "class_id": c1})
        self._pass(r1["code"], 24, plan)
        rep = self.t.get("/api/runs/%d/qstats" % r1["id"])
        self.assertEqual(len(rep["rows"]), 3)
        hints = dict((r[1], r[8]) for r in rep["rows"])
        self.assertIn("слишком лёгкий", hints["Лёгкий"])
        self.assertIn("проверьте ключ", hints["Ключ"])
        self.assertIn("неработающий вариант", hints["Ключ"])
        self.assertNotIn("плохо различает", hints["Хороший"])
        self.assertEqual(self.t.get("/api/runs/%d/qstats?format=xlsx" % r1["id"], raw=True)[:2], b"PK")
        r2 = self.t.post("/api/runs", {"test_id": tid, "class_id": c2})
        self._pass(r2["code"], 5, lambda i, t: "да" if "Лёгкий" in t else ("верный" if "Ключ" in t else "1"))
        small = self.t.get("/api/runs/%d/qstats" % r2["id"])
        self.assertTrue(all(not r[8] for r in small["rows"]))          # меньше 20 — без подсказок
        allr = self.t.get("/api/tests/%d/qstats?raw=1" % tid)
        self.assertEqual(allr["people"], 29)
        cmp = self.t.get("/api/tests/%d/compare?raw=1" % tid)
        self.assertEqual(cmp["classes"], ["9А", "9Б"])
        self.assertEqual(cmp["data"]["9Б"]["avg"], 100.0)
        self.assertEqual(self.t.get("/api/tests/%d/compare?format=xlsx" % tid, raw=True)[:2], b"PK")

    def test_pcs_report(self):
        tid = self._test()
        cid = self.make_class("5В", 2)
        r = self.t.post("/api/runs", {"test_id": tid, "class_id": cid})
        self._pass(r["code"], 2, lambda i, t: "да")
        rep = self.t.get("/api/runs/%d/pcs" % r["id"])
        self.assertEqual(len(rep["rows"]), 2)
        self.assertEqual(rep["seatings"], [])
        self.assertEqual(self.t.get("/api/runs/%d/pcs?format=xlsx" % r["id"], raw=True)[:2], b"PK")

    def test_seating_from_sg_file(self):
        import base64
        import json
        payload = {"format": "schoolgrade-classes", "classes": [{"id": 77, "name": "6Г", "grade": 6, "students": [
            {"id": 501, "last_name": "Аристов", "first_name": "Ян"}, {"id": 502, "last_name": "Борисова", "first_name": "Ева"}],
            "seating": [{"assignment_id": 9, "subject": "Математика", "group": "", "room": "Каб. 12",
                         "seats": {"501": {"pc": "ПК1", "net": "K12-PC01"}, "502": {"pc": "ПК2", "net": ""}}}]}]}
        data = base64.b64encode(json.dumps(payload, ensure_ascii=False).encode("utf-8")).decode()
        self.t.post("/api/import/schoolgrade_file", {"name": "x.sgclasses.json", "data": data})
        cid = [c for c in self.t.get("/api/classes") if c["name"] == "6Г"][0]["id"]
        tid = self._test()
        r = self.t.post("/api/runs", {"test_id": tid, "class_id": cid})
        rep = self.t.get("/api/runs/%d/pcs" % r["id"])
        self.assertEqual(rep["seating"], 9)
        self.assertIn("ПК1", "".join(x[2] for x in rep["rows"]))


    def test_folders_bad_requests_400(self):
        t = self.t
        fid = t.post("/api/folders", {"name": "Папка"})["id"]
        t.post("/api/folders", {"name": 5}, expect=400)
        t.post("/api/folders", {"name": "X", "kind": "zzz"}, expect=400)
        t.put("/api/folders/%d" % fid, {"sort": "abc"}, expect=400)
        t.call("PUT", "/api/folders/%d" % fid, [1, 2], expect=400)
        t.put("/api/folders/abc", {"name": "Y"}, expect=404)
        t.put("/api/folders/%d" % fid, {"parent_id": "abc"}, expect=404)
        pf = t.post("/api/folders", {"name": "Псих", "kind": "psy"})["id"]
        tid = t.post("/api/tests", {"title": "Т"})["id"]
        t.post("/api/tests/%d/move" % tid, {"folder_id": pf}, expect=400)
        t.post("/api/tests/%d/move" % tid, {"folder_id": fid})

    def test_razuv_thresholds(self):
        t = self.t
        d = t.get("/api/psy/razuv/thresholds")
        self.assertEqual(len(d["scales"]), 8)
        self.assertTrue(all(s["value"] == 75 for s in d["scales"]))
        t.put("/api/psy/razuv/thresholds", {"values": {"demo": 5}}, expect=400)
        self.assertEqual(t.put("/api/psy/razuv/thresholds", {"values": {"demo": 40, "fail": 90}})["changed"], 2)
        vals = dict((s["id"], s["value"]) for s in t.get("/api/psy/razuv/thresholds")["scales"])
        self.assertEqual((vals["demo"], vals["fail"], vals["pessim"]), (40, 90, 75))
        from schooltest import psy_174
        old = psy_174.raz_thresholds
        psy_174.raz_thresholds = lambda: dict(old(), demo=40)
        try:
            res = {"scales": [], "text": [], "warnings": []}
            psy_174._raz_score({12: "y", 14: "y"}, res)       # демонстративность 2 из 5 = 40 %
            self.assertIn("Демонстративность", res["alert"])
        finally:
            psy_174.raz_thresholds = old
        t.put("/api/psy/razuv/thresholds", {"values": {"demo": 75, "fail": 75}})

    def test_bass_pairs(self):
        from schooltest import psy_174
        qs = psy_174.questions("bass")
        self.assertEqual([q["pair"] for q in qs[:2]], ["most", "least"])


    def test_catalog_with_fake_server(self):
        """Каталог: поиск, добавление теста, «Поделиться» — с поддельным сервером каталога."""
        import gzip
        import json
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer
        got = {}
        doc = {"format": "schooltest-test", "version": 1, "test": {"title": "Из каталога", "subject": "Физика", "settings": {}},
               "tasks": [{"num": 1, "questions": [{"type": "single", "points": 1, "body": {"text": "?", "options": [
                   {"id": "a", "text": "1"}, {"id": "b", "text": "2"}]}, "answer": {"correct": ["a"]}}]}], "media": []}

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, code, body, ct="application/json"):
                self.send_response(code)
                self.send_header("Content-Type", ct)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if "a=list" in self.path:
                    got["q"] = self.path
                    self._send(200, json.dumps({"tests": [{"id": 3, "title": "Из каталога", "subject": "Физика"}], "count": 1}).encode())
                elif "a=consent" in self.path:
                    self._send(200, json.dumps({"version": "v1", "text": "Условия", "levels": {"1": "Базовая"}}).encode())
                elif "download.php?id=3" in self.path:
                    self._send(200, gzip.compress(json.dumps(doc).encode()), "application/octet-stream")
                else:
                    self._send(404, b"{}")

            def do_POST(self):
                n = int(self.headers["Content-Length"])
                got["post"] = self.rfile.read(n)
                self._send(200, json.dumps({"ok": True, "no": "Т-2026-0001"}).encode())
        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            self.t.put("/api/catalog/url", {"url": "http://127.0.0.1:%d" % srv.server_port})
            res = self.t.get("/api/catalog/search?q=%D1%84%D0%B8%D0%B7")
            self.assertEqual(res["tests"][0]["id"], 3)
            tid = self.t.post("/api/catalog/import", {"id": 3})["id"]
            self.assertEqual(self.t.get("/api/tests/%d" % tid)["title"], "Из каталога")
            self.assertEqual(self.t.get("/api/catalog/consent")["version"], "v1")
            self.t.post("/api/tests/%d/share" % tid, {"pd": True, "consent": True, "consent_version": "v1"}, expect=400)   # нет почты
            r = self.t.post("/api/tests/%d/share" % tid, {"pd": True, "consent": True, "consent_version": "v1",
                                                         "author_email": "a@b.by", "topic": "Механика", "level": 1})
            self.assertEqual(r["no"], "Т-2026-0001")
            self.assertIn("Механика".encode("utf-8"), got["post"])
            self.assertIn(b"\x1f\x8b", got["post"])          # файл теста .stest (gzip)
        finally:
            srv.shutdown()
            self.t.put("/api/catalog/url", {"url": ""})


if __name__ == "__main__":
    unittest.main()
