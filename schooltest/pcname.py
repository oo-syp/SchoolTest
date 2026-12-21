# -*- coding: utf-8 -*-
"""1.7.4: имя компьютера, за которым ученик проходит тест.

Сервер знает IP-адрес ученика и по нему спрашивает у Windows имя компьютера (DNS, а в сети без DNS — NetBIOS),
например INF1-1. Запрос выполняется в отдельном потоке, чтобы не задерживать начало теста; ответ кэшируется.
Если имя узнать не удалось, в результатах показывается IP-адрес."""
import socket
import threading
import time

from .web import db

_cache = {}
_lock = threading.Lock()
TTL = 600            # секунд: компьютеры в кабинете не меняют имена во время урока


def short(name):
    """INF1-1.school.local → INF1-1"""
    name = (name or "").strip().rstrip(".")
    if not name:
        return ""
    if name.replace(".", "").isdigit():          # вернулся IP-адрес — имени нет
        return ""
    return name.split(".")[0].upper()


def resolve(ip):
    if not ip:
        return ""
    with _lock:
        hit = _cache.get(ip)
        if hit and time.time() - hit[1] < TTL:
            return hit[0]
    name = ""
    try:
        if ip in ("127.0.0.1", "::1"):
            name = socket.gethostname()
        else:
            name = socket.gethostbyaddr(ip)[0]
    except (OSError, UnicodeError):
        name = ""
    name = short(name)
    with _lock:
        _cache[ip] = (name, time.time())
    return name


def note(attempt_id, ip, resolver=None):
    """Запомнить адрес компьютера попытки и в фоне узнать его имя."""
    ip = (ip or "").strip()
    if ip.startswith("::ffff:"):
        ip = ip[7:]
    db().ex("UPDATE attempts SET pc_ip=? WHERE id=?", (ip, attempt_id))

    def work():
        name = (resolver or resolve)(ip)
        if name:
            try:
                db().ex("UPDATE attempts SET pc_name=? WHERE id=?", (name, attempt_id))
            except Exception:  # noqa — база могла закрыться при остановке сервера
                pass
    threading.Thread(target=work, daemon=True).start()


def label(a):
    """Что показать в столбце «Компьютер»."""
    try:
        return a["pc_name"] or a["pc_ip"] or ""
    except (KeyError, IndexError):
        return ""
