# -*- coding: utf-8 -*-
"""SchoolTest 2.0: качество вопросов, сравнение классов по тесту, отчёт «Кто за каким ПК».

Качество вопроса (классическая теория тестов):
  сложность — доля набранных баллов (0–100 %); ниже 20 % «слишком трудный», выше 90 % «слишком лёгкий»;
  различающая способность — доля баллов у верхних 27 % учеников по сумме минус у нижних 27 %;
    ниже 0,2 «плохо различает», меньше 0 «проверьте ключ»;
  связь с итогом — корреляция балла за вопрос с суммой за остальные вопросы; ниже 0,15 «вопрос стоит переписать»;
  дистракторы (single/multi) — сколько раз выбран каждый вариант; неверный никто не выбрал — «неработающий вариант»,
    неверный выбирали чаще верного — «проверьте ключ».
Подсказки показываются, когда выполнили не меньше MIN_N учеников. Психодиагностика и анкеты не учитываются,
вопросы с ручной проверкой — после проверки. Бумажные попытки не учитываются (ответов по вопросам нет).
"""
import json
import math

from . import grading as G, attempts as A, pcname as PC
from .web import router, db, need, FileResponse, is_admin, fio
from . import i18n, xlsx

MIN_N = 20
XLSX_CT = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
SKIP_TYPES = ("likert", "info")


def _resp(row):
    try:
        return json.loads(row["response"]) if row and row.get("response") else None
    except ValueError:
        return None


def _num(x, nd=2):
    if x is None:
        return ""
    s = ("%." + str(nd) + "f") % x
    return s.replace(".", ",")


def _pearson(xs, ys):
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if not sx or not sy:
        return None
    return sxy / (sx * sy)


def collect(runs):
    """Ответы по вопросам из завершённых онлайн-попыток данных запусков.
    Возвращает (questions: {qid: q}, order: [qid], people: [{qid: (got, max, resp)}])."""
    questions, order, people = {}, [], []
    for r in runs:
        snap = A.snapshot_for(r["id"])
        if not snap or snap.get("psy") or r.get("kind") == "psy":
            continue
        scale = snap["test"]["settings"].get("scale")
        qmap = dict((q["id"], q) for q in snap["questions"])
        for q in snap["questions"]:
            if q["type"] in SKIP_TYPES:
                continue
            if q["id"] not in questions:
                questions[q["id"]] = q
                order.append(q["id"])
        for a in db().q("SELECT * FROM attempts WHERE run_id=? AND status='finished' AND paper=0", (r["id"],)):
            ans = A.answers_map(a["id"])
            person = {}
            for e in json.loads(a["plan"] or "[]"):
                q = qmap.get(e.get("q"))
                if not q or q["type"] in SKIP_TYPES:
                    continue
                row = ans.get(q["id"])
                if G.is_manual(q) and (row or {}).get("manual") is None:
                    continue           # ручная проверка ещё не сделана
                maxp = G.question_points(q, scale)
                if not maxp:
                    continue
                got = (row or {}).get("manual") if (row or {}).get("manual") is not None else (row or {}).get("auto")
                person[q["id"]] = (float(got or 0), float(maxp), _resp(row))
            if person:
                people.append(person)
    return questions, order, people


def stats(runs):
    questions, order, people = collect(runs)
    totals = [sum(g for g, m, _ in p.values()) / max(sum(m for g, m, _ in p.values()), 1e-9) for p in people]
    ranked = sorted(range(len(people)), key=lambda i: totals[i])
    k = max(1, int(round(len(people) * 0.27))) if people else 0
    low, high = set(ranked[:k]), set(ranked[-k:]) if k else set()
    out = []
    for qid in order:
        q = questions[qid]
        idx = [i for i, p in enumerate(people) if qid in p]
        n = len(idx)
        res = {"qid": qid, "type": q["type"], "text": q["body"].get("text") or "", "n": n,
               "difficulty": None, "discrimination": None, "item_rest": None, "options": [], "hints": []}
        if n:
            fr = [people[i][qid][0] / people[i][qid][1] for i in idx]
            res["difficulty"] = 100.0 * sum(people[i][qid][0] for i in idx) / sum(people[i][qid][1] for i in idx)
            hi = [people[i][qid][0] / people[i][qid][1] for i in idx if i in high]
            lo = [people[i][qid][0] / people[i][qid][1] for i in idx if i in low]
            if hi and lo:
                res["discrimination"] = sum(hi) / len(hi) - sum(lo) / len(lo)
            rest = []
            for i in idx:
                p = people[i]
                g = sum(v[0] for kq, v in p.items() if kq != qid)
                m = sum(v[1] for kq, v in p.items() if kq != qid)
                rest.append(g / m if m else 0)
            res["item_rest"] = _pearson(fr, rest)
            if q["type"] in ("single", "multi"):
                right = set(str(x) for x in ((q.get("answer") or {}).get("correct") or []))
                cnt = dict((str(o["id"]), 0) for o in q["body"].get("options", []))
                for i in idx:
                    r = people[i][qid][2] or {}
                    for c in ([r.get("choice")] if q["type"] == "single" else (r.get("choices") or [])):
                        if str(c) in cnt:
                            cnt[str(c)] += 1
                best_right = max([cnt[o] for o in cnt if o in right] or [0])
                for o in q["body"].get("options", []):
                    o = dict(o, id=str(o["id"]))
                    res["options"].append({"id": o["id"], "text": o.get("text") or "[картинка]", "right": o["id"] in right, "n": cnt[o["id"]]})
                    if o["id"] not in right and n >= MIN_N:
                        if cnt[o["id"]] == 0:
                            res["hints"].append("неработающий вариант: «%s»" % (o.get("text") or "картинка")[:40])
                        elif cnt[o["id"]] > best_right:
                            res["hints"].append("проверьте ключ: неверный вариант «%s» выбирают чаще верного" % (o.get("text") or "картинка")[:40])
        if n >= MIN_N:
            d, ds, ir = res["difficulty"], res["discrimination"], res["item_rest"]
            if d is not None and d < 20:
                res["hints"].insert(0, "слишком трудный")
            if d is not None and d > 90:
                res["hints"].insert(0, "слишком лёгкий")
            flat = d is not None and (d >= 97 or d <= 3)   # почти все ответили одинаково — различать нечего
            if flat:
                pass
            elif ds is not None and ds < 0:
                res["hints"].append("проверьте ключ: сильные ученики решают хуже слабых")
            elif ds is not None and ds < 0.2:
                res["hints"].append("плохо различает сильных и слабых")
            if ir is not None and ir < 0.15 and not flat:
                res["hints"].append("вопрос стоит переписать")
        out.append(res)
    return {"people": len(people), "questions": out, "reliable": len(people) >= MIN_N, "min_n": MIN_N}


def _plain(t):
    import re
    t = re.sub(r"\{\{[^}]+\}\}", "___", t or "")
    t = re.sub(r"\\[\(\)\[\]]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def stats_report(title, st, subtitle=""):
    rows = []
    for i, q in enumerate(st["questions"], 1):
        rows.append([i, _plain(q["text"])[:200], G.TYPE_NAMES.get(q["type"], q["type"]), q["n"],
                     ("%s %%" % _num(q["difficulty"], 1)) if q["difficulty"] is not None else "",
                     _num(q["discrimination"]), _num(q["item_rest"]),
                     "; ".join("%s%s — %d" % ("✓ " if o["right"] else "", o["text"][:30], o["n"]) for o in q["options"]),
                     "; ".join(q["hints"]) if st["reliable"] else ""])
    foot = ["Сложность — доля набранных баллов; различающая способность — разница долей у верхних и нижних 27 % учеников; "
            "связь с итогом — корреляция балла за вопрос с суммой за остальные вопросы."]
    if not st["reliable"]:
        foot.append("Выполнили меньше %d учеников: показатели ненадёжны, подсказки не показываются." % st["min_n"])
    return {"name": "Качество вопросов", "title": title, "subtitle": subtitle or ("Учтено попыток: %d" % st["people"]),
            "headers": ["№", "Вопрос", "Тип", "Ответили", "Сложность", "Различающая способность", "Связь с итогом", "Варианты (✓ — верный)", "Подсказки"],
            "widths": [5, 50, 16, 10, 11, 13, 11, 50, 40], "rows": rows, "footer": foot}


def _run(rid, req):
    from .api_runs import get_run
    return get_run(rid, req)


def _test(tid, req):
    t = db().one("SELECT * FROM tests WHERE id=?", (int(tid),))
    need(t, "Тест не найден", 404)
    return t


def _test_runs(tid, req, year_id=None):
    sql = "SELECT r.* FROM runs r LEFT JOIN classes c ON c.id=r.class_id WHERE r.test_id=? AND r.mode='online' AND r.kind='test'"
    args = [int(tid)]
    if not is_admin(req):
        sql += " AND r.teacher_id=?"
        args.append(req.user["id"])
    if year_id:
        sql += " AND c.year_id=?"
        args.append(int(year_id))
    return db().q(sql + " ORDER BY r.created_at", args)


def _out(rep, req, fname):
    rep = i18n.report(rep, req.lang)
    if req.arg("format") == "xlsx":
        return FileResponse(xlsx.build([rep]), fname, XLSX_CT)
    return rep


@router.route("GET", "/api/runs/:rid/qstats")
def api_run_qstats(req, rid):
    r = _run(rid, req)
    snap = A.snapshot_for(r["id"])
    st = stats([r])
    return _out(stats_report("Качество вопросов: «%s»" % snap["test"]["title"], st), req, "Качество_вопросов.xlsx")


@router.route("GET", "/api/tests/:tid/qstats")
def api_test_qstats(req, tid):
    """Накопленно по всем онлайн-запускам теста (учитель — по своим запускам, администратор — по всем)."""
    t = _test(tid, req)
    runs = _test_runs(tid, req)
    st = stats(runs)
    if req.arg("raw"):
        return st
    return _out(stats_report("Качество вопросов (все запуски): «%s»" % t["title"], st,
                             "Запусков: %d, учтено попыток: %d" % (len(runs), st["people"])), req, "Качество_вопросов_все.xlsx")


@router.route("GET", "/api/tests/:tid/compare")
def api_test_compare(req, tid):
    """Сравнение классов: средний процент и доля полностью верных ответов по каждому вопросу по классам."""
    t = _test(tid, req)
    runs = _test_runs(tid, req, req.arg("year_id"))
    by_class = {}
    for r in runs:
        by_class.setdefault(r["class_id"], []).append(r)
    cols, data, order, qtext = [], {}, [], {}
    for cid, rr in by_class.items():
        name = db().val("SELECT name FROM classes WHERE id=?", (cid,)) or "—"
        questions, qorder, people = collect(rr)
        for qid in qorder:
            if qid not in qtext:
                qtext[qid] = questions[qid]["body"].get("text") or ""
                order.append(qid)
        pct = [100.0 * sum(v[0] for v in p.values()) / max(sum(v[1] for v in p.values()), 1e-9) for p in people]
        per_q = {}
        for qid in qorder:
            vals = [p[qid] for p in people if qid in p]
            if vals:
                per_q[qid] = 100.0 * sum(1 for g, m, _ in vals if g >= m - 1e-9) / len(vals)
        cols.append(name)
        data[name] = {"n": len(people), "avg": (sum(pct) / len(pct)) if pct else None, "q": per_q}
    cols.sort()
    rows = [["", "Выполнили"] + [data[c]["n"] for c in cols],
            ["", "Средний результат, %"] + [_num(data[c]["avg"], 1) if data[c]["avg"] is not None else "" for c in cols]]
    for i, qid in enumerate(order, 1):
        rows.append([i, _plain(qtext[qid])[:120]] + [(_num(data[c]["q"][qid], 0) + " %") if qid in data[c]["q"] else "" for c in cols])
    rep = {"name": "Сравнение классов", "title": "Сравнение классов по тесту «%s»" % t["title"],
           "subtitle": "Доля полностью верных ответов по каждому вопросу", "headers": ["№", "Вопрос"] + cols,
           "widths": [5, 60] + [12] * len(cols), "rows": rows}
    if req.arg("raw"):
        return {"classes": cols, "data": data, "order": order}
    return _out(rep, req, "Сравнение_классов.xlsx")


@router.route("GET", "/api/runs/:rid/pcs")
def api_run_pcs(req, rid):
    """Кто за каким ПК проходил тест: фактический компьютер, ПК по рассадке SchoolGrade, время, совпадение."""
    import time as _t
    r = _run(rid, req)
    from . import sgbridge
    opts = sgbridge.seating_options(r)
    chosen = sgbridge.pick_seating(r, opts, req.arg("seating"))
    seating = (chosen or {}).get("seats") or {}
    rows, used = [], {}
    atts = db().q("SELECT a.*, s.sg_id FROM attempts a LEFT JOIN students s ON s.id=a.student_id "
                  "WHERE a.run_id=? AND a.paper=0 ORDER BY a.student_name, a.num", (r["id"],))
    last = {}
    for a in atts:
        last[a["student_id"]] = a           # последняя попытка ученика
    for s in db().q("SELECT * FROM students WHERE class_id=? AND active=1", (r["class_id"],)):
        if s["id"] not in last and str(s.get("sg_id") or "") in seating:
            last[s["id"]] = {"student_name": fio(s), "sg_id": s["sg_id"], "pc_name": "", "pc_ip": "", "started_at": None, "finished_at": None}
    atts = sorted(last.values(), key=lambda a: a["student_name"] or "")
    for a in atts:
        pc = PC.label(a)
        if pc:
            used.setdefault(pc.lower(), []).append(a["student_name"])
    for a in atts:
        pc = PC.label(a)
        plan = seating.get(str(a.get("sg_id") or "")) or {}
        want = plan.get("net") or plan.get("pc") or ""
        alts = [x.lower() for x in (plan.get("net"), plan.get("pc"), plan.get("ip")) if x]
        ok = "" if not want or not pc else ("да" if pc.lower() in alts or (a.get("pc_ip") or "").lower() in alts else "нет")
        two = len(used.get(pc.lower(), [])) > 1 if pc else False
        note = "за этим ПК было несколько учеников" if two else ("не начинал(а)" if not a.get("started_at") else "")
        rows.append([a["student_name"], pc or "—", (plan.get("pc") or "") + ((" (" + plan["net"] + ")") if plan.get("net") and plan.get("net") != plan.get("pc") else ""),
                     _t.strftime("%H:%M", _t.localtime(a["started_at"])) if a.get("started_at") else "",
                     _t.strftime("%H:%M", _t.localtime(a["finished_at"])) if a.get("finished_at") else "",
                     ok, note])
    rep = {"name": "Компьютеры", "title": "Кто за каким ПК проходил тест «%s»" % r["title"],
           "subtitle": ("Рассадка SchoolGrade: %s%s" % (chosen["subject"], (", " + chosen["room"]) if chosen.get("room") else "")) if chosen
           else ("Выберите рассадку SchoolGrade" if opts else "Рассадки из SchoolGrade нет: включите связь или загрузите файл классов SchoolGrade"),
           "headers": ["Ученик", "ПК фактически", "ПК по рассадке", "Начало", "Окончание", "Совпадает", "Примечание"],
           "widths": [30, 18, 22, 10, 10, 10, 30], "rows": rows,
           "mismatch": sum(1 for x in rows if x[5] == "нет"),
           "seatings": [{"id": o.get("assignment_id"), "name": o.get("subject", "") + ((" (" + o["group"] + ")") if o.get("group") else "")} for o in opts],
           "seating": (chosen or {}).get("assignment_id")}
    if req.arg("format") != "xlsx":
        return i18n.report(rep, req.lang)
    rep.pop("seatings"); rep.pop("seating"); rep.pop("mismatch")
    return _out(rep, req, "Компьютеры.xlsx")
