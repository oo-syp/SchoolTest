# -*- coding: utf-8 -*-
"""Подготовка к централизованному экзамену / тестированию (ЦЭ, ЦТ) по образцу бланка ответов РИКЗ.

Что делает модуль:
  * вариант — предмет, номер варианта, ключи ответов частей А и В и схема баллов; тексты заданий в программе
    не хранятся (задания учащиеся решают по бумажному или электронному варианту, который у вас есть);
  * проведение по коду: учащийся открывает онлайн-бланк (часть А, отмена отметок, часть В, замена ответов);
  * ввод ответов с бумажных бланков самим учителем в такую же форму;
  * автоматический подсчёт первичного балла по правилам схемы начисления баллов РИКЗ и, если задана таблица
    соответствия, тестового балла по 100-балльной шкале;
  * разбор: средние значения, распределение, процент верных ответов по каждому заданию, выгрузка в Excel.
"""
import json
import re
import time

from .web import router, ApiError, FileResponse, db, need, is_admin, fio, XLSX_CT
from . import xlsx
from .api_surveys import _new_code

MAX_A, MAX_B = 60, 40
OPTIONS = 5
MAX_CANCEL, MAX_REPLACE = 6, 4

# коды учебных предметов, как на бланке
SUBJECTS = [("01", "РУС", "Русский язык"), ("02", "БЕЛ", "Белорусский язык"), ("03", "ФИЗ", "Физика"), ("04", "МАТ", "Математика"),
            ("05", "ХИМ", "Химия"), ("06", "БИО", "Биология"), ("07", "АНГ", "Английский язык"), ("08", "НЕМ", "Немецкий язык"),
            ("09", "ИСП", "Испанский язык"), ("10", "ФРА", "Французский язык"), ("11", "ИБВ", "История Беларуси"),
            ("12", "ОБЩ", "Обществоведение"), ("13", "ГЕО", "География"), ("14", "КИТ", "Китайский язык")]

_FOREIGN = {"b": 22, "partial": []}


def _rng(*parts):
    out = []
    for p in parts:
        if isinstance(p, tuple):
            out.extend(range(p[0], p[1] + 1))
        else:
            out.append(p)
    return out


# Структура заданий и схема баллов демонстрационных вариантов: число заданий А и В, баллы и режим оценивания части А,
# номера заданий В, оцениваемых 0/1/2 (остальные — 0/2). Ключи ответов учитель вводит сам.
TEMPLATES = {
    "РУС": {"a": 18, "a_pts": 2, "a_mode": "012", "b": 22, "partial": _rng(1, 7, 13, 16, (18, 22))},
    "БЕЛ": {"a": 18, "a_pts": 2, "a_mode": "012", "b": 22, "partial": _rng((9, 11))},
    "ФИЗ": {"a": 10, "a_pts": 1, "a_mode": "01", "b": 20, "partial": []},
    "МАТ": {"a": 10, "a_pts": 1, "a_mode": "01", "b": 20, "partial": _rng(1, 2)},
    "ХИМ": {"a": 16, "a_pts": 1, "a_mode": "01", "b": 22, "partial": _rng((1, 3), 6, 7, 9, (11, 15))},
    "БИО": {"a": 16, "a_pts": 1, "a_mode": "01", "b": 22, "partial": _rng((1, 7), (9, 11), 14, 18, 19, 21)},
    "ИНЯ": {"a": 18, "a_pts": 1, "a_mode": "01", "b": 22, "partial": []},
    "ИБВ": {"a": 16, "a_pts": 1, "a_mode": "01", "b": 22, "partial": _rng(1, 4, 5, 7, 9, (11, 14), (16, 18), (20, 22))},
    "ОБЩ": {"a": 16, "a_pts": 1, "a_mode": "01", "b": 22, "partial": _rng((6, 22))},
    "ГЕО": {"a": 16, "a_pts": 1, "a_mode": "01", "b": 22, "partial": _rng(6, 7, 9, 10, 14, 16, 17, 20, 21)},
}
_LANG = {"АНГ", "НЕМ", "ИСП", "ФРА", "КИТ"}


def template_for(code):
    return TEMPLATES["ИНЯ" if code in _LANG else code]


def new_spec(code):
    t = template_for(code)
    a = [{"key": [], "pts": t["a_pts"], "mode": t["a_mode"]} for _ in range(t["a"])]
    b = [{"key": "", "pts": 2, "kind": "free", "partial": (i + 1) in t["partial"]} for i in range(t["b"])]
    return {"a": a, "b": b}


# ------------------------------------------------------------------ подсчёт

_LATIN = {"A": "А", "B": "В", "C": "С", "E": "Е", "H": "Н", "K": "К", "M": "М", "O": "О", "P": "Р", "T": "Т", "X": "Х", "Y": "У"}


def norm_text(s):
    """Для коротких ответов: без пробелов, строчные, запятая как десятичный разделитель — точка."""
    s = re.sub(r"[\s ]+", "", str(s or "")).lower()
    return s.replace(",", ".")


def _cyr(s):
    s = re.sub(r"[\s ,;.\-]+", "", str(s or "")).upper()
    return "".join(_LATIN.get(ch, ch) for ch in s)


def score_a(item, chosen):
    """(баллы, число ошибок, верно_ли). chosen — множество номеров отметок 1..5."""
    key = set(int(x) for x in item.get("key") or [])
    pts = int(item.get("pts") or 1)
    if not key:
        return 0, None, None
    chosen = set(chosen)
    errors = len(chosen - key) + len(key - chosen)
    if not chosen:
        return 0, errors, False
    if errors == 0:
        return pts, 0, True
    if item.get("mode") == "012" and len(key) >= 2 and errors == 1:
        return max(pts - 1, 0), 1, False
    return 0, errors, False


def score_b(item, answer):
    """(баллы, верно_ли_полностью). kind: free — слово/число (0 или pts); match — соответствие «А3Б5В1»; set — цифры без порядка."""
    pts = int(item.get("pts") or 2)
    key = str(item.get("key") or "")
    kind = item.get("kind") or "free"
    ans = str(answer or "")
    if not key.strip():
        return 0, None
    if not norm_text(ans):
        return 0, False
    partial = bool(item.get("partial"))
    if kind == "match":
        k, a = _cyr(key), _cyr(ans)
        if k == a:
            return pts, True
        if partial and len(a) == len(k) and all(a[i] == k[i] for i in range(0, len(k), 2)) \
                and sum(1 for i in range(1, len(k), 2) if a[i] != k[i]) == 1:
            return max(pts - 1, 0), False
        return 0, False
    if kind == "set":
        k = [c for c in key if c.isdigit()]
        a = [c for c in ans if c.isdigit()]
        if len(a) != len(set(a)):
            return 0, False
        sk, sa = set(k), set(a)
        if sk == sa:
            return pts, True
        if partial and sa and ((sa < sk and len(sk - sa) == 1) or (sa > sk and len(sa - sk) == 1)):
            return max(pts - 1, 0), False
        return 0, False
    alts = [norm_text(x) for x in key.split("/") if norm_text(x)]
    return (pts, True) if norm_text(ans) in alts else (0, False)


def effective(blank, na, nb):
    """Применяет «отмену ошибочных отметок» и «замену ответов части В». Возвращает (A: {n: set}, B: {n: str})."""
    A = {}
    for n, opts in (blank.get("a") or {}).items():
        try:
            n = int(n)
        except (TypeError, ValueError):
            continue
        if 1 <= n <= na:
            A[n] = set(int(o) for o in opts if str(o).isdigit() and 1 <= int(o) <= OPTIONS)
    for pair in (blank.get("cancel") or [])[:MAX_CANCEL]:
        try:
            n, o = int(pair[0]), int(pair[1])
        except (TypeError, ValueError, IndexError):
            continue
        if n in A:
            A[n].discard(o)
    B = {}
    for n, v in (blank.get("b") or {}).items():
        try:
            n = int(n)
        except (TypeError, ValueError):
            continue
        if 1 <= n <= nb:
            B[n] = str(v or "").strip()
    for pair in (blank.get("replace") or [])[:MAX_REPLACE]:
        try:
            n = int(pair[0])
            v = str(pair[1] or "").strip()
        except (TypeError, ValueError, IndexError):
            continue
        if 1 <= n <= nb and v:
            B[n] = v
    return A, B


def clean_blank(blank, na, nb):
    """Приводит присланный бланк к стандартному виду и ограничивает размеры."""
    blank = blank if isinstance(blank, dict) else {}
    A, B = effective({"a": blank.get("a"), "b": blank.get("b")}, na, nb)
    raw_a = {}
    for n, opts in (blank.get("a") or {}).items():
        try:
            n = int(n)
        except (TypeError, ValueError):
            continue
        if 1 <= n <= na:
            v = sorted(set(int(o) for o in opts if str(o).isdigit() and 1 <= int(o) <= OPTIONS))
            if v:
                raw_a[str(n)] = v
    raw_b = {}
    for n, v in (blank.get("b") or {}).items():
        try:
            n = int(n)
        except (TypeError, ValueError):
            continue
        if 1 <= n <= nb and str(v or "").strip():
            raw_b[str(n)] = str(v).strip()[:60]
    cancel, replace = [], []
    for pair in (blank.get("cancel") or [])[:MAX_CANCEL]:
        try:
            n, o = int(pair[0]), int(pair[1])
            if 1 <= n <= na and 1 <= o <= OPTIONS:
                cancel.append([n, o])
        except (TypeError, ValueError, IndexError):
            pass
    for pair in (blank.get("replace") or [])[:MAX_REPLACE]:
        try:
            n = int(pair[0])
            v = str(pair[1] or "").strip()[:60]
            if 1 <= n <= nb and v:
                replace.append([n, v])
        except (TypeError, ValueError, IndexError):
            pass
    return {"a": raw_a, "b": raw_b, "cancel": cancel, "replace": replace}


def grade(spec, blank, conv=None):
    """Полный подсчёт по ключам варианта. Возвращает primary, max, a, b, test и разбор по заданиям."""
    sa, sb = spec.get("a") or [], spec.get("b") or []
    A, B = effective(blank, len(sa), len(sb))
    items, a_pts, b_pts = [], 0, 0
    for i, it in enumerate(sa, 1):
        chosen = A.get(i, set())
        p, err, ok = score_a(it, chosen)
        a_pts += p
        items.append({"t": "A%d" % i, "pts": p, "max": int(it.get("pts") or 1), "ok": ok, "given": sorted(chosen),
                      "key": sorted(int(x) for x in it.get("key") or []), "keyed": bool(it.get("key"))})
    for i, it in enumerate(sb, 1):
        ans = B.get(i, "")
        p, ok = score_b(it, ans)
        b_pts += p
        items.append({"t": "B%d" % i, "pts": p, "max": int(it.get("pts") or 2), "ok": ok, "given": ans,
                      "key": it.get("key") or "", "keyed": bool(str(it.get("key") or "").strip())})
    primary = a_pts + b_pts
    mx = sum(x["max"] for x in items if x["keyed"])
    test = None
    if conv and primary in conv:
        test = conv[primary]
    return {"a": a_pts, "b": b_pts, "primary": primary, "max": mx, "test": test, "items": items}


def parse_conv(text):
    """Таблица соответствия «первичный → тестовый». Строки вида «35=78», «35 78», «35 - 78» или «35;78»."""
    out = {}
    for line in str(text or "").splitlines():
        m = re.match(r"^\s*(\d+)\s*[=;:\-–—\s]\s*(\d+)\s*$", line)
        if m:
            out[int(m.group(1))] = int(m.group(2))
    return out


def conv_text(conv):
    return "\n".join("%d=%d" % (k, conv[k]) for k in sorted(conv))


def clean_spec(spec):
    spec = spec if isinstance(spec, dict) else {}
    a, b = [], []
    for it in (spec.get("a") or [])[:MAX_A]:
        key = sorted(set(int(x) for x in (it.get("key") or []) if str(x).isdigit() and 1 <= int(x) <= OPTIONS))
        pts = min(max(int(it.get("pts") or 1), 1), 4)
        a.append({"key": key, "pts": pts, "mode": "012" if it.get("mode") == "012" else "01"})
    for it in (spec.get("b") or [])[:MAX_B]:
        kind = it.get("kind") if it.get("kind") in ("free", "match", "set") else "free"
        pts = min(max(int(it.get("pts") or 2), 1), 4)
        b.append({"key": str(it.get("key") or "").strip()[:80], "pts": pts, "kind": kind,
                  "partial": bool(it.get("partial")) and kind != "free"})
    return {"a": a, "b": b}


# ------------------------------------------------------------------ доступ и вспомогательное

def _teacher(req):
    need(req.user and req.user["role"] in ("teacher", "admin"), "Недостаточно прав")


def _variant(vid, req, write=False):
    v = db().one("SELECT * FROM exam_variants WHERE id=?", (int(vid),))
    need(v, "Вариант не найден", 404)
    if write or not is_admin(req):
        need(v["owner_id"] == req.user["id"] or is_admin(req), "Недостаточно прав")
    return v


def _v_out(v, full=True):
    v = dict(v)
    spec = json.loads(v.pop("spec") or "{}")
    conv = json.loads(v.pop("conv") or "{}")
    v["conv"] = dict((int(k), x) for k, x in conv.items())
    v["conv_text"] = conv_text(v["conv"])
    if full:
        v["spec"] = spec
    v["a_count"], v["b_count"] = len(spec.get("a") or []), len(spec.get("b") or [])
    v["keyed"] = sum(1 for x in spec.get("a") or [] if x.get("key")) + sum(1 for x in spec.get("b") or [] if str(x.get("key") or "").strip())
    return v


def _run(rid, req=None, write=False):
    r = db().one("SELECT * FROM exam_runs WHERE id=?", (int(rid),))
    need(r, "Не найдено", 404)
    if req is not None:
        need(r["owner_id"] == req.user["id"] or is_admin(req), "Недостаточно прав")
    return r


def _snap(r):
    return json.loads(r["snapshot"] or "{}")


def _class_students(class_id):
    if not class_id:
        return []
    rows = db().q("SELECT * FROM students WHERE class_id=? AND active=1 AND (left_date IS NULL OR left_date='') "
                  "ORDER BY last_name, first_name", (class_id,))
    return [{"id": s["id"], "name": fio(dict(s))} for s in rows]


# ------------------------------------------------------------------ варианты

@router.route("GET", "/api/exam/templates")
def api_exam_templates(req):
    _teacher(req)
    out = []
    for num, code, name in SUBJECTS:
        t = template_for(code)
        out.append({"num": num, "code": code, "name": name, "a": t["a"], "b": t["b"], "partial": t["partial"],
                    "max": t["a"] * t["a_pts"] + t["b"] * 2})
    return {"subjects": out}


@router.route("GET", "/api/exam/variants")
def api_exam_variants(req):
    _teacher(req)
    if is_admin(req) and req.arg("all") == "1":
        rows = db().q("SELECT * FROM exam_variants WHERE archived=0 ORDER BY id DESC")
    else:
        rows = db().q("SELECT * FROM exam_variants WHERE archived=0 AND owner_id=? ORDER BY id DESC", (req.user["id"],))
    out = []
    for v in rows:
        o = _v_out(v, full=False)
        o["runs"] = db().val("SELECT COUNT(*) FROM exam_runs WHERE variant_id=?", (v["id"],))
        out.append(o)
    return {"items": out}


@router.route("POST", "/api/exam/variants")
def api_exam_variant_add(req):
    _teacher(req)
    d = req.json() or {}
    code = d.get("subject")
    need(code in [s[1] for s in SUBJECTS], "Выберите предмет", 400)
    title = (d.get("title") or "").strip() or "Вариант %s" % (d.get("variant_no") or "")
    spec = new_spec(code)
    vid = db().insert("exam_variants", {"owner_id": req.user["id"], "title": title.strip(), "subject": code,
                                        "variant_no": str(d.get("variant_no") or "").strip()[:10],
                                        "spec": json.dumps(spec, ensure_ascii=False), "conv": "{}",
                                        "created_at": time.time()})
    return {"id": vid}


@router.route("GET", "/api/exam/variants/:vid")
def api_exam_variant_get(req, vid):
    _teacher(req)
    return _v_out(_variant(vid, req))


@router.route("PUT", "/api/exam/variants/:vid")
def api_exam_variant_put(req, vid):
    _teacher(req)
    v = _variant(vid, req, write=True)
    d = req.json() or {}
    spec = clean_spec(d["spec"]) if "spec" in d else json.loads(v["spec"])
    conv = parse_conv(d["conv_text"]) if "conv_text" in d else json.loads(v["conv"] or "{}")
    subject = d.get("subject") if d.get("subject") in [s[1] for s in SUBJECTS] else v["subject"]
    db().ex("UPDATE exam_variants SET title=?, subject=?, variant_no=?, spec=?, conv=? WHERE id=?",
            ((d.get("title") if d.get("title") is not None else v["title"]).strip(), subject,
             str(d.get("variant_no") if d.get("variant_no") is not None else v["variant_no"]).strip()[:10],
             json.dumps(spec, ensure_ascii=False), json.dumps(dict((str(k), x) for k, x in conv.items())), v["id"]))
    return {"ok": True}


@router.route("DELETE", "/api/exam/variants/:vid")
def api_exam_variant_del(req, vid):
    _teacher(req)
    v = _variant(vid, req, write=True)
    db().ex("UPDATE exam_variants SET archived=1 WHERE id=?", (v["id"],))
    return {"ok": True}


# ------------------------------------------------------------------ проведение

@router.route("POST", "/api/exam/variants/:vid/runs")
def api_exam_run_start(req, vid):
    _teacher(req)
    v = _variant(vid, req, write=True)
    spec = json.loads(v["spec"])
    need(any(x.get("key") for x in spec["a"]) or any(str(x.get("key") or "").strip() for x in spec["b"]),
         "Введите ключи ответов хотя бы для одного задания", 400)
    d = req.json() or {}
    class_id = d.get("class_id") or None
    show = d.get("show") if d.get("show") in ("none", "score", "full") else "score"
    snap = {"title": v["title"], "subject": v["subject"], "variant_no": v["variant_no"], "spec": spec,
            "conv": json.loads(v["conv"] or "{}"), "show": show}
    code = _new_code()
    rid = db().insert("exam_runs", {"variant_id": v["id"], "class_id": class_id, "owner_id": req.user["id"], "code": code,
                                    "status": "open", "snapshot": json.dumps(snap, ensure_ascii=False), "created_at": time.time()})
    return {"id": rid, "code": code}


@router.route("GET", "/api/exam/variants/:vid/runs")
def api_exam_runs(req, vid):
    _teacher(req)
    v = _variant(vid, req)
    out = []
    for r in db().q("SELECT * FROM exam_runs WHERE variant_id=? ORDER BY id DESC", (v["id"],)):
        r = dict(r)
        r.pop("snapshot", None)
        r["results"] = db().val("SELECT COUNT(*) FROM exam_results WHERE run_id=?", (r["id"],))
        r["class_name"] = db().val("SELECT name FROM classes WHERE id=?", (r["class_id"],)) if r["class_id"] else ""
        out.append(r)
    return {"items": out}


@router.route("POST", "/api/exam_runs/:rid/close")
def api_exam_run_close(req, rid):
    _teacher(req)
    r = _run(rid, req)
    db().ex("UPDATE exam_runs SET status='closed', closed_at=? WHERE id=?", (time.time(), r["id"]))
    return {"ok": True}


def _analysis(snap, results):
    spec = snap["spec"]
    n = len(results)
    prim = [x["primary"] for x in results]
    items = []
    codes = ["A%d" % i for i in range(1, len(spec["a"]) + 1)] + ["B%d" % i for i in range(1, len(spec["b"]) + 1)]
    for c in codes:
        got = [next((i for i in x["detail"]["items"] if i["t"] == c), None) for x in results]
        got = [g for g in got if g and g["keyed"]]
        if not got:
            continue
        full = sum(1 for g in got if g["pts"] == g["max"])
        items.append({"t": c, "pct": round(100.0 * full / len(got), 1), "avg": round(sum(g["pts"] for g in got) / float(len(got)), 2),
                      "max": got[0]["max"]})
    dist = {}
    for p in prim:
        dist[p] = dist.get(p, 0) + 1
    return {"n": n, "avg": round(sum(prim) / float(n), 2) if n else None, "min": min(prim) if n else None,
            "max": max(prim) if n else None,
            "avg_test": round(sum(x["test"] for x in results if x["test"] is not None) / float(sum(1 for x in results if x["test"] is not None)), 1)
            if any(x["test"] is not None for x in results) else None,
            "items": items, "hardest": sorted(items, key=lambda i: i["pct"])[:5],
            "dist": [{"primary": k, "n": dist[k]} for k in sorted(dist)]}


def _results(r):
    snap = _snap(r)
    out = []
    for x in db().q("SELECT * FROM exam_results WHERE run_id=? ORDER BY name", (r["id"],)):
        det = json.loads(x["detail"] or "{}")
        out.append({"id": x["id"], "student_id": x["student_id"], "name": x["name"], "source": x["source"],
                    "primary": x["primary_score"], "max": det.get("max"), "test": x["test_score"],
                    "a": det.get("a"), "b": det.get("b"), "detail": det, "blank": json.loads(x["blank"] or "{}"),
                    "created_at": x["created_at"]})
    return snap, out


@router.route("GET", "/api/exam_runs/:rid")
def api_exam_run_get(req, rid):
    _teacher(req)
    r = _run(rid, req)
    snap, results = _results(r)
    done = set(x["student_id"] for x in results if x["student_id"])
    students = [dict(s, done=s["id"] in done) for s in _class_students(r["class_id"])]
    out = dict((k, r[k]) for k in ("id", "variant_id", "class_id", "code", "status", "created_at", "closed_at"))
    out.update(title=snap["title"], subject=snap["subject"], variant_no=snap["variant_no"], show=snap.get("show"),
               a_count=len(snap["spec"]["a"]), b_count=len(snap["spec"]["b"]), has_conv=bool(snap.get("conv")),
               class_name=db().val("SELECT name FROM classes WHERE id=?", (r["class_id"],)) if r["class_id"] else "",
               students=students, results=results, analysis=_analysis(snap, results))
    return out


def _save(r, snap, student_id, name, blank, source):
    spec = snap["spec"]
    blank = clean_blank(blank, len(spec["a"]), len(spec["b"]))
    conv = dict((int(k), v) for k, v in (snap.get("conv") or {}).items())
    det = grade(spec, blank, conv)
    row = {"run_id": r["id"], "student_id": student_id, "name": name, "source": source, "blank": json.dumps(blank, ensure_ascii=False),
           "primary_score": det["primary"], "test_score": det["test"], "detail": json.dumps(det, ensure_ascii=False),
           "created_at": time.time()}
    old = db().one("SELECT id FROM exam_results WHERE run_id=? AND student_id=?", (r["id"], student_id)) if student_id else None
    if old:
        db().ex("UPDATE exam_results SET name=?, source=?, blank=?, primary_score=?, test_score=?, detail=?, created_at=? WHERE id=?",
                (row["name"], source, row["blank"], row["primary_score"], row["test_score"], row["detail"], row["created_at"], old["id"]))
    else:
        db().insert("exam_results", row)
    return det


@router.route("PUT", "/api/exam_runs/:rid/paper")
def api_exam_paper(req, rid):
    """Ввод ответов с бумажного бланка: ученик из списка класса (или имя вручную) и содержимое бланка."""
    _teacher(req)
    r = _run(rid, req)
    d = req.json() or {}
    snap = _snap(r)
    sid, name = d.get("student_id"), (d.get("name") or "").strip()
    if sid:
        s = db().one("SELECT * FROM students WHERE id=? AND class_id=?", (int(sid), r["class_id"]))
        need(s, "Ученик не найден в классе", 404)
        name = fio(dict(s))
    need(name, "Выберите ученика или введите имя", 400)
    det = _save(r, snap, int(sid) if sid else None, name, d.get("blank"), "paper")
    return {"ok": True, "primary": det["primary"], "max": det["max"], "test": det["test"]}


@router.route("DELETE", "/api/exam_results/:xid")
def api_exam_result_del(req, xid):
    _teacher(req)
    x = db().one("SELECT * FROM exam_results WHERE id=?", (int(xid),))
    need(x, "Не найдено", 404)
    _run(x["run_id"], req)
    db().ex("DELETE FROM exam_results WHERE id=?", (x["id"],))
    return {"ok": True}


@router.route("GET", "/api/exam_runs/:rid/xlsx")
def api_exam_xlsx(req, rid):
    _teacher(req)
    r = _run(rid, req)
    snap, results = _results(r)
    spec = snap["spec"]
    heads = ["№", "Учащийся", "Часть А", "Часть В", "Первичный балл", "Из", "Тестовый балл", "Ввод"]
    codes = ["A%d" % i for i in range(1, len(spec["a"]) + 1)] + ["B%d" % i for i in range(1, len(spec["b"]) + 1)]
    heads += codes
    rows = []
    for i, x in enumerate(sorted(results, key=lambda z: z["name"]), 1):
        by = dict((it["t"], it) for it in x["detail"]["items"])
        rows.append([i, x["name"], x["a"], x["b"], x["primary"], x["max"], "" if x["test"] is None else x["test"],
                     "бланк" if x["source"] == "paper" else "онлайн"] + [by[c]["pts"] if c in by and by[c]["keyed"] else "" for c in codes])
    an = _analysis(snap, results)
    foot = "Средний первичный балл: %s" % (an["avg"] if an["avg"] is not None else "—")
    sheet = {"name": "Результаты", "title": "%s. Вариант %s" % (snap["title"], snap["variant_no"] or "—"),
             "subtitle": "Подготовка к ЦЭ/ЦТ", "headers": heads, "rows": rows,
             "widths": [5, 30, 9, 9, 12, 7, 12, 9] + [5] * len(codes), "footer": foot}
    return FileResponse(xlsx.build([sheet]), "ЦЭ-ЦТ_%s.xlsx" % (snap["title"][:30].replace(" ", "_")), XLSX_CT)


# ------------------------------------------------------------------ публичная часть (ученик)

@router.route("POST", "/api/ex/join", public=True)
def ex_join(req):
    d = req.json() or {}
    code = str(d.get("code") or "").strip()
    r = db().one("SELECT * FROM exam_runs WHERE code=? AND status='open'", (code,))
    need(r, "Работа с таким кодом не найдена или закрыта", 404)
    snap = _snap(r)
    done = set(x[0] for x in db().conn.execute("SELECT student_id FROM exam_results WHERE run_id=? AND student_id IS NOT NULL", (r["id"],)))
    studs = [dict(s, done=s["id"] in done) for s in _class_students(r["class_id"])]
    sub = next((s for s in SUBJECTS if s[1] == snap["subject"]), ("", "", ""))
    return {"run_id": r["id"], "title": snap["title"], "subject": snap["subject"], "subject_num": sub[0], "subject_name": sub[2],
            "variant_no": snap["variant_no"], "a_count": len(snap["spec"]["a"]), "b_count": len(snap["spec"]["b"]),
            "students": studs, "class_fixed": bool(r["class_id"])}


@router.route("POST", "/api/ex/:rid/submit", public=True)
def ex_submit(req, rid):
    r = _run(rid)
    need(r["status"] == "open", "Работа уже закрыта", 409)
    d = req.json() or {}
    snap = _snap(r)
    sid, name = d.get("student_id"), (d.get("name") or "").strip()[:80]
    if r["class_id"]:
        need(sid, "Выберите себя в списке", 400)
        s = db().one("SELECT * FROM students WHERE id=? AND class_id=? AND active=1", (int(sid), r["class_id"]))
        need(s, "Ученик не найден в списке класса", 404)
        need(not db().val("SELECT 1 FROM exam_results WHERE run_id=? AND student_id=?", (r["id"], s["id"])),
             "Ответы этого ученика уже приняты. Если нужно исправить, обратитесь к учителю.", 409)
        sid, name = s["id"], fio(dict(s))
    else:
        need(name, "Введите фамилию и имя", 400)
        sid = None
    det = _save(r, snap, sid, name, d.get("blank"), "online")
    show = snap.get("show") or "score"
    out = {"ok": True, "show": show}
    if show in ("score", "full"):
        out.update(primary=det["primary"], max=det["max"], test=det["test"], a=det["a"], b=det["b"])
    if show == "full":
        out["items"] = det["items"]
    return out
