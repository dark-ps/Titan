from __future__ import annotations;import base64;import json;import mimetypes;import os;import queue;import re;import shutil;import subprocess;import threading;import time;import urllib.error;import urllib.request;import uuid;from pathlib import Path;from urllib.parse import urljoin,urlparse;PROTOCOL="2025-06-18";CONNECT_TIMEOUT=120;CALL_TIMEOUT=120;MAX_TEXT=60_000
class McpError(Exception):
 pass
class _Base:
 def __init__(self,name):
  self.name=name;self._id=0;self._lock=threading.Lock();self._pending:dict[int,queue.Queue]={};self.stderr_tail:list[str]=[];self.closed=False
 def _next(self):
  with self._lock:
   self._id+=1;return self._id
 def _dispatch(self,msg):
  if not isinstance(msg,dict):
   return
  if "id" in msg and("result" in msg or "error" in msg)and "method" not in msg:
   q=self._pending.get(msg["id"])
   if q:
    q.put(msg)
  elif "method" in msg and "id" in msg:
   m=msg["method"]
   if m=="ping":
    self._send({"jsonrpc":"2.0","id":msg["id"],"result":{}})
   elif m=="roots/list":
    self._send({"jsonrpc":"2.0","id":msg["id"],"result":{"roots":[]}})
   else:
    self._send({"jsonrpc":"2.0","id":msg["id"],"error":{"code":-32601,"message":"not supported"}})
 def request(self,method,params=None,timeout=CALL_TIMEOUT):
  rid=self._next();q:queue.Queue=queue.Queue();self._pending[rid]=q
  try:
   self._send({"jsonrpc":"2.0","id":rid,"method":method,"params":params or{}},wait_for=q)
   try:
    msg=q.get(timeout=timeout)
   except queue.Empty:
    raise McpError(f"{self.name}: {method} timed out after {timeout}s")
   if "error" in msg:
    e=msg["error"]or{};raise McpError(f"{e.get('message', 'error')} (code {e.get('code')})")
   return msg.get("result")
  finally:
   self._pending.pop(rid,None)
 def notify(self,method,params=None):
  self._send({"jsonrpc":"2.0","method":method,**({"params":params}if params else{})})
 def _send(self,msg,wait_for=None):
  raise NotImplementedError
 def close(self):
  self.closed=True
class _Stdio(_Base):
 def __init__(self,name,command,args,env):
  super().__init__(name);exe=shutil.which(command)or command;full_env={**os.environ,**{str(k):str(v)for k,v in(env or{}).items()}}
  try:
   self.p=subprocess.Popen([exe,*[str(a)for a in args]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=full_env,bufsize=0)
  except FileNotFoundError:
   raise McpError(f"Command not found: {command}. Install it (Node.js for npx, uv for uvx) and try again.")
  except OSError as e:
   raise McpError(f"Can't start {command}: {e}")
  threading.Thread(target=self._read_out,daemon=True,name=f"mcp-out-{name}").start();threading.Thread(target=self._read_err,daemon=True,name=f"mcp-err-{name}").start();self._wlock=threading.Lock()
 def _read_out(self):
  buf=b""
  try:
   while True:
    chunk=self.p.stdout.read1(65536)if hasattr(self.p.stdout,"read1")else self.p.stdout.read(65536)
    if not chunk:
     break
    buf+=chunk
    while b"\n" in buf:
     line,buf=buf.split(b"\n",1);line=line.strip()
     if not line:
      continue
     try:
      self._dispatch(json.loads(line.decode("utf-8","replace")))
     except ValueError:
      self.stderr_tail.append(line[:200].decode("utf-8","replace"))
  except Exception:
   pass
  self.closed=True
  for q in list(self._pending.values()):
   q.put({"error":{"message":"server exited","code":-1}})
 def _read_err(self):
  try:
   for line in iter(self.p.stderr.readline,b""):
    self.stderr_tail.append(line.decode("utf-8","replace").rstrip()[:300]);del self.stderr_tail[:-30]
  except Exception:
   pass
 def _send(self,msg,wait_for=None):
  if self.closed or self.p.poll()is not None:
   raise McpError(f"{self.name} is not running"+(f": {self.stderr_tail[-1]}" if self.stderr_tail else ""))
  data=(json.dumps(msg,ensure_ascii=False,separators=(",",":"))+"\n").encode("utf-8")
  with self._wlock:
   try:
    self.p.stdin.write(data);self.p.stdin.flush()
   except(BrokenPipeError,OSError):
    raise McpError(f"{self.name} closed its input")
 def close(self):
  super().close()
  try:
   self.p.stdin.close()
  except Exception:
   pass
  try:
   self.p.terminate();self.p.wait(timeout=3)
  except Exception:
   try:
    self.p.kill()
   except Exception:
    pass
class _Http(_Base):
 def __init__(self,name,url,headers=None):
  super().__init__(name);u=urlparse(url)
  if u.scheme not in("http","https")or not u.netloc:
   raise McpError("MCP URL must be http(s)://…")
  self.url,self.headers=url,{str(k):str(v)for k,v in(headers or{}).items()};self.session=None;self.legacy_post=None;self.mode="streamable"
 def _hdrs(self,extra=None):
  h={"Content-Type":"application/json","Accept":"application/json, text/event-stream","MCP-Protocol-Version":PROTOCOL,**self.headers}
  if self.session:
   h["Mcp-Session-Id"]=self.session
  h.update(extra or{});return h
 def _post(self,url,msg,wait_for):
  req=urllib.request.Request(url,data=json.dumps(msg).encode(),headers=self._hdrs(),method="POST")
  try:
   r=urllib.request.urlopen(req,timeout=CALL_TIMEOUT)
  except urllib.error.HTTPError as e:
   if e.code in(404,405)and self.mode=="streamable" and not self.session and msg.get("method")=="initialize":
    raise _Fallback()
   raise McpError(f"HTTP {e.code} from {self.name}")
  except Exception as e:
   raise McpError(f"Can't reach {self.name}: {e}")
  sid=r.headers.get("Mcp-Session-Id")
  if sid:
   self.session=sid
  ctype=(r.headers.get("Content-Type")or "").lower()
  if r.status==202 or not ctype:
   return
  if "text/event-stream" in ctype:
   threading.Thread(target=self._read_sse,args=(r,),daemon=True).start()
  else:
   try:
    body=json.loads(r.read().decode("utf-8","replace"))
   except ValueError:
    return
   for m in(body if isinstance(body,list)else[body]):
    self._dispatch(m)
 def _read_sse(self,resp,on_endpoint=None):
  ev,data="message",[]
  try:
   for raw in resp:
    line=raw.decode("utf-8","replace").rstrip("\r\n")
    if line=="":
     if data:
      payload="\n".join(data)
      if ev=="endpoint" and on_endpoint:
       on_endpoint(payload)
      else:
       try:
        self._dispatch(json.loads(payload))
       except ValueError:
        pass
     ev,data="message",[]
    elif line.startswith("event:"):
     ev=line[6:].strip()
    elif line.startswith("data:"):
     data.append(line[5:].lstrip())
  except Exception:
   pass
 def _legacy_connect(self):
  self.mode="legacy";ready=threading.Event()
  def endpoint(p):
   self.legacy_post=urljoin(self.url,p);ready.set()
  req=urllib.request.Request(self.url,headers={"Accept":"text/event-stream",**self.headers});resp=urllib.request.urlopen(req,timeout=CONNECT_TIMEOUT);threading.Thread(target=self._read_sse,args=(resp,endpoint),daemon=True).start()
  if not ready.wait(CONNECT_TIMEOUT):
   raise McpError(f"{self.name}: no endpoint event from the SSE server")
 def _send(self,msg,wait_for=None):
  if self.mode=="legacy":
   self._post(self.legacy_post,msg,wait_for)
  else:
   self._post(self.url,msg,wait_for)
 def request(self,method,params=None,timeout=CALL_TIMEOUT):
  try:
   return super().request(method,params,timeout)
  except _Fallback:
   self._legacy_connect();return super().request(method,params,timeout)
 def close(self):
  super().close()
  if self.session:
   try:
    urllib.request.urlopen(urllib.request.Request(self.url,headers=self._hdrs(),method="DELETE"),timeout=3)
   except Exception:
    pass
class _Fallback(Exception):
 pass
class Server:
 def __init__(self,name,cfg):
  self.name,self.cfg=name,cfg;self.state="connecting";self.error="";self.tools:list[dict]=[];self.client:_Base|None=None;self.info={};self.t0=time.time();self._stop=threading.Event();threading.Thread(target=self._boot,daemon=True,name=f"mcp-boot-{name}").start()
 def _connect(self):
  c=self.cfg
  if c.get("url"):
   cl=_Http(self.name,c["url"],c.get("headers"))
  else:
   cl=_Stdio(self.name,c.get("command",""),_subst(c.get("args",[])),c.get("env"))
  self.client=cl;r=cl.request("initialize",{"protocolVersion":PROTOCOL,"capabilities":{},"clientInfo":{"name":"titan","version":"1.0"}},CONNECT_TIMEOUT);self.info=(r or{}).get("serverInfo",{});cl.notify("notifications/initialized");tools,cursor=[],None
  for _ in range(20):
   res=cl.request("tools/list",{"cursor":cursor}if cursor else{},CONNECT_TIMEOUT)or{};tools+=res.get("tools",[]);cursor=res.get("nextCursor")
   if not cursor:
    break
  self.tools=[t for t in tools if isinstance(t,dict)and t.get("name")]
 def _boot(self):
  err=None
  for attempt in(1,2):
   try:
    self._connect();self.state="ready" if not self._stop.is_set()else "stopped";return
   except Exception as e:
    tail=""
    if self.client and getattr(self.client,"stderr_tail",None):
     tail=" — "+" | ".join(self.client.stderr_tail[-2:])
    err=(str(e)+tail)[:400]
    if self.client:
     try:
      self.client.close()
     except Exception:
      pass
     self.client=None
    if attempt==2 or self._stop.is_set()or isinstance(e,McpError)and "Command not found" in str(e):
     break
    time.sleep(1)
  self.state="stopped" if self._stop.is_set()else "error";self.error=err or ""
 def call(self,tool,args):
  if self.state!="ready" or not self.client:
   raise McpError(f"{self.name} is {self.state}"+(f": {self.error}" if self.error else ""))
  return self.client.request("tools/call",{"name":tool,"arguments":args or{}},CALL_TIMEOUT)
 def stop(self):
  self._stop.set()
  if self.client:
   self.client.close()
  self.state="stopped"
def _subst(args):
 ws=str(os.environ.get("PS_WORKSPACE",""));return[str(a).replace("{workspace}",ws or ".")for a in args]
_VISION=re.compile(r"(gpt-4o|gpt-4\.1|gpt-4-turbo|gpt-5|chatgpt-4o|\bo[134](?:-|$)|claude-(?:3|4|5|sonnet|opus|haiku|fable)|gemini|gemma-?3|llava|bakllava|" r"minicpm-v|qwen[0-9.]*-?vl|qwen2\.5-?omni|pixtral|llama-?3\.2-?(?:11|90)b|llama-?4|internvl|moondream|vision|-vl\b|mistral-(?:small-3|medium)|grok-(?:2-vision|4))",re.I);_AUDIO=re.compile(r"(gpt-4o-(?:audio|realtime|mini-audio)|gpt-audio|gemini|qwen[0-9.]*-?omni|voxtral|whisper)",re.I);_VIDEO=re.compile(r"(gemini|qwen[0-9.]*-?omni|qwen[0-9.]*-?vl)",re.I)
def detect_modalities(model:str,override=None)->list:
 if isinstance(override,list)and override:
  return sorted({m for m in override if m in("text","image","audio","video")}|{"text"})
 m=["text"]
 if _VISION.search(model or ""):m.append("image")
 if _AUDIO.search(model or ""):m.append("audio")
 if _VIDEO.search(model or ""):m.append("video")
 return m
def _human(n):
 return f"{n} B" if n<1024 else f"{n / 1024:.1f} KB" if n<1048576 else f"{n / 1048576:.1f} MB"
def _probe(path:Path,kind:str)->str:
 bits=[]
 if kind=="image":
  try:
   from PIL import Image
   with Image.open(path)as im:
    bits.append(f"{im.width}x{im.height}px")
  except Exception:
   pass
 elif shutil.which("ffprobe"):
  try:
   out=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(path)],capture_output=True,text=True,timeout=10).stdout.strip()
   if out:
    bits.append(f"{float(out):.1f}s")
  except Exception:
   pass
 return ", ".join(bits)
def adapt(result:dict,mods:list,ws:Path|None,server:str="mcp")->str:
 if not isinstance(result,dict):
  return str(result)[:MAX_TEXT]
 parts,saved=[],[];outdir=None
 def save(kind,data_b64,mime,name_hint=""):
  nonlocal outdir;ext=mimetypes.guess_extension((mime or "").split(";")[0].strip())or{"image":".png","audio":".wav","video":".mp4"}.get(kind,".bin");base=Path(ws)if ws else Path(os.environ.get("PS_WORKSPACE")or ".");outdir=outdir or(base/"mcp-media");outdir.mkdir(parents=True,exist_ok=True);fn=outdir/f"{server}-{int(time.time())}-{uuid.uuid4().hex[:6]}{ext}";fn.write_bytes(base64 .b64decode(data_b64+"="*(-len(data_b64)%4)));return fn
 for c in result.get("content")or[]:
  t=c.get("type")
  if t=="text":
   parts.append(str(c.get("text","")))
  elif t in("image","audio"):
   try:
    fn=save(t,c.get("data",""),c.get("mimeType",""))
   except Exception as e:
    parts.append(f"[{t} result could not be saved: {e}]");continue
   rel=fn.relative_to(Path(ws)).as_posix()if ws and Path(ws)in fn.parents else str(fn);facts=", ".join(x for x in(c.get("mimeType",""),_human(fn.stat().st_size),_probe(fn,t))if x);saved.append(rel)
   if t in mods:
    parts.append(f"[{t} saved to {rel} ({facts}). This model can perceive it: refer to it by path when you need to look again.]")
   else:
    parts.append(f"[{t} saved to {rel} ({facts}). This model is text-only for {t}s and cannot look at it directly. " f"Use a vision/OCR/transcription tool on that path (for example a Python script or an MCP server that describes {t}s), " f"or tell the user what you could not see. Do not guess its content.]")
  elif t=="resource":
   r=c.get("resource")or{}
   if "text" in r:
    parts.append(f"[resource {r.get('uri', '')}]\n{r['text']}")
   elif "blob" in r:
    kind="image" if str(r.get("mimeType","")).startswith("image/")else "audio" if str(r.get("mimeType","")).startswith("audio/")else "video" if str(r.get("mimeType","")).startswith("video/")else "file"
    try:
     fn=save(kind,r["blob"],r.get("mimeType",""));rel=fn.relative_to(Path(ws)).as_posix()if ws and Path(ws)in fn.parents else str(fn);parts.append(f"[binary resource {r.get('uri', '')} saved to {rel} ({r.get('mimeType', '')}, {_human(fn.stat().st_size)})]")
    except Exception as e:
     parts.append(f"[resource could not be saved: {e}]")
  elif t=="resource_link":
   parts.append(f"[link {c.get('name', '')}: {c.get('uri', '')}]")
 if not parts and result.get("structuredContent")is not None:
  parts.append(json.dumps(result["structuredContent"],ensure_ascii=False,indent=2))
 text="\n".join(p for p in parts if p).strip()or "(empty result)"
 if len(text)>MAX_TEXT:
  text=text[:MAX_TEXT]+f"\n… [truncated, {len(text) - MAX_TEXT} more characters]"
 return("Error: "+text)if result.get("isError")else text
def _schema_line(t)->str:
 s=t.get("inputSchema")or{};props,req=s.get("properties")or{},set(s.get("required")or[])
 if not props:
  return "no arguments"
 out=[]
 for k,v in list(props.items())[:8]:
  typ=v.get("type","any")if isinstance(v,dict)else "any";out.append(f"{k}{'' if k in req else '?'}: {typ}")
 return ", ".join(out)
class WebMcp:
 _ошибка=None
 def __init__(self,read_config=None):
  self._read=read_config;self.servers:dict[str,Server]={};self._lock=threading.RLock();self.reload()
 @property
 def серв(self):
  return{n:s for n,s in self.servers.items()if s.state=="ready"}
 def reload(self):
  try:
   cfg=(self._read()if self._read else{}).get("servers",{})or{}
  except Exception:
   cfg={}
  with self._lock:
   for name in list(self.servers):
    if name not in cfg or cfg[name].get("disabled")or cfg[name]!=self.servers[name].cfg or self.servers[name].state=="error":
     self.servers.pop(name).stop()
   for name,c in cfg.items():
    if name not in self.servers and not c.get("disabled"):
     self.servers[name]=Server(name,dict(c))
 def status(self)->list:
  with self._lock:
   return[{"name":n,"state":s.state,"error":s.error,"tools":len(s.tools),"server":(s.info or{}).get("name",""),"age":int(time.time()-s.t0)}for n,s in self.servers.items()]
 def список(self)->list:
  out=[]
  with self._lock:
   for n,s in self.servers.items():
    if s.state!="ready":
     continue
    for t in s.tools:
     out.append({"name":f"{n}__{t['name']}","server":n,"tool":t["name"],"description":(t.get("description")or "").strip().replace("\n"," "),"schema":_schema_line(t),"inputSchema":t.get("inputSchema")or{}})
  return out
 def resolve(self,name:str):
  name=str(name or "").strip()
  with self._lock:
   if "__" in name:
    srv,tool=name.split("__",1)
    if srv in self.servers and self.servers[srv].state=="ready" and any(t["name"]==tool for t in self.servers[srv].tools):
     return self.servers[srv],tool
   hits=[(s,t["name"])for s in self.servers.values()if s.state=="ready" for t in s.tools if t["name"]==name]
  if len(hits)==1:
   return hits[0]
  if len(hits)>1:
   raise McpError(f"Tool '{name}' exists on several servers ({', '.join(h[0].name for h in hits)}); call it as server__{name}")
  raise McpError(f"Unknown MCP tool '{name}'. Available: "+", ".join(t["name"]for t in self.список()[:30]))
 def has(self,name)->bool:
  try:
   self.resolve(name);return True
  except McpError:
   return False
 def call_raw(self,name,args):
  srv,tool=self.resolve(name);return srv,srv.call(tool,args if isinstance(args,dict)else{})
 def вызов(self,n,a):
  try:
   srv,res=self.call_raw(n,a);return adapt(res,["text"],None,srv.name)
  except McpError as e:
   return f"Error: {e}"
 def стоп_все(self):
  with self._lock:
   for s in self.servers.values():
    s.stop()
   self.servers.clear()
_MGR:WebMcp|None=None;_MLOCK=threading.Lock()
def manager(read_config=None)->WebMcp:
 global _MGR
 with _MLOCK:
  if _MGR is None:
   _MGR=WebMcp(read_config)
  return _MGR
CATALOG=[{"id":"youtube-transcript","name":"YouTube Transcript","icon":"youtube","desc":"Read the captions/transcript of any YouTube video","command":"npx","args":["-y","@kimtaeyoon83/mcp-server-youtube-transcript"],"env":[],"needs":"Node.js"},{"id":"youtube","name":"YouTube Data","icon":"youtube","desc":"Search videos, channels, playlists, comments and stats","command":"npx","args":["-y","zubeid-youtube-mcp-server"],"env":[{"key":"YOUTUBE_API_KEY","label":"YouTube Data API key","secret":True}],"needs":"Node.js"},{"id":"fetch","name":"Fetch","icon":"globe","desc":"Download any web page and turn it into clean text","command":"uvx","args":["mcp-server-fetch"],"env":[],"needs":"uv"},{"id":"filesystem","name":"Filesystem","icon":"folder","desc":"Read and write files inside the project folder","command":"npx","args":["-y","@modelcontextprotocol/server-filesystem","{workspace}"],"env":[],"needs":"Node.js"},{"id":"github","name":"GitHub","icon":"github","desc":"Repos, issues, pull requests and code search","command":"npx","args":["-y","@modelcontextprotocol/server-github"],"env":[{"key":"GITHUB_PERSONAL_ACCESS_TOKEN","label":"GitHub token","secret":True}],"needs":"Node.js"},{"id":"brave-search","name":"Brave Search","icon":"search","desc":"Web and local search through the Brave API","command":"npx","args":["-y","@modelcontextprotocol/server-brave-search"],"env":[{"key":"BRAVE_API_KEY","label":"Brave Search API key","secret":True}],"needs":"Node.js"},{"id":"playwright","name":"Playwright Browser","icon":"monitor","desc":"Drive a real browser: open pages, click, fill, screenshot","command":"npx","args":["-y","@playwright/mcp@latest"],"env":[],"needs":"Node.js"},{"id":"memory","name":"Knowledge Graph Memory","icon":"brain","desc":"A small graph memory the model can write to and recall","command":"npx","args":["-y","@modelcontextprotocol/server-memory"],"env":[],"needs":"Node.js"},{"id":"sequential-thinking","name":"Sequential Thinking","icon":"list-ordered","desc":"Step-by-step reasoning scratchpad for hard problems","command":"npx","args":["-y","@modelcontextprotocol/server-sequential-thinking"],"env":[],"needs":"Node.js"},{"id":"context7","name":"Context7 Docs","icon":"book-open","desc":"Up-to-date library documentation on demand","command":"npx","args":["-y","@upstash/context7-mcp"],"env":[],"needs":"Node.js"},]
def catalog()->list:
 have_node,have_uv=bool(shutil.which("npx")),bool(shutil.which("uvx"));out=[]
 for c in CATALOG:
  ok=have_uv if c["command"]=="uvx" else have_node;out.append({**c,"runtime_ok":ok})
 return out
