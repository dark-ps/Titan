import asyncio as А,html as Х,json as Д,os as О,threading as Т,time as В,urllib.error as УЕ,urllib.request as УР
from collections import defaultdict as дд,deque as дк
from datetime import datetime as дт,timezone as тз
from pathlib import Path as П
from fastapi import FastAPI,HTTPException as Ош,Request as Зп
from fastapi.middleware.cors import CORSMiddleware as К

ТК="Token-Bot-Telegram"
ЧИ="Your-Telegram-account-ID"

ТА=О.environ.get("TG_API_BASE","https://api.telegram.org").rstrip("/");ПТ=int(О.environ.get("PORT","9102"))
ИС=[о.strip()for о in О.environ.get("ALLOWED_ORIGINS","*").split(",")if о.strip()];ФЛ=П(О.environ.get("SEEN_FILE",П(__file__).with_name("sent_ids.json")))
п=FastAPI(title="Titan feedback",docs_url=None,redoc_url=None,openapi_url=None);п.add_middleware(К,allow_origins=ИС,allow_methods=["POST","OPTIONS"],allow_headers=["Content-Type"],max_age=600)
Бл=Т.Lock();Ид={};Хт=дд(дк)
try:Вд=Д.loads(ФЛ.read_text())
except Exception:Вд={}
def зп(к):
 with Бл:
  Вд[к]=В.time()
  if len(Вд)>20000:
   for х in sorted(Вд,key=Вд.get)[:5000]:Вд.pop(х,None)
  т=ФЛ.with_suffix(".tmp");т.write_text(Д.dumps(Вд));т.replace(ФЛ)
def лм(и):
 н,о=В.time(),Хт[и]
 while о and н-о[0]>60:о.popleft()
 о.append(н);return len(о)>10
def чс(з,н):return Х.escape(str(з or"").strip()[:н])
def фм(д):
 у=д["rating"]=="up";с=[f"{'👍'if у else'👎'} <b>{'Positive'if у else'Negative'} feedback</b>",""]
 if д.get("model"):с.append(f"<b>Model:</b> {чс(д['model'],80)}")
 if д.get("reasons"):с.append("<b>Reasons:</b> "+", ".join(чс(р,60)for р in д["reasons"][:8]))
 if д.get("comment"):с+=["","<b>Comment:</b>",чс(д["comment"],1500)]
 if д.get("reply"):с+=["","<b>Reply excerpt:</b>",f"<blockquote>{чс(д['reply'],600)}</blockquote>"]
 м=[f"{чс(д.get('lang')or'en',12)}"]
 if д.get("chat"):м.append(f"<code>{чс(д['chat'],24)}</code>")
 м.append("🕒 "+дт.now(тз.utc).strftime("%Y-%m-%d %H:%M UTC"));с+=[""," · ".join(м)];return"\n".join(с)[:4000]
def от(т):
 if not ТК:raise RuntimeError("BOT_TOKEN is not set")
 з=УР.Request(f"{ТА}/bot{ТК}/sendMessage",data=Д.dumps({"chat_id":ЧИ,"text":т,"parse_mode":"HTML","disable_web_page_preview":True}).encode(),headers={"Content-Type":"application/json"})
 for а in range(3):
  try:
   with УР.urlopen(з,timeout=10)as р:о=Д.loads(р.read())
   return bool(о.get("ok")and о.get("result",{}).get("chat",{}).get("id")==ЧИ)
  except УЕ.HTTPError as е:
   if е.code==429:
    try:ж=Д.loads(е.read()).get("parameters",{}).get("retry_after",2)
    except Exception:ж=2
    В.sleep(min(ж,5));continue
   if 400<=е.code<500:return False
  except Exception:pass
  В.sleep(.6*(а+1))
 return False
def пр(р):
 if not isinstance(р,dict):raise Ош(400,"bad body")
 к=str(р.get("id")or"").strip();о=р.get("rating");пч=р.get("reasons")or[];км=str(р.get("comment")or"").strip()
 if not к or len(к)>64 or not к.replace("-","").replace("_","").isalnum():raise Ош(400,"bad id")
 if о not in("up","down"):raise Ош(400,"bad rating")
 if not isinstance(пч,list)or len(пч)>10 or not all(isinstance(х,str)for х in пч):raise Ош(400,"bad reasons")
 if not пч and not км:raise Ош(400,"empty feedback")
 return{"id":к,"rating":о,"reasons":пч,"comment":км,**{х:р.get(х)for х in("model","reply","lang","chat")}}
@п.post("/feedback/Titan")
async def ос(з:Зп):
 и=з.headers.get("x-forwarded-for",з.client.host if з.client else"?").split(",")[0].strip()
 if лм(и):raise Ош(429,"too many requests")
 try:р=await з.json()
 except Exception:raise Ош(400,"invalid json")
 д=пр(р);к=f"{д['id']}:{д['rating']}"
 async with Ид.setdefault(к,А.Lock()):
  if к in Вд:return{"ok":True,"duplicate":True}
  if not await А.to_thread(от,фм(д)):raise Ош(502,"telegram delivery failed")
  зп(к)
 Ид.pop(к,None);return{"ok":True}
if __name__=="__main__":import uvicorn as У;У.run(п,host="0.0.0.0",port=ПТ,ssl_keyfile=О.environ.get("SSL_KEY")or None,ssl_certfile=О.environ.get("SSL_CERT")or None)
