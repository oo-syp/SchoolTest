# -*- coding: utf-8 -*-
"""SchoolTest 2.0: каталог тестов СЮП (media.syp.by/programs/tests) прямо из программы.

  GET  /api/catalog/search?q=&subject=&grade=&official=  — поиск в каталоге (через сервер SchoolTest)
  GET  /api/catalog/consent                              — условия публикации (версия и текст)
  POST /api/catalog/import {id}                          — скачать тест из каталога и добавить к своим тестам
  POST /api/tests/:tid/share {...}                       — «Поделиться в каталоге»: заявка уходит модераторам каталога

Компьютеру с SchoolTest нужен выход в интернет; адрес каталога берётся из справочника (список «links»), запасной — встроенный на syp.by;
адрес, который администратор задал вручную (setting catalog_url), главнее. Сохранённый прежний адрес на media.oo-syp.ru
считается не выбором администратора, а устаревшим значением по умолчанию: он сбрасывается.
"""
import json
import ssl
import urllib.error
import urllib.parse
import urllib.request
import uuid

from . import APP_VERSION
from .api_io import export_test, import_test_doc, read_test_file, _safe_name
from .api_tests import get_test
from .web import router, ApiError, db, need, is_admin

DEFAULT_URL = "https://media.syp.by/programs/tests"
OLD_HOSTS = ("media.oo-syp.ru", "www.media.oo-syp.ru")
UA = "SchoolTest/" + APP_VERSION
TIMEOUT = 20
MAX_DOWNLOAD = 40 * 1024 * 1024


def base_url():
    u = (db().get_setting("catalog_url") or "").strip().rstrip("/")
    if u and (urllib.parse.urlsplit(u).hostname or "").lower() in OLD_HOSTS:
        u = ""
        db().set_setting("catalog_url", "")
    if not u:
        try:
            from .api_refs import refs
            u = refs().link("tests_catalog", DEFAULT_URL)
        except Exception:  # noqa — справочник не должен ломать каталог
            u = DEFAULT_URL
        u = (u or DEFAULT_URL).strip().rstrip("/")
    need(u.startswith("https://") or u.startswith("http://"), "Неверный адрес каталога", 400)
    return u


def _ctx():
    try:
        return ssl.create_default_context()
    except Exception:  # noqa
        return None


def _open(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=dict({"User-Agent": UA}, **(headers or {})))
    try:
        return urllib.request.urlopen(req, timeout=TIMEOUT, context=_ctx())
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode("utf-8")).get("error")
        except Exception:  # noqa
            msg = None
        if e.code == 404 and not msg and "/api.php" in url:
            msg = "Каталог на сайте ещё не обновлён до версии 1.1 (нет api.php). Тесты можно скачать на сайте и импортировать файлом."
        raise ApiError(400 if e.code < 500 else 502, msg or "Каталог ответил с ошибкой (%d)" % e.code)
    except (urllib.error.URLError, OSError):
        raise ApiError(502, "Нет связи с каталогом тестов. Проверьте выход в интернет на компьютере с SchoolTest.")


def _json(url, data=None, headers=None):
    with _open(url, data, headers) as r:
        try:
            return json.loads(r.read(4 * 1024 * 1024).decode("utf-8"))
        except ValueError:
            raise ApiError(502, "Каталог вернул неожиданный ответ")


def _teacher(req):
    need(req.user and req.user["role"] in ("teacher", "psychologist", "admin"), "Недостаточно прав")


@router.route("GET", "/api/catalog/search")
def api_cat_search(req):
    _teacher(req)
    args = {"a": "list"}
    for k in ("q", "subject", "grade", "official"):
        v = (req.arg(k) or "").strip()
        if v:
            args[k] = v[:100]
    res = _json(base_url() + "/api.php?" + urllib.parse.urlencode(args))
    res["url"] = base_url()
    return res


@router.route("GET", "/api/catalog/consent")
def api_cat_consent(req):
    _teacher(req)
    return _json(base_url() + "/api.php?a=consent")


@router.route("POST", "/api/catalog/import")
def api_cat_import(req):
    _teacher(req)
    cid = int((req.json() or {}).get("id") or 0)
    need(cid > 0, "Не выбран тест", 400)
    with _open(base_url() + "/download.php?id=%d" % cid) as r:
        data = r.read(MAX_DOWNLOAD + 1)
    need(len(data) <= MAX_DOWNLOAD, "Файл теста слишком большой", 400)
    doc = read_test_file(data)
    tid, errors = import_test_doc(doc, req.user["id"])
    db().audit(req.user, req.ip, "catalog_import", {"catalog_id": cid, "test": tid})
    return {"id": tid, "errors": errors}


def _multipart(fields, fname, fdata):
    b = "----SchoolTest" + uuid.uuid4().hex
    out = []
    for k, v in fields.items():
        out.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (b, k, v)).encode("utf-8"))
    out.append(("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
                "Content-Type: application/octet-stream\r\n\r\n" % (b, fname)).encode("utf-8"))
    out.append(fdata)
    out.append(("\r\n--%s--\r\n" % b).encode("utf-8"))
    return b"".join(out), "multipart/form-data; boundary=" + b


@router.route("POST", "/api/tests/:tid/share")
def api_cat_share(req, tid):
    """Отправить свой тест в каталог. Публикует модератор каталога после проверки."""
    t = get_test(tid, req, write=True)
    d = req.json() or {}
    need(d.get("pd") and d.get("consent"), "Подтвердите оба пункта перед отправкой", 400)
    need(d.get("consent_version"), "Прочитайте условия публикации", 400)
    email = (d.get("author_email") or "").strip()
    need("@" in email and "." in email.split("@")[-1], "Укажите почту: на неё придёт ответ модератора", 400)
    need(db().val("SELECT COUNT(*) FROM questions WHERE test_id=?", (t["id"],)), "В тесте нет вопросов", 400)
    fields = {"title": d.get("title") or t["title"], "subject": d.get("subject") or t["subject"] or "",
              "topic": d.get("topic") or "", "description": d.get("description") or t.get("description") or "",
              "grade_from": int(d.get("grade_from") or t.get("grade") or 0), "grade_to": int(d.get("grade_to") or t.get("grade") or 0),
              "level": int(d.get("level") or 0), "author_name": d.get("author_name") or req.user.get("full_name") or "",
              "author_school": d.get("author_school") or "", "author_email": email,
              "pd": "1", "consent": "1", "consent_version": d.get("consent_version"), "website": ""}
    body, ctype = _multipart(fields, _safe_name(t["title"]) + ".stest", export_test(t["id"]))
    res = _json(base_url() + "/submit.php", body, {"Content-Type": ctype})
    need(res.get("ok"), res.get("error") or "Каталог не принял тест", 400)
    db().audit(req.user, req.ip, "catalog_share", {"test": t["id"], "no": res.get("no")})
    return {"ok": True, "no": res.get("no")}


@router.route("PUT", "/api/catalog/url")
def api_cat_url(req):
    need(is_admin(req), "Только администратор")
    u = ((req.json() or {}).get("url") or "").strip().rstrip("/")
    need(not u or u.startswith("https://") or u.startswith("http://"), "Адрес должен начинаться с https://", 400)
    db().set_setting("catalog_url", u or None)
    return {"url": u or DEFAULT_URL}
