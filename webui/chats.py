from __future__ import annotations;import json;import re;import shutil;import threading;import time;import uuid;from pathlib import Path;from.import store;from.store import ApiError;PROJECTS=store.ROOT/"Projects";_lock=threading.RLock();_ID=re.compile(r"^[a-f0-9]{12}$");_PROJ=re.compile(r"^[^\x00-\x1f<>:\"/\\|?*]{1,60}$");_SKIP_DIRS={".git","node_modules","__pycache__",".venv","venv",".idea",".vscode",".darkps"}
def _path(cid:str)->None:
 if not _ID.match(str(cid or "")):
  raise ApiError("Bad chat id",400)
def _read(cid:str)->dict:
 _path(cid)
 try:
  chat=store.database.chat_get(cid)
  if chat is None:raise ApiError("Chat not found",404)
  return chat
 except ApiError:raise
 except Exception:raise ApiError("Couldn't read the chat from the database",500)
def _write(chat:dict)->None:
 store.database.chat_save(chat)
def _summary(c:dict)->dict:
 return{"id":c["id"],"title":c.get("title")or "","updated":c.get("updated",0),"created":c.get("created",0),"pinned":bool(c.get("pinned")),"archived":bool(c.get("archived")),"project":c.get("project")or "","model":c.get("model")or "","count":c["count"]if "count" in c else len(c.get("messages")or[])}
def list_chats(q:str="",archived:bool=False)->list:
 q=(q or "").strip().lower();rows=[]
 with _lock:
  for c in store.database.chat_index(archived):
   if q:
    hay=(c.get("title")or "").lower()
    if q not in hay:hay=" ".join(m.get("text","")for m in((store.database.chat_get(c["id"])or{}).get("messages")or[])).lower()
    if q not in hay:continue
   rows.append(_summary(c))
 rows.sort(key=lambda r:(not r["pinned"],-r["updated"]));return rows
def create_chat(project:str="",model:str="",mode:str="")->dict:
 now=time.time();c={"id":uuid.uuid4().hex[:12],"title":"","created":now,"updated":now,"pinned":False,"project":clean_project(project,create=False),"model":model or "","mode":mode or "","auto_approve":False,"skills":[],"thinking":False,"effort":"medium","messages":[]}
 with _lock:
  _write(c)
 return c
def get_chat(cid:str)->dict:
 with _lock:
  return _read(cid)
def update_chat(cid:str,d:dict)->dict:
 with _lock:
  c=_read(cid)
  if "title" in d:
   c["title"]=str(d["title"]or "").strip()[:120];c["title_user"]=bool(c["title"])
  if "pinned" in d:
   c["pinned"]=bool(d["pinned"])
  if "archived" in d:
   c["archived"]=bool(d["archived"])
   if c["archived"]:
    c["pinned"]=False
  if "model" in d:
   c["model"]=str(d["model"]or "");c["mode"]=str(d.get("mode")or "")
  if "project" in d:
   c["project"]=clean_project(d["project"],create=False)
  if "auto_approve" in d:
   c["auto_approve"]=bool(d["auto_approve"])
  if "skills" in d:
   c["skills"]=list(dict.fromkeys(str(x)for x in(d.get("skills")or[])if re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,60}",str(x))))[:40]
  if "thinking" in d:
   c["thinking"]=bool(d["thinking"])
  if "effort" in d:
   e=str(d["effort"]or "medium").lower();c["effort"]=e if e in("minimal","low","medium","high","xhigh","max")else "medium"
  _write(c);return c
def delete_chat(cid:str)->dict:
 _path(cid)
 with _lock:store.database.chat_delete(cid)
 return{"ok":True}
def add_message(cid:str,msg:dict)->dict:
 with _lock:
  c=_read(cid);msg.setdefault("id",uuid.uuid4().hex[:10]);msg.setdefault("ts",time.time());c["messages"].append(msg);c["updated"]=time.time()
  if not c.get("title")and msg.get("role")=="user":
   c["title"]=auto_title(msg.get("text","")or ", ".join(str(a.get("name")or a.get("path",""))for a in msg.get("attachments")or[]))
  _write(c);return msg
def ensure_title(cid:str,text:str="",atts=None)->None:
 with _lock:
  c=_read(cid)
  if c.get("title"):return
  c["title"]=auto_title(text or ", ".join(str(a.get("name")or a.get("path",""))for a in atts or[]));_write(c)
def set_ai_title(cid:str,title:str,turns:int)->bool:
 with _lock:
  c=_read(cid)
  if c.get("title_user"):return False
  c["title_ai_turn"]=turns
  if title and title!=c.get("title"):c["title"]=title[:120]
  _write(c);return True
def truncate_from(cid:str,index:int)->dict:
 with _lock:
  c=_read(cid)
  if 0<=index<len(c["messages"]):
   c["messages"]=c["messages"][:index];c["updated"]=time.time();_write(c)
  return c
def auto_title(text:str)->str:
 import re as _q;text=_q.sub(r"\[\[quote\]\][\s\S]*?\[\[/quote\]\]\n?","",text or "")
 t=re.sub(r"\s+"," ",re.sub(r"```.*?```"," ",text or "",flags=re.S)).strip();t=re.sub(r"^(please|pls|\u0644\u0648 \u0633\u0645\u062d\u062a|\u0645\u0646 \u0641\u0636\u0644\u0643|\u0645\u0645\u0643\u0646|\u0627\u0631\u064a\u062f|\u0623\u0631\u064a\u062f|\u0627\u0646\u064a \u0627\u0631\u064a\u062f|\u0627\u0628\u064a|\u0623\u0628\u064a)\s+","",t,flags=re.I)
 if len(t)>30:
  cut=t[:30].rsplit(" ",1)[0];t=(cut or t[:30]).rstrip(" ,.;:-")
 return t or "New chat"
def clean_project(name,create=True)->str:
 name=str(name or "").strip().strip(".")
 if not name:
  return ""
 if not _PROJ.match(name)or store._reserved(name):
  raise ApiError("Bad project name",400)
 if create:
  (PROJECTS/name).mkdir(parents=True,exist_ok=True)
  try:(PROJECTS/name/".titan-project").touch()
  except OSError:pass
 return name
def workspace_for(project:str="")->Path:
 PROJECTS.mkdir(parents=True,exist_ok=True);name=clean_project(project,create=True)if project else "";return(PROJECTS/name).resolve()if name else PROJECTS.resolve()
def list_projects()->list:
 PROJECTS.mkdir(parents=True,exist_ok=True);counts={}
 for c in list_chats():
  counts[c["project"]]=counts.get(c["project"],0)+1
 rows=[]
 for d in sorted(PROJECTS.iterdir(),key=lambda p:p.name.lower()):
  if d.is_dir()and not d.name.startswith(".")and(d.name in counts or(d/".titan-project").exists()or(d/".darkps").exists()):
   rows.append({"name":d.name,"chats":counts.get(d.name,0)})
 return rows
def create_project(name:str)->dict:
 return{"name":clean_project(name,create=True)}
def _all_chats()->list:
 return list_chats(archived=False)+list_chats(archived=True)
def rename_project(old:str,new:str)->dict:
 old=clean_project(old,create=False);new=clean_project(new,create=False)
 if not old or not new:
  raise ApiError("Project name required")
 if old==new:
  return{"name":new}
 src,dst=PROJECTS/old,PROJECTS/new
 if not src.is_dir():
  raise ApiError("Project not found",404)
 if dst.exists()and dst.resolve()!=src.resolve():
  raise ApiError("A project with this name already exists",409)
 try:
  src.rename(dst)
 except OSError as e:
  raise ApiError(f"Couldn't rename the folder: {e}",400)
 with _lock:
  for c in _all_chats():
   if c["project"]==old:
    update_chat(c["id"],{"project":new})
 return{"name":new}
def delete_project(name:str,remove_files:bool=False)->dict:
 name=clean_project(name,create=False)
 if not name:
  raise ApiError("Project name required")
 with _lock:
  for c in _all_chats():
   if c["project"]==name:
    update_chat(c["id"],{"project":""})
 if remove_files:
  shutil.rmtree(PROJECTS/name,ignore_errors=True)
 return{"ok":True}
def _inside(base:Path,target:Path)->bool:
 try:
  target.resolve().relative_to(base.resolve());return True
 except Exception:
  return False
def safe_path(project:str,rel:str)->Path:
 base=workspace_for(project);p=(base/(rel or "")).resolve()
 if not _inside(base,p):
  raise ApiError("Path is outside the workspace",403)
 return p
def tree(project:str,limit:int=1500)->list:
 base=workspace_for(project);out=[];real={x["name"]for x in list_projects()}if not project else set()
 for p in sorted(base.rglob("*"),key=lambda x:(str(x.parent).lower(),x.is_file(),x.name.lower())):
  rel=p.relative_to(base)
  if any(part in _SKIP_DIRS or part.startswith((".darkps",".titan"))for part in rel.parts):
   continue
  if not project and rel.parts and rel.parts[0]in real:
   continue
  try:
   st=p.stat()
  except OSError:
   continue
  out.append({"path":rel.as_posix(),"name":p.name,"dir":p.is_dir(),"size":0 if p.is_dir()else st.st_size,"mtime":st.st_mtime})
  if len(out)>=limit:
   break
 return out
TEXT_EXT={".py",".txt",".md",".json",".js",".ts",".jsx",".tsx",".html",".css",".yml",".yaml",".toml",".ini",".cfg",".sh",".bat",".ps1",".sql",".csv",".xml",".c",".h",".cpp",".java",".go",".rs",".php",".rb",".kt",".swift",".env",".log",".svg",".lua",".dart",".mk",".gradle"};IMG_EXT={".png",".jpg",".jpeg",".gif",".webp",".bmp",".svg",".ico"};VIDEO_EXT={".mp4",".m4v",".webm",".mov",".mkv",".ogv"};AUDIO_EXT={".mp3",".m4a",".aac",".wav",".ogg",".oga",".opus",".flac"};ARCH_EXT={".zip",".jar",".apk",".docx",".xlsx",".pptx"};
def kind_of(name:str)->str:
 e=Path(name).suffix.lower()
 return "image" if e in IMG_EXT else "video" if e in VIDEO_EXT else "audio" if e in AUDIO_EXT else "pdf" if e==".pdf" else "docx" if e==".docx" else "archive" if e in ARCH_EXT or e in{".tar",".gz",".tgz",".7z",".rar",".bz2",".xz"} else ""
def read_file(project:str,rel:str,limit:int=400_000)->dict:
 p=safe_path(project,rel)
 if not p.is_file():
  raise ApiError("File not found",404)
 ext=p.suffix.lower();size=p.stat().st_size
 if ext in IMG_EXT and ext!=".svg":
  return{"kind":"image","name":p.name,"size":size}
 k=None if ext==".svg" else kind_of(p.name)
 if k:
  return{"kind":k,"name":p.name,"size":size}
 if ext not in TEXT_EXT and size>0:
  head=p.read_bytes()[:2048]
  if b"\x00" in head:
   return{"kind":"binary","name":p.name,"size":size}
 data=p.read_bytes()[:limit];return{"kind":"text","name":p.name,"size":size,"truncated":size>limit,"text":data.decode("utf-8",errors="replace")}
def save_upload(project:str,name:str,raw:bytes)->dict:
 base=workspace_for(project);up=base/"uploads";up.mkdir(parents=True,exist_ok=True);stem=re.sub(r"[^\w.\- \u0600-\u06FF]","_",Path(name or "file").name).strip(" .")or "file";target=up/stem;i=1
 while target.exists():
  target=up/f"{Path(stem).stem}-{i}{Path(stem).suffix}";i+=1
 target.write_bytes(raw);return{"path":target.relative_to(base).as_posix(),"name":target.name,"size":len(raw)}
def delete_file(project:str,rel:str)->dict:
 p=safe_path(project,rel)
 if p==workspace_for(project):
  raise ApiError("Can't delete the workspace")
 if p.is_dir():
  shutil.rmtree(p,ignore_errors=True)
 elif p.exists():
  p.unlink()
 return{"ok":True}

def zip_entries(project:str,rel:str,limit:int=500)->dict:
 import zipfile
 p=safe_path(project,rel)
 if not p.is_file():
  raise ApiError("File not found",404)
 try:
  with zipfile.ZipFile(p)as z:
   infos=z.infolist();items=[{"name":i.filename,"size":i.file_size,"dir":i.is_dir()}for i in infos[:limit]]
   return{"items":items,"count":len(infos),"truncated":len(infos)>limit,"packed":sum(i.compress_size for i in infos),"size":sum(i.file_size for i in infos)}
 except zipfile.BadZipFile:
  raise ApiError("Not a readable zip archive",400)

# ---- sharing -------------------------------------------------------------------------------
def _share(token:str,kind:str)->dict:
 sh=store.database.share_get(token)
 if not sh or sh["kind"]!=kind:
  raise _gone(token)
 return sh
def _gone(token:str)->ApiError:
 if store.database.share_dead(token):
  return ApiError("Access denied: this link was revoked",403)
 return ApiError("This link doesn't exist or was removed",404)
def share_chat_state(cid:str)->dict:
 _read(cid);return{"token":store.database.share_find("chat",cid)}
def _file_key(project:str,rel:str):
 project=clean_project(project,create=False);p=safe_path(project,rel)
 return project,p.relative_to(workspace_for(project)).as_posix()
def share_file_state(project:str,rel:str)->dict:
 project,rel=_file_key(project,rel);return{"token":store.database.share_find("file","",project,rel)}
def share_file_off(project:str,rel:str)->dict:
 project,rel=_file_key(project,rel);store.database.share_revoke("file","",project,rel);return{"ok":True}
def share_chat(cid:str)->dict:
 _read(cid);return{"token":store.database.share_create("chat",cid)}
def unshare_chat(cid:str)->dict:
 _read(cid);store.database.share_revoke("chat",cid);return{"ok":True}
def share_file_make(project:str,rel:str)->dict:
 project=clean_project(project,create=False);p=safe_path(project,rel)
 if not p.is_file():
  raise ApiError("File not found",404)
 return{"token":store.database.share_create("file","",project,p.relative_to(workspace_for(project)).as_posix())}
def _owner_chat(sh:dict)->dict:
 with store.database.as_user(sh["user_id"]):
  c=store.database.chat_get(sh["chat_id"])
 if not c:
  raise ApiError("This chat was deleted by its owner",404)
 return c
def shared_view(token:str)->dict:
 sh=store.database.share_get(token)
 if not sh:
  raise _gone(token)
 if sh["kind"]=="chat":
  c=_owner_chat(sh);msgs=[]
  for m in c.get("messages")or[]:
   m=dict(m);m.pop("trace",None);msgs.append(m)
  return{"kind":"chat","chat":{"id":"","title":c.get("title")or "","model":c.get("model")or "","messages":msgs,"created":c.get("created",0),"updated":c.get("updated",0),"shared":True}}
 p=safe_path(sh["project"],sh["path"])
 if not p.is_file():
  raise ApiError("This file was removed by its owner",404)
 d=read_file(sh["project"],sh["path"]);d.update(name=p.name,path=sh["path"],size=p.stat().st_size,kind2=kind_of(p.name));d["kind_of"]=d.get("kind");return{"kind":"file","file":d}
def shared_path(token:str)->Path:
 sh=_share(token,"file");p=safe_path(sh["project"],sh["path"])
 if not p.is_file():
  raise ApiError("This file was removed by its owner",404)
 return p
def shared_zip(token:str)->dict:
 sh=_share(token,"file");return zip_entries(sh["project"],sh["path"])
def shared_add(token:str)->dict:
 sh=store.database.share_get(token)
 if not sh:
  raise _gone(token)
 if sh["kind"]=="chat":
  src=_owner_chat(sh);now=time.time();c=create_chat("",src.get("model")or "",src.get("mode")or "")
  c.update(title=src.get("title")or "",messages=[dict(m)for m in src.get("messages")or[]],created=now,updated=now,from_share=True)
  with _lock:
   _write(c)
  return{"kind":"chat","id":c["id"]}
 p=safe_path(sh["project"],sh["path"]);r=save_upload("",p.name,p.read_bytes());return{"kind":"file","path":r["path"]}
