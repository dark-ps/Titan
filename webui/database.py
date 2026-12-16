from __future__ import annotations
import contextlib
import json
import os
import re
import sqlite3
import threading
import time
import zipfile
from pathlib import Path
from .vault import Vault
APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parent
DATA_DIR = ROOT / "core" / "Auth"
DB_PATH = DATA_DIR / "titan.db"
CHAT_DIR = DATA_DIR / "chats"
BACKUP_DIR = DATA_DIR / "backups"
KEY_FILE = Path(os.environ.get("TITAN_MASTER_KEY_FILE") or DATA_DIR / "master.key")
OWNER = 1
_ID = re.compile(r"[a-f0-9]{12}")
_LOCK = threading.RLock()
_local = threading.local()
_vault: Vault | None = None
MAIN_MIGRATIONS = [
    """
    CREATE TABLE users(id INTEGER PRIMARY KEY, email TEXT UNIQUE, name TEXT NOT NULL DEFAULT '',
        avatar TEXT NOT NULL DEFAULT '', pw_hash TEXT, created REAL NOT NULL);
    CREATE TABLE sessions(token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        created REAL NOT NULL, expires REAL NOT NULL);
    CREATE INDEX ix_sessions_user ON sessions(user_id);
    CREATE INDEX ix_sessions_expires ON sessions(expires);
    CREATE TABLE providers(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, name TEXT NOT NULL,
        position INTEGER NOT NULL, data BLOB NOT NULL, api_key BLOB, PRIMARY KEY(user_id,name));
    CREATE TABLE config_items(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, section TEXT NOT NULL,
        position INTEGER NOT NULL, data BLOB NOT NULL, PRIMARY KEY(user_id,section,position));
    CREATE TABLE settings(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, key TEXT NOT NULL,
        data BLOB NOT NULL, updated REAL NOT NULL, PRIMARY KEY(user_id,key));
    CREATE TABLE skills(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, name TEXT NOT NULL,
        content BLOB NOT NULL, description BLOB NOT NULL, created REAL NOT NULL, updated REAL NOT NULL,
        PRIMARY KEY(user_id,name));
    CREATE TABLE projects(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, created REAL NOT NULL, UNIQUE(user_id,name));
    CREATE TABLE chats(id TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        project_id INTEGER REFERENCES projects(id) ON DELETE SET NULL, meta BLOB NOT NULL,
        message_count INTEGER NOT NULL, created REAL NOT NULL, updated REAL NOT NULL,
        pinned INTEGER NOT NULL, archived INTEGER NOT NULL);
    CREATE INDEX ix_chats_list ON chats(user_id,archived,pinned DESC,updated DESC);
    CREATE INDEX ix_chats_project ON chats(project_id);
    CREATE TABLE rolls(ip TEXT PRIMARY KEY, at REAL, show INTEGER, picks TEXT, visits INTEGER);
    CREATE TABLE app_state(key TEXT PRIMARY KEY, value TEXT NOT NULL);
    """,
    """
    CREATE TABLE shares(token TEXT PRIMARY KEY, kind TEXT NOT NULL, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        chat_id TEXT, project TEXT NOT NULL DEFAULT '', path TEXT NOT NULL DEFAULT '', created REAL NOT NULL);
    CREATE INDEX ix_shares_owner ON shares(user_id,kind,chat_id);
    """
]
CHAT_MIGRATIONS = [
    "CREATE TABLE messages(seq INTEGER PRIMARY KEY, mac TEXT NOT NULL, body BLOB NOT NULL);",
]
def _chmod(path, mode):
    with contextlib.suppress(OSError):
        os.chmod(path, mode)
def _open(path: Path) -> sqlite3.Connection:
    if not path.exists():
        os.close(os.open(path, os.O_WRONLY | os.O_CREAT, 0o600))
    c = sqlite3.connect(path, timeout=20, isolation_level=None)
    c.row_factory = sqlite3.Row
    for pragma in ("foreign_keys=ON", "busy_timeout=20000", "journal_mode=WAL", "synchronous=FULL", "secure_delete=ON"):
        c.execute("PRAGMA " + pragma)
    return c
@contextlib.contextmanager
def _tx(c):
    c.execute("BEGIN IMMEDIATE")
    try:
        yield c
    except BaseException:
        c.execute("ROLLBACK")
        raise
    c.execute("COMMIT")
def _statements(script):
    return [s for s in (x.strip() for x in script.split(";")) if s]
def _migrate(c, scripts, path: Path):
    version = c.execute("PRAGMA user_version").fetchone()[0]
    if version > len(scripts):
        raise RuntimeError(f"{path.name} was created by a newer version of Titan")
    if version == len(scripts):
        return
    if version:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        _copy_db(path, BACKUP_DIR / f"pre-v{len(scripts)}-{path.stem}-{time.time_ns()}.db")
    with _tx(c):
        version = c.execute("PRAGMA user_version").fetchone()[0]
        for number in range(version, len(scripts)):
            for statement in _statements(scripts[number]):
                c.execute(statement)
            c.execute(f"PRAGMA user_version={number + 1}")
def _copy_db(source: Path, target: Path):
    src, dst = sqlite3.connect(source), sqlite3.connect(target)
    try:
        src.backup(dst)
    finally:
        src.close()
        dst.close()
    _chmod(target, 0o600)
@contextlib.contextmanager
def db():
    with _LOCK:
        c = _open(DB_PATH)
        try:
            yield c
        finally:
            c.close()
@contextlib.contextmanager
def transaction():
    with db() as c, _tx(c):
        yield c
def vault() -> Vault:
    return _vault
def current_user() -> int:
    return getattr(_local, "user", OWNER)
@contextlib.contextmanager
def as_user(user_id: int):
    previous = current_user()
    _local.user = int(user_id)
    try:
        yield
    finally:
        _local.user = previous
def _json(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
def _seal(value, *context, secret=False) -> bytes:
    fn = _vault.seal_secret if secret else _vault.seal
    return fn(_json(value), "|".join(map(str, context)))
def _unseal(blob, *context):
    return json.loads(_vault.open(bytes(blob), "|".join(map(str, context))))
LIST_SECTIONS = ("models", "local_models", "service_files", "custom_tools", "custom_skills")
def config_get(default):
    u, out = current_user(), {}
    with db() as c:
        flag = c.execute("SELECT value FROM app_state WHERE key=?", (f"config:{u}",)).fetchone()
        if not flag:
            return default
        out = {s: [] for s in LIST_SECTIONS}
        out.update(providers={}, env={}, default_model="")
        for r in c.execute("SELECT * FROM providers WHERE user_id=? ORDER BY position", (u,)):
            p = _unseal(r["data"], "provider", u, r["name"])
            p["api_key"] = _unseal(r["api_key"], "apikey", u, r["name"]) if r["api_key"] else ""
            out["providers"][r["name"]] = p
        for r in c.execute("SELECT * FROM config_items WHERE user_id=? ORDER BY section,position", (u,)):
            value = _unseal(r["data"], "config", u, r["section"], r["position"])
            section = r["section"]
            if section == "env":
                out["env"][value[0]] = value[1]
            elif section == "default_model":
                continue
            else:
                out[section].append(value)
    return out
def _config_write(c, u, cfg):
    c.execute("DELETE FROM providers WHERE user_id=?", (u,))
    c.execute("DELETE FROM config_items WHERE user_id=?", (u,))
    for position, (name, provider) in enumerate((cfg.get("providers") or {}).items()):
        data = dict(provider)
        key = data.pop("api_key", "")
        c.execute("INSERT INTO providers VALUES(?,?,?,?,?)", (
            u, name, position, _seal(data, "provider", u, name, secret=True),
            _seal(key, "apikey", u, name, secret=True) if key else None))
    sections = {s: cfg.get(s) or [] for s in LIST_SECTIONS}
    sections["env"] = [[k, v] for k, v in (cfg.get("env") or {}).items()]
    for section, values in sections.items():
        for position, value in enumerate(values):
            c.execute("INSERT INTO config_items VALUES(?,?,?,?)", (
                u, section, position, _seal(value, "config", u, section, position, secret=section == "env")))
    c.execute("INSERT OR REPLACE INTO app_state VALUES(?,?)", (f"config:{u}", "1"))
def config_set(value):
    with transaction() as c:
        _config_write(c, current_user(), value)
def settings_get(key, default=None):
    u = current_user()
    with db() as c:
        r = c.execute("SELECT data FROM settings WHERE user_id=? AND key=?", (u, str(key))).fetchone()
    return _unseal(r[0], "setting", u, key) if r else default
def _setting_write(c, u, key, value):
    c.execute("INSERT INTO settings VALUES(?,?,?,?) ON CONFLICT(user_id,key) DO UPDATE SET data=excluded.data,updated=excluded.updated",
              (u, str(key), _seal(value, "setting", u, key, secret=True), time.time()))
def settings_set(key, value):
    with transaction() as c:
        _setting_write(c, current_user(), key, value)
def _skill(u, r):
    return {"name": r["name"], "content": _unseal(r["content"], "skill", u, r["name"]),
            "description": _unseal(r["description"], "skilldesc", u, r["name"]),
            "created": r["created"], "updated": r["updated"]}
def skill_list():
    u = current_user()
    with db() as c:
        return [_skill(u, r) for r in c.execute("SELECT * FROM skills WHERE user_id=? ORDER BY name COLLATE NOCASE", (u,))]
def skill_get(name):
    u = current_user()
    with db() as c:
        r = c.execute("SELECT * FROM skills WHERE user_id=? AND name=?", (u, name)).fetchone()
    return _skill(u, r) if r else None
def _skill_write(c, u, name, content, description, created, updated):
    c.execute("INSERT INTO skills VALUES(?,?,?,?,?,?) ON CONFLICT(user_id,name) DO UPDATE SET content=excluded.content,"
              "description=excluded.description,updated=excluded.updated",
              (u, name, _seal(content, "skill", u, name), _seal(description, "skilldesc", u, name), created, updated))
def skill_save(name, content, description=""):
    with transaction() as c:
        now = time.time()
        _skill_write(c, current_user(), name, content, description, now, now)
def skill_delete(name):
    with transaction() as c:
        c.execute("DELETE FROM skills WHERE user_id=? AND name=?", (current_user(), name))
def _chat_path(cid) -> Path:
    if not _ID.fullmatch(str(cid or "")):
        raise ValueError("bad chat id")
    return CHAT_DIR / f"{cid}.db"
def _owner_of(c, cid):
    r = c.execute("SELECT user_id FROM chats WHERE id=?", (cid,)).fetchone()
    return r[0] if r else None
def _project_id(c, u, name):
    if not name:
        return None
    c.execute("INSERT OR IGNORE INTO projects(user_id,name,created) VALUES(?,?,?)", (u, name, time.time()))
    return c.execute("SELECT id FROM projects WHERE user_id=? AND name=?", (u, name)).fetchone()[0]
def _chat_write(c, u, chat):
    cid = chat["id"]
    path = _chat_path(cid)
    owner = _owner_of(c, cid)
    if owner not in (None, u):
        raise PermissionError("chat belongs to another user")
    messages = chat.get("messages") or []
    chat_db = _open(path)
    try:
        _migrate(chat_db, CHAT_MIGRATIONS, path)
        with _tx(chat_db):
            have = {r["seq"]: r["mac"] for r in chat_db.execute("SELECT seq,mac FROM messages")}
            for seq, message in enumerate(messages):
                raw = _json(message)
                mac = _vault.mac(raw)
                if have.get(seq) != mac:
                    chat_db.execute("INSERT OR REPLACE INTO messages VALUES(?,?,?)",
                                    (seq, mac, _vault.seal(raw, f"message|{u}|{cid}|{seq}")))
            chat_db.execute("DELETE FROM messages WHERE seq>=?", (len(messages),))
    finally:
        chat_db.close()
    meta = {k: v for k, v in chat.items() if k != "messages"}
    c.execute(
        "INSERT INTO chats VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET project_id=excluded.project_id,"
        "meta=excluded.meta,message_count=excluded.message_count,updated=excluded.updated,pinned=excluded.pinned,"
        "archived=excluded.archived",
        (cid, u, _project_id(c, u, chat.get("project")), _seal(meta, "chat", u, cid), len(messages),
         float(chat.get("created") or 0), float(chat.get("updated") or 0),
         int(bool(chat.get("pinned"))), int(bool(chat.get("archived")))))
def chat_save(chat):
    with transaction() as c:
        _chat_write(c, current_user(), chat)
def _messages(u, cid):
    path = _chat_path(cid)
    if not path.exists():
        raise RuntimeError("chat database file is missing")
    c = _open(path)
    try:
        _migrate(c, CHAT_MIGRATIONS, path)
        return [json.loads(_vault.open(bytes(r["body"]), f"message|{u}|{cid}|{r['seq']}"))
                for r in c.execute("SELECT seq,body FROM messages ORDER BY seq")]
    finally:
        c.close()
def chat_get(cid):
    u = current_user()
    with db() as c:
        r = c.execute("SELECT meta FROM chats WHERE id=? AND user_id=?", (cid, u)).fetchone()
        if not r:
            return None
        chat = _unseal(r[0], "chat", u, cid)
        chat["messages"] = _messages(u, cid)
    return chat
def chat_index(archived=False):
    u = current_user()
    with db() as c:
        rows = c.execute("SELECT id,meta,message_count FROM chats WHERE user_id=? AND archived=? ORDER BY pinned DESC,updated DESC",
                         (u, int(bool(archived)))).fetchall()
    return [dict(_unseal(r["meta"], "chat", u, r["id"]), count=r["message_count"]) for r in rows]
def chat_delete(cid):
    path = _chat_path(cid)
    with db() as c:
        with _tx(c):
            deleted = c.execute("DELETE FROM chats WHERE id=? AND user_id=?", (cid, current_user())).rowcount
        if deleted:
            for suffix in ("", "-wal", "-shm"):
                Path(str(path) + suffix).unlink(missing_ok=True)
def backup_now(label="auto", keep=7) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    target = BACKUP_DIR / f"{label}-{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 1000000}.zip"
    scratch = BACKUP_DIR / ".scratch.db"
    with _LOCK, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for source in [DB_PATH, *sorted(CHAT_DIR.glob("*.db"))]:
            _copy_db(source, scratch)
            z.write(scratch, source.relative_to(DATA_DIR).as_posix())
            scratch.unlink()
    _chmod(target, 0o600)
    for old in sorted(BACKUP_DIR.glob(f"{label}-*.zip"), key=lambda p: p.stat().st_mtime)[:-keep]:
        old.unlink()
    return target
def initialize():
    global _vault
    with _LOCK:
        for folder in (DATA_DIR, CHAT_DIR, BACKUP_DIR):
            folder.mkdir(parents=True, exist_ok=True)
            _chmod(folder, 0o700)
        ignore = DATA_DIR / ".gitignore"
        if not ignore.exists():
            ignore.write_text("*\n", encoding="utf-8")
        existed = DB_PATH.exists() and DB_PATH.stat().st_size > 0
        c = _open(DB_PATH)
        try:
            _migrate(c, MAIN_MIGRATIONS, DB_PATH)
            check = c.execute("SELECT value FROM app_state WHERE key='key_check'").fetchone()
            _vault = Vault(KEY_FILE, may_create=check is None)
            with _tx(c):
                if check is None:
                    c.execute("INSERT INTO app_state VALUES('key_check',?)", (_vault.seal(b"titan", "key_check").hex(),))
                else:
                    _vault.open(bytes.fromhex(check[0]), "key_check")
                c.execute("INSERT OR IGNORE INTO users(id,created) VALUES(?,?)", (OWNER, time.time()))
        finally:
            c.close()
        from . import legacy
        legacy.run()
        if existed:
            newest = max((p.stat().st_mtime for p in BACKUP_DIR.glob("auto-*.zip")), default=0)
            if time.time() - newest > 86400:
                backup_now()
initialize()

def share_create(kind, chat_id="", project="", path=""):
    import secrets
    u = current_user()
    with transaction() as c:
        r = c.execute("SELECT token FROM shares WHERE user_id=? AND kind=? AND COALESCE(chat_id,'')=? AND project=? AND path=?",
                      (u, kind, chat_id or "", project or "", path or "")).fetchone()
        if r:
            return r[0]
        token = secrets.token_urlsafe(18)
        c.execute("INSERT INTO shares VALUES(?,?,?,?,?,?,?)", (token, kind, u, chat_id or None, project or "", path or "", time.time()))
        return token
def share_get(token):
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,64}", str(token or "")):
        return None
    with db() as c:
        r = c.execute("SELECT * FROM shares WHERE token=?", (token,)).fetchone()
        return dict(r) if r else None
def share_find(kind, chat_id="", project="", path=""):
    with db() as c:
        r = c.execute("SELECT token FROM shares WHERE user_id=? AND kind=? AND COALESCE(chat_id,'')=? AND project=? AND path=?",
                      (current_user(), kind, chat_id or "", project or "", path or "")).fetchone()
        return r[0] if r else None
_DEAD = "CREATE TABLE IF NOT EXISTS shares_dead(token TEXT PRIMARY KEY, revoked REAL)"
def share_revoke(kind, chat_id="", project="", path=""):
    where = " FROM shares WHERE user_id=? AND kind=? AND COALESCE(chat_id,'')=? AND project=? AND path=?"
    args = (current_user(), kind, chat_id or "", project or "", path or "")
    with transaction() as c:
        c.execute(_DEAD)
        c.execute("INSERT OR IGNORE INTO shares_dead SELECT token, ?" + where, (time.time(),) + args)
        c.execute("DELETE" + where, args)
def share_dead(token):
    with transaction() as c:
        c.execute(_DEAD)
        return c.execute("SELECT 1 FROM shares_dead WHERE token=?", (str(token),)).fetchone() is not None
