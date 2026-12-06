from __future__ import annotations;import os,shutil,subprocess,sys,tempfile,time;from pathlib import Path;from urllib.parse import urlparse;_WIN=["C:/Program Files/Google/Chrome/Application/chrome.exe","C:/Program Files (x86)/Google/Chrome/Application/chrome.exe","C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe","C:/Program Files/Microsoft/Edge/Application/msedge.exe"];_MAC=["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome","/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge","/Applications/Chromium.app/Contents/MacOS/Chromium"]
def find_browser()->str:
 env=os.environ.get("PS_BROWSER")
 if env and Path(env).exists():
  return env
 for n in("google-chrome","google-chrome-stable","chromium","chromium-browser","chrome","msedge","microsoft-edge"):
  p=shutil.which(n)
  if p:
   return p
 for p in _WIN+_MAC+["/opt/pw-browsers/chromium"]:
  if Path(p).exists():
   return p
 return ""
def _target(ws:Path,url:str)->str:
 url=(url or "").strip()
 if not url:
  raise ValueError("url is required (http(s) address or an HTML file inside the workspace)")
 u=urlparse(url)
 if u.scheme in("http","https")and u.netloc:
  return url
 if u.scheme in("","file"):
  rel=(u.path if u.scheme=="file" else url).lstrip("/")if not Path(url).is_absolute()else url;p=(ws/rel).resolve()if not Path(rel).is_absolute()else Path(rel).resolve()
  if ws.resolve()not in p.parents and p!=ws.resolve():
   raise ValueError("local files must be inside the workspace")
  if not p.is_file():
   raise ValueError(f"file not found in workspace: {rel}")
  return p.as_uri()
 raise ValueError("only http(s) URLs and workspace HTML files are allowed")
def take(ws:Path,url:str,name:str="",width:int=1280,height:int=800,full_page:bool=False,wait_ms:int=800)->dict:
 try:
  target=_target(ws,url)
 except ValueError as e:
  return{"ok":False,"error":str(e)}
 width=max(320,min(int(width or 1280),2560));height=max(240,min(int(height or 800),2000));out_dir=ws/"screenshots";out_dir.mkdir(parents=True,exist_ok=True);safe="".join(c for c in(name or "")if c.isalnum()or c in "-_")[:40]or time.strftime("shot-%Y%m%d-%H%M%S");out=out_dir/(safe+".png");err="";info_title=info_text=""
 try:
  from playwright.sync_api import sync_playwright
  with sync_playwright()as p:
   exe=find_browser();kw={"executable_path":exe}if exe else{};b=p.chromium.launch(args=["--no-sandbox"],**kw)
   try:
    pg=b.new_page(viewport={"width":width,"height":height});pg.goto(target,wait_until="load",timeout=30000);pg.wait_for_timeout(max(0,min(int(wait_ms or 0),8000)));pg.screenshot(path=str(out),full_page=bool(full_page))
    try:
     info_title=pg.title();info_text=pg.inner_text("body")[:1500]
    except Exception:
     info_title=info_text=""
   finally:
    b.close()
  engine="playwright"
 except Exception as e:
  err=f"{type(e).__name__}: {e}"[:200];exe=find_browser()
  if not exe:
   return{"ok":False,"error":"No browser found. Install Google Chrome, Edge or Chromium (or set PS_BROWSER), or `pip install playwright`. "+err}
  prof=tempfile.mkdtemp(prefix="ps-shot-");cmd=[exe,"--headless=new","--disable-gpu","--no-sandbox","--hide-scrollbars",f"--user-data-dir={prof}",f"--window-size={width},{height}",f"--virtual-time-budget={max(1000, int(wait_ms or 0) + 3000)}",f"--screenshot={out}",target]
  try:
   subprocess.run(cmd,capture_output=True,timeout=60)
  except Exception as e2:
   return{"ok":False,"error":f"screenshot failed: {type(e2).__name__}: {e2}"[:300]}
  finally:
   shutil.rmtree(prof,ignore_errors=True)
  engine="chrome-cli"
 if not out.is_file()or out.stat().st_size<100:
  return{"ok":False,"error":"the browser produced no image. "+err}
 return{"ok":True,"path":"screenshots/"+out.name,"size":out.stat().st_size,"engine":engine,"title":info_title,"text":info_text,"width":width,"height":height}
