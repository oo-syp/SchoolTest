# -*- coding: utf-8 -*-
"""Каталогизация тестов: папки произвольной вложенности (1.3), общие и личные (1.7.4).

Тест без folder_id лежит в «корневой» папке (папки не требуется создавать).
Общая папка видна всем педагогам, личная — только владельцу (и администратору).
Переименовать, переместить и удалить папку может её владелец; папки прежних версий (без владельца) и любые другие —
администратор. Переместить тест в папку может только тот, кто вправе редактировать сам тест (владелец или администратор).
Личная папка вкладывается только в свою личную папку, общая — только в общую.
"""
from .web import router, db, need, is_admin
from . import api_tests

KINDS = ("test", "psy")


def _body(req):
    """2.0: неверный запрос — понятная ошибка 400, а не 500."""
    d = req.json()
    need(isinstance(d, dict), "Неверный запрос", 400)
    return d


def _name(d):
    name = d.get("name")
    need(name is None or isinstance(name, str), "Название папки — текст", 400)
    name = (name or "").strip()
    need(name, "Укажите название папки", 400)
    need(len(name) <= 120, "Название папки — не длиннее 120 символов", 400)
    return name


def _uid(req):
    return req.user["id"] if req.user else None


def visible(f, req):
    """Видна ли папка пользователю."""
    return not f["personal"] or is_admin(req) or f["owner_id"] == _uid(req)


def can_manage(f, req):
    """Может ли пользователь переименовать, переместить или удалить папку."""
    return is_admin(req) or (f["owner_id"] is not None and f["owner_id"] == _uid(req))


def _folder(fid):
    try:
        fid = int(fid)
    except (TypeError, ValueError):
        need(False, "Папка не найдена", 404)
    f = db().one("SELECT * FROM folders WHERE id=?", (fid,))
    need(f, "Папка не найдена", 404)
    return f


def _check_parent(parent, kind, personal, req, owner=None):
    """Проверить, что в папку parent можно положить папку данного вида."""
    need(parent["kind"] == kind, "Папка другого раздела", 400)
    need(visible(parent, req), "Папка не найдена", 404)
    if personal:
        need(parent["personal"] and parent["owner_id"] == (owner if owner is not None else _uid(req)),
             "Личную папку можно вложить только в личную папку", 400)
    else:
        need(not parent["personal"], "Общую папку нельзя вложить в личную", 400)


def _tree(kind, req):
    rows = [r for r in db().q("SELECT f.*, u.full_name AS owner_name FROM folders f LEFT JOIN users u ON u.id=f.owner_id "
                              "WHERE f.kind=? ORDER BY f.personal, f.sort, f.name COLLATE NOCASE", (kind,)) if visible(r, req)]
    ids = set(r["id"] for r in rows)
    by_parent = {}
    for r in rows:
        pid = r["parent_id"] if r["parent_id"] in ids else None    # родитель не виден — показываем на верхнем уровне
        by_parent.setdefault(pid, []).append(r)
    counts = dict((r["folder_id"], r["n"]) for r in db().q(
        "SELECT folder_id, COUNT(*) n FROM tests WHERE archived=0 GROUP BY folder_id")) if kind == "test" else {}
    me = _uid(req)

    def build(pid):
        out = []
        for r in by_parent.get(pid, []):
            node = dict(r)
            node["personal"] = bool(r["personal"])
            node["mine"] = r["owner_id"] is not None and r["owner_id"] == me
            node["owner_name"] = r["owner_name"] or ""
            node["can_manage"] = can_manage(r, req)
            node["count"] = counts.get(r["id"], 0)
            node["children"] = build(r["id"])
            out.append(node)
        return out

    return build(None)


@router.route("GET", "/api/folders")
def api_folders_list(req):
    kind = req.arg("kind") or "test"
    root_count = db().val("SELECT COUNT(*) FROM tests WHERE archived=0 AND folder_id IS NULL") if kind == "test" else 0
    return {"tree": _tree(kind, req), "root_count": root_count}


@router.route("POST", "/api/folders")
def api_folder_add(req):
    need(req.user and req.user["role"] in ("teacher", "psychologist", "admin"), "Недостаточно прав")
    d = _body(req)
    name = _name(d)
    kind = d.get("kind") or "test"
    need(kind in KINDS, "Неизвестный раздел папки", 400)
    personal = 1 if d.get("personal") else 0
    parent_id = d.get("parent_id") or None
    if parent_id is not None:
        parent = _folder(parent_id)
        _check_parent(parent, kind, personal, req)
        parent_id = parent["id"]
    fid = db().insert("folders", {"parent_id": parent_id, "kind": kind, "name": name,
                                  "owner_id": _uid(req), "personal": personal})
    db().audit(req.user, req.ip, "folder_add", ("личная: " if personal else "") + name)
    return {"id": fid}


@router.route("PUT", "/api/folders/:fid")
def api_folder_put(req, fid):
    f = _folder(fid)
    need(can_manage(f, req), "Изменять эту папку может только её владелец или администратор")
    d = _body(req)
    row = {}
    if "name" in d:
        row["name"] = _name(d)
    if "parent_id" in d:
        pid = d.get("parent_id") or None
        if pid is not None:
            parent = _folder(pid)
            need(parent["id"] != f["id"], "Папка не может быть вложена сама в себя", 400)
            _check_parent(parent, f["kind"], f["personal"], req, f["owner_id"])
            cur = parent
            while cur:
                need(cur["id"] != f["id"], "Нельзя переместить папку внутрь её собственной подпапки", 400)
                cur = db().one("SELECT * FROM folders WHERE id=?", (cur["parent_id"],)) if cur["parent_id"] else None
            pid = parent["id"]
        row["parent_id"] = pid
    if "sort" in d:
        try:
            row["sort"] = int(d["sort"] or 0)
        except (TypeError, ValueError):
            need(False, "Порядок — целое число", 400)
    if row:
        db().update("folders", f["id"], row)
        db().audit(req.user, req.ip, "folder_edit", f["name"] + (" → " + row["name"] if row.get("name") else ""))
    return {"ok": True}


@router.route("DELETE", "/api/folders/:fid")
def api_folder_delete(req, fid):
    """Удаляет папку. Тесты из неё не удаляются, а переходят в корневую папку; вложенные папки поднимаются на уровень выше."""
    f = _folder(fid)
    need(can_manage(f, req), "Удалить эту папку может только её владелец или администратор")
    with db().tx():
        db().ex("UPDATE tests SET folder_id=NULL WHERE folder_id=?", (f["id"],))
        db().ex("UPDATE folders SET parent_id=? WHERE parent_id=?", (f["parent_id"], f["id"]))
        db().ex("DELETE FROM folders WHERE id=?", (f["id"],))
    db().audit(req.user, req.ip, "folder_delete", f["name"])
    return {"ok": True}


@router.route("POST", "/api/tests/:tid/move")
def api_test_move(req, tid):
    """Переместить тест в папку (null — в корень)."""
    t = api_tests.get_test(tid, req, write=True)
    d = _body(req)
    fid = d.get("folder_id") or None
    if fid is not None:
        f = _folder(fid)
        need(visible(f, req), "Папка не найдена", 404)
        need(f["kind"] == "test", "Папка другого раздела", 400)
        need(not f["personal"] or f["owner_id"] == t["owner_id"] or is_admin(req),
             "В личную папку можно положить только тесты её владельца", 400)
        fid = f["id"]
    db().update("tests", t["id"], {"folder_id": fid})
    return {"ok": True}
