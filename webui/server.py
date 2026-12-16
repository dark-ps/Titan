from __future__ import annotations;import hmac;from.import auth,builder,features,memory;import json;import os;import re;import secrets;import shutil;import subprocess;import sys;import threading;import webbrowser;from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer;from pathlib import Path;from urllib.parse import parse_qs,unquote,urlparse;import base64;from.import chats,database,engine,store;from.store import ApiError;STATIC=Path(__file__).resolve().parent/"static";MAX_BODY=12*1024*1024;MAX_MESSAGE=40_000;ASSETS={"app.js":"application/javascript","extras.js":"application/javascript","feedback.js":"application/javascript","denied.js":"application/javascript","feedback.css":"text/css","app.css":"text/css","app-glass.css":"text/css","titan-logo.svg":"image/svg+xml"};ASSET_DIRS={"vendor":{".mjs":"application/javascript",".js":"application/javascript"},"fonts":{".woff":"font/woff",".woff2":"font/woff2",".ttf":"font/ttf",".otf":"font/otf"},"animations/loading":{".tgs":"application/gzip"},"animations/step":{".tgs":"application/gzip"},"animations/flow":{".tgs":"application/gzip"},"animations/welcome":{".tgs":"application/gzip"},"animations/think":{".tgs":"application/gzip"}}
DENIED="""<!doctype html><html dir="ltr" lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>403 · Titan</title><style>
:root{--bg:#faf9f5;--card:#fff;--tx:#1f1e1d;--mu:#73726c;--ln:#0000001a;color-scheme:light dark}
@media(prefers-color-scheme:dark){:root{--bg:#1f1e1d;--card:#2b2a28;--tx:#f4f3ee;--mu:#a5a29a;--ln:#ffffff1a}}
body{margin:0;min-height:100vh;min-height:100dvh;display:grid;place-items:center;padding:20px;box-sizing:border-box;background:var(--bg);color:var(--tx);font-family:Inter,system-ui,sans-serif;text-align:center}
main{width:100%;max-width:340px;box-sizing:border-box;padding:28px 22px;border-radius:26px;background:var(--card);border:1px solid var(--ln)}
b{display:block;font:600 46px/1.1 "Source Serif 4",Georgia,serif}h1{font-size:19px;margin:10px 0 6px}p{margin:0 0 18px;color:var(--mu);font-size:14px;line-height:1.7}
a{display:inline-block;padding:10px 20px;border-radius:14px;background:var(--tx);color:var(--bg);text-decoration:none;font-size:14px}</style></head>
<body><main><b>403</b><h1>Access denied</h1><p>The owner revoked this link, so it no longer opens.</p><a href="/">Back to Titan</a></main><script src="/denied.js"></script></body></html>"""
def _asset_dir_file(rel):
 if re.fullmatch(r"providers/[a-z0-9_-]{1,40}/(dark|light)\.svg",rel):
  f=STATIC/rel;return(f,"image/svg+xml")if f.is_file()else None
 parts=rel.rsplit("/",1)
 if len(parts)!=2 or parts[0]not in ASSET_DIRS or parts[1]in("",".","..")or "\\" in parts[1]:
  return None
 ext=Path(parts[1]).suffix.lower();ctype=ASSET_DIRS[parts[0]].get(ext);f=STATIC/parts[0]/parts[1];return(f,ctype)if ctype and f.is_file()else None
_state={"server":None,"url":None}
def _cookie_token(headers):
 for part in(headers.get("Cookie")or "").split(";"):
  k,_,v=part.strip().partition("=")
  if k==auth.COOKIE:return v
 return ""
I18N=Path(__file__).resolve().parent/"i18";LANG_RX=re.compile(r"^[a-z]{2,3}(?:-[A-Za-z0-9]{2,4})?$");RTL={"ar","he","fa","ur","ps","sd","ug","yi","dv","ckb"}
def _lang_file(path):
 f=I18N/path
 if f.suffix!=".json" or not LANG_RX.match(f.stem)or not f.is_file()or f.stat().st_size>1_000_000:return None
 try:
  data=json.loads(f.read_text(encoding="utf-8-sig"));strings=data.get("strings",data);meta=data.get("_meta")or{}
  strings={k:v for k,v in strings.items()if k!="_meta" and isinstance(v,str)and v}
  d=meta.get("dir")if meta.get("dir")in("ltr","rtl")else("rtl" if f.stem.split("-")[0]in RTL else "ltr")
  return{"_meta":{"code":f.stem,"name":str(meta.get("name")or f.stem),"english":str(meta.get("english")or f.stem),"dir":d},"strings":strings}
 except Exception:return None
def _languages():
 return[x["_meta"]for x in(_lang_file(f.name)for f in sorted(I18N.glob("*.json")))if x]
def _token():
 return secrets.token_urlsafe(24)
def _generate(d):
 kind=d.get("kind");desc=str(d.get("description","")).strip();model=d.get("model")
 if not desc or not model:
  raise ApiError("Add a description and pick a model")
 if kind=="skill":
  sys_p=("You write SKILL.md files for an autonomous CLI coding agent. Output ONLY the file content, " "no code fences, no commentary. It must start with this front-matter:\n---\nname: <kebab-case-name>\n" "description: <one precise sentence saying WHEN the agent should use this skill>\nversion: 1.0\n---\n" "Then clear, actionable Markdown instructions: purpose, step-by-step workflow, rules, and checks.")
 elif kind=="tool":
  sys_p=("You write single-file Python tools for an autonomous CLI agent. Output ONLY Python code, no code fences. " "Rules: the file starts with '#' comment lines documenting what the tool does and exactly how to use it " "(the agent reads these comments as the documentation); then imports (standard library or requests only); " "then public functions (no leading underscore) with clear arguments that RETURN a string result; finish with " "an `if __name__ == '__main__':` CLI using sys.argv. Handle errors and return readable messages.")
 else:
  raise ApiError("Unsupported type")
 text,_,_=store.run_service(model,[{"role":"system","content":sys_p},{"role":"user","content":desc}],limit_s=120);text=text.strip();m=re.match(r"^```[a-zA-Z]*\n(.*?)\n```\s*$",text,re.S)
 if m:
  text=m.group(1)
 return{"content":text}
def _describe_skill(d):
 model=str(d.get("model")or "").strip();content=str(d.get("content")or "").strip()
 if not model or not content:raise ApiError("Pick a model and add the skill content")
 if len(content)>180_000:raise ApiError("Skill file is too big")
 prompt="You edit a skills catalog. Read the skill below and return ONLY a JSON object with keys name and description. name: English lowercase kebab-case, short and clear, 2-6 words. description: one short sentence in the content's language saying when to use the skill. No text outside the JSON.\n\nSkill:\n"+content[:160_000];text,_,_=store.run_service(model,[{"role":"user","content":prompt}],limit_s=90)
 match=re.search(r"\{.*?\}",text,re.S)
 try:obj=json.loads(match.group(0))if match else{}
 except Exception:obj={}
 name=re.sub(r"[^a-z0-9_-]+","-",str(obj.get("name")or "").lower()).strip("-_")[:61];desc=re.sub(r"\s+"," ",str(obj.get("description")or "")).strip()[:220]
 if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,60}",name):
  base=re.search(r"(?m)^name:\s*([a-z0-9][a-z0-9_-]{0,60})\s*$",content[:3000]);name=base.group(1)if base else "user-skill"
 if not desc:
  desc=re.sub(r"\s+"," ",content.split("---",2)[-1]).strip()[:220]
 body=content
 if body.startswith("---"):
  end=body.find("\n---",3)
  if end>=0:body=body[end+4:].lstrip("\r\n")
 result=f"---\nname: {name}\ndescription: {desc}\nversion: 1.0\n---\n\n{body}".strip()+"\n";return{"name":name,"description":desc,"content":result}
def _test(d):
 model=d.get("model");prompt=str(d.get("prompt")or "Say hi in one sentence.");text,think,secs=store.run_service(model,[{"role":"user","content":prompt}],limit_s=60);return{"text":text,"thinking":think,"seconds":secs}
def _пм(f,*a):
 try:return f(*a)
 except ValueError as e:raise ApiError(str(e),400)
def _build_routes():
 R=[]
 def route(method,pattern):
  rx=re.compile("^"+pattern+"$")
  def deco(fn):
   R.append((method,rx,fn));return fn
  return deco
 @route("GET","/api/overview")
 def _(m,q,b):return store.overview()
 @route("GET","/api/presets")
 def _(m,q,b):return store.PRESETS
 @route("GET","/api/providers")
 def _(m,q,b):return store.list_providers()
 @route("POST","/api/providers")
 def _(m,q,b):return store.save_provider(b)
 @route("DELETE",r"/api/providers/([^/]+)")
 def _(m,q,b):return store.delete_provider(m.group(1))
 @route("POST",r"/api/providers/([^/]+)/fetch-models")
 def _(m,q,b):
  from.import backends;cfg=dict(store.provider_cfg(m.group(1))or{})
  if not cfg:
   raise ApiError("Provider not found",404)
  try:
   return{"models":backends.list_models(cfg)}
  except Exception as e:
   raise ApiError(f"Couldn't fetch the list: {e}",502)
 @route("POST","/api/providers/connect")
 def _(m,q,b):
  from.import backends;name=str(b.get("name","")).strip();prev=store.provider_cfg(name)or{};key=b.get("api_key","")
  if not key or str(key).startswith("••••"):
   key=prev.get("api_key","")
  cfg={"kind":b.get("kind","openai"),"base_url":b.get("base_url",""),"api_key":key,"headers":b.get("headers")or prev.get("headers")or{}}
  try:
   ids=backends.list_models(cfg)
  except Exception as e:
   raise ApiError(f"Couldn't connect: {e}",502)
  if not ids:
   raise ApiError("Connected, but this key can't see any models",502)
  store.save_provider(b);return{"ok":True,**store.sync_models(name,ids)}
 @route("POST",r"/api/providers/([^/]+)/sync")
 def _(m,q,b):
  from.import backends;cfg=dict(store.provider_cfg(m.group(1))or{})
  if not cfg:
   raise ApiError("Provider not found",404)
  try:
   ids=backends.list_models(cfg)
  except Exception as e:
   raise ApiError(f"Couldn't refresh: {e}",502)
  return{"ok":True,**store.sync_models(m.group(1),ids)}
 @route("POST","/api/provider-probe")
 def _(m,q,b):
  from.import backends;cfg={"kind":b.get("kind","openai"),"base_url":b.get("base_url",""),"api_key":b.get("api_key",""),"headers":b.get("headers")or{}}
  if str(cfg["api_key"]).startswith("••••")and b.get("name"):
   cfg["api_key"]=(store.provider_cfg(b["name"])or{}).get("api_key","")
  try:
   return{"models":backends.list_models(cfg)}
  except Exception as e:
   raise ApiError(f"Connection failed: {e}",502)
 @route("GET","/api/models")
 def _(m,q,b):return store.list_models()
 @route("POST","/api/models")
 def _(m,q,b):return store.add_model(b.get("name"),b.get("provider"))
 @route("DELETE","/api/models")
 def _(m,q,b):return store.delete_model(q.get("name",[""])[0],q.get("provider",[""])[0])
 @route("POST","/api/models/default")
 def _(m,q,b):return store.set_default_model(b.get("name"))
 @route("POST","/api/test")
 def _(m,q,b):return _test(b)
 @route("POST","/api/generate")
 def _(m,q,b):return _generate(b)
 @route("POST","/api/skills/describe")
 def _(m,q,b):return _describe_skill(b)
 @route("GET","/api/service-files")
 def _(m,q,b):return store.list_service_files()
 @route("GET",r"/api/service-files/([^/]+)")
 def _(m,q,b):return store.get_service_file(m.group(1))
 @route("POST","/api/service-files")
 def _(m,q,b):
  r=store.save_service_file(b.get("filename"),b.get("code"),bool(b.get("overwrite")));mn=str(b.get("model_name")or "").strip()
  if mn:
   stem=str(b.get("filename")).strip();stem=stem[:-3]if stem.endswith(".py")else stem;store.add_model(mn,stem)
  return r
 @route("DELETE",r"/api/service-files/([^/]+)")
 def _(m,q,b):return store.delete_service_file(m.group(1))
 @route("GET","/api/local")
 def _(m,q,b):return store.list_local()
 @route("POST","/api/local")
 def _(m,q,b):return store.add_local(b.get("name"),b.get("repo"))
 @route("DELETE",r"/api/local/([^/]+)")
 def _(m,q,b):return store.delete_local(m.group(1),q.get("files",["0"])[0]=="1")
 @route("POST","/api/local/files")
 def _(m,q,b):
  try:
   return{"files":store.list_gguf(b.get("repo"))}
  except ApiError:
   raise
  except Exception as e:
   raise ApiError(f"Can't reach HuggingFace: {e}",502)
 @route("POST","/api/local/download")
 def _(m,q,b):return store.start_download(b.get("name"),b.get("file"))
 @route("POST","/api/local/control")
 def _(m,q,b):return store.control_download(b.get("name"),b.get("action"))
 @route("GET","/api/local/jobs")
 def _(m,q,b):return list(store.JOBS.values())[-10:]
 @route("GET","/api/features/roll")
 def _(m,q,b):return features.roll(q["_ip"][0])
 @route("POST","/api/features/snapshots")
 def _(m,q,b):return{"items":features.snap_list(b.get("project",""))}
 @route("POST","/api/features/snapshot")
 def _(m,q,b):return features.snap_create(b.get("project",""))
 @route("POST","/api/features/restore")
 def _(m,q,b):return features.snap_restore(b.get("project",""),b.get("id"))
 @route("POST","/api/features/sweep")
 def _(m,q,b):return features.sweep(b.get("project",""))
 @route("POST","/api/features/xray")
 def _(m,q,b):return features.xray(b.get("project",""))
 @route("POST","/api/features/backup")
 def _(m,q,b):return features.backup(b.get("passphrase"))
 @route("GET","/api/skills")
 def _(m,q,b):return store.list_skills()
 @route("GET",r"/api/skills/([^/]+)")
 def _(m,q,b):return store.get_skill(m.group(1))
 @route("PUT",r"/api/skills/([^/]+)")
 def _(m,q,b):return store.save_skill(m.group(1),b.get("content"))
 @route("DELETE",r"/api/skills/([^/]+)")
 def _(m,q,b):return store.delete_skill(m.group(1))
 @route("POST","/api/skills-import")
 def _(m,q,b):return store.import_skills(b.get("filename"),b.get("data"),b.get("files"))
 @route("GET","/api/tools")
 def _(m,q,b):return store.list_tools()
 @route("GET",r"/api/tools/([^/]+)")
 def _(m,q,b):return store.get_tool(m.group(1))
 @route("PUT",r"/api/tools/([^/]+)")
 def _(m,q,b):return store.save_tool(m.group(1),b.get("content"))
 @route("DELETE",r"/api/tools/([^/]+)")
 def _(m,q,b):return store.delete_tool(m.group(1))
 @route("GET","/api/mcp")
 def _(m,q,b):return store.list_mcp()
 @route("GET","/api/mcp-live")
 def _(m,q,b):return engine.mcp_live()
 @route("PUT",r"/api/mcp/([^/]+)")
 def _(m,q,b):
  r=store.save_mcp(m.group(1),b);engine.mcp_reload();return r
 @route("DELETE",r"/api/mcp/([^/]+)")
 def _(m,q,b):
  r=store.delete_mcp(m.group(1));engine.mcp_reload();return r
 @route("GET","/api/memory")
 def _(m,q,b):return memory.все()
 @route("PUT","/api/memory")
 def _(m,q,b):return memory.задать((b or{}).get("enabled"))
 @route("POST","/api/memory")
 def _(m,q,b):return _пм(memory.добавить,b.get("text"),b.get("topic"))
 @route("PUT",r"/api/memory/([a-f0-9]{8})")
 def _(m,q,b):return _пм(memory.изменить,m.group(1),b.get("text"),b.get("topic"))
 @route("DELETE",r"/api/memory/([a-f0-9]{8})")
 def _(m,q,b):return _пм(memory.удалить,m.group(1))
 @route("GET","/api/app/boot")
 def _(m,q,b):
  eng=engine.engine_status();return{"engine":eng,"models":store.list_models(),"local":store.list_local(),"projects":chats.list_projects(),"running":engine.running_ids(),"default_model":engine._default_model(),"link":store.link_status(),"ui_glass":database.settings_get("ui_glass",False)is True}
 @route("POST","/api/app/presence")
 def _(m,q,b):
  from . import engine as _e;import time as _t
  _e.PRESENCE["in_app"]=not(isinstance(b,dict)and b.get("in_app")is False);_e.PRESENCE["ts"]=_t.time();return{"ok":True}
 @route("GET","/api/prefs")
 def _(m,q,b):return{"ui_glass":database.settings_get("ui_glass",False)is True}
 @route("PUT","/api/prefs")
 def _(m,q,b):
  if isinstance(b,dict)and"ui_glass"in b:database.settings_set("ui_glass",b["ui_glass"]is True)
  return{"ui_glass":database.settings_get("ui_glass",False)is True}
 @route("POST","/api/app/warm")
 def _(m,q,b):
  engine.warm_up();return{"ok":True}
 @route("GET","/api/chats")
 def _(m,q,b):return chats.list_chats((q.get("q")or[""])[0],(q.get("archived")or[""])[0]=="1")
 @route("POST","/api/chats")
 def _(m,q,b):return chats.create_chat(b.get("project",""),b.get("model",""),b.get("mode",""))
 @route("GET",r"/api/chats/([a-f0-9]{12})")
 def _(m,q,b):
  c=chats.get_chat(m.group(1));r=engine.get_run(m.group(1));c["run"]={"active":bool(r and not r.done),"status":r.status if r else ""};return c
 @route("PUT",r"/api/chats/([a-f0-9]{12})")
 def _(m,q,b):return chats.update_chat(m.group(1),b)
 @route("DELETE",r"/api/chats/([a-f0-9]{12})")
 def _(m,q,b):
  r=engine.get_run(m.group(1))
  if r and not r.done:
   r.stop()
  return chats.delete_chat(m.group(1))
 @route("POST","/api/builder/start")
 def _(m,q,b):return builder.начать(b.get("curl"),b.get("notes",""),b.get("model",""))
 @route("POST","/api/builder/register")
 def _(m,q,b):
  if b.get("chat")and not b.get("provider"):
   c=chats.get_chat(str(b["chat"]));last=next((x for x in reversed(c["messages"])if x["role"]=="assistant"),{});text=last.get("text","")+"\n"+"\n".join(bl.get("text","")for bl in last.get("blocks",[])if isinstance(bl,dict));reg=builder.разобрать(text)
   if not reg:
    raise ApiError("The agent didn't finish with a REGISTER line",409)
   b={**b,**reg}
  return builder.записать(b.get("provider"),b.get("models")or[])
 @route("POST",r"/api/chats/([a-f0-9]{12})/steer")
 def _(m,q,b):
  text=str(b.get("text")or "").strip()[:40000];run=engine.get_run(m.group(1))
  if not text:
   raise ApiError("Empty message",400)
  if not run or run.done:
   raise ApiError("Not running",409)
  run.inbox.append(text);return{"ok":True}
 @route("POST",r"/api/chats/([a-f0-9]{12})/unsteer")
 def _(m,q,b):
  text=str(b.get("text")or "").strip()[:40000];run=engine.get_run(m.group(1))
  if run and not run.done and text in run.inbox:
   run.inbox.remove(text);return{"ok":True,"removed":True}
  return{"ok":True,"removed":False}
 @route("POST",r"/api/chats/([a-f0-9]{12})/send")
 def _(m,q,b):
  cid=m.group(1);text=str(b.get("text")or "").strip();atts=[{"path":str(a["path"])[:300],"name":str(a.get("name")or "")[:200],"pasted":bool(a.get("pasted")),**({"preview":str(a.get("preview")or "")[:400],"lines":int(a.get("lines")or 0),"size":int(a.get("size")or 0)}if a.get("pasted")else{})}for a in(b.get("attachments")or[])if isinstance(a,dict)and a.get("path")][:12];old=engine.get_run(cid)
  if old and not old.done:
   raise ApiError("A run is already going in this chat. Wait or stop it.",409)
  if b.get("regen"):
   c=chats.get_chat(cid);idx=max((i for i,x in enumerate(c["messages"])if x["role"]=="user"),default=-1)
   if idx<0:
    raise ApiError("Nothing to regenerate")
   last=c["messages"][idx];chats.truncate_from(cid,idx+1);run=engine.start_run(cid,last.get("text",""),last.get("attachments"),regen=True)
  else:
   if not text and not atts:
    raise ApiError("Empty message")
   if len(text)>MAX_MESSAGE:
    raise ApiError(f"Message too long (max {MAX_MESSAGE} chars)",413)
   if b.get("edit_index")is not None:
    chats.truncate_from(cid,int(b["edit_index"]))
   chats.ensure_title(cid,text,atts);run=engine.start_run(cid,text,atts)
  return{"ok":True,"events":len(run.events)}
 @route("POST",r"/api/chats/([a-f0-9]{12})/stop")
 def _(m,q,b):
  r=engine.get_run(m.group(1))
  if r and not r.done:
   r.stop()
  return{"ok":True}
 @route("POST",r"/api/chats/([a-f0-9]{12})/answer")
 def _(m,q,b):
  r=engine.get_run(m.group(1))
  if not r or r.done:
   raise ApiError("Nothing is running",404)
  ok=r.answer(str(b.get("id")or ""),bool(b.get("ok",True)),str(b.get("text")or ""),bool(b.get("always")));return{"ok":ok}
 @route("GET","/api/projects")
 def _(m,q,b):return chats.list_projects()
 @route("POST","/api/projects")
 def _(m,q,b):return chats.create_project(b.get("name"))
 @route("PUT",r"/api/projects/([^/]+)")
 def _(m,q,b):return chats.rename_project(m.group(1),b.get("name"))
 @route("DELETE",r"/api/projects/([^/]+)")
 def _(m,q,b):return chats.delete_project(m.group(1),bool(b.get("remove_files")))
 @route("GET","/api/public-base")
 def _(m,q,b):return{"base":_state.get("base")}
 @route("GET","/api/files")
 def _(m,q,b):return chats.tree((q.get("project")or[""])[0])
 @route("GET","/api/file")
 def _(m,q,b):return chats.read_file((q.get("project")or[""])[0],(q.get("path")or[""])[0])
 @route("GET",r"/api/chats/([a-f0-9]{12})/share")
 def _(m,q,b):return chats.share_chat_state(m.group(1))
 @route("GET","/api/files/share")
 def _(m,q,b):return chats.share_file_state((q.get("project")or[""])[0],(q.get("path")or[""])[0])
 @route("DELETE","/api/files/share")
 def _(m,q,b):return chats.share_file_off((q.get("project")or[""])[0],(q.get("path")or[""])[0])
 @route("POST",r"/api/chats/([a-f0-9]{12})/share")
 def _(m,q,b):return chats.share_chat(m.group(1))
 @route("DELETE",r"/api/chats/([a-f0-9]{12})/share")
 def _(m,q,b):return chats.unshare_chat(m.group(1))
 @route("POST","/api/files/share")
 def _(m,q,b):return chats.share_file_make(b.get("project",""),str(b.get("path")or ""))
 @route("GET",r"/api/shared/([A-Za-z0-9_-]{16,64})")
 def _(m,q,b):return chats.shared_view(m.group(1))
 @route("GET",r"/api/shared/([A-Za-z0-9_-]{16,64})/zip")
 def _(m,q,b):return chats.shared_zip(m.group(1))
 @route("POST",r"/api/shared/([A-Za-z0-9_-]{16,64})/add")
 def _(m,q,b):return chats.shared_add(m.group(1))
 @route("GET","/api/file/zip")
 def _(m,q,b):return chats.zip_entries((q.get("project")or[""])[0],(q.get("path")or[""])[0])
 @route("DELETE","/api/file")
 def _(m,q,b):return chats.delete_file((q.get("project")or[""])[0],(q.get("path")or[""])[0])
 @route("POST","/api/upload")
 def _(m,q,b):
  try:
   raw=base64 .b64decode(str(b.get("data")or ""),validate=False)
  except Exception:
   raise ApiError("Bad file")
  if not raw:
   raise ApiError("Empty file")
  if len(raw)>4_500_000:
   raise ApiError("File is over 4.5 MB",413)
  return chats.save_upload(b.get("project",""),str(b.get("name")or "file"),raw)
 return R
ROUTES=_build_routes()
_MIME={".mp4":"video/mp4",".m4v":"video/mp4",".webm":"video/webm",".mov":"video/quicktime",".mkv":"video/x-matroska",".ogv":"video/ogg",".mp3":"audio/mpeg",".m4a":"audio/mp4",".aac":"audio/aac",".wav":"audio/wav",".ogg":"audio/ogg",".oga":"audio/ogg",".opus":"audio/ogg",".flac":"audio/flac",".pdf":"application/pdf",".zip":"application/zip",".docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document",".xlsx":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",".pptx":"application/vnd.openxmlformats-officedocument.presentationml.presentation",".json":"application/json; charset=utf-8",".md":"text/plain; charset=utf-8",".csv":"text/plain; charset=utf-8"}
class Handler(BaseHTTPRequestHandler):
 server_version="PsDashboard/1.0"
 def log_message(self,*a):
  pass
 def _session(self):
  for t in(_cookie_token(self.headers),self.headers.get("X-Session","")):
   if auth.проверить(t):return t
  return ""
 def _set_cookie(self,token,age):
  self._cookie=f"{auth.COOKIE}={token}; Path=/; Max-Age={age}; HttpOnly; SameSite=Strict"
 def _send(self,code,body,ctype="application/json; charset=utf-8"):
  data=body if isinstance(body,bytes)else json.dumps(body,ensure_ascii=False).encode("utf-8");self.send_response(code);self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("Referrer-Policy","no-referrer")
  if getattr(self,"_cookie",None):self.send_header("Set-Cookie",self._cookie);self._cookie=None
  if ctype.startswith("text/html"):
   self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; " "img-src 'self' data: blob:; media-src 'self' blob:; frame-src 'self' blob:; object-src 'none'; worker-src 'self' blob:; connect-src 'self' http://dark.ps:9102 https://dark.ps:9102; frame-ancestors 'none'")
  self.end_headers();self.wfile.write(data)
 @staticmethod
 def _shell(title,script=None):
  return("<!doctype html><html><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1,viewport-fit=cover,maximum-scale=1,user-scalable=no,interactive-widget=resizes-content\">" "<meta name=\"color-scheme\" content=\"light dark\"><title>"+title+"</title><link rel=\"icon\" href=\"/titan-logo.svg\" type=\"image/svg+xml\">" "<link rel=\"preload\" as=\"font\" type=\"font/woff2\" href=\"/fonts/Inter-Regular.woff2\" crossorigin><link rel=\"preload\" as=\"font\" type=\"font/woff2\" href=\"/fonts/Inter-Medium.woff2\" crossorigin><link rel=\"preload\" as=\"font\" type=\"font/woff2\" href=\"/fonts/Inter-SemiBold.woff2\" crossorigin><link rel=\"preload\" as=\"font\" type=\"font/woff2\" href=\"/fonts/SourceSerif4-Variable.woff2\" crossorigin><link rel=\"preload\" as=\"font\" type=\"font/woff2\" href=\"/fonts/NotoSansArabic-Variable.woff2\" crossorigin><link rel=\"preload\" as=\"font\" type=\"font/woff2\" href=\"/fonts/NotoNaskhArabic-Variable.woff2\" crossorigin><link rel=\"preload\" as=\"font\" type=\"font/woff2\" href=\"/fonts/JetBrainsMono-Regular.woff2\" crossorigin>" "<link rel=\"stylesheet\" href=\"/app.css\"></head><body><div id=\"root\"></div><script src=\"/app.js\" defer></script><script src=\"/extras.js\" defer></script><link rel=\"stylesheet\" href=\"/feedback.css\"><script src=\"/feedback.js\" defer></script></body></html>").encode("utf-8")
 def _вход(self,method,path,body):
  сес=self._session()
  try:
   with database.as_user(auth.пользователь(сес)or database.OWNER):
    if method=="GET" and path=="/api/auth/state":
     ok=bool(сес)
     if ok:auth.продлить(сес);self._set_cookie(сес,auth.СРОК)
     return self._send(200,{"admin":auth.есть_админ(),"authed":ok,**(auth.профиль()if ok else{"email":""})})
    if path=="/api/auth/profile":
     if not сес:
      return self._send(401,{"error":"auth"})
     if method=="GET":
      return self._send(200,auth.профиль())
     if method=="POST":
      return self._send(200,auth.обновить(body.get("name"),body.get("avatar"),body.get("old"),body.get("new")or None,token=сес))
    if method=="POST" and path in("/api/auth/setup","/api/auth/login"):
     if path.endswith("setup"):
      tok=self.headers.get("X-Token","")
      if not(tok and hmac.compare_digest(tok.encode(),self.server.token.encode())):
       return self._send(403,{"error":"Open the link printed in the terminal to create the admin"})
      new=auth.создать(body.get("email"),body.get("password"))
     else:
      new=auth.войти(body.get("email"),body.get("password"),self.client_address[0])
     self._set_cookie(new,auth.СРОК)
     return self._send(200,{"session":"cookie","email":auth.почта()})
    if method=="POST" and path=="/api/auth/logout":
     for t in(сес,_cookie_token(self.headers),self.headers.get("X-Session","")):
      if t:auth.выйти(t)
     self._set_cookie("",0);return self._send(200,{"ok":True})
  except auth.ОшибкаВхода as e:
   return self._send(e.code,{"error":str(e)})
  return self._send(404,{"error":"no such endpoint"})
 def _host_ok(self):
  host=(self.headers.get("Host")or "").lower().strip()
  if host not in self.server.allowed_hosts:
   try:
    import ipaddress;h,_,p=host.rpartition(":")
    if not h or p!=str(self.server.server_address[1]):return False
    ipaddress.ip_address(h.strip("[]"))
   except Exception:return False
  origin=self.headers.get("Origin")
  if origin:
   try:
    parsed=urlparse(origin)
    if parsed.scheme!="http" or parsed.netloc.lower()!=host:return False
   except Exception:return False
  return True
 def _handle(self,method):
  try:
   if not self._host_ok():
    return self._send(403,{"error":"forbidden host/origin"})
   u=urlparse(self.path);path=u.path
   if method=="GET" and re.fullmatch(r"/[rx]/[A-Za-z0-9_-]{16,64}",path)and database.share_dead(path[3:]):
    return self._send(403,DENIED.encode("utf-8"),"text/html; charset=utf-8")
   if method=="GET" and(path in("/","/chat","/chat.html")or re.fullmatch(r"/[cs]/[a-f0-9]{12}",path)or re.fullmatch(r"/[rx]/[A-Za-z0-9_-]{16,64}",path)):
    return self._send(200,self._shell("Titan"),"text/html; charset=utf-8")
   if method=="GET" and path in("/admin","/index.html","/dashboard"):
    return self._send(200,self._shell("Titan · Settings"),"text/html; charset=utf-8")
   if method=="GET" and path.lstrip("/")in ASSETS and "/" not in path.lstrip("/"):
    name=path.lstrip("/");return self._send(200,(STATIC/name).read_bytes(),ASSETS[name]+"; charset=utf-8")
   if method=="GET":
    hit=_asset_dir_file(path.lstrip("/"))
    if hit:
     return self._send(200,hit[0].read_bytes(),hit[1])
   if method=="GET" and path=="/i18/index.json":
    return self._send(200,_languages())
   if method=="GET" and path.startswith("/i18/"):
    name=path[5:];data=_lang_file(name)if "/" not in name and "\\" not in name else None
    return self._send(200,data)if data else self._send(404,{"error":"not found"})
   if method=="GET" and path=="/favicon.ico":
    return self._send(204,b"","image/x-icon")
   if not path.startswith("/api/"):
    return self._send(404,{"error":"not found"})
   body={}
   if method in("POST","PUT","DELETE"):
    n=int(self.headers.get("Content-Length")or 0)
    if n>MAX_BODY:
     return self._send(413,{"error":"too large"})
    if n:
     raw=self.rfile.read(n)
     try:
      body=json.loads(raw.decode("utf-8"))
     except Exception:
      return self._send(400,{"error":"invalid JSON"})
     if not isinstance(body,dict):
      return self._send(400,{"error":"JSON object expected"})
   q=parse_qs(u.query);q["_ip"]=[self.client_address[0]];path=unquote(path)
   if path.startswith("/api/auth/"):
    return self._вход(method,path,body)
   if not self._session():
    tok=self.headers.get("X-Token","")
    if not(path=="/api/presets" and self.client_address[0]=="127.0.0.1" and tok and hmac.compare_digest(tok,self.server.token)):
     return self._send(401,{"error":"auth"})
   if method=="GET":
    sm=re.match(r"^/api/chats/([a-f0-9]{12})/stream$",path)
    if sm:
     return self._stream(sm.group(1),q)
    if path=="/api/file/raw":
     return self._raw_file(q)
    sr=re.match(r"^/api/shared/([A-Za-z0-9_-]{16,64})/raw$",path)
    if sr:
     return self._serve_path(chats.shared_path(sr.group(1)),(q.get("dl")or[""])[0]=="1")
   for meth,rx,fn in ROUTES:
    if meth!=method:
     continue
    m=rx.match(path)
    if m:
     return self._send(200,fn(m,q,body))
   return self._send(404,{"error":"no such endpoint"})
  except ApiError as e:
   self._send(e.code,{"error":str(e)})
  except(BrokenPipeError,ConnectionResetError):
   pass
  except Exception as e:
   try:
    self._send(500,{"error":f"{type(e).__name__}: {e}"})
   except Exception:
    pass
 def _stream(self,cid,q):
  run=engine.get_run(cid)
  if run is None:
   return self._send(404,{"error":"no run"})
  try:
   start=int((q.get("from")or["0"])[0])
  except ValueError:
   start=0
  self.send_response(200);self.send_header("Content-Type","text/event-stream; charset=utf-8");self.send_header("Cache-Control","no-store");self.send_header("X-Accel-Buffering","no");self.send_header("Connection","close");self.end_headers();self.close_connection=True
  try:
   for ev in run.stream(start):
    if ev is None:
     self.wfile.write(b": ping\n\n")
    else:
     self.wfile.write(b"data: "+json.dumps(ev,ensure_ascii=False).encode("utf-8")+b"\n\n")
    self.wfile.flush()
  except(BrokenPipeError,ConnectionResetError,OSError):
   pass
 def _raw_file(self,q):
  project=(q.get("project")or[""])[0];rel=(q.get("path")or[""])[0];p=chats.safe_path(project,rel)
  if not p.is_file():
   raise ApiError("File not found",404)
  self._serve_path(p,(q.get("dl")or[""])[0]=="1")
 def _serve_path(self,p,download=False):
  import mimetypes;from urllib.parse import quote
  ext=p.suffix.lower();ctype=_MIME.get(ext)or mimetypes.guess_type(p.name)[0]or "application/octet-stream"
  pv="pv=1" in self.path and not download
  if not pv and ctype in("text/html","image/svg+xml","application/xhtml+xml"):
   ctype="text/plain; charset=utf-8"
  size=p.stat().st_size;start,end,code=0,size-1,200;rng=self.headers.get("Range")or ""
  mm=re.match(r"bytes=(\d*)-(\d*)$",rng.strip())
  if mm and size:
   a,b=mm.groups()
   if a=="" and b!="":start=max(0,size-int(b))
   elif a!="":
    start=int(a)
    if b!="":end=min(size-1,int(b))
   if start>end or start>=size:
    self.send_response(416);self.send_header("Content-Range",f"bytes */{size}");self.send_header("Content-Length","0");self.end_headers();return
   code=206
  length=end-start+1 if size else 0
  self.send_response(code);self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(length));self.send_header("Accept-Ranges","bytes");self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
  if code==206:self.send_header("Content-Range",f"bytes {start}-{end}/{size}")
  if pv:self.send_header("Content-Security-Policy","sandbox allow-scripts")
  self.send_header("Content-Disposition",("attachment" if download else "inline")+"; filename*=UTF-8''"+quote(p.name))
  self.end_headers()
  if not length or self.command=="HEAD":return
  with open(p,"rb")as fh:
   fh.seek(start);left=length
   while left>0:
    chunk=fh.read(min(262144,left))
    if not chunk:break
    self.wfile.write(chunk);left-=len(chunk)
 def do_GET(self):self._handle("GET")
 def do_POST(self):self._handle("POST")
 def do_PUT(self):self._handle("PUT")
 def do_DELETE(self):self._handle("DELETE")
class _Server(ThreadingHTTPServer):
 daemon_threads=True;allow_reuse_address=os.name!="nt"
 def server_bind(self):
  if os.name=="nt":
   try:
    import socket;self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
   except Exception:
    pass
  super().server_bind()
def _public_ip():
 import ipaddress,urllib.request
 if os.environ.get("DARKPS_PUBLIC","1")=="0":return None
 for u in("https://api.ipify.org","https://ifconfig.me/ip"):
  try:
   with urllib.request.urlopen(u,timeout=3)as r:
    ip=ipaddress.ip_address(r.read(64).decode().strip())
   if ip.version==4 and ip.is_global:return str(ip)
  except Exception:pass
 return None
def _network_ips():
 import ipaddress,socket;found=set();route_ip=None
 for target in(("8.8.8.8",53),("192.0.2.1",9)):
  sock=None
  try:
   sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);sock.connect(target);candidate=sock.getsockname()[0]
   if ipaddress.ip_address(candidate).is_private:
    route_ip=candidate;break
  except Exception:pass
  finally:
   if sock:sock.close()
 try:
  for item in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET):
   ip=item[4][0]
   if ip!="127.0.0.1" and ipaddress.ip_address(ip).is_private:found.add(ip)
 except Exception:pass
 found.discard("0.0.0.0");ordered=([route_ip]if route_ip else[])+sorted(found-({route_ip}if route_ip else set()))+["127.0.0.1"];return list(dict.fromkeys(ordered))
def _self_check(port,token):
 import urllib.request
 try:
  req=urllib.request.Request(f"http://127.0.0.1:{port}/api/presets",headers={"X-Token":token})
  with urllib.request.urlopen(req,timeout=3)as r:
   return r.status==200 and isinstance(json.loads(r.read().decode("utf-8")),list)
 except Exception:
  return False
def _open_browser(url):
 if os.environ.get("DARKPS_WEBUI_OPEN","1")=="0":
  return
 try:
  if shutil.which("termux-open-url"):
   subprocess.Popen(["termux-open-url",url],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  elif sys.platform in("win32","darwin")or os.environ.get("DISPLAY")or os.environ.get("WAYLAND_DISPLAY"):
   threading.Thread(target=webbrowser.open,args=(url,),daemon=True).start()
 except Exception:
  pass
def start(root=None,open_browser=True,quiet=False):
 if _state["server"]is not None:
  return _state["url"]
 if os.environ.get("DARKPS_WEBUI","1")=="0":
  return None
 store.DATA.mkdir(parents=True,exist_ok=True);store.edit_model_py(add=[(m["name"],m["provider"])for m in store.load()["models"]]);want=int(os.environ.get("DARKPS_WEBUI_PORT","8765"));srv,port,token=None,None,_token()
 for p in list(range(want,want+20))+[0]:
  try:
   cand=_Server(("0.0.0.0",p),Handler)
  except OSError:
   continue
  pub=_public_ip();cand.token=token;cand.local_ips=_network_ips();port_no=cand.server_address[1];cand.allowed_hosts={f"{ip}:{port_no}" for ip in cand.local_ips}|{f"localhost:{port_no}"}|({f"{pub}:{port_no}"}if pub else set());threading.Thread(target=cand.serve_forever,daemon=True,name="ps-dashboard").start()
  if _self_check(cand.server_address[1],token):
   srv,port=cand,cand.server_address[1];break
  cand.shutdown();cand.server_close()
 if srv is None:
  return None
 lan_ip=next((ip for ip in srv.local_ips if ip!="127.0.0.1"),"127.0.0.1");url=f"http://{lan_ip}:{port}/"+("" if auth.есть_админ()else f"?t={srv.token}");local=url;url=url.replace(lan_ip,pub,1)if pub else url;_state.update(server=srv,url=url,base=f"http://{pub}:{port}"if pub else None)
 if pub and not quiet:print("Local:",local,"| Public:",url)
 if not quiet:
  try:
   print(
    f"\033[38;2;190;120;90mHello!\033[0m "
    f"\033[38;2;220;215;205mThe interface will open automatically.\033[0m\n"
    f"\033[38;2;145;140;130mIf it doesn't open, you can access it via this link:\033[0m\n"
    f"\033[38;2;190;120;90m{url}\033[0m",
    flush=True)
  except Exception:
   pass
 if open_browser:
  _open_browser(url)
 return url
def stop():
 srv=_state.get("server")
 if srv:
  srv.shutdown();srv.server_close();_state.update(server=None,url=None)
