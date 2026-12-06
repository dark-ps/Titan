from __future__ import annotations;import json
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
 resp.encoding="utf-8"
 for raw in resp.iter_lines(chunk_size=1,decode_unicode=True):
  if not raw:
   continue
  if raw.startswith("data:"):
   raw=raw[5:].strip()
  if raw=="[DONE]":
   return
  try:
   yield json.loads(raw)
  except Exception:
   continue
def _fail(resp):
 body=""
 try:
  body=resp.text[:600]
 except Exception:
  pass
 raise RuntimeError(f"HTTP {resp.status_code} from provider: {body}")
def _thinking():
 try:
  from webui import engine;run=getattr(engine._cur,"run",None);return None if run is None else bool(getattr(run,"thinking",False)),str(getattr(run,"effort","")or "")
 except Exception:
  return None,""
def _openai(cfg,model,messages):
 import requests;base=(cfg.get("base_url")or "https://api.openai.com/v1").rstrip("/");headers={"Content-Type":"application/json"}
 if cfg.get("api_key"):
  headers["Authorization"]="Bearer "+cfg["api_key"]
 headers.update(cfg.get("headers")or{});payload={"model":model,"messages":_clean(messages,keep_parts=True),"stream":True};on,effort=_thinking()
 if on and cfg.get("reasoning_param"):
  payload["reasoning_effort"]={"low":"low","medium":"medium","high":"high","max":"high"}.get(effort,"medium")
 payload.update(cfg.get("extra_body")or{});r=requests.post(base+"/chat/completions",headers=headers,json=payload,stream=True,timeout=(15,180))
 if r.status_code>=400:
  _fail(r)
 if "json" in(r.headers.get("content-type")or "")and "event-stream" not in(r.headers.get("content-type")or ""):
  r.encoding="utf-8";data=r.json();txt=((data.get("choices")or[{}])[0].get("message")or{}).get("content")
  if txt:
   yield txt
  return
 for ev in _sse(r):
  if isinstance(ev,dict)and ev.get("error"):
   raise RuntimeError(str(ev["error"]))
  choices=ev.get("choices")or[]
  if not choices:
   continue
  delta=choices[0].get("delta")or{};reasoning=delta.get("reasoning_content")or delta.get("reasoning")
  if reasoning:
   yield{"type":"thinking","text":str(reasoning)}
  if delta.get("content"):
   yield delta["content"]
def _anthropic(cfg,model,messages):
 import requests;base=(cfg.get("base_url")or "https://api.anthropic.com").rstrip("/")
 if base.endswith("/v1"):
  base=base[:-3]
 headers={"Content-Type":"application/json","x-api-key":cfg.get("api_key",""),"anthropic-version":"2023-06-01",};headers.update(cfg.get("headers")or{});system,turns=[],[]
 for m in _clean(messages):
  if m["role"]=="system":
   system.append(m["content"]);continue
  if turns and turns[-1]["role"]==m["role"]:
   turns[-1]["content"]+="\n\n"+m["content"]
  else:
   turns.append(dict(m))
 if not turns or turns[0]["role"]!="user":
  turns.insert(0,{"role":"user","content":"(start)"})
 payload={"model":model,"max_tokens":int(cfg.get("max_tokens")or 8192),"messages":turns,"stream":True}
 if system:
  payload["system"]="\n\n".join(system)
 on,effort=_thinking()
 if on:
  budget={"low":1024,"medium":4000,"high":10000,"max":24000}.get(effort,4000);payload["thinking"]={"type":"enabled","budget_tokens":budget};payload["max_tokens"]=max(int(payload["max_tokens"]),budget+4096)
 payload.update(cfg.get("extra_body")or{});r=requests.post(base+"/v1/messages",headers=headers,json=payload,stream=True,timeout=(15,180))
 if r.status_code>=400:
  _fail(r)
 for ev in _sse(r):
  t=ev.get("type")
  if t=="error":
   raise RuntimeError(str(ev.get("error")))
  if t=="content_block_delta":
   d=ev.get("delta")or{}
   if d.get("type")=="thinking_delta" and d.get("thinking"):
    yield{"type":"thinking","text":d["thinking"]}
   elif d.get("text"):
    yield d["text"]
KINDS={"openai":_openai,"anthropic":_anthropic}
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
