from __future__ import annotations;import json;import re
def _text(content):
 if content is None:
  return ""
 if isinstance(content,list):
  return "".join(p.get("text","")if isinstance(p,dict)else str(p)for p in content)
 return str(content)
def _clean(messages,keep_parts=False):
 out=[]
 for m in messages or[]:
  if not isinstance(m,dict):
   continue
  role=m.get("role","user")
  if role not in("system","user","assistant"):
   role="user"
  content=m.get("content")
  if keep_parts and isinstance(content,list):
   out.append({"role":role,"content":content})
  else:
   out.append({"role":role,"content":_text(content)})
 return out
def _sse(resp):
 resp.encoding="utf-8";got=False;stray=[]
 for raw in resp.iter_lines(chunk_size=1,decode_unicode=True):
  if not raw:
   continue
  line=raw
  if line.startswith("data:"):
   line=line[5:].strip()
  if line=="[DONE]":
   return
  try:
   ev=json.loads(line)
  except Exception:
   stray.append(raw);continue
  if isinstance(ev,dict):
   got=True;yield ev
  else:
   stray.append(raw)
 if not got and stray:
  raise RuntimeError("\n".join(stray))
def _fail(resp):
 resp.encoding="utf-8"
 try:
  body=resp.text
 except Exception:
  body=""
 raise RuntimeError(body or f"HTTP {resp.status_code}")
def _raw(ev):
 return json.dumps(ev,ensure_ascii=False)
def _thinking():
 try:
  from webui import engine;run=getattr(engine._cur,"run",None);return None if run is None else bool(getattr(run,"thinking",False)),str(getattr(run,"effort","")or "")
 except Exception:
  return None,""
def _host(cfg):
 from urllib.parse import urlparse
 return (urlparse(cfg.get("base_url")or "").hostname or "").lower()
def _claude_ver(model):
 m=re.search(r"(opus|sonnet|haiku|fable|mythos)-(\d+)(?:[-.](\d+))?",str(model).lower())
 if not m:
  return None
 return m.group(1),(int(m.group(2)),int(m.group(3)or 0))
def native_effort(cfg,model):
 kind=cfg.get("kind","openai");host=_host(cfg);name=str(model).lower()
 if kind=="anthropic"and(host=="api.anthropic.com"or not host):
  v=_claude_ver(name)
  if not v:
   return None
  fam,ver=v
  if fam in("fable","mythos"):
   return ["low","medium","high"]+([] if"preview"in name else["xhigh"])+["max"]
  if fam=="opus"and ver==(4,5):
   return ["low","medium","high"]
  if fam=="haiku"and ver<(5,0)or ver<(4,6):
   return None
  return ["low","medium","high"]+(["xhigh"]if ver>=(4,7)else[])+["max"]
 if kind=="openai"and host=="api.openai.com":
  if re.match(r"^o\d",name):
   return ["low","medium","high"]
  if re.match(r"^gpt-5(?!\.)",name):
   return ["minimal","low","medium","high"]
  if re.match(r"^gpt-(5\.|[6-9])",name):
   return ["low","medium","high","xhigh"]
 return None
def native_default(cfg,model):
 lv=native_effort(cfg,model)
 if not lv:
  return None
 n=str(model).lower()
 return "medium"if("opus-5-5"in n or"haiku-5-5"in n or n.startswith("gpt-5")or re.match(r"^o\d",n))and"medium"in lv else("high"if"high"in lv else lv[0])
def _openai(cfg,model,messages):
 import requests;base=(cfg.get("base_url")or "https://api.openai.com/v1").rstrip("/");headers={"Content-Type":"application/json"}
 if cfg.get("api_key"):
  headers["Authorization"]="Bearer "+cfg["api_key"]
 headers.update(cfg.get("headers")or{});payload={"model":model,"messages":_clean(messages,keep_parts=True),"stream":True};on,effort=_thinking();nat=native_effort(cfg,model)
 if nat:
  payload["reasoning_effort"]=effort if effort in nat else native_default(cfg,model)
 elif on and cfg.get("reasoning_param"):
  payload["reasoning_effort"]={"low":"low","medium":"medium","high":"high"}.get(effort,"high" if effort in("xhigh","max")else"medium")
 payload.update(cfg.get("extra_body")or{});r=requests.post(base+"/chat/completions",headers=headers,json=payload,stream=True,timeout=(15,180))
 if r.status_code>=400:
  _fail(r)
 if "json" in(r.headers.get("content-type")or "")and "event-stream" not in(r.headers.get("content-type")or ""):
  r.encoding="utf-8";raw_body=r.text
  try:
   data=json.loads(raw_body);txt=((data.get("choices")or[{}])[0].get("message")or{}).get("content")
  except Exception:
   txt=None
  if txt:
   yield txt;return
  raise RuntimeError(raw_body)
 for ev in _sse(r):
  if ev.get("error"):
   raise RuntimeError(_raw(ev))
  choices=ev.get("choices")or[]
  if not choices:
   continue
  delta=choices[0].get("delta")or{};reasoning=delta.get("reasoning_content")or delta.get("reasoning")
  if reasoning:
   yield{"type":"thinking","text":str(reasoning)}
  if delta.get("content"):
   yield delta["content"]
def _anth_blocks(c,force=False):
 if isinstance(c,str):
  return [{"type":"text","text":c}]if force else c
 out=[]
 for p in c or[]:
  if not isinstance(p,dict):
   out.append({"type":"text","text":str(p)});continue
  if p.get("type")=="image_url":
   u=(p.get("image_url")or{}).get("url","")
   if u.startswith("data:")and ";base64," in u:
    head,b=u.split(",",1);out.append({"type":"image","source":{"type":"base64","media_type":head[5:].split(";")[0],"data":b}})
  elif p.get("text")is not None:
   out.append({"type":"text","text":str(p["text"])})
 if not force and not any(x["type"]=="image"for x in out):
  return "".join(x.get("text","")for x in out)
 return out
def _anthropic(cfg,model,messages):
 import requests;base=(cfg.get("base_url")or "https://api.anthropic.com").rstrip("/")
 if base.endswith("/v1"):
  base=base[:-3]
 headers={"Content-Type":"application/json","x-api-key":cfg.get("api_key",""),"anthropic-version":"2023-06-01",};headers.update(cfg.get("headers")or{});system,turns=[],[]
 for m in _clean(messages,keep_parts=True):
  if m["role"]=="system":
   system.append(_text(m["content"]));continue
  blocks=_anth_blocks(m["content"])
  if turns and turns[-1]["role"]==m["role"]:
   prev=turns[-1]["content"]
   if isinstance(prev,str)and isinstance(blocks,str):
    turns[-1]["content"]=prev+"\n\n"+blocks
   else:
    turns[-1]["content"]=_anth_blocks(prev,True)+_anth_blocks(blocks,True)
  else:
   turns.append({"role":m["role"],"content":blocks})
 if not turns or turns[0]["role"]!="user":
  turns.insert(0,{"role":"user","content":"(start)"})
 payload={"model":model,"max_tokens":int(cfg.get("max_tokens")or 8192),"messages":turns,"stream":True}
 if system:
  payload["system"]="\n\n".join(system)
 on,effort=_thinking();nat=native_effort(cfg,model)
 if nat:
  payload["output_config"]={"effort":effort if effort in nat else native_default(cfg,model)};payload["max_tokens"]=max(int(payload["max_tokens"]),16000)
  if on:
   payload["thinking"]={"type":"enabled","budget_tokens":10000}if _claude_ver(model)==("opus",(4,5))else{"type":"adaptive"}
 elif on:
  budget={"low":1024,"medium":4000,"high":10000,"max":24000}.get(effort,4000);payload["thinking"]={"type":"enabled","budget_tokens":budget};payload["max_tokens"]=max(int(payload["max_tokens"]),budget+4096)
 payload.update(cfg.get("extra_body")or{});r=requests.post(base+"/v1/messages",headers=headers,json=payload,stream=True,timeout=(15,180))
 if r.status_code>=400:
  _fail(r)
 for ev in _sse(r):
  t=ev.get("type")
  if t=="error":
   raise RuntimeError(_raw(ev))
  if t=="content_block_delta":
   d=ev.get("delta")or{}
   if d.get("type")=="thinking_delta" and d.get("thinking"):
    yield{"type":"thinking","text":d["thinking"]}
   elif d.get("text"):
    yield d["text"]
FANUON_MODELS=["large-07","prime-07","ice-0001"]
def _fanuon_images(messages):
 import base64;blobs=[]
 for m in messages or[]:
  c=m.get("content")if isinstance(m,dict)else None
  if isinstance(c,list):
   for p in c:
    u=(p.get("image_url")or{}).get("url","")if isinstance(p,dict)and p.get("type")=="image_url"else ""
    if u.startswith("data:")and ";base64," in u:
     head,b=u.split(",",1);mt=head[5:].split(";")[0];ext=mt.split("/")[-1]or"png"
     try:
      blobs.append(("image%d.%s"%(len(blobs)+1,ext),base64.b64decode(b),mt))
     except Exception:
      pass
 return[],blobs[-10:]
def _fanuonai(cfg,model,messages):
 import requests,mimetypes,os;base=(cfg.get("base_url")or "https://api.halagpt.ps/v1").rstrip("/");url=base+("" if base.endswith("/chat/completions") else "/chat/completions")
 headers={};
 if cfg.get("api_key"):
  headers["Authorization"]="Bearer "+cfg["api_key"]
 headers.update(cfg.get("headers")or{});msgs=_clean(messages);system="\n\n".join(m["content"]for m in msgs if m["role"]=="system");turns=[m for m in msgs if m["role"]!="system"]
 if len(turns)==1:
  prompt=turns[0]["content"]
 else:
  names={"user":"User","assistant":"Assistant"};prompt="\n\n".join(f"{names.get(m['role'],'User')}: {m['content']}"for m in turns)
 on,_e=_thinking();fields={"prompt":prompt,"system":system,"model":model,"enable_thinking":"true" if on else "false","stream":"true"};paths,blobs=_fanuon_images(messages);opened=[]
 try:
  if paths or blobs:
   files=[]
   for p in paths[-10:]:
    f=open(p,"rb");opened.append(f);files.append(("files",(os.path.basename(p),f,mimetypes.guess_type(p)[0]or"image/png")))
   for n,b,mt in blobs[:max(0,10-len(files))]:
    files.append(("files",(n,b,mt)))
   r=requests.post(url,headers=headers,data=fields,files=files,stream=True,timeout=(15,300))
  else:
   headers["Content-Type"]="application/json";fields["enable_thinking"]=bool(on);fields["stream"]=True;r=requests.post(url,headers=headers,json=fields,stream=True,timeout=(15,300))
  if r.status_code>=400:
   _fail(r)
  ct=r.headers.get("content-type")or ""
  if "event-stream" not in ct and "json" in ct:
   r.encoding="utf-8";body=r.text
   try:
    d=json.loads(body);txt=((d.get("choices")or[{}])[0].get("message")or{}).get("content")
   except Exception:
    txt=None
   if txt:
    yield txt;return
   raise RuntimeError(body)
  for ev in _sse(r):
   if ev.get("error"):
    raise RuntimeError(_raw(ev))
   ch=ev.get("choices")
   if not ch:
    raise RuntimeError(_raw(ev))
   d=ch[0].get("delta")or{};th=d.get("reasoning_content")or d.get("reasoning")or d.get("thinking")
   if th:
    yield{"type":"thinking","text":str(th)}
   if d.get("content"):
    yield d["content"]
 finally:
  for f in opened:
   f.close()
KINDS={"openai":_openai,"anthropic":_anthropic,"fanuonai":_fanuonai}
def stream(provider,model,messages):
 from webui import store;cfg=store.provider_cfg(provider)
 if not cfg:
  raise RuntimeError(f"Provider '{provider}' is not configured. Open the dashboard > Online models.")
 fn=KINDS.get(cfg.get("kind","openai"))
 if fn is None:
  raise RuntimeError(f"Unknown provider kind: {cfg.get('kind')}")
 yield from fn(cfg,model,messages)
def list_models(cfg):
 import requests;kind=cfg.get("kind","openai");headers=dict(cfg.get("headers")or{})
 if kind=="fanuonai":
  return list(FANUON_MODELS)
 if kind=="anthropic":
  base=(cfg.get("base_url")or "https://api.anthropic.com").rstrip("/")
  if base.endswith("/v1"):
   base=base[:-3]
  url=base+"/v1/models?limit=100";headers.update({"x-api-key":cfg.get("api_key",""),"anthropic-version":"2023-06-01"})
 else:
  url=(cfg.get("base_url")or "https://api.openai.com/v1").rstrip("/")+"/models"
  if cfg.get("api_key"):
   headers["Authorization"]="Bearer "+cfg["api_key"]
 r=requests.get(url,headers=headers,timeout=20)
 if r.status_code>=400:
  raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
 data=r.json();items=data.get("data")if isinstance(data,dict)else data;ids=[]
 for it in items or[]:
  if isinstance(it,dict)and(it.get("id")or it.get("name")):
   ids.append(str(it.get("id")or it.get("name")))
 return sorted(set(ids))
