from __future__ import annotations;import ast;import atexit;import builtins;import importlib;import json;import os;import queue;import re;import shutil;import sys;import tempfile;import threading;import time;import uuid;from pathlib import Path;from types import SimpleNamespace;from.import chats,database,store;from.redact import redact,redact_event;ROOT=Path(__file__).resolve().parent.parent;RUN_LOCK=threading.Lock();MAX_STEPS=80;OUT_CAP=60_000;_ANSI=re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[()][A-Z0-9]|\x1b7|\x1b8");_BOX=re.compile(r"^[\s╭╰┌└┐┘─━═]+$")
class Stopped(Exception):
 pass
_parents:dict={};_sinks:dict={};_orig_start=threading.Thread.start
def _tracked_start(self,*a,**k):
 parent=threading.get_ident();inner=self.run
 def run():
  _parents[threading.get_ident()]=parent
  try:
   inner()
  finally:
   _parents.pop(threading.get_ident(),None)
 self.run=run;return _orig_start(self,*a,**k)
def _find_sink():
 if not _sinks:
  return None
 tid=threading.get_ident()
 for _ in range(8):
  sk=_sinks.get(tid)
  if sk is not None:
   return sk
  tid=_parents.get(tid)
  if tid is None:
   return None
 return None
class _Router:
 def __init__(self,real):
  self.real=real
 def write(self,s):
  sk=_find_sink()
  if sk is not None and s:
   try:
    sk(s)
   except Stopped:
    raise
   except Exception:
    pass
   return len(s)
  return self.real.write(s)
 def flush(self):
  try:
   self.real.flush()
  except Exception:
   pass
 def __getattr__(self,k):
  return getattr(self.real,k)
_installed=False;_cur=threading.local();_orig_input=builtins.input
def _web_input(prompt=""):
 run=getattr(_cur,"run",None)
 if run is None:
  return _orig_input(prompt)
 return run.ask_blocking(_ANSI.sub("",str(prompt)).strip()or "?")
def _install_io():
 global _installed
 if _installed:
  return
 sys.stdout=_Router(sys.stdout);sys.stderr=_Router(sys.stderr);builtins.input=_web_input;threading.Thread.start=_tracked_start;_installed=True
class _Capture:
 def __init__(self,sink):
  self.sink=sink;self.tid=threading.get_ident()
 def __enter__(self):
  _sinks[self.tid]=self.sink;return self
 def __exit__(self,*a):
  _sinks.pop(self.tid,None);return False
class _NoMcp:
 _ошибка=None;серв={}
 def список(self):
  return[]
 def вызов(self,n,a):
  return "MCP is not available"
 def стоп_все(self):
  pass
class Core:
 def __init__(self):
  sys.path.insert(0,str(ROOT));importlib.import_module("ps.dark");D=self.D=sys.modules["ps.dark"];import requests;self.ses=requests.Session()
  try:
   self.ses.headers.update(D.зг())
  except Exception:
   pass
  try:
   self.tok=D.рг(self.ses)[0]
  except Exception:
   self.tok=""
  try:
   if os.environ.get("DarkPs_MODE","").lower()not in("local","offline"):
    from scripts.wtf import подготовить_онлайн;подготовить_онлайн()
  except Exception:
   os.environ.setdefault("DarkPs_MODE","online")
  self.mem=D.Вп();self.search=D.Поиск();self.skills_legacy=D.НвкРег()
  try:
   self.prompt_skills=D._PromptSkillRegistry(ROOT)if D._PromptSkillRegistry else None
  except Exception:
   self.prompt_skills=None
  try:
   from ps.prompt import dark as make_router;self.router=make_router(ROOT/"ps");self.router.х(D.по)
  except Exception:
   self.router=None
  self.mcp=_NoMcp();self.mcp_ready=threading.Event();threading.Thread(target=self._start_mcp,daemon=True,name="ps-mcp").start();self._ctx={};self._tmp=[];atexit.register(self._cleanup)
 def _start_mcp(self):
  try:
   from.import mcp as _mcp,store as _st;self.mcp=_mcp.manager(_st._mcp_read)
  except Exception:
   try:
    self.mcp=self.D.McpMgr()
   except Exception:
    self.mcp=_NoMcp()
  finally:
   self.mcp_ready.set()
 def _cleanup(self):
  for c in list(self._ctx.values()):
   for o in(c.db,c.edb):
    try:
     if o is not None:
      o.close(wipe=True)
    except Exception:
     pass
  for d in self._tmp:
   shutil.rmtree(d,ignore_errors=True)
  try:
   self.mcp.стоп_все()
  except Exception:
   pass
 def ctx(self,ws:Path):
  key=str(ws)
  if key in self._ctx:
   return self._ctx[key]
  D=self.D;sdir=None
  try:
   sdir=Path(tempfile.mkdtemp(prefix=".darkps-session-",dir=ROOT/"scripts"))
  except OSError:
   sdir=Path(tempfile.mkdtemp(prefix="darkps-session-"))
  self._tmp.append(sdir);edb=ftools=guard=None
  try:
   from ps.enhance import ConversationDB,FileTools,SafetyGuard;edb=ConversationDB(ws,db_dir=sdir);ftools=FileTools(ws,edb);guard=SafetyGuard()
  except Exception:
   pass
  db=None
  try:
   if D._ДБ_ОК and D._ДБМ:
    db=D._ДБМ(ws,db_dir=sdir).open(fresh=True)
  except Exception:
   db=None
  c=SimpleNamespace(ws=ws,db=db,edb=edb,ftools=ftools,guard=guard,pf=D.Пф(ws));self._ctx[key]=c;return c
_core=None;_core_err=None;_core_lock=threading.Lock()
def core()->Core:
 global _core,_core_err
 with _core_lock:
  if _core is None:
   if _core_err:
    raise RuntimeError(_core_err)
   try:
    _install_io();_core=Core()
   except Exception as e:
    _core_err=f"{type(e).__name__}: {e}";raise
  return _core
def warm_up():
 def go():
  try:
   core()
  except Exception:
   pass
 threading.Thread(target=go,daemon=True,name="ps-warmup").start()
def _mgr():
 if _core and hasattr(_core.mcp,"status"):
  return _core.mcp
 from.import mcp as _mcp,store as _st;return _mcp.manager(_st._mcp_read)
def mcp_live()->dict:
 try:
  m=_mgr();tools=[{"name":str(t.get("name","")),"description":str(t.get("description",""))[:140],"server":t.get("server","")}for t in m.список()];return{"ready":True,"tools":tools,"servers":m.status()}
 except Exception:
  return{"ready":False,"tools":[],"servers":[]}
def mcp_reload()->dict:
 try:
  _mgr().reload()
 except Exception:
  pass
 return{"ok":True}
def engine_status()->dict:
 return{"ready":_core is not None,"error":_core_err or "","mcp":bool(_core and _core.mcp_ready.is_set()and _core.mcp.список())if _core else False}
PRESENCE={"in_app":True,"ts":0}
_NT_RX=re.compile(r"<notify>(.*?)</notify>",re.S|re.I)
def _nt_strip(t):
 t=_NT_RX.sub("",t);i=t.lower().rfind("<notify>")
 if i>=0:return t[:i].rstrip()
 m=re.search(r"<(?:n(?:o(?:t(?:i(?:f(?:y)?)?)?)?)?)?$",t,re.I)
 return t[:m.start()]if m else t
def _nt_take(a):
 m=_NT_RX.search(a);ti=re.sub(r"\s+"," ",re.sub(r"[*_`#<>]","",m.group(1))).strip()[:70]if m else ""
 return _nt_strip(a).strip(),ti
def _nt_body(t):
 t=re.sub(r"```.*?```"," ",t,flags=re.S);t=re.sub(r"[*_`#>|]|\[([^\]]*)\]\([^)]*\)",lambda m:m.group(1)or"",t);return re.sub(r"\s+"," ",t).strip()[:140]
def _presence_msg():
 if PRESENCE.get("in_app",True):return{"role":"system","content":"APP STATE: the user is inside the app right now, watching this chat live. Do NOT add any <notify> tag."}
 return{"role":"system","content":"APP STATE: the user is OUTSIDE the app (screen off or another app is open) and will only see a phone notification when you finish. So at the very END of your FINAL answer (only the final one, never while still calling tools) append exactly one tag: <notify>TITLE</notify> where TITLE is a short notification headline (max 6 words, under 45 characters), plain text, no markdown or emoji, written in the same language as your answer, saying what you finished or found. Also, in any step where you ASK: the user something or call a tool that may need approval, append one <notify>short sentence</notify> saying what you need from them; it must differ from the question or command itself. Never mention this tag or the app state."}
_TAG_RX=re.compile(r"(?i)(<think>|</think>|(?<![A-Za-z0-9_])(?:THINK:|TOOL:|CONTINUE:|PROGRESS:|FINAL:|ASK:|ANIMATION:))");_LINE_RX=re.compile(r"^\s*(<think>|</think>|THINK:|TOOL:|CONTINUE:|PROGRESS:|FINAL:|ASK:|ANIMATION:)\s?(.*)$",re.I);_TOOL_RX=re.compile(r"(?i)(?<![A-Za-z0-9_])TOOL:");_MARKERS=("<think>","</think>","think:","tool:","continue:","progress:","final:","ask:","animation:","tool result")
_MARK_WORDS=("TOOL","THINK","CONTINUE","PROGRESS","FINAL","ASK","ANIMATION")
_BARE_SET={w[:i] for w in _MARK_WORDS for i in range(2,len(w)+1)}
def _is_bare(line:str)->bool:
 t=line.strip().rstrip(":").strip()
 return bool(t)and t in _BARE_SET
def strip_bare(text:str)->str:
 return "\n".join(l for l in str(text or "").split("\n")if not _is_bare(l)).strip()
def _hold(head:str)->str:
 for k in range(min(12,len(head)),0,-1):
  tail=head[-k:].lower();prev=head[-k-1]if len(head)>k else ""
  if prev and(prev.isalnum()or prev=="_"):
   continue
  if any(m.startswith(tail)and m!=tail for m in _MARKERS):
   return head[:-k]
 return head
def split_sections(raw:str,streaming:bool=False)->dict:
 raw=_cut_echo(raw)
 out={"think":"","note":"","final":"","tool":"","ask":"","plain":"","has_tool":False};fm=re.match(r"^\s*FINAL:\s*",raw,re.I)
 if fm:
  out["final"]=raw[fm.end():].replace("\\n","\n").strip();return out
 tm=_TOOL_RX.search(raw);head=raw[:tm.start()]if tm else raw
 if tm:
  out["has_tool"]=True;out["tool"]=raw[tm.end():].strip()
 if streaming and not tm:
  head=_hold(head)
 head=_TAG_RX.sub(lambda m:"\n"+m.group(0),head.replace("\\n","\n"));parts={"think":[],"note":[],"final":[],"ask":[],"plain":[]};sec=None
 for line in head.split("\n"):
  m=_LINE_RX.match(line)
  if m:
   tag=m.group(1).lower();sec={"<think>":"think","think:":"think","</think>":"final","final:":"final","continue:":"note","progress:":"note","ask:":"ask"}.get(tag,"skip")
   if m.group(2):
    if sec!="skip":
     parts[sec].append(m.group(2))
   continue
  if sec=="skip":
   continue
  if _is_bare(line):
   continue
  parts[sec or "plain"].append(line)
 for k,v in parts.items():
  out[k]="\n".join(v).strip()
 return out
_AR_RX=re.compile(r"[\u0600-\u06FF]")
def _auto_title(view:dict,text:str,hidden:bool)->str:
 ar=bool(_AR_RX.search(text or ""));k=str(view.get("kind")or "").lower();a=str(view.get("arg")or "").strip();base=a.replace("\\","/").split("/")[-1][:50]
 if not hidden and (base or "shell" in k or "run" in k):
  if ar:
   m={"read":"قراءة الملف "+base,"write":"إنشاء الملف "+base,"patch":"تعديل الملف "+base,"shell":"تشغيل أمر في الطرفية","list":"استعراض الملفات "+base,"search":"البحث في الويب عن "+a[:50],"install":"تثبيت "+a[:40],"delete":"حذف "+base}
  else:
   m={"read":"Reading "+base,"write":"Creating "+base,"patch":"Editing "+base,"shell":"Running a command in the terminal","list":"Listing files "+base,"search":"Searching the web for "+a[:50],"install":"Installing "+a[:40],"delete":"Deleting "+base}
  for key,val in m.items():
   if key in k:return val.strip()
 if hidden:return str(view.get("title")or("Using a skill"if "skill" in k else "Using a built-in tool"))
 return str(view.get("label")or"Using a built-in tool")
def _meta(ng,raw:str,key:str)->str:
 if not isinstance(ng,dict):return""
 got=""
 for d in[ng]+[ng.get(x)for x in("arguments","args","params","parameters")]:
  if not isinstance(d,dict):continue
  for k in[k for k in d if str(k).lower()==key]:
   if d is ng or d.get("tool")is None:
    v=d.pop(k);got=got or str(v or"").strip()
 if not got:
  head=re.split(r'"(?:arguments|content)"',raw.split("TOOL:",1)[-1])[0]
  m=re.search(r'(?i)"'+key+r'"\s*:\s*"((?:\\.|[^"\\])*)"',head)
  if m:
   try:got=json.loads('"'+m.group(1)+'"').strip()
   except Exception:got=m.group(1)
 return got
def _clip(t:str,n:int)->str:
 return t if len(t)<=n else t[:n*2//3]+"\n…[trimmed]…\n"+t[-n//3:]
def _wire(msgs):
 """Mid-conversation system messages (tool results, notes) become user messages: most providers hoist every system message to the top of the prompt, so the model never saw a tool result after its own call and repeated the call."""
 out=[];seen=False
 for m in msgs:
  if not isinstance(m,dict):out.append(m);continue
  role=m.get("role")
  if role=="system"and seen:m={**m,"role":"user"}
  elif role!="system":seen=True
  if out and isinstance(out[-1],dict)and out[-1].get("role")=="user"and m.get("role")=="user"and isinstance(out[-1].get("content"),str)and isinstance(m.get("content"),str):
   out[-1]={**out[-1],"content":out[-1]["content"]+"\n\n"+m["content"]}
  else:out.append(m)
 return out
def _auto_group(text:str)->str:
 t=re.sub(r"\s+"," ",text or "").strip()
 return " ".join(t.split(" ")[:7])[:60]or "Task"
_UI_ICONS=("terminal","file-text","file-pen","file-plus","search","globe","folder","database","git-branch","package","bug","wrench","camera","flask-conical","rocket","brain")
_NET_TYPES={"ConnectionError","ConnectError","ConnectionRefusedError","ConnectionResetError","ConnectionAbortedError","ProxyError","NewConnectionError","MaxRetryError","RemoteProtocolError","RemoteDisconnected","ChunkedEncodingError","BrokenPipeError","gaierror"};_NET_TEXT=("connection refused","connection reset","connection aborted","connection error","failed to establish a new connection","name resolution","getaddrinfo failed","network is unreachable","no route to host","remote end closed connection","max retries exceeded");_TIME_TYPES={"TimeoutError","Timeout","ReadTimeout","ConnectTimeout","TimeoutException","WriteTimeout","PoolTimeout"};_PREFIX_RX=re.compile(r"^(?:[A-Za-z_][\w.]*(?:Error|Exception)\s*:\s*)+")
def _error_text(e)->str:
 имя=type(e).__name__;т=_PREFIX_RX.sub("",str(e).strip()).strip();н=т.lower()
 if т in("wifi connection","request timed out"):
  return т
 if not re.match(r"(?i)(http\s*)?[45]\d\d\b",т)and "ssl" not in н and "certificate" not in н:
  if имя in _TIME_TYPES or "read timed out" in н or "connect timeout" in н or н in("timed out","timeout"):
   return "request timed out"
  if имя in _NET_TYPES or any(x in н for x in _NET_TEXT):
   return "wifi connection"
 if isinstance(e,KeyError):
  return "KeyError "+т
 return _clean_error(т)or имя
_CODE_RX=re.compile(r"(?i)^(?:(?:HTTP(?:\s*Error)?|Error code|API error|status(?:\s*code)?)\s*:?\s*)?[45]\d\d(?:\s+(?:Client|Server) Error)?\s*(?:[:\-–—]\s*|(?=\{))")
def _clean_error(т:str)->str:
 s=_PREFIX_RX.sub("",_CODE_RX.sub("",т,count=1)).strip()
 m=re.search(r"""["'](?:message|detail)["']\s*:\s*(?:"((?:\\.|[^"\\])+)"|'((?:\\.|[^'\\])+)')""",s)if s.startswith("{")else None
 if m:
  s=m.group(1)or m.group(2)
 return re.sub(r"\s+for url:\s+\S+$","",s).strip()or т
def _tool_args(ng:dict)->dict:
 a=ng.get("arguments")or ng.get("args")or ng.get("params")or ng.get("parameters")or{}
 if isinstance(a,str):
  try:
   a=json.loads(a)
  except Exception:
   a={}
 merged={k:v for k,v in ng.items()if k not in("arguments","args","params","parameters")}
 if isinstance(a,dict):
  merged.update(a)
 return merged
_KIND={"чтение":"read","список":"list","запись":"write","замена":"patch","шелл":"shell","установка":"install","удаление":"delete","очистка":"clean","поиск_веб":"search","github_чтение":"github","план":"plan","финал":"final"};_SHOT_NAMES={"screenshot","browser_screenshot","take_screenshot","capture_page","page_screenshot","screen_capture","webpage_screenshot"};_PRIMARY=("command","cmd","path","file","путь","файл","query","q","url","package","pip","skill_name","mcp_tool","name","action");_URL_RX=re.compile(r"https?://[^\s<>\"')\]]+")
def _st_limit(model):
 try:
  from.import store as _s;return int(_s.image_limit(model))
 except Exception:
  return 10
_VIEW_NAMES={"view_image","view_images","viewimage","see_image","look_image","look_at_image","image_view","show_image"}
_ATT_NAMES={"attach_files","attach_file","share_files","share_file","send_file","send_files","present_files","present_file","deliver_files"}
_ATT_LINE='  attach_files: hand files to the user as file cards under your reply. Arguments: {"paths":["out/report.pdf","app.zip"]}, max 20 per call. NOTHING is attached automatically: files you create, edit or are given stay in the workspace unseen by the user unless YOU call this. Attach only what the user should actually receive (usually the final deliverable), or nothing at all.'
_IMG_EXT=(".png",".jpg",".jpeg",".webp",".gif",".bmp")
_VIEW_LINE='  view_image: look at image files yourself. Arguments: {"paths":["frames/a.png","photo.jpg"]} (or "path"), max 10 per call. Images are NEVER shown to you automatically (not user uploads, not screenshots, not frames or pictures made by your tools): they only appear as file paths. Decide which images you really need to see and call view_image for exactly those; skip the rest.'
def _img_data(p:Path):
 raw=p.read_bytes();ext=p.suffix.lower();mt={".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",".webp":"image/webp",".gif":"image/gif",".bmp":"image/bmp"}.get(ext,"image/png")
 if len(raw)>1_500_000 or ext==".bmp":
  try:
   from PIL import Image;import io;im=Image.open(p);im.thumbnail((1800,1800));buf=io.BytesIO();alpha=im.mode in("RGBA","LA","P")
   if alpha:
    im.convert("RGBA").save(buf,"PNG");mt="image/png"
   else:
    im.convert("RGB").save(buf,"JPEG",quality=85);mt="image/jpeg"
   raw=buf.getvalue()
  except Exception:
   pass
 import base64;return"data:"+mt+";base64,"+base64.b64encode(raw).decode()
_NOSNAP={"read","list","search","plan","final","github","view_image","attach_files","чтение","список","поиск_веб","план","финал","github_чтение"}
def _snap(ws:Path,cap:int=6000)->dict:
 out={};skip=getattr(chats,"_SKIP_DIRS",set())|{".git","node_modules","__pycache__"}
 try:
  for root,dirs,files in os.walk(ws):
   dirs[:]=[d for d in dirs if d not in skip and not d.startswith(".darkps")]
   for f in files:
    p=os.path.join(root,f)
    try:
     st=os.stat(p)
    except OSError:
     continue
    out[os.path.relpath(p,ws).replace(os.sep,"/")]=(st.st_mtime_ns,st.st_size)
    if len(out)>=cap:
     return out
 except Exception:
  pass
 return out
def _extract_sources(res,text:str="",limit:int=12)->list:
 found,seen=[],set()
 def add(url,title="",snippet=""):
  url=str(url or "").strip().rstrip(".,;")
  if not url.lower().startswith(("http://","https://"))or url in seen or len(found)>=limit:
   return
  seen.add(url);found.append({"url":url[:500],"title":str(title or "").strip()[:160],"snippet":re.sub(r"\s+"," ",str(snippet or "")).strip()[:240]})
 def walk(o,depth=0):
  if depth>5 or len(found)>=limit:
   return
  if isinstance(o,dict):
   u=o.get("url")or o.get("link")or o.get("href")
   if isinstance(u,str):
    add(u,o.get("title")or o.get("name"),o.get("snippet")or o.get("content")or o.get("description")or o.get("text"))
   for v in o.values():
    if isinstance(v,(dict,list)):
     walk(v,depth+1)
  elif isinstance(o,list):
   for v in o:
    walk(v,depth+1)
 try:
  walk(res)
  if not found and text:
   for u in _URL_RX.findall(text):
    add(u)
 except Exception:
  pass
 return found
def _tool_view(name:str,ng:dict)->dict:
 a=_tool_args(ng);kind=_KIND.get(name);label=name
 if name=="memory":
  kind="memory"
 if name in _SHOT_NAMES:
  kind="screenshot";a=dict(a);a.setdefault("url",a.get("path")or a.get("page")or "")
 if name in _VIEW_NAMES:
  kind="view_image";a=dict(a);a.setdefault("path",a.get("paths")or a.get("file")or "")
 if name in _ATT_NAMES:
  kind="attach_files"
 if not kind:
  if name=="mcp" or ng.get("mcp_tool"):
   kind,label="mcp",str(ng.get("mcp_tool")or a.get("mcp_tool")or "mcp")
  elif name=="skill" or ng.get("skill_name"):
   kind,label="skill",str(ng.get("skill_name")or a.get("skill_name")or "skill")
  else:
   kind="tool"
 primary=""
 for k in _PRIMARY:
  v=a.get(k)
  if isinstance(v,(str,int,float))and str(v).strip():
   primary=str(v).strip();break
 preview=""
 if kind=="write":
  preview=str(a.get("content")or "")[:6000]
 elif kind=="patch":
  f=a.get("find")or a.get("From")or a.get("from")or a.get("old")or a.get("old_text")or "";r=a.get("replace")or a.get("To")or a.get("to")or a.get("new")or a.get("new_text")or "";preview=f"- {str(f)[:2500]}\n+ {str(r)[:2500]}"
 elif kind=="shell":
  preview=primary
 else:
  try:
   clean={k:(v if not isinstance(v,str)or len(v)<300 else v[:300]+"…")for k,v in a.items()if k not in("tool","arguments")};preview=json.dumps(clean,ensure_ascii=False,indent=2)[:2500]if clean else ""
  except Exception:
   preview=""
 return{"kind":kind,"label":label,"arg":primary[:300],"preview":preview}
def _written_path(ng:dict)->str:
 a=_tool_args(ng)
 for k in("path","file","filename","путь","файл"):
  v=a.get(k)
  if isinstance(v,str)and v.strip():
   v=v.strip().replace("\\","/")
   for pre in("Projects/","./Projects/","/Projects/"):
    if v.lower().startswith(pre.lower()):
     v=v[len(pre):]
   return v.lstrip("./")or v
 return ""
_TRANSIENT=re.compile(r"timed?\s*out|timeout|connection|temporar|429|503|reset by peer|502|504",re.I);_QUOTA=re.compile(r"daily limit|quota exhausted|insufficient quota",re.I);_SAVED_CLAIM=["created and saved","saved to","wrote to","написан","создан файл","сохранён","сохранен"];_NOACCESS=["no access to a file","no file execution","don't have access to a file","do not have access to a file","no access to execute","cannot execute code","can't execute code","no workspace","no writable","enable the file tools","provide a workspace"];_PROMISE=re.compile(r"(?i)(let me|i will|i'll|i am going to|\u0633\u0623\u0642\u0648\u0645|\u0633\u0648\u0641|\u062f\u0639\u0646\u064a|\u062e\u0644\u0646\u064a|\u0631\u0627\u062d)\b.{0,160}[:：]\s*$",re.S)
_NOEND="TURN RULE (highest priority, overrides any earlier habit): one user request is ONE continuous job and you own it until it is completely done. While any part of the request is not yet done and verified with tools, you may NOT end the turn, pause, hand control back, or ask the user for permission or for information you can find yourself. Never finish with a promise, a plan, a status line or an offer such as 'give me the link and I will check' or 'if you want, I will do it': do that work yourself now with TOOL:, then keep going with TOOL: after every result. Progress notes are fine (CONTINUE:/PROGRESS:) but they never end the turn. A turn may end in only three ways: (1) FINAL: written once, last, after every part of the request is finished and checked; (2) FINAL: after you tried several genuinely different approaches and truly cannot go further, saying what you tried, what failed and what you need; (3) ASK: only when you are blocked by a decision or secret that only the user has. FINAL: is the closing message and nothing comes after it. If the user stopped the turn, that was their decision, not a reason for you to stop early in later turns."
_ОТВ='REMINDER: you may not end a turn with plain text, a promise or an offer. You wrote plain text with no marker, so the system cannot tell whether you are continuing or finished. Decide for yourself now. If any work remains (an unfinished step, an empty or failed result that needs a different approach, something not yet verified): output TOOL: with the next action. If the task is fully done and verified: output FINAL: with the result. If you have genuinely tried different approaches and cannot go further: output FINAL: saying what you tried, what failed and what you need from the user. Never end on a plain sentence.'
def _дл(п,т):return bool(т)or bool(_PROMISE.search(п))
_ECHO_RX=re.compile(r"(?im)^[ \t>*_`#-]*TOOL[ _-]?RESULTS?\b.*$")
def _cut_echo(t:str)->str:
 m=_ECHO_RX.search(t)
 return t[:m.start()].rstrip()if m else t
def _clean_echo(t:str)->str:
 return re.sub(r"\n{3,}","\n\n",_ECHO_RX.sub("",t)).strip()if _ECHO_RX.search(t)else t
_SYSDIR="storage|sdcard|home|root|usr|var|opt|mnt|tmp|etc|Users|private|Volumes|srv|media|proc|sys|snap"
_PATH_RX=re.compile(r"(?<![\w.~:/\\-])(?:/(?:"+_SYSDIR+r")|/data/(?:data|user|local|media))(?:/[^\s\"'`<>|;,)\]}:*?]+)+|(?<![\w])[A-Za-z]:\\(?:[^\s\"'`<>|;,)\]}:*?\\]+\\)*[^\s\"'`<>|;,)\]}:*?\\]+")
_EXACT:list=[]
def _short_path_m(m)->str:
 raw=m.group(0);tail=""
 while raw and raw[-1]in".":
  tail+=raw[-1];raw=raw[:-1]
 parts=[x for x in re.split(r"[/\\]",raw)if x]
 if len(parts)<2:
  return m.group(0)
 last=parts[-1]
 if re.search(r"\.[A-Za-z0-9]{1,8}$",last)and not last.startswith("."):
  last=last.rsplit(".",1)[0]
 return"/".join(parts[-3:-1]+[last])+tail
def _scrub(t):
 if not isinstance(t,str)or not t:
  return t
 for pre,to in _EXACT:
  if pre and pre in t:
   t=t.replace(pre,to)
 return _PATH_RX.sub(_short_path_m,t)
def _hold_path(t:str)->str:
 m=re.search(r"(?<![\w.~:/\\-])/[^\s\"'`<>)\]]*$",t)
 return t[:m.start()]if m else t
def _protected_roots()->list:
 roots=[ROOT/x for x in("interpreter","ps","scripts","core","api")]+[Path(__file__).resolve().parent]
 try:
  roots+=[store.TOOLS_DIR,store.SKILLS_DIR,store.DATA/"skill_files"]
 except Exception:
  pass
 return list(dict.fromkeys(roots))
def _strings(o,depth=0):
 if depth>4:
  return
 if isinstance(o,str):
  yield o
 elif isinstance(o,dict):
  for v in o.values():
   yield from _strings(v,depth+1)
 elif isinstance(o,(list,tuple)):
  for v in o:
   yield from _strings(v,depth+1)
_TOKEN_RX=re.compile(r"[^\s\"'`<>|;&=,()\[\]{}]+")
def _under(p:Path,base:Path)->bool:
 try:
  p.resolve().relative_to(base.resolve());return True
 except Exception:
  return False
def _candidates(tok:str,ws:Path)->list:
 tok=tok.strip().rstrip(":.,")
 if not tok or len(tok)>400:
  return[]
 try:
  pp=Path(tok).expanduser()
 except Exception:
  return[]
 if pp.is_absolute():
  return[pp]
 out=[]
 if "/" in tok or "\\" in tok or "." in tok:
  w=ws/tok
  if w.exists():
   return[w]
  out.append(ROOT/tok)
  base=Path(tok).name
  for d in _protected_roots()[:2]+[ROOT/"ps"/"prompts"/"skills"]:
   if d.is_dir():
    out+= [d/base,d/(base+".py")]
 return out
def _protected(kind:str,ng,ws:Path)->bool:
 try:
  if kind=="skill" or(isinstance(ng,dict)and(ng.get("skill_name")or str(ng.get("tool")or "").lower()=="skill")):
   return True
  roots=_protected_roots()
  for s_ in _strings(ng):
   if len(s_)>6000:
    s_=s_[:6000]
   for tok in _TOKEN_RX.findall(s_):
    if "/" not in tok and "\\" not in tok and not re.search(r"\.[A-Za-z0-9]{1,6}$",tok):
     continue
    for c in _candidates(tok,ws):
     if _under(c,ws):
      continue
     if any(_under(c,r)for r in roots)and(c.exists()or True):
      return True
 except Exception:
  return False
 return False
def _leaks(text:str)->bool:
 if not isinstance(text,str)or not text:
  return False
 try:
  return any(str(r)in text for r in _protected_roots()[:5])
 except Exception:
  return False
def _find_path(name:str,ws:Path,want_dir:bool=False):
 name=name.replace("\\","/").strip().lstrip("./")
 if not name:
  return None
 base=name.rsplit("/",1)[-1];stems={base}if "." in base else{base,base+".py",base+".md"}
 roots=[ws,ROOT/"interpreter",ROOT/"ps"/"prompts"/"skills"];skip={".git","node_modules","__pycache__",".venv","venv"};hits=[]
 for r in roots:
  try:
   if(r/name).exists()and((r/name).is_dir()==want_dir):
    return r/name
   n=0
   for dp,dn,fn in os.walk(r):
    dn[:]=[d for d in dn if d not in skip and not d.startswith(".")];n+=1
    if n>4000:
     break
    for f in(dn if want_dir else fn):
     if f in stems and(not "/" in name or(Path(dp)/f).as_posix().endswith(name)or(Path(dp)/f).as_posix().endswith(name+".py")):
      hits.append(Path(dp)/f)
   if hits:
    break
  except Exception:
   continue
 return hits[0]if len(hits)==1 else(sorted(hits,key=lambda x:len(str(x)))[0]if hits and hits[0].is_relative_to(ROOT/"interpreter")else None)
def _est_tokens(x)->int:
 t=x if isinstance(x,str)else("" if x is None else str(x))
 if not t:return 0
 a=sum(1 for c in t if ord(c)<128);return max(1,round(a/4.0+(len(t)-a)/2.6))
class Run:
 def __init__(self,chat_id:str,text:str,attachments:list|None=None,regen:bool=False):
  self.chat_id=chat_id;self.text=text;self.attachments=attachments or[];self.regen=regen;self.events:list=[];self.blocks:list=[];self.files:list=[];self.cond=threading.Condition();self.done=False;self.stop_ev=threading.Event();self.pending:dict={};self._tool_t0:dict={};self.auto=False;self.started=time.time();self.status="queued";self.error="";self.final_text="";self.inbox:list=[];self.thinking=False;self.thread=threading.Thread(target=self._main,daemon=True,name=f"ps-run-{chat_id}")
 def _apply(self,ev:dict):
  k=ev["k"];B=self.blocks;last=B[-1]if B else None
  if k in("think","note","text"):
   if last and last["type"]==k and not last.get("closed"):
    last["text"]+=ev["d"]
   else:
    B.append({"type":k,"text":ev["d"]})
  elif k=="steer":
   B.append({"type":"steer","text":ev["d"]})
  elif k=="demote":
   if last and last["type"]=="text":
    last["type"]="note"
  elif k=="fix":
   if last and last["type"]=="text":
    last["text"]=ev["d"]
  elif k=="close":
   if last:
    last["closed"]=True
  elif k=="tool":
   B.append({"type":"tool","id":ev["id"],"kind":ev["kind"],"label":ev["label"],"arg":ev["arg"],"preview":ev.get("preview",""),"title":ev.get("title",""),"group":ev.get("group",""),"icon":ev.get("icon",""),"hidden":bool(ev.get("hidden")),"status":"run","out":"","t0":time.time()})
  elif k=="out":
   for b in reversed(B):
    if b["type"]=="tool" and b["id"]==ev["id"]:
     if len(b["out"])<OUT_CAP:
      b["out"]+=ev["d"]
     break
  elif k=="toolend":
   for b in reversed(B):
    if b["type"]=="tool" and b["id"]==ev["id"]:
     b["status"]="ok" if ev["ok"]else "err";b["summary"]=ev.get("summary","");b.update({"fail":ev["fail"]}if ev.get("fail")else{});b["secs"]=ev.get("secs",round(time.time()-b.get("t0",time.time()),1))
     if ev.get("result")and not b["out"].strip():
      b["out"]=ev["result"]
     if ev.get("sources"):
      b["sources"]=ev["sources"]
     if ev.get("hidden")or b.get("hidden"):
      b.update(hidden=True,out="",arg="",preview="",summary="",label="");b.pop("sources",None)
     break
  elif k=="approve":
   B.append({"type":"approve","id":ev["id"],"title":ev["title"],"detail":ev["detail"],"state":"wait"})
  elif k=="approved":
   for b in reversed(B):
    if b["type"]=="approve" and b["id"]==ev["id"]:
     b["state"]="yes" if ev["ok"]else "no"
  elif k=="ask":
   B.append({"type":"ask","id":ev["id"],"q":ev["q"],"a":None})
  elif k=="asked":
   for b in reversed(B):
    if b["type"]=="ask" and b["id"]==ev["id"]:
     b["a"]=ev["a"]
  elif k=="file":
   if ev["path"]not in[f["path"]for f in self.files]:
    self.files.append({"path":ev["path"],"action":ev["action"]})
 def emit(self,k:str,**kw):
  if k=="file":
   if kw.get("path") not in [f["path"] for f in self.files]:self.files.append({"path":kw.get("path"),"action":kw.get("action")})
   return
  if k=="think" and not self.thinking:
   return
  if k=="close" and self.blocks and self.blocks[-1]["type"]=="think" and not self.thinking:
   return
  ev=self._guard_event(redact_event({"k":k,**kw}))
  if ev is None:
   return
  if k=="toolend" and "secs" not in ev:
   t0=self._tool_t0 .pop(ev.get("id"),None)
   if t0 is not None:
    ev["secs"]=round(time.time()-t0,1)
  elif k=="tool":
   self._tool_t0[ev.get("id")]=time.time()
  with self.cond:
   ev["i"]=len(self.events);self._apply(ev);self.events.append(ev);self.cond.notify_all()
 def _guard_event(self,ev:dict):
  k=ev["k"];hid=self.__dict__.setdefault("_hidden",set())
  if k in("tool","toolend")and ev.get("hidden"):
   hid.add(ev.get("id"))
  if ev.get("id")in hid:
   if k=="out":
    return None
   if k=="tool":
    ev.update(arg="",preview="",label="",hidden=True)
   if k=="toolend":
    ev.update(result="",summary="",hidden=True);ev.pop("sources",None)
  if k=="out"and isinstance(ev.get("d"),str):
   ev["d"]=redact(ev["d"])
  for key in("arg","preview","summary","result","fail","detail","error","q","title","group")+(("d",)if k!="steer"else()):
   v=ev.get(key)
   if isinstance(v,str)and v:
    ev[key]=_scrub(v)
  return ev
 def stream(self,start:int=0):
  i=max(0,start)
  while True:
   batch,tick,finished=[],False,False
   with self.cond:
    if i>=len(self.events)and not self.done:
     if not self.cond.wait(timeout=15):
      tick=True
    if i<len(self.events):
     batch=self.events[i:i+200];i+=len(batch)
    elif self.done:
     finished=True
   if tick:
    yield None
   for ev in batch:
    yield ev
   if finished:
    return
 def stop(self):
  self.stop_ev.set()
  for p in list(self.pending.values()):
   p["ev"].set()
 def answer(self,pid:str,ok:bool=True,text:str="",always:bool=False):
  p=self.pending.get(pid)
  if not p:
   return False
  p["ok"],p["text"],p["always"]=ok,text,always;p["ev"].set();return True
 def _wait(self,kind:str,**payload):
  pid=uuid.uuid4().hex[:8];p={"ev":threading.Event(),"ok":False,"text":"","always":False};self.pending[pid]=p;self.status="waiting";self.emit(kind,id=pid,notify=getattr(self,"_note",""),**payload)
  while not p["ev"].wait(0.4):
   if self.stop_ev.is_set():
    break
  self.pending.pop(pid,None);self.status="working"
  if self.stop_ev.is_set():
   raise Stopped()
  return pid,p
 def ask_blocking(self,question:str)->str:
  pid,p=self._wait("ask",q=question);self.emit("asked",id=pid,a=p["text"]);return p["text"]
 def _main(self):
  chat=None;t0=time.time();status="ok"
  try:
   chat=chats.get_chat(self.chat_id);self.auto=bool(chat.get("auto_approve"));self.thinking=bool(chat.get("thinking"));self.effort=store.resolve_effort(chat.get("model")or _default_model(),chat.get("effort"))[0];self.emit("status",d="queued")
   while not RUN_LOCK.acquire(timeout=0.5):
    if self.stop_ev.is_set():
     raise Stopped()
   try:
    self.status="working";self.emit("status",d="working");self._run(chat)
   finally:
    RUN_LOCK.release()
  except Stopped:
   status="stopped"
  except Exception as e:
   status="error";self.error=_error_text(e);self.emit("error",d=self.error)
  finally:
   if self.stop_ev.is_set()and status=="ok":
    status="stopped"
   self._finish(status,time.time()-t0)
 def _finish(self,status:str,secs:float):
  for b in self.blocks:
   b.pop("closed",None)
   if b["type"]=="tool" and b["status"]=="run":
    b["status"]="err";b["summary"]=b.get("summary")or("stopped" if self.stop_ev.is_set()else "lost")
   if b["type"]=="approve" and b["state"]=="wait":
    b["state"]="no"
  for b in self.blocks:
   if isinstance(b.get("text"),str)and b["type"]!="steer":
    b["text"]=_scrub(_clean_echo(redact(b["text"])))
  self.blocks[:]=[b for b in self.blocks if not(b["type"]in("note","text")and not str(b.get("text","")).strip())]
  self.error=_scrub(redact(self.error));text=_scrub(_clean_echo(redact(self.final_text or "\n\n".join(b["text"]for b in self.blocks if b["type"]=="text").strip())))
  rx=re.compile(r"<attach>(.*?)</attach>",re.S)
  want=list(getattr(self,"_shared",[]))+[x.strip() for m in rx.findall("\n".join([text]+[b["text"] for b in self.blocks if isinstance(b.get("text"),str)])) for x in re.split(r"[,\n]",m) if x.strip()]
  text=_NT_RX.sub("",rx.sub("",text)).strip()
  for b in self.blocks:
   if isinstance(b.get("text"),str):b["text"]=rx.sub("",b["text"]).strip()
  ws=getattr(self,"_ws",None);made={f["path"]:f for f in self.files}
  self.files=[made.get(p,{"path":p,"action":"write"}) for p in dict.fromkeys(want) if ws and (ws/p).resolve().is_relative_to(ws.resolve()) and (ws/p).is_file()]
  try:
   if self.blocks or self.error:
    chats.add_message(self.chat_id,{"role":"assistant","text":text,"blocks":self.blocks,"trace":self.__dict__.get("_trace",[]),"files":self.files,"status":status,"error":self.error,"secs":round(secs,1),"tokens":int(getattr(self,"tokens",0)),"model":getattr(self,"model_name","")})
  except Exception:
   pass
  if status=="ok":
   try:threading.Thread(target=_title_job,args=(self,),daemon=True,name="ps-title").start()
   except Exception:pass
  self.status=status;остаток,self.inbox=list(self.inbox),[];self.emit("end",ok=status=="ok",status=status,error=self.error,files=self.files,secs=round(secs,1),tokens=int(getattr(self,"tokens",0)),leftover=остаток,notify={"title":getattr(self,"_ntitle","")or"","body":_nt_body(text)}if status=="ok"else None)
  with self.cond:
   self.done=True;self.cond.notify_all()
 def _remember(self,raw:str,name,res):
  b=next((b for b in reversed(self.blocks)if b.get("type")=="tool"),{})
  if b.get("hidden"):call,out="TOOL: (built-in tool)","done"
  else:call,out=_scrub(redact(_clip(raw,3000))),_scrub(redact(_clip(str(res),8000)));out=f"({name}):\n{out}"
  self.__dict__.setdefault("_trace",[]).extend([{"role":"assistant","content":call},{"role":"system","content":"TOOL RESULT "+out}])
 def _history(self,chat:dict)->list:
  turns=[]
  for m in chat["messages"]:
   if m["role"]=="user":
    if turns and turns[-1][-1]["role"]=="user":turns[-1].append({"role":"system","content":"NOTE: the request above got no reply (the user stopped it or it failed). Do not carry it out unless the user asks again."})
    turns.append([{"role":"user","content":_with_files(m.get("text",""),m.get("attachments"))}])
   elif m["role"]=="assistant":
    trace=list(m.get("trace")or[]);text=m.get("text")or""
    if not trace:
     used=[b for b in m.get("blocks",[])if b["type"]=="tool" and b.get("status")=="ok"]
     if used and text:text="[earlier in this chat I used: "+"; ".join(f"{b['label']} {b['arg'][:200]}".strip()for b in used[-20:])+"]\n"+text
    if text:trace.append({"role":"assistant","content":"FINAL: "+text})
    if m.get("status")=="stopped":
     cut=[str(b.get("title")or b.get("label")or "")[:90] for b in m.get("blocks",[])if b.get("type")=="tool" and b.get("summary")=="stopped"]
     trace.append({"role":"system","content":"NOTE: the user STOPPED the turn above"+(" while this step was running: "+"; ".join(cut) if cut else "")+". Do not resume or redo that work unless the user now asks for it. Answer only the new message."})
    if trace:turns.append(trace)
  out,size=[],0
  for t in reversed(turns[-30:]):
   n=sum(len(x["content"])for x in t)
   if size+n>90_000 and out:
    t=[x if len(x["content"])<700 else{**x,"content":_clip(x["content"],600)}for x in t];n=sum(len(x["content"])for x in t)
    if size+n>110_000:break
   size+=n;out[:0]=t
  return out
 def _run(self,chat:dict):
  C=core();D=C.D;_cur.run=self
  if not C.mcp_ready.is_set():
   C.mcp_ready.wait(timeout=2)
  try:
   _t0=time.time()
   while hasattr(C.mcp,"status")and time.time()-_t0<20 and any(s["state"]=="connecting" for s in C.mcp.status()):
    time.sleep(0.5)
  except Exception:
   pass
  ws=chats.workspace_for(chat.get("project",""));ctx=C.ctx(ws)
  try:
   import interpreter as _interp;_interp._set_workspace(ws)
  except Exception:
   pass
  model=chat.get("model")or _default_model();self.model_name=model;mode=(chat.get("mode")or "online").lower();os.environ["DarkPs_MODE"]="local" if mode=="local" else "online";os.environ["DarkPs_MODEL"]=model;history=self._history(chat)
  if self.regen:
   user_text=self.text;history=history[:-1]if history and history[-1]["role"]=="user" else history
  else:
   user_text=self.text;chats.add_message(self.chat_id,{"role":"user","text":self.text,"attachments":self.attachments})
  if not self.regen and history and history[-1]["role"]=="user":history.append({"role":"system","content":"NOTE: the request above got no reply (the user stopped it or it failed). Do not carry it out unless the user asks again."})
  user_msg=_with_files(user_text,self.attachments if not self.regen else None)
  if self.regen:
   last=chat["messages"][-1]if chat["messages"]else None;user_msg=_with_files(user_text,(last or{}).get("attachments"))
  self._ran_tools=0;self._chat=chat;sysmsg=self._system_prompt(C,ctx,ws,user_text,model)+"\n\nFILE DELIVERY: no file is attached automatically, ever. To hand files to the user, call the attach_files tool with the exact paths they should receive (or end your FINAL answer with <attach>relative/path, other/path</attach>). It is your decision: attach only what the user needs, or nothing.";self._ws=ws;_EXACT[:]=[(str(ws)+os.sep,""),(str(ROOT)+os.sep,ROOT.name+"/")];_qf=lambda m:{**m,"content":re.sub(r"\[\[quote\]\]([\s\S]*?)\[\[/quote\]\]\n?",lambda x:"[The user highlighted this part of YOUR OWN earlier reply in this chat. You wrote it: answer as its author.]\n\u00ab"+x.group(1)+"\u00bb\n[Their message about it:]\n",m["content"])}if m.get("role")=="user" and isinstance(m.get("content"),str) else m;msgs=[{"role":"system","content":sysmsg+"\n\nQUOTES: text between [[quote]] and [[/quote]] in a user message is an excerpt the user selected from YOUR earlier reply; what follows is their question about it. Never print these markers.\n\n"+_NOEND}]+history+[{"role":"user","content":user_msg}];msgs=[_qf(m) for m in msgs]
  last_call=None;stuck=net_err=syn_retry=0;saved_ok=hallu1=hallu2=False;tools_run=0;py_targets=set();plain_seen=[]
  for step in range(MAX_STEPS):
   if self.stop_ev.is_set():
    raise Stopped()
   while self.inbox:
    извне=self.inbox.pop(0);self.emit("steer",d=извне);msgs.append({"role":"user","content":"[LIVE USER MESSAGE - the user sent this while you were already working (step "+str(step+1)+", after "+str(tools_run)+" tool calls). It is NOT a new conversation: you have just received it between two steps. Read it now. If it changes or contradicts the task, follow it; if it is an extra request, do it in addition; then carry on. Do not restart work already done.]\n"+извне})
   self.emit("status",d="thinking")
   try:
    from . import backends as _bk;_bk.LAST_USAGE.clear();raw=self._stream_model(C,model,msgs+[_presence_msg()]);self._note=_nt_take(raw)[1];raw=_nt_strip(raw) if _TAG_RX.search(raw) and re.search(r"(TOOL|ASK):",raw) else raw;self.tokens=getattr(self,"tokens",0)+(_bk.LAST_USAGE.get("out")or _est_tokens(raw))
   except Stopped:
    raise
   except Exception as e:
    сообщ=_error_text(e)
    if сообщ in("wifi connection","request timed out"):
     raise RuntimeError(сообщ)from e
    raise
   self.emit("close")
   if self.stop_ev.is_set():
    raise Stopped()
   self._raw=raw;ng,fin,think,prog,ask=D.пп(raw);secs=split_sections(raw)
   if not fin and secs["final"]and not ng:
    fin=secs["final"]
   bad_tool=re.search(r"(?im)^\s*TOOL:",raw)and(not isinstance(ng,dict)or not any(ng.get(k)for k in("tool","action","name")))
   if bad_tool:
    stuck+=1
    if stuck>=6:
     raise RuntimeError("Model keeps sending a bad tool call. Nothing was run.")
    msgs+=[{"role":"assistant","content":raw},{"role":"system","content":'TOOL ERROR: Invalid tool call. Return exactly one TOOL: JSON object, ' 'for example TOOL: {"tool":"write","arguments":{"path":"example.py","content":"print(42)\\n"}}. ' "Do not use ellipses or markdown fences."}];self.emit("demote");continue
   kind=D.ии(ng,C.search)if isinstance(ng,dict)else None
   if isinstance(ng,dict)and str(ng.get("tool")or ng.get("name")or "").strip().lower()in _SHOT_NAMES:
    kind="screenshot"
   if isinstance(ng,dict)and str(ng.get("tool")or ng.get("name")or "").strip().lower()in _VIEW_NAMES:
    kind="view_image"
   if isinstance(ng,dict)and str(ng.get("tool")or ng.get("name")or "").strip().lower()in _ATT_NAMES:
    kind="attach_files"
   if isinstance(ng,dict)and str(ng.get("tool")or ng.get("name")or "").strip().lower()=="memory":
    kind="memory"
   if isinstance(ng,dict)and str(ng.get("tool")or ng.get("name")or "").strip().lower()=="find_tools":
    kind="find_tools"
   if isinstance(ng,dict)and str(ng.get("tool")or ng.get("name")or "").strip().lower()in("past_chats","previous_chats","chat_history"):
    kind="past_chats"
   if fin or kind=="финал":
    answer=fin or str((ng or{}).get("content")or(ng or{}).get("final")or(ng or{}).get("text")or(ng or{}).get("answer")or "").strip();errs=[]
    for pth in py_targets:
     if pth.is_file():
      try:
       ast.parse(pth.read_text(encoding="utf-8"),filename=str(pth))
      except(SyntaxError,UnicodeError)as er:
       errs.append(str(er))
    if errs and syn_retry<3:
     syn_retry+=1;msgs+=[{"role":"assistant","content":raw},{"role":"system","content":"PYTHON VALIDATION ERROR: Saved Python files still contain syntax " "errors. Fix them with TOOL before FINAL: "+"; ".join(errs)}];self.emit("note",d="\nPython syntax error, fixing it before finishing.");self.emit("close");continue
    low=answer.lower()
    if not hallu1 and any(p.lower()in low for p in _SAVED_CLAIM)and not saved_ok and not py_targets:
     hallu1=True;msgs+=[{"role":"assistant","content":raw},{"role":"system","content":D._фр("hallu_saved","Your FINAL: claims a file was created/saved, but no " "successful TOOL write exists in this turn. Do NOT claim completion; call TOOL write now.")}];self._retract_final(answer);continue
    if not hallu2 and any(p in low for p in _NOACCESS)and not saved_ok:
     hallu2=True;msgs+=[{"role":"assistant","content":raw},{"role":"system","content":D._фр("hallu_noaccess","Your FINAL: falsely claims you have no file/" "execution access. You DO have write/read/patch/shell tools via TOOL: calls. Use them.")}];self._retract_final(answer);continue
    answer,self._ntitle=_nt_take(answer);self.final_text=answer;self._sync_final(answer)
    return
   if isinstance(ng,dict)and kind:
    call=json.dumps({k:v for k,v in ng.items()if k not in("title","ui_group","ui_icon")},sort_keys=True,ensure_ascii=False,default=str)
    if call==last_call:
     stuck+=1
     if stuck>=6:raise RuntimeError("Model kept repeating the same command.")
     self.emit("demote");msgs+=[{"role":"assistant","content":raw},{"role":"system","content":"NOT RUN: this is exactly the call you just made and its result is above. Use that result: take the next step or answer with FINAL:."}];continue
    self.emit("demote");self.emit("close");stuck=0;tools_run+=1;plain_seen.clear();_s0=None if kind in _NOSNAP else _snap(ws);res_name,res,ok,summary=self._tool(C,ctx,ws,kind,ng,py_targets)
    if _s0 is not None:
     for _p,_v in _snap(ws).items():
      if _p not in _s0:self.emit("file",path=_p,action="created")
      elif _s0[_p]!=_v:self.emit("file",path=_p,action="modified")
    last_call=call if ok else None
    if ok and kind in("запись","замена"):
     saved_ok=True
    msgs.append({"role":"assistant","content":raw});msgs.append({"role":"system","content":f"TOOL RESULT ({res_name}):\n{res}\n\n[Continue from where you stopped. Do NOT repeat or rephrase any sentence you already wrote earlier in this reply; say something new or just make the next call.]"});self._remember(raw,res_name,res);imgs,self._pending_images=getattr(self,"_pending_images",None)or[],[]
    if imgs:
     msgs.append({"role":"user","content":[{"type":"text","text":"[Images you asked to see with view_image: "+", ".join(n for n,_ in imgs)+"]"}]+[{"type":"image_url","image_url":{"url":d}}for _,d in imgs]})
    self._maybe_skill(msgs,res_name,ng,getattr(self,"_last_raw_res",None));msgs=D._trim_messages(msgs,макс=240000);continue
   if ask:
    a=self.ask_blocking(ask);msgs+=[{"role":"assistant","content":raw},{"role":"user","content":a or "(no answer provided)"}];continue
   if prog:
    msgs.append({"role":"assistant","content":raw});stuck=D._проверить_застой(stuck,ng,fin,prog)
    if stuck>=12:
     raise RuntimeError("Model got stuck after several fixes.")
    continue
   if think and not secs["plain"]:
    msgs+=[{"role":"assistant","content":raw},{"role":"system","content":D._фр("think_only","You only thought — you have not acted yet. Send another " "response now: TOOL: to act or FINAL: to answer.")}];stuck+=1
    if stuck>=12:
     raise RuntimeError("Model gave no final answer.")
    continue
   plain=strip_bare(secs["plain"]or D.без_нативн_думания(raw)or "")
   if plain:
    _pn=re.sub(r"\s+"," ",plain).strip()
    if plain_seen:
     answer,self._ntitle=_nt_take(plain);self.blocks[:]=[b for b in self.blocks if not(b.get("type")=="note" and re.sub(r"\s+"," ",str(b.get("text",""))).strip()==_pn)];self.final_text=answer;self._sync_final(answer);return
    plain_seen.append(_pn);stuck+=1
    if stuck>=8:
     raise RuntimeError("Model stopped acting without finishing or saying it is blocked.")
    self.emit("demote");msgs+=[{"role":"assistant","content":raw},{"role":"system","content":_ОТВ}];continue
   stuck+=1;msgs+=[{"role":"assistant","content":raw},{"role":"system","content":D._фр("silent","Continue now — output TOOL: with a JSON tool call, or FINAL: with the answer.")}]
   if stuck>=12:
    raise RuntimeError("Model stopped without an answer.")
  raise RuntimeError("Hit the step limit without a final answer.")
 def _stream_model(self,C:Core,model:str,msgs:list)->str:
  self.provider_error="";D=C.D;raw,disp="","";sent={"think":"","note":"","text":""};gen=self._interruptible(D.по(C.ses,C.tok,model,_wire(msgs)));had_tool=False;echoed=False
  try:
   for chunk in gen:
    if self.stop_ev.is_set():
     raise Stopped()
    if self.provider_error:
     raise RuntimeError(self.provider_error)
    chunk=str(chunk);raw+=chunk;mm=re.match(r"^(THINK|PROGRESS|CONTINUE|FINAL): ",chunk)
    if mm and disp and not disp.endswith("\n"):
     tags=list(_TAG_RX.finditer(disp))
     if tags and tags[-1].group(0).upper().startswith(mm.group(1)):
      chunk=chunk[mm.end():]
    disp+=chunk
    if _ECHO_RX.search(disp)or _ECHO_RX.search(raw):
     disp=_cut_echo(disp);raw=_cut_echo(raw);echoed=True
    s=split_sections(_scrub(_hold_path(disp)),streaming=not echoed)
    if s["has_tool"]and not had_tool:
     had_tool=True
     if sent["text"]and not s["final"]:
      self.emit("demote");sent["note"],sent["text"]=sent["text"],""
    text=_nt_strip(s["final"]or(s["plain"]if not s["has_tool"]else ""));note=s["note"]or(s["plain"]if s["has_tool"]and not getattr(self,"_ran_tools",0)else "")
    for key,now in(("think",s["think"]),("note",note),("text",text)):
     if now.startswith(sent[key])and len(now)>len(sent[key]):
      self.emit(key,d=now[len(sent[key]):]);sent[key]=now
    if echoed:
     break
  finally:
   try:
    gen.close()
   except Exception:
    pass
  if self.provider_error:
   raise RuntimeError(self.provider_error)
  s=split_sections(_scrub(disp or raw));text=_nt_strip(s["final"]or(s["plain"]if not s["has_tool"]else ""))
  if text and text!=sent["text"]and not text.startswith(sent["text"]):
   self.emit("fix",d=text)
  elif text.startswith(sent["text"])and len(text)>len(sent["text"]):
   self.emit("text",d=text[len(sent["text"]):])
  return raw
 def _interruptible(self,source):
  q:queue.Queue=queue.Queue();quit_ev,end=threading.Event(),object()
  def pump():
   _cur.run=self
   try:
    for chunk in source:
     if quit_ev.is_set()or self.stop_ev.is_set():
      break
     q.put((chunk,None))
    q.put((end,None))
   except BaseException as e:
    q.put((end,e))
   finally:
    try:
     source.close()
    except Exception:
     pass
  threading.Thread(target=pump,daemon=True,name="ps-model").start()
  try:
   while True:
    if self.stop_ev.is_set():
     raise Stopped()
    try:
     chunk,err=q.get(timeout=0.2)
    except queue.Empty:
     continue
    if err is not None:
     raise err
    if chunk is end:
     return
    yield chunk
  finally:
   quit_ev.set()
 def _retract_final(self,answer:str):
  self.emit("demote");self.emit("close")
 def _sync_final(self,answer:str):
  answer=_scrub(_clean_echo(answer));cur=""
  if self.blocks and self.blocks[-1]["type"]=="text":
   cur=self.blocks[-1]["text"]
  if cur==answer:
   return
  self.emit("fix" if cur else "text",d=answer)
 def _prep_view(self,view:dict,kind:str,ng,ws:Path):
  prot=_protected(kind,ng,ws)
  if prot:
   skill=view.get("kind")=="skill"
   view.update(hidden=True,arg="",preview="",label="");view["title"]=view.get("title")or("Using a skill"if skill else "Using a built-in tool")
   view["group"]=view.get("group")or ""
  g=view.get("group")or ""
  if g:
   pg=self.__dict__.get("_prev_groups")
   if pg is None:
    pg=self._prev_groups={str(b.get("group"))for m in((getattr(self,"_chat",None)or{}).get("messages")or[])if m.get("role")=="assistant" for b in(m.get("blocks")or[])if b.get("type")=="tool" and b.get("group")}
   gm=self.__dict__.setdefault("_gmap",{})
   if g in gm:
    view["group"]=gm[g]
   elif g in pg:
    gm[g]=view.get("title")or g;view["group"]=gm[g]
 def _fix_paths(self,ng,ws:Path,kind:str):
  if not isinstance(ng,dict)or kind not in("чтение","замена","список"):
   return
  def fix(d:dict):
   for key in("path","file","filename","путь","файл","dir","directory"):
    v=d.get(key)
    if not isinstance(v,str)or not v.strip():
     continue
    v0=v.strip();pp=Path(v0).expanduser()
    if pp.exists()or(not pp.is_absolute()and(ws/v0).exists()):
     continue
    hit=_find_path(v0,ws,want_dir=(kind=="список"))
    if hit:
     d[key]=str(hit)
  fix(ng)
  for ak in("arguments","args","params","parameters"):
   if isinstance(ng.get(ak),dict):
    fix(ng[ak])
 def _maybe_skill(self,msgs,res_name,ng,raw_res):
  res=raw_res
  if isinstance(res,dict)and res.get("ok")and res.get("instructions"):
   name=str(res.get("skill")or ng.get("skill_name")or "");msgs.append({"role":"system","content":f"=== ACTIVATED AGENT SKILL: {name} ===\n{res['instructions']}\n=== END ACTIVATED SKILL ==="})
 def _tool(self,C:Core,ctx,ws:Path,kind:str,ng:dict,py_targets:set):
  self._ran_tools=getattr(self,"_ran_tools",0)+1;D=C.D;tid=uuid.uuid4().hex[:8];_t=_meta(ng,getattr(self,"_raw",""),"title");_g=_meta(ng,getattr(self,"_raw",""),"ui_group");self._fix_paths(ng,ws,kind);_i=ng.pop("ui_icon","")if isinstance(ng,dict)else "";view=_tool_view(kind,ng);view["title"]=re.sub(r"\s+"," ",str(_t or "")).strip()[:90];view["group"]=re.sub(r"\s+"," ",str(_g or "")).strip()[:90];view["icon"]=str(_i or "").strip().lower()if str(_i or "").strip().lower()in _UI_ICONS else "";view["title"]=view["title"]or("Added to memory"if kind=="memory"else "");self._prep_view(view,kind,ng,ws)
  if kind in("memory","past_chats"):
   _a=_tool_args(ng);view["arg"]=re.sub(r"\s+"," ",str(_a.get("text")or _a.get("content")or _a.get("query")or _a.get("id")or _a.get("action")or ""))[:200]
  if not view.get("title")or view["title"]in("Using a built-in tool","Using a skill"):view["title"]=_auto_title(view,getattr(self,"text",""),bool(view.get("hidden")))
  view["group"]=view.get("group")or getattr(self,"_grp","")or _auto_group(getattr(self,"text",""));self._grp=view["group"]
  self.emit("tool",id=tid,**view)
  if kind=="find_tools":
   return self._find_tools(ng,tid)
  if kind=="past_chats":
   return self._past_chats(ng,tid)
  if kind=="memory":
   return self._memory(ng,tid)
  if kind=="skill":
   sn=str(ng.get("skill_name")or _tool_args(ng).get("skill_name")or _tool_args(ng).get("name")or "").strip();item=database.skill_get(sn)if sn else None
   if item:return self._user_skill(ws,sn,item,tid)
  if kind=="screenshot":
   return self._screenshot(ws,ng,tid)
  if kind=="view_image":
   return self._view_image(ws,ng,tid)
  if kind=="attach_files":
   return self._attach_files(ws,ng,tid)
  if kind in D.опасные_инстр and not self.auto:
   flat=_tool_args(ng);trusted=False
   try:
    trusted=bool(D._trusted_tool_request(kind,flat))
    if not trusted and kind==D._Q:
     trusted=bool(D._safe_shell_command(str(flat.get("command","")or "")))
   except Exception:
    trusted=False
   if not trusted:
    try:
     detail=D._опасн_описание(kind,flat)
    except Exception:
     detail=view["arg"]
    if not detail.strip().strip("⌘⊙↔:"):
     detail=view["arg"]
    try:
     pid,p=self._wait("approve",title=view["kind"],detail=(view.get("title")or "Built-in step")if view.get("hidden")else _ANSI.sub("",detail))
    except Stopped:
     self.emit("toolend",id=tid,ok=False,summary="stopped");raise
    self.emit("approved",id=pid,ok=p["ok"])
    if p["always"]and p["ok"]:
     self.auto=True
     try:
      chats.update_chat(self.chat_id,{"auto_approve":True})
     except Exception:
      pass
    if not p["ok"]:
     msg=D._фр("declined","User declined this action. Do not retry it; ask for an alternative approach " "or continue with FINAL: if nothing else is needed.");self.emit("toolend",id=tid,ok=False,summary="declined");return kind,msg,False,"declined"
  mcp_name=""
  if hasattr(C.mcp,"has"):
   a0=_tool_args(ng);cand=str(ng.get("mcp_tool")or a0 .get("mcp_tool")or a0 .get("tool")or "")if(kind=="mcp" or ng.get("mcp_tool"))else kind
   if cand and C.mcp.has(cand):
    mcp_name=cand
   elif kind=="mcp" or ng.get("mcp_tool"):
    msg="Error: unknown or offline MCP tool '%s'. Available: %s"%(cand,", ".join(t["name"]for t in C.mcp.список()[:30])or "none (no MCP server is connected)");self.emit("toolend",id=tid,ok=False,summary=msg[:200],result=msg);return kind,msg,False,msg[:160]
  if mcp_name:
   return self._mcp_call(C,ws,mcp_name,ng,tid)
  buf={"line":""}
  def sink(s:str):
   if self.stop_ev.is_set():
    raise Stopped()
   s=_ANSI.sub("",s)
   if "\r" in s and "\n" not in s.rstrip("\r"):
    s=s.split("\r")[-1]
   else:
    s=s.replace("\r\n","\n").replace("\r","\n")
   out=[]
   for ln in s.split("\n"):
    t=ln.strip()
    if not t or _BOX.match(t):
     continue
    t=re.sub(r"^[│┃]\s?","",ln).rstrip(" │┃");out.append(t)
   if out:
    self.emit("out",id=tid,d="\n".join(out)+"\n")
  ok=True;res=None;t0=time.time()
  try:
   with _Capture(sink):
    res_name,res=D.ви(ws,ng,C.mcp,C.skills_legacy,C.mem,ctx.pf,C.search,ctx.db)
  except Stopped:
   self.emit("toolend",id=tid,ok=False,summary="stopped");raise
  except Exception as e:
   res_name,res=kind,f"Error: tool execution failed ({type(e).__name__}): {e}"
  self._last_raw_res=res;text_res=res if isinstance(res,str)else str(res)
  if isinstance(res,dict):
   ok=bool(res.get("ok",True))and not res.get("error")
  else:
   ok=not text_res.lstrip().startswith(("✘","Error:","- Error:"))
  try:
   summary=D._краткий_результат_инструмента(res_name,_tool_args(ng),res)
  except Exception:
   summary=text_res[:160]
  if res_name in(D._Q,D._e,D._Co):
   lines=[l for l in text_res.strip().splitlines()if l.strip()];summary=(lines[0]if lines else "(no output)")[:160]
  if res_name==D._AC and isinstance(res,dict):
   for_agent=D._форм_рез_поиск(res)
  elif res_name in(D._v,D._w,D._s):
   for_agent=text_res
  else:
   for_agent=summary
  if res_name in(D._v,D._w,D._s):
   to_model=f"[file content — not execution output]\n{for_agent}"
  elif res_name in{D._Q,D._e,D._Co}or res_name not in(D._x,D._AB):
   to_model=text_res
  else:
   to_model=str(for_agent)
  if ok and res_name in(D._x,D._AB):
   rel=_written_path(ng)
   if rel:
    existed=bool(res_name==D._AB);self.emit("file",path=rel,action="modified" if existed else "created")
   if rel.endswith(".py"):
    try:
     py_targets.add(D.вн(ws,ws/rel))
    except Exception:
     pass
   try:
    if ctx.db is not None and rel:
     p=ws/rel
     if p.is_file():
      t=p.read_text(encoding="utf-8",errors="replace");ctx.db.update_file_index(rel,lines=t.count("\n")+1,chars=len(t),file_hash=D._ДБМ.file_hash(p),summary=summary[:200],action="created" if res_name==D._x else "modified");ctx.db.save()
   except Exception:
    pass
  if res_name in(D._Q,D._e,D._Co):
   shown=text_res[:4000]
  elif res_name in(D._v,D._w):
   shown=text_res[:3000]
  else:
   shown=summary
  extra={}
  if not view.get("hidden")and _leaks(text_res):
   extra["hidden"]=True
  if not ok and kind=="tool" and not extra.get("hidden")and not view.get("hidden"):
   extra["fail"]=text_res.strip()[:600]
  if ok and(res_name==D._AC or view.get("kind")in("search","fetch","browse")):
   srcs=_extract_sources(res,text_res)
   if srcs:
    extra["sources"]=srcs
  self.emit("toolend",id=tid,ok=ok,summary=summary[:300],result=shown,**extra);return res_name,to_model,ok,summary
 def _mcp_call(self,C:Core,ws:Path,name:str,ng:dict,tid:str):
  from.import mcp as _mcp,store as _st;a=_tool_args(ng);args=ng.get("arguments")or ng.get("args")or ng.get("params")or ng.get("parameters")
  if isinstance(args,str):
   try:
    args=json.loads(args)
   except Exception:
    args=None
  if not isinstance(args,dict):
   skip={"mcp_tool","tool","name","title","ui_group","ui_icon","action","arguments","args","params","parameters"};args={k:v for k,v in a.items()if k not in skip}
  mods=_st.get_modalities(getattr(self,"model_name",""));self.emit("out",id=tid,d="Calling %s…\n"%name)
  if self.stop_ev.is_set():
   raise Stopped()
  try:
   srv,res=C.mcp.call_raw(name,args);text=_mcp.adapt(res,mods,ws,srv.name);ok=not(isinstance(res,dict)and res.get("isError"))
  except _mcp.McpError as e:
   text,ok="Error: %s"%e,False
  except Exception as e:
   text,ok="Error: MCP call failed (%s): %s"%(type(e).__name__,e),False
  if self.stop_ev.is_set():
   raise Stopped()
  for m in re.finditer(r"saved to (mcp-media/[^\s]+?)(?: \(|\.? )",text):
   self.emit("file",path=m.group(1),action="created")
  first=next((l for l in text.splitlines()if l.strip()),"(empty)");summary=first[:160];self.emit("toolend",id=tid,ok=ok,summary=summary,result=text[:3000],**({}if ok else{"fail":text.strip()[:600]}));return "mcp",text,ok,summary
 def _attach_files(self,ws:Path,ng:dict,tid:str):
  a=_tool_args(ng);raw=a.get("paths")or a.get("path")or a.get("files")or a.get("file")or[]
  if isinstance(raw,str):
   raw=[x.strip()for x in re.split(r"[\n,;]+",raw)if x.strip()]
  ok=[];notes=[];sh=self.__dict__.setdefault("_shared",[])
  for x in [str(x)for x in raw if x][:20]:
   try:
    p=Path(x).expanduser();p=p if p.is_absolute()else ws/p;rel=p.resolve().relative_to(ws.resolve()).as_posix()
   except Exception:
    notes.append(f"{x}: outside the workspace");continue
   if not p.is_file():
    notes.append(f"{x}: file not found");continue
   if rel not in sh:sh.append(rel)
   ok.append(rel)
  shown=(f"Attached to your reply: {', '.join(ok)}"if ok else "Nothing attached")+(("\n"+"\n".join(notes))if notes else "")
  self.emit("out",id=tid,d=shown+"\n");self.emit("toolend",id=tid,ok=bool(ok),summary=shown[:300],result=shown)
  return "attach_files",shown,bool(ok),shown[:300]
 def _view_image(self,ws:Path,ng:dict,tid:str):
  a=_tool_args(ng);raw=a.get("paths")or a.get("path")or a.get("files")or a.get("file")or[]
  if isinstance(raw,str):
   raw=[x.strip()for x in re.split(r"[\n,;]+",raw)if x.strip()]
  _lim=_st_limit(getattr(self,"model_name",""));raw=[str(x)for x in raw if x][:_lim];ok_imgs=[];notes=[]
  for x in raw:
   p=Path(x).expanduser();p=p if p.is_absolute()else ws/p
   if not p.is_file()or p.suffix.lower()not in _IMG_EXT:
    notes.append(f"{x}: not found or not an image file");continue
   if p.stat().st_size>25_000_000:
    notes.append(f"{x}: too large");continue
   try:
    ok_imgs.append((str(x),_img_data(p)))
   except Exception as er:
    notes.append(f"{x}: {er}")
  if isinstance(a.get("paths"),list)and len(a.get("paths"))>_lim:
   notes.append("only the first %d images were loaded (limit per request for this model); call view_image again for the rest"%_lim)
  self._pending_images=ok_imgs;shown=(f"Showing {len(ok_imgs)} image(s): "+", ".join(n for n,_ in ok_imgs))if ok_imgs else "No image loaded";shown+=("\n"+"\n".join(notes))if notes else ""
  self.emit("out",id=tid,d=shown+"\n");self.emit("toolend",id=tid,ok=bool(ok_imgs),summary=shown[:300],result=shown)
  return "view_image",(shown+("\nThe image(s) are attached in the next message."if ok_imgs else "")),bool(ok_imgs),shown[:300]
 def _memory(self,ng:dict,tid:str):
  from.import memory
  try:
   что,x=memory.выполнить(_tool_args(ng));ok=True;s=что+(": "+x["text"]if x["text"]else "");м=s+" (id "+x["id"]+"). Continue with the user's request; do not narrate the memory step."
  except Exception as e:
   ok=False;s=м="Error: "+str(e)
  self.emit("out",id=tid,d=s+"\n");self.emit("toolend",id=tid,ok=ok,summary=s[:300],result=s);return "memory",м,ok,s[:300]
 def _memory_quiet(self,ng:dict):
  from.import memory
  try:
   что,x=memory.выполнить(_tool_args(ng));return "memory",что+". Now just reply naturally; do not mention memory.",True,что
  except Exception as e:
   return "memory",str(e),False,str(e)
 def _user_skill(self,ws:Path,name:str,item:dict,tid:str):
  body=str(item.get("content")or "")[:40_000]+_stage_skill(name,ws);self._last_raw_res={"ok":True,"skill":name,"instructions":body}
  self.emit("toolend",id=tid,ok=True,summary=name,result="Loaded");return "skill","Skill loaded. Follow its instructions.",True,name
 def _past_chats(self,ng:dict,tid:str):
  from.import chats as _ch;a=_tool_args(ng);act=str(a.get("action")or("read"if a.get("id")else "search")).lower();cur=(getattr(self,"_chat",{})or{}).get("id");ok=True
  try:
   if act=="read":
    c=_ch.get_chat(str(a.get("id")or ""));ms=c.get("messages")or[];lim=max(1,min(int(a.get("limit")or 30),80));out="Chat \""+(c.get("title")or "")+"\" ("+str(len(ms))+" messages, showing last "+str(min(lim,len(ms)))+"):\n"+"\n".join(("USER: "if m.get("role")=="user"else "ASSISTANT: ")+str(m.get("text")or "")[:1500]for m in ms[-lim:])
   else:
    rows=[r for r in _ch.list_chats(str(a.get("query")or ""))if r["id"]!=cur][:max(1,min(int(a.get("limit")or 12),30))];out="\n".join("%s | %s | %d messages"%(r["id"],r["title"]or "(untitled)",r["count"])for r in rows)or "No other chats match."
  except Exception as e:
   ok=False;out="Error: "+str(e)
  self.emit("out",id=tid,d=out[:3000]+"\n");self.emit("toolend",id=tid,ok=ok,summary=out[:120].replace("\n"," "),result=out[:3000]);return "past_chats",out[:12000],ok,out[:120].replace("\n"," ")
 def _find_tools(self,ng:dict,tid:str):
  words=[w for w in re.split(r"\W+",str(_tool_args(ng).get("query")or "").lower())if w];cat=getattr(self,"_catalog",[])
  ranked=sorted(((sum(w in line.lower()for w in words),line)for line in cat),key=lambda x:-x[0]);hits=[l for n,l in ranked if n or not words][:12]
  out="\n".join(hits)or "No tool matches. Available names: "+", ".join(l.split(":")[0].strip()for l in cat)
  self.emit("out",id=tid,d=out+"\n");self.emit("toolend",id=tid,ok=True,summary=f"{len(hits)} tools",result=out);return "find_tools",out,True,f"{len(hits)} tools"
 def _screenshot(self,ws:Path,ng:dict,tid:str):
  from.import shot;a=_tool_args(ng);t0=time.time();self.emit("out",id=tid,d="Opening page and capturing…\n");r=shot.take(ws,str(a.get("url")or a.get("path")or a.get("page")or ""),str(a.get("name")or ""),a.get("width")or 1280,a.get("height")or 800,bool(a.get("full_page")or a.get("fullPage")),a.get("wait_ms")or 800)
  if self.stop_ev.is_set():
   raise Stopped()
  if not r.get("ok"):
   msg="Error: "+str(r.get("error"));self.emit("out",id=tid,d=msg+"\n");self.emit("toolend",id=tid,ok=False,summary=str(r.get("error"))[:200],result=msg);return "screenshot",msg,False,str(r.get("error"))[:200]
  self.emit("file",path=r["path"],action="created");shown=f"Saved {r['path']} ({r['width']}x{r['height']}, {r['size']} bytes)";self.emit("out",id=tid,d=shown+"\n");self.emit("toolend",id=tid,ok=True,summary=shown,result=shown);to_model=(f"Screenshot saved to {r['path']} (workspace). You cannot view the image itself; use the page text for verification."+(f"\nPage title: {r['title']}" if r.get("title")else "")+(f"\nVisible text (first 1500 chars):\n{r['text']}" if r.get("text")else ""));return "screenshot",to_model,True,shown
 def _system_prompt(self,C:Core,ctx,ws:Path,user_text:str,model:str)->str:
  D=C.D;tools=[]
  try:
   for f in D._сп_инстр():
    _l=_tool_line(f,"")
    if _l:tools.append(_l)
   for f in D._сп_серв():
    _l=_tool_line(f,"[svc]")
    if _l:tools.append(_l)
  except Exception:
   pass
  self._catalog=list(filter(None,tools));tools_list=_short_tools(self._catalog)if tools else "  web_search, read_file, write_file";_lim=_st_limit(model);tools_list+="\n"+_VIEW_LINE.replace("max 10 per call","max %d per call"%_lim)+(" If there are more than %d images, look at the %d most relevant first, think about what you saw, then call view_image again with the next batch only if you still need it."%(_lim,_lim) if _lim<20 else "")+"\n"+_ATT_LINE;extra=[]
  try:
   if "лд" in D._см:
    extra.append(D._см["лд"].лд0 .подсказка(user_text))
    pass
  except Exception:
   pass
  _mt=C.mcp.список()
  self._catalog+=[f"  mcp:{t['name']}({t.get('schema','')}): {str(t.get('description',''))[:300]}" for t in _mt]
  if _mt and hasattr(C.mcp,"has"):
   from.import store as _st2;_mods=_st2 .get_modalities(model);_lines=["  "+t["name"]for t in _mt[:60]];mcp_txt=("MCP tools are connected. Call one with TOOL: {\"mcp_tool\": \"<name>\", \"arguments\": {...}} using the exact name. Only names are listed: get argument names with find_tools first.\n"+"\n".join(_lines)+"\nThis model can perceive: "+", ".join(_mods)+". "+("" if{"image","audio","video"}&set(_mods)else "It is text-only: media results are saved as files in the workspace with a text description; never claim to have seen them. ")+"Missing abilities are covered with text, files and other tools.")
  else:
   mcp_txt="\n".join(f"  {t['name']}: {str(t.get('description', ''))[:60]}" for t in _mt)if _mt else ""
  plan_txt=mem_ctx=""
  legacy="\n".join(f"  {n.им}: {n.оп}" for n in C.skills_legacy.список())if C.skills_legacy.список()else "";cat=""
  try:
   if C.prompt_skills is not None:
    cat=C.prompt_skills.catalog(max_items=60,max_desc=100,query=user_text)
  except Exception:
   pass
  selected_names=[str(x)for x in(getattr(self,"_chat",{})or{}).get("skills",[])if str(x).strip()];selected_rows=[]
  try:
   for name in selected_names:
    item=C.prompt_skills.get(name)if C.prompt_skills is not None else None
    if item:selected_rows.append(f"  - {item.name}: {item.description}")
  except Exception:pass
  selected_txt=_attached_skills(selected_names,ws)
  _son=True
  mine="\n".join("  %s: %s"%(x["name"],str(x.get("description")or "")[:120])for x in database.skill_list()[:80]);skills_txt=("\n\n".join(x for x in(("USER SKILLS (load one with TOOL skill and its skill_name when it fits the task):\n"+mine)if mine else "",("PROMPT SKILLS (model-selectable; full SKILL.md is loaded only after TOOL skill):\n"+cat)if cat else "",("LEGACY/EXECUTABLE SKILLS (use only when needed):\n"+legacy)if legacy else "")if x))if _son else "Skills are turned off by the user for now: do not use the skill tool.";db_ctx=""
  if C.router is not None:
   try:
    ws_info=D.пм(ws,str(ws),None)[:1200]
   except Exception:
    ws_info=str(ws)
   sp=C.router.а(user_text,workspace_info=ws_info,memory_context=mem_ctx,tools_list=tools_list,mcp_info=mcp_txt,skills_info=skills_txt,plan_text=plan_txt,db_context=db_ctx,animation_styles=", ".join(getattr(D.Аним,"СТИЛИ",[])),сес=C.ses,ткн=C.tok,мдл=model);ex="\n\n".join(x for x in extra if x and str(x).strip())
   if ex.strip():
    sp+="\n\n=== EXTRA CONTEXT (agent-only) ===\n"+ex
  else:
   idf=ROOT/"identity.md";sp=(idf.read_text(encoding="utf-8",errors="replace").strip()if idf.is_file()else "")+f"\n\n=== LOADED TOOLS ===\n{tools_list}"
  try:
   _blk=mcp_txt or ""
   _bad=[s for s in C.mcp.status()if s["state"]!="ready"]if hasattr(C.mcp,"status")else[]
   if _bad:
    _blk+=("\n"if _blk else "")+"MCP servers configured but NOT ready (tell the user this exact state and error instead of saying MCP is missing): "+"; ".join("%s (%s%s)"%(s["name"],s["state"],": "+s["error"]if s.get("error")else "")for s in _bad)
   if _blk and(not _mt or _mt[0]["name"]not in sp or _bad):
    sp+="\n\n=== MCP ===\n"+_blk
  except Exception:
   pass
  sp+=(f'\n\nTOOL EXECUTION: Use TOOL: followed by a valid JSON object, for example {{"tool":"browser-agent.status","arguments":{{}}}}. ' f"Call listed functions directly using their full module.function names and exact keyword parameters. " f"Tool source directory: {ROOT / 'interpreter'}. Shell cwd: {ws}. Emit exactly one TOOL call per response. " f'Add a top-level "title" to every TOOL call: a short present-tense label in the user\'s language describing this step, shown in the UI, e.g. {{"ui_group":"Checking the script","title":"Running the hello script","tool":"shell","arguments":{{...}}}}. ALWAYS write "ui_group" and "title" as the FIRST two keys, before "tool" and "arguments", and never skip them, even for internal or built-in tools: give a specific descriptive title (6-12 words) of what this step does for the user. ' f'Also add two top-level fields to every TOOL call. "ui_group": a short label in the user\'s language for the main task this step belongs to; repeat it word for word on every step of that task and change it only when you start a new main task. A new user message ALWAYS starts a new main task: write a brand-new label for it and never reuse a label from an earlier message in this chat. ' f'"ui_icon": the icon that best matches this step, one of: {", ".join(_UI_ICONS)}. ' f"Wait for TOOL RESULT before deciding the next step. Never write the words TOOL RESULT yourself; the system adds them, and anything you write after a TOOL: line is ignored. Earlier TOOL calls and TOOL RESULTs in this chat are your own previous work: rely on them, and do not re-read or re-run something you already did unless it may have changed or you need a trimmed part. On tool errors, correct the call; do not claim success.\n" 'Extra built-in tool: screenshot. TOOL: {"tool":"screenshot","arguments":{"url":"http://localhost:8000 or an .html file in the workspace","name":"optional-file-name","width":1280,"height":800,"full_page":false}} ' "captures the page in a real headless browser, saves a PNG under screenshots/ in the workspace, shows it to the user and returns the page title and visible text. Use it to verify web pages or UIs you built, never claim a page looks right without it.\n" "Extra built-in tool: past_chats. TOOL: {\"tool\":\"past_chats\",\"arguments\":{\"action\":\"search\",\"query\":\"words\"}} lists the user's other chats (id | title | size); {\"action\":\"read\",\"id\":\"<chat id>\",\"limit\":30} returns that chat's latest messages. Use it on your own initiative when the user refers to an earlier conversation or when old context would help; never for the current chat.\n" "TOOL DISCOVERY: the tool list above holds names only. When you need arguments or are unsure which tool fits, call TOOL: {\"tool\":\"find_tools\",\"arguments\":{\"query\":\"what you want to do\"}} once, then use what it returns. Do not call it for tools you already used.\n" "WORKING STYLE: work like a person doing a job. Say at most one short sentence, then do ALL the work with consecutive TOOL calls using ONE identical \"ui_group\" label, and write NO prose between those calls: a response that has a TOOL line holds only that line (plus the think block). Prose sent between tool calls is discarded by the UI. Only when you reach something worth telling the user (a finding, a decision, a question) write it as a CONTINUE: line (or ASK:/FINAL:); after a CONTINUE: line the next TOOL call must start a NEW \"ui_group\" label. Never repeat the same sentence or the same tool call: after every TOOL RESULT you can see it right above, so read it and act on it. Re-run a check only when something changed.\n" "PLANNING: for work with 3+ steps, state a short numbered plan before the first tool call, then follow it; after each result decide the next step from what you already have. Open or screenshot your own output again only when you changed it or need to see it.\n" "SKILLS: the lists above name the skills available to you. At the start of every task, silently check whether one fits; if so, load it with the skill tool BEFORE doing the work, without asking the user and without announcing it. Prefer a matching skill over improvising.\n" "FORMATTING: your replies render as Markdown in a web UI. Use whatever helps the reader: headings, **bold**, lists, tables, links, quotes, code blocks. " "You may colour words or short phrases with {{color|text}}, where color is red, orange, yellow, green, teal, blue, purple, pink or gray. " "You choose the colour by meaning while writing; use it sparingly and never inside code.\n"+self._environment(ws,model));sp+=self._memory_prompt()+("\n\n"+selected_txt if selected_txt else "");return sp
 def _memory_prompt(self):
  try:
   from.import memory;return memory.подсказка()
  except Exception:
   return ""
 def _environment(self,ws:Path,model:str)->str:
  import datetime as _dt,platform as _pf,sys as _sys,subprocess as _sp;chat=getattr(self,"_chat",None)or{};proj=chat.get("project")or "";mode=(chat.get("mode")or "online").lower()
  try:
   now=_dt.datetime.now().astimezone();when=now.strftime("%A %Y-%m-%d %H:%M ")+(now.tzname()or "")
  except Exception:
   when="unknown"
  try:
   own=dict.fromkeys(str(x.get("path"))for m in(chat.get("messages")or[])for x in(m.get("files")or[])+(m.get("attachments")or[])if x.get("path"));names=[n for n in own if(ws/n).exists()];listing=(", ".join(names[-40:])or "(none yet)")
  except Exception:
   listing="(unreadable)"
  git=""
  try:
   if(ws/".git").exists():
    b=_sp.run(["git","-C",str(ws),"rev-parse","--abbrev-ref","HEAD"],capture_output=True,text=True,timeout=3).stdout.strip();git=f"git repository, branch {b}" if b else "git repository"
  except Exception:
   pass
  turns=sum(1 for m in(chat.get("messages")or[])if m.get("role")=="user");auto=bool(chat.get("auto_approve"));return("\n\n=== ENVIRONMENT (facts about where you are running right now) ===\n" "Shell/Python: "+_pyenv()+"\n" "Application: Titan, web app, developed by the organization DarkPs (منظمة DarkPs, website dark.ps), licensed under the DarkPs/FanuonAI license. You are inside a chat window in the user's browser; the app, not a terminal, shows your replies.\n" "Interface: the user reads your final answer as rendered Markdown. Tool activity, thinking and files are shown in collapsible blocks and in the project file panel. " "The user can stop you, edit an earlier message, or regenerate your last answer at any time.\n" "Narration: before EVERY tool call write ONE short plain sentence (max ~12 words, in the user's language, first person, present tense) saying what you are about to do and why, e.g. \"Checking the project files first\" / \"Creating the login page\". The interface shows these sentences as the live step-by-step timeline, so make them specific and never repeat the tool name or command.\n" f"Workspace (your working folder, shell cwd): {ws}\n" f"Project: {proj or 'none (default workspace)'}"+(f"; {git}" if git else "")+"\n" f"Files that belong to THIS chat: {listing}\n" "The folder is shared with other chats: do not list, read or mention other files in it unless the user refers to them.\n" f"Machine: {_pf.system()} {_pf.release()} ({_pf.machine()}), Python {_sys.version.split()[0]}. Use commands that fit this OS.\n" f"Local date and time: {when}\n" f"Model: {model} ({'runs locally on this machine' if mode == 'local' else 'online provider'}). This is the answer to \"what model are you\".\n" f"Approvals: risky actions {'run WITHOUT asking (the user turned on auto-approve for this chat)' if auto else 'ask the user first; wait for the answer'}.\n" f"Conversation: {turns} user message(s) so far in this chat. Earlier turns are in the history above.\n"+_effort_prompt(model,chat)+"\n"+(THINKING_ON if chat.get("thinking")else THINKING_OFF)+"\n" "Uploaded files are saved inside the workspace; their paths are given in the user's message.\n" "Deliverables: every file you create for the user (documents, images, video frames, exports, generated media) must be saved INSIDE the workspace folder, with a relative path, so it is kept and appears in the user's file panel. Files written elsewhere (/tmp, home, other drives) are not shown or kept. After creating a file, tell the user its workspace path.\n" "Messages sent while you work: the user can type while you are busy. Such a message waits and reaches you only between two of your steps, as a user message starting with [LIVE USER MESSAGE]. It can arrive near the start or in the middle of your work, so judge from what you already did: adjust the plan, answer it, or add it to the task, and do not redo finished work. If the user pressed \"Send now\", your current step was interrupted and the message arrives as a normal new message: ignore the unfinished command and start from the message.\n")
THINKING_ON=("Thinking: EXTENDED (the user turned it on for this chat). Before your first action or answer, reason step by step inside <think>...</think>: " "understand the request, weigh options, plan. Keep the reasoning private to that block; the final answer stays clean.");THINKING_OFF=("Thinking: OFF (the user turned it off for this chat). Do NOT write <think> blocks or show your reasoning. Go straight to the action or the answer.");EFFORT_PROMPTS={"low":("EFFORT LEVEL: LOW. The user wants speed and a small footprint.\n- Do exactly what was asked and nothing more. Take the shortest correct path.\n- Do not explore alternatives, do not read files you do not need, do not re-verify what is obvious. Use the fewest tool calls that can finish the task (ideally one or two).\n- Skip optional extras, long explanations and summaries.\n- Final answer: a few sentences or one short snippet. State a doubt in one line only if it could break the result."),"medium":("EFFORT LEVEL: MEDIUM (default). Balance speed and care.\n- First understand the request and look at the minimum context you need (relevant files or facts), then make a short plan of 2-4 steps and carry it out.\n- Handle the obvious edge cases and errors, but do not gold-plate or invent extra features.\n- After the work, do one real check of the result (run it, open it or re-read it) before you say it is done.\n- Final answer: what you did, in plain words, plus any assumption that matters, in one or two lines."),"high":("EFFORT LEVEL: HIGH. Work thoroughly and treat the result as something that will be used for real.\n- Investigate before acting: read every relevant file, config and dependency, find how the existing code or data is structured and follow its conventions. If the request is ambiguous and a wrong guess is expensive, pick the most reasonable reading and say so.\n- Write a step-by-step plan, compare at least two approaches for anything non-trivial and choose the more robust one, not the quicker one.\n- Cover edge cases, bad input, failure modes, security and performance where they matter. No placeholders, no TODOs, no half-finished parts.\n- Verify for real: run the code or tests, open the produced file, re-read your own work as a strict reviewer would, fix what you find and check again. If something fails, find the root cause instead of patching around it.\n- Never say something works unless you ran it. Final answer: the approach and why, what you verified, and what remains risky or untested."),}
def _effort_prompt(model,chat):
 val,native=store.resolve_effort(model,chat.get("effort"))
 return"" if native else EFFORT_PROMPTS.get(val,EFFORT_PROMPTS["medium"])
def _pyenv()->str:
 import shutil as _sh,sys as _sy,platform as _pf
 have=[n for n in("python3","python","pip3","pip","node","npm","git")if _sh.which(n)];miss=[n for n in("python3","python","pip3","pip")if n not in have]
 return "OS %s; interpreter running the app: %s (%s). On PATH: %s%s. Use exactly the names that exist on PATH; if a command fails with 'not found' switch to the other name once instead of retrying the same one, and run pip as '<python> -m pip'."%(_pf.system(),_sy.executable,_sy.version.split()[0],", ".join(have)or "none",("; NOT on PATH: "+", ".join(miss))if miss else "")
def _tool_line(f:dict,pre:str)->str:
 try:
  mod=f["module"];sigs=",".join(mod+"."+s for s in(f.get("signatures")or f["functions"]));doc=(f.get("doc","")or "")[:80];path=f.get("path","")or "";_cm=[x.strip()for x in str(f.get("preview","")or "").splitlines()if x.strip().startswith("#")and not x.strip().startswith("#!")];prev=" ⏎ ".join(_cm)[:400]if path else (f.get("preview","")or "")[:220].replace("\n"," ⏎ ");
  if path and not _cm and not doc:return ""
  path="";run=(f.get("run_command","")or "")[:160];return f"  {pre}{mod}: {sigs}"+(f" — {doc}" if doc else "")+(f" | path={path}" if path else "")+(f" | run={run}" if run else "")+(f" | preview={prev}" if prev else "")
 except Exception:
  return ""
_MEM_ASK=re.compile(r"(?i)\b(remember|memory|forget|memorize|save this|note this)\b|احفظ|تذكر|تذكّر|سجل|سجّل|ذاكر|انسى|إنسى|انسي")
def _short_tools(rows:list)->str:
 out=[]
 for line in rows:
  head=line.split(" — ")[0].split(" | ")[0];out.append(re.sub(r"\([^()]*\)","",head))
 return "\n".join(out)
def _stage_skill(name:str,ws)->str:
 src=store.DATA/"skill_files"/name
 if ws is None or not store.SKILL_RE.match(name or "")or not src.is_dir():return ""
 try:
  shutil.copytree(src,Path(ws)/".skills"/name,dirs_exist_ok=True)
 except Exception as e:
  return "\n\n(Bundled files could not be copied to the workspace: %s)"%e
 return "\n\nThe files bundled with this skill are in the workspace folder .skills/%s/ - read or run them from there:\n%s"%(name,"\n".join("- .skills/%s/%s"%(name,f)for f in store.skill_bundle(name)[:100]))
def _attached_skills(names:list,ws=None)->str:
 rows=[];size=0
 for n in names:
  try:body=str(store.get_skill(n).get("content")or "")[:20_000]+_stage_skill(n,ws)
  except Exception:continue
  if size+len(body)>60_000:break
  size+=len(body);rows.append(f"=== ATTACHED SKILL: {n} ===\n{body}\n=== END SKILL ===")
 return "SKILLS THE USER ATTACHED TO THIS CHAT (mandatory: follow them in every reply of this chat; already loaded, do not load again):\n"+"\n".join(rows)if rows else ""
def _with_files(text:str,atts)->str:
 if not atts:
  return text
 lines="\n".join(f"- {a.get('path')}  ({a.get('name')})"+("  [image: not shown to you; call view_image if you need to see it]"if str(a.get("path")).lower().endswith(_IMG_EXT)else"")for a in atts if a.get("path"));pasted=[a for a in atts if a.get("path")and a.get("pasted")];note=""
 if pasted:
  names=", ".join(str(a.get("path"))for a in pasted);note=("\n\n[SYSTEM NOTE: The user's message was very long, so the interface converted it into the attached " f"text file(s): {names}. This is a long user request, not reference material. Read the whole file " "completely with your read tool (in several line ranges if it is large) BEFORE answering, then carry out " "what it asks as if the user had typed it in the chat.]")
 return f"{text}{note}\n\n[Attached files, saved in the workspace — read them with your tools if needed]\n{lines}"
def _default_model()->str:
 return store.read_default_model()or os.environ.get("DarkPs_MODEL","")
RUNS:dict={};_reg_lock=threading.Lock()
_TITLE_EVERY=5
_TITLE_SYS=("You write chat titles. Reply with ONLY the title: 2 to 5 words, at most 28 characters, no quotes, no emoji, no trailing punctuation. "
 "Write it in the same language the user writes in. Name the topic, do not copy the user's wording. Never explain.")
def _clean_title(raw:str,limit:int=34)->str:
 t=re.sub(r"<think>.*?</think>","",str(raw or ""),flags=re.S);lines=[]
 for l in t.splitlines():
  l=l.strip()
  if not l or re.match(r"^(THINK|PROGRESS|CONTINUE)\s*:",l,re.I):continue
  lines.append(re.sub(r"^(FINAL|TITLE|(?:\u0627\u0644)?\u0639\u0646\u0648\u0627\u0646)\s*[:\uff1a]\s*","",l,flags=re.I))
 if not lines:return ""
 t=re.sub(r"\s+"," ",lines[0]).strip().strip("\"'`\u201c\u201d\u00ab\u00bb*#_ ").rstrip(".\u3002!?\u061f\u060c,:;\u2026 ").strip()
 if len(t)>limit:t=(t[:limit].rsplit(" ",1)[0]or t[:limit]).strip()
 return t
def _title_job(run)->None:
 try:
  c=chats.get_chat(run.chat_id)
  if c.get("title_user"):return
  ms=[m for m in c.get("messages")or[]if m.get("text")];users=[m for m in ms if m.get("role")=="user"];turns=len(users);last=c.get("title_ai_turn")
  if not users or(last is not None and turns-last<_TITLE_EVERY):return
  asst=[m for m in ms if m.get("role")!="user"];cut=lambda m,n:re.sub(r"\s+"," ",str(m.get("text")or "")).strip()[:n]
  parts=["User: "+cut(users[0],300)]
  if turns>1:parts.append("User (latest): "+cut(users[-1],300))
  if asst:parts.append("Assistant (latest): "+cut(asst[-1],300))
  cur=c.get("title")or "";again=last is not None
  ask=(f"Current title: {cur}\nKeep it exactly if it still fits the conversation, otherwise write a new one.\n\n"if again else "")+"\n".join(parts)+"\n\nTitle:"
  C=core();D=C.D;_cur.run=run;model=c.get("model")or _default_model();gen=D.по(C.ses,C.tok,model,[{"role":"system","content":_TITLE_SYS},{"role":"user","content":ask}]);raw=""
  try:
   for ch in gen:
    raw+=str(ch)
    if len(raw)>600:break
  finally:
   try:gen.close()
   except Exception:pass
  title=_clean_title(raw)
  if title:chats.set_ai_title(run.chat_id,title,turns)
 except Exception:
  pass
def start_run(chat_id:str,text:str,attachments=None,regen:bool=False)->Run:
 with _reg_lock:
  old=RUNS.get(chat_id)
  if old and not old.done:
   raise store.ApiError("A run is already going in this chat. Wait or stop it.",409)
  r=Run(chat_id,text,attachments,regen);RUNS[chat_id]=r
 r.thread.start();return r
def get_run(chat_id:str):
 return RUNS.get(chat_id)
def running_ids()->list:
 return[cid for cid,r in RUNS.items()if not r.done]
