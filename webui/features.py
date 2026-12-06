from __future__ import annotations;import base64;import hashlib;import hmac;import io;import json;import os;import random;import re;import threading;import time;import zipfile;from pathlib import Path;from.import chats,crypto,database,store,vault;from.redact import _RULES;from.store import ApiError;SNAPS=store.DATA/"snapshots";_lock=threading.RLock();SHOW_RATE=0.20;HOLD_SECONDS=6*3600;CATALOG=[{"id":"timemachine","name":"Time Machine","icon":"history","desc":"Snapshot the workspace and roll it back in one click"},{"id":"sweep","name":"Secret Sweep","icon":"shield-check","desc":"Scan the project for keys and tokens that leaked into files"},{"id":"xray","name":"Project X-ray","icon":"scan-search","desc":"Languages, biggest files and TODOs at a glance"},{"id":"vault","name":"Encrypted Backup","icon":"lock","desc":"Every chat and setting in one passphrase-locked file"},];_IDS={c["id"]for c in CATALOG}
def _salt()->bytes:
 value=database.settings_get("features_salt")
 if not value:
  value=os.urandom(32).hex();database.settings_set("features_salt",value)
 return bytes.fromhex(value)
def _ip_key(ip:str)->str:
 return hmac.new(_salt(),(ip or "?").encode(),hashlib.sha256).hexdigest()
def roll(ip:str)->dict:
 k,now=_ip_key(ip),time.time()
 with _lock:
  with database.transaction() as db:
   row=db.execute("SELECT at, show, picks, visits FROM rolls WHERE ip=?",(k,)).fetchone()
   if row and now-row[0]<HOLD_SECONDS:
    show,picks=bool(row[1]),json.loads(row[2]or "[]");db.execute("UPDATE rolls SET visits=visits+1 WHERE ip=?",(k,))
   else:
    show=random.random()<SHOW_RATE;n=random.choices([2,3,4],weights=[25,50,25])[0];picks=[c["id"]for c in random.sample(CATALOG,n)]if show else[];db.execute("INSERT OR REPLACE INTO rolls(ip, at, show, picks, visits) VALUES(?,?,?,?,?)",(k,now,int(show),json.dumps(picks),(row[3]+1)if row else 1))
 by={c["id"]:c for c in CATALOG};return{"show":show,"items":[by[i]for i in picks if i in by]}
_SKIP=chats._SKIP_DIRS|{".darkps"};_TEXT=chats.TEXT_EXT
def _files(project:str,limit=6000):
 base=chats.workspace_for(project);n=0
 for root,dirs,files in os.walk(base):
  dirs[:]=[d for d in dirs if d not in _SKIP and not d.startswith(".darkps")]
  if not project and Path(root)==base:
   names={p["name"]for p in chats.list_projects()};dirs[:]=[d for d in dirs if d not in names]
  for f in files:
   p=Path(root)/f
   if p.is_symlink():
    continue
   yield base,p;n+=1
   if n>=limit:
    return
def _snapdir(project:str)->Path:
 name=chats.clean_project(project,create=False)if project else "_shared";d=SNAPS/name;d.mkdir(parents=True,exist_ok=True);return d
def snap_list(project:str)->list:
 d=_snapdir(project);out=[]
 for z in sorted(d.glob("*.zip"),reverse=True):
  try:
   out.append({"id":z.stem,"size":z.stat().st_size,"at":z.stat().st_mtime,"files":len(zipfile.ZipFile(z).namelist())})
  except Exception:
   continue
 return out
def snap_create(project:str,note:str="")->dict:
 d=_snapdir(project);sid=time.strftime("%Y%m%d-%H%M%S");k=1
 while(d/f"{sid}.zip").exists():
  k+=1;sid=time.strftime("%Y%m%d-%H%M%S")+f"-{k}"
 total=0
 with zipfile.ZipFile(d/f"{sid}.zip","w",zipfile.ZIP_DEFLATED)as z:
  for base,p in _files(project):
   try:
    sz=p.stat().st_size
   except OSError:
    continue
   if sz>25_000_000:
    continue
   total+=sz
   if total>400_000_000:
    raise ApiError("Workspace is too large for a snapshot (400 MB limit)",413)
   z.write(p,p.relative_to(base).as_posix())
 for old in sorted(d.glob("*.zip"))[:-20]:
  old.unlink(missing_ok=True)
 return{"id":sid}
def snap_restore(project:str,sid:str)->dict:
 if not re.fullmatch(r"\d{8}-\d{6}(?:-\d{1,3})?",str(sid or "")):
  raise ApiError("Bad snapshot id",400)
 z=_snapdir(project)/f"{sid}.zip"
 if not z.exists():
  raise ApiError("Snapshot not found",404)
 data=z.read_bytes();snap_create(project,"before-restore");base=chats.workspace_for(project);n=0
 with zipfile.ZipFile(io.BytesIO(data))as zf:
  for info in zf.infolist():
   if info.is_dir():
    continue
   target=(base/info.filename).resolve()
   if not chats._inside(base,target):
    continue
   target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(zf.read(info));n+=1
 return{"ok":True,"restored":n}
_NAMES=re.compile(r"(?:^|/)(?:\.env(?:\..+)?|id_rsa|id_ed25519|.*\.pem|.*\.p12|credentials(?:\.json)?|.*\.key)$",re.I)
def sweep(project:str)->dict:
 found,scanned=[],0
 for base,p in _files(project):
  rel=p.relative_to(base).as_posix()
  if _NAMES.search(rel):
   found.append({"file":rel,"line":0,"kind":"sensitive file name","preview":""})
  if p.suffix.lower()not in _TEXT and p.suffix:
   continue
  try:
   if p.stat().st_size>1_500_000:
    continue
   text=p.read_text("utf-8",errors="ignore")
  except OSError:
   continue
  scanned+=1
  for i,line in enumerate(text.splitlines(),1):
   if len(line)>600:
    continue
   for rx,label in _RULES:
    m=rx.search(line)
    if m:
     s=m.group(0);mask=s[:4]+"…"+s[-2:]if len(s)>10 else "…";kind=label.strip("[]").replace("REDACTED","").strip().title()or "Key / token";found.append({"file":rel,"line":i,"kind":kind or "Key / token","preview":mask});break
   if len(found)>=300:
    return{"scanned":scanned,"findings":found,"truncated":True}
 return{"scanned":scanned,"findings":found,"truncated":False}
def xray(project:str)->dict:
 by_ext,big,todos,lines,nfiles,total={},[],0,0,0,0
 for base,p in _files(project):
  try:
   sz=p.stat().st_size
  except OSError:
   continue
  nfiles+=1;total+=sz;rel=p.relative_to(base).as_posix();big.append((sz,rel));ext=p.suffix.lower()or "(none)";e=by_ext.setdefault(ext,{"ext":ext,"files":0,"lines":0,"bytes":0});e["files"]+=1;e["bytes"]+=sz
  if p.suffix.lower()in _TEXT and sz<1_500_000:
   try:
    t=p.read_text("utf-8",errors="ignore")
   except OSError:
    continue
   n=t.count("\n")+1;e["lines"]+=n;lines+=n;todos+=len(re.findall(r"\b(?:TODO|FIXME|HACK|XXX)\b",t))
 big.sort(reverse=True);return{"files":nfiles,"bytes":total,"lines":lines,"todos":todos,"langs":sorted(by_ext.values(),key=lambda x:(-x["lines"],-x["bytes"]))[:8],"biggest":[{"path":r,"size":s}for s,r in big[:5]]}
def backup(passphrase:str)->dict:
 if not isinstance(passphrase,str)or len(passphrase)<8:
  raise ApiError("Use a passphrase of at least 8 characters",400)
 data={"v":1,"at":time.time(),"chats":[],"projects":[p["name"]for p in chats.list_projects()],"skills":[]}
 for c in chats.list_chats(archived=False)+chats.list_chats(archived=True):
  try:
   data["chats"].append(chats.get_chat(c["id"]))
  except Exception:
   continue
 try:
  for s in store.list_skills():
   data["skills"].append(store.get_skill(s["name"]if isinstance(s,dict)else s))
 except Exception:
  pass
 raw=json.dumps(data,ensure_ascii=False).encode("utf-8");salt=os.urandom(16);blob=b"PTB2"+salt+vault.gcm_seal(crypto.derive(passphrase,salt),zlib_compress(raw),b"PTB2"+salt);return{"name":time.strftime("titan-backup-%Y%m%d-%H%M%S.ptbk"),"data":base64 .b64encode(blob).decode(),"bytes":len(blob),"chats":len(data["chats"])}
def zlib_compress(b:bytes)->bytes:
 import zlib;return zlib.compress(b,6)
def backup_open(blob:bytes,passphrase:str)->dict:
 import zlib
 if blob[:4]not in(b"PTBK",b"PTB2"):
  raise ApiError("Not a Titan backup",400)
 try:
  key=crypto.derive(passphrase,blob[4:20]);raw=zlib.decompress(vault.gcm_open(key,blob[20:],blob[:20])if blob[:4]==b"PTB2" else crypto.blob_open(key,blob[20:],aad=b"PTBK"))
 except(ValueError,vault.VaultError):
  raise ApiError("Wrong passphrase or damaged file",400)
 return json.loads(raw.decode("utf-8"))
