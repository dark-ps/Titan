from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import threading
import time

from . import database

СРОК = 400 * 86400
COOKIE = "titan_session"
ПОЧТА_RX = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,24}$")
_ошибки = {}
_замок = threading.Lock()
_N, _R, _P = 2 ** 15, 8, 1


class ОшибкаВхода(Exception):
    def __init__(self, msg, code=400):
        super().__init__(msg)
        self.code = code


def _scrypt(password, salt, n, r, p):
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, maxmem=128 * 1024 * 1024, dklen=32)


def _hash(password):
    salt = secrets.token_bytes(16)
    return f"scrypt${_N}${_R}${_P}${salt.hex()}${_scrypt(password, salt, _N, _R, _P).hex()}"


def _verify(password, stored):
    kind, *parts = stored.split("$")
    if kind == "scrypt":
        n, r, p = map(int, parts[:3])
        got = _scrypt(password, bytes.fromhex(parts[3]), n, r, p).hex()
    else:  # migrated PBKDF2 record
        got = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(parts[1]), int(parts[0])).hex()
    return hmac.compare_digest(got, parts[-1])


def _ключ(token):
    return hashlib.sha256(token.encode("utf-8", "replace")).hexdigest()


def _user(uid=database.OWNER):
    with database.db() as c:
        return c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()


def есть_админ():
    return bool(_user()["pw_hash"])


def почта():
    return _user()["email"] or ""


def _новая_сессия(uid=database.OWNER):
    token = secrets.token_urlsafe(32)
    now = time.time()
    with database.transaction() as c:
        c.execute("DELETE FROM sessions WHERE expires<=?", (now,))
        c.execute("INSERT INTO sessions VALUES(?,?,?,?)", (_ключ(token), uid, now, now + СРОК))
    return token


def создать(email, пароль):
    email = str(email or "").strip().lower()
    пароль = str(пароль or "")
    if not ПОЧТА_RX.match(email):
        raise ОшибкаВхода("Enter a valid email")
    if len(пароль) < 8:
        raise ОшибкаВхода("Password needs 8+ characters")
    if len(пароль) > 256:
        raise ОшибкаВхода("Password too long")
    hashed = _hash(пароль)
    with database.transaction() as c:
        done = c.execute("UPDATE users SET email=?,pw_hash=? WHERE id=? AND pw_hash IS NULL",
                         (email, hashed, database.OWNER)).rowcount
    if not done:
        raise ОшибкаВхода("Admin already exists", 409)
    return _новая_сессия()


def войти(email, пароль, ip):
    now = time.time()
    seen = _ошибки.get(ip)
    if seen and seen[1] > now:
        raise ОшибкаВхода(f"Too many tries. Wait {int(seen[1] - now) + 1}s", 429)
    email = str(email or "").strip().lower()
    пароль = str(пароль or "")[:1024]
    with database.db() as c:
        user = c.execute("SELECT * FROM users WHERE email=? AND pw_hash IS NOT NULL", (email,)).fetchone()
    if not есть_админ():
        raise ОшибкаВхода("No admin yet", 409)
    reference = user or _user()
    ok = _verify(пароль, reference["pw_hash"]) and user is not None
    if not ok:
        with _замок:
            n = (seen[0] if seen else 0) + 1
            _ошибки[ip] = [n, now + min(300, 2 ** (n - 4)) if n >= 5 else 0]
        raise ОшибкаВхода("Wrong email or password", 400)
    _ошибки.pop(ip, None)
    if not user["pw_hash"].startswith("scrypt$"):
        with database.transaction() as c:
            c.execute("UPDATE users SET pw_hash=? WHERE id=?", (_hash(пароль), user["id"]))
    return _новая_сессия(user["id"])


def пользователь(token):
    if not token or len(token) > 200:
        return None
    with database.db() as c:
        row = c.execute("SELECT user_id FROM sessions WHERE token_hash=? AND expires>?", (_ключ(token), time.time())).fetchone()
    return row[0] if row else None


def проверить(token):
    return пользователь(token) is not None


def продлить(token):
    with database.transaction() as c:
        c.execute("UPDATE sessions SET expires=? WHERE token_hash=? AND expires>?",
                  (time.time() + СРОК, _ключ(token), time.time()))


def выйти(token):
    with database.transaction() as c:
        c.execute("DELETE FROM sessions WHERE token_hash=?", (_ключ(token or ""),))


def профиль():
    user = _user(database.current_user())
    return {"email": user["email"] or "", "name": user["name"], "avatar": user["avatar"]}


def обновить(имя=None, аватар=None, старый=None, новый=None, token=""):
    uid = database.current_user()
    user = _user(uid)
    if not user["pw_hash"]:
        raise ОшибкаВхода("No admin yet", 409)
    changes = {}
    if имя is not None:
        changes["name"] = re.sub(r"\s+", " ", str(имя)).strip()[:60]
    if аватар is not None:
        аватар = str(аватар)
        if аватар and (not re.match(r"^data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$", аватар) or len(аватар) > 600_000):
            raise ОшибкаВхода("Bad image")
        changes["avatar"] = аватар
    if новый is not None:
        if not _verify(str(старый or ""), user["pw_hash"]):
            raise ОшибкаВхода("Current password is wrong")
        if not 8 <= len(str(новый)) <= 256:
            raise ОшибкаВхода("Password needs 8+ characters")
        changes["pw_hash"] = _hash(str(новый))
    with database.transaction() as c:
        for column, value in changes.items():
            c.execute(f"UPDATE users SET {column}=? WHERE id=?", (value, uid))
        if "pw_hash" in changes:
            c.execute("DELETE FROM sessions WHERE user_id=? AND token_hash<>?", (uid, _ключ(token)))
    return профиль()
