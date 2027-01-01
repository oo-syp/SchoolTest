# -*- coding: utf-8 -*-
"""2.0: справочники (SchoolRefs) в SchoolTest — те же списки и свои пункты, что и в SchoolGrade."""
import time

from . import APP_VERSION
from . import refs as RF
from .web import router, ApiError, db, app, need, need_admin

# где в данных SchoolTest хранятся значения из списков справочника
REFS_USAGE = {
    "subjects": [("tests", "subject"), ("bank_questions", "subject")],
}


def refs():
    a = app()
    r = getattr(a, "refs", None)
    if r is None or r.db is not a.db:
        r = RF.Refs(a.db, a.data_dir, a.static_dir, "SchoolTest", APP_VERSION, REFS_USAGE)
        a.refs = r
    return r


def refs_for_me(req):
    """Подсказки для полей и новость об обновлении справочника (администратору)."""
    out = {"subjects": [], "pending": None, "notice": None, "support_url": RF.LINK_DEFAULTS["support"]}
    try:
        R_ = refs()
        out["subjects"] = R_.names("subjects")
        out["support_url"] = R_.link("support")
        if req.user and req.user["role"] == "admin":
            R_.auto_check()
            out["pending"] = R_.pending_for_user()
            out["notice"] = R_.notice_for_user()
    except Exception:  # noqa — справочник не должен мешать входу
        pass
    return out


def _err(e):
    raise ApiError(400, str(e))


@router.route("GET", "/api/refs")
def api_refs(req):
    need_admin(req)
    R_ = refs()
    st = R_.status()
    lists = []
    for m in R_.lists_meta():
        its = R_.items(m["key"], hidden=True)
        m["count"] = len([x for x in its if not x["custom"]])
        m["custom"] = len([x for x in its if x["custom"]])
        m["hidden"] = len([x for x in its if x["hidden"]])
        lists.append(m)
    st["lists"] = lists
    return st


@router.route("GET", "/api/refs/list/:key")
def api_refs_list(req, key):
    need_admin(req)
    R_ = refs()
    need(key in R_.data()["lists"], "Нет такого списка", 404)
    its = R_.items(key, hidden=True)
    for it in its:
        if it["custom"]:
            it["used"] = R_.usage_count(key, it["name"])
    meta = [m for m in R_.lists_meta() if m["key"] == key][0]
    meta["items"] = its
    meta["tracked"] = key in REFS_USAGE
    return meta


@router.route("POST", "/api/refs/custom")
def api_refs_custom_add(req):
    need_admin(req)
    d = req.json()
    try:
        code = refs().add_custom(d.get("list"), d.get("name"), user=req.user["login"])
    except RF.RefsError as e:
        _err(e)
    db().audit(req.user, req.ip, "refs_custom_add", "%s: %s" % (d.get("list"), d.get("name")))
    return {"ok": True, "code": code}


@router.route("PUT", "/api/refs/custom/:code")
def api_refs_custom_put(req, code):
    need_admin(req)
    try:
        n = refs().rename_custom(code, req.json().get("name"))
    except RF.RefsError as e:
        _err(e)
    db().audit(req.user, req.ip, "refs_custom_rename", code)
    return {"ok": True, "changed": n}


@router.route("DELETE", "/api/refs/custom/:code")
def api_refs_custom_del(req, code):
    need_admin(req)
    try:
        refs().delete_custom(code)
    except RF.RefsError as e:
        _err(e)
    db().audit(req.user, req.ip, "refs_custom_delete", code)
    return {"ok": True}


@router.route("POST", "/api/refs/custom/:code/replace")
def api_refs_custom_replace(req, code):
    need_admin(req)
    try:
        r = refs().replace_custom(code, req.json().get("target"))
    except RF.RefsError as e:
        _err(e)
    db().audit(req.user, req.ip, "refs_custom_replace", "%s -> %s" % (code, req.json().get("target")))
    return r


@router.route("PUT", "/api/refs/hidden")
def api_refs_hidden(req):
    need_admin(req)
    d = req.json()
    try:
        refs().set_hidden(d.get("list"), d.get("code"), bool(d.get("hidden")))
    except RF.RefsError as e:
        _err(e)
    db().audit(req.user, req.ip, "refs_hidden", "%s %s %s" % (d.get("list"), d.get("code"), bool(d.get("hidden"))))
    return {"ok": True}


@router.route("POST", "/api/refs/check")
def api_refs_check(req):
    need_admin(req)
    try:
        r = refs().check_remote(force=True)
    except RF.RefsError as e:
        _err(e)
    db().set_setting("refs_last_check_ts", time.time())
    return r


@router.route("POST", "/api/refs/accept")
def api_refs_accept(req):
    need_admin(req)
    try:
        r = refs().accept_pending()
    except RF.RefsError as e:
        _err(e)
    db().audit(req.user, req.ip, "refs_update_accepted", r["version"])
    return r


@router.route("POST", "/api/refs/decline")
def api_refs_decline(req):
    need_admin(req)
    p = refs().pending()
    refs().decline_pending()
    db().audit(req.user, req.ip, "refs_update_declined", p and p["version"] or "")
    return {"ok": True}


@router.route("POST", "/api/refs/upload")
def api_refs_upload(req):
    need_admin(req)
    try:
        r = refs().upload(req.json().get("data"))
    except RF.RefsError as e:
        _err(e)
    db().audit(req.user, req.ip, "refs_uploaded", r["version"])
    return r


@router.route("PUT", "/api/refs/settings")
def api_refs_settings(req):
    need_admin(req)
    b = req.json()
    if "auto_check" in b:
        db().set_setting("refs_auto_check", bool(b.get("auto_check")))
    if "auto_install" in b:
        on = bool(b.get("auto_install"))
        db().set_setting("refs_auto_install", on)
        db().audit(req.user, req.ip, "refs_auto_install_on" if on else "refs_auto_install_off")
    return {"ok": True}


@router.route("GET", "/api/refs/merge")
def api_refs_merge(req):
    """Свои пункты учреждения, совпадающие по названию с общими: программа сама их не объединяет."""
    need_admin(req)
    return {"merge": refs().merge_candidates()}


@router.route("POST", "/api/refs/notice/dismiss")
def api_refs_notice_dismiss(req):
    need_admin(req)
    refs().dismiss_notice()
    return {"ok": True}
