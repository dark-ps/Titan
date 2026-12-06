from __future__ import annotations

import io
import json
import re
import sqlite3
import time
import zipfile
from pathlib import Path

from . import database as d


def _sources():
    old_data = d.APP_DIR / "data"
    older = d.ROOT / "webui_data"
    files = [old_data / n for n in ("app.sqlite3", "app.sqlite3-wal", "app.sqlite3-shm", "admin.json", "sessions.json",
                                    "features.db", "features.db-wal", "features.db-shm", ".features.salt",
                                    "token.txt", "URL.txt")]
    files += [older / n for n in ("config.json", "token.txt", "URL.txt")]
    files += sorted((older / "chats").glob("*.json"))
    files.append(d.ROOT / "MCP" / "mcp.json")
    return old_data, older, [f for f in files if f.is_file()]


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(path: Path, table: str):
    if not path.is_file():
        return []
    c = sqlite3.connect(path)
    c.row_factory = sqlite3.Row
    try:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone():
            return []
        return [dict(r) for r in c.execute(f"SELECT * FROM {table}")]
    finally:
        c.close()


def _backup(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.relative_to(d.ROOT).as_posix())
    target = d.BACKUP_DIR / f"before-migration-{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 1000000}.zip.enc"
    target.write_bytes(d.vault().seal(buffer.getvalue(), "legacy-backup"))
    d._chmod(target, 0o600)
    if d.vault().open(target.read_bytes(), "legacy-backup") != buffer.getvalue():
        raise RuntimeError("legacy backup verification failed")


def _snapshots(old_data: Path):
    old = old_data / "snapshots"
    if not old.is_dir():
        return
    for f in list(old.rglob("*.zip")):
        target = d.DATA_DIR / "snapshots" / f.relative_to(old)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            f.replace(target)
    for folder in sorted([p for p in old.rglob("*") if p.is_dir()], reverse=True) + [old]:
        if not any(folder.iterdir()):
            folder.rmdir()


def run():
    old_data, older, files = _sources()
    _snapshots(old_data)
    if not files:
        return
    _backup(files)
    app = old_data / "app.sqlite3"
    u = d.OWNER
    chats, skills, settings, config = {}, {}, {}, None
    for f in sorted((older / "chats").glob("*.json")):
        data = _read(f)
        if not (re.fullmatch(r"[a-f0-9]{12}", f.stem) and isinstance(data, dict) and data.get("id") == f.stem):
            raise RuntimeError(f"Unrecognised chat file, nothing was deleted: {f}")
        chats[f.stem] = data
    for r in _rows(app, "chats"):
        chats[r["id"]] = json.loads(r["payload"])
    if (older / "config.json").is_file():
        config = _read(older / "config.json")
    for r in _rows(app, "app_config"):
        config = json.loads(r["payload"])
    mcp_file = d.ROOT / "MCP" / "mcp.json"
    if mcp_file.is_file():
        settings["mcp"] = _read(mcp_file)
    for r in _rows(app, "app_settings"):
        settings[r["key"]] = json.loads(r["payload"])
    for name in (config or {}).get("custom_skills", []):
        f = d.ROOT / "ps" / "prompts" / "skills" / f"{name}.md"
        if re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,60}", str(name)) and f.is_file():
            text = f.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"(?m)^description:\s*(.+)$", text[:2000])
            skills[name] = (text, m.group(1).strip() if m else "", time.time(), time.time())
    for r in _rows(app, "user_skills"):
        skills[r["name"]] = (r["content"], r["description"], r["created"], r["updated"])

    admin = _read(old_data / "admin.json") if (old_data / "admin.json").is_file() else None
    sessions = _read(old_data / "sessions.json") if (old_data / "sessions.json").is_file() else {}

    with d.as_user(u), d.transaction() as c:
        if admin and not c.execute("SELECT pw_hash FROM users WHERE id=?", (u,)).fetchone()[0]:
            pw = f"pbkdf2${int(admin.get('iter', 240000))}${admin['salt']}${admin['hash']}"
            c.execute("UPDATE users SET email=?,name=?,avatar=?,pw_hash=?,created=? WHERE id=?",
                      (admin["email"], admin.get("name", ""), admin.get("avatar", ""), pw, admin.get("created", time.time()), u))
        for token_hash, expires in sessions.items():
            c.execute("INSERT OR IGNORE INTO sessions VALUES(?,?,?,?)", (token_hash, u, time.time(), expires))
        if config is not None and not c.execute("SELECT 1 FROM app_state WHERE key=?", (f"config:{u}",)).fetchone():
            d._config_write(c, u, config)
        for key, value in settings.items():
            if not c.execute("SELECT 1 FROM settings WHERE user_id=? AND key=?", (u, key)).fetchone():
                d._setting_write(c, u, key, value)
        for name, row in skills.items():
            if not c.execute("SELECT 1 FROM skills WHERE user_id=? AND name=?", (u, name)).fetchone():
                d._skill_write(c, u, name, *row)
        for cid, chat in chats.items():
            if d._owner_of(c, cid) is None:
                d._chat_write(c, u, chat)
                if d._messages(u, cid) != (chat.get("messages") or []):
                    raise RuntimeError(f"Verification failed for chat {cid}; nothing was deleted")
        for r in _rows(old_data / "features.db", "rolls"):
            c.execute("INSERT OR IGNORE INTO rolls VALUES(?,?,?,?,?)", (r["ip"], r["at"], r["show"], r["picks"], r["visits"]))

    for f in files:
        f.unlink()
    for folder in (older / "chats", older, old_data):
        try:
            folder.rmdir()
        except OSError:
            pass
