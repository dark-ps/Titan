import importlib;import os;import sys;import threading;import traceback;from pathlib import Path;ROOT=Path(__file__).resolve().parent.parent
if str(ROOT)not in sys.path:
 sys.path.insert(0,str(ROOT))
OK,BAD,WARN="  [OK] ","  [XX] ","  [!!] "
def try_import(name,timeout=25):
 box={}
 def go():
  try:
   box["mod"]=importlib.import_module(name)
  except BaseException as e:
   box["err"]=f"{type(e).__name__}: {e}";box["tb"]="".join(traceback.format_exc().strip().splitlines(True)[-3:])
 t=threading.Thread(target=go,daemon=True);t.start();t.join(timeout)
 if t.is_alive():
  return None,f"still importing after {timeout}s (waits for input or loops at import time)",""
 return box.get("mod"),box.get("err",""),box.get("tb","")
def main():
 print(f"webui folder : {Path(__file__).resolve().parent}");print(f"main project : {ROOT}");print(f"cwd          : {os.getcwd()}");print();print("Files the webui expects in the main project:")
 for rel in("model.py","main.py","api","ps","ps/dark.py","scripts","scripts/wtf.py","interpreter","core"):
  p=ROOT/rel;print((OK if p.exists()else BAD)+rel)
 print();print("Importing the parent modules (same as the web UI does):")
 for name in("model","ps.dark","scripts.wtf","ps.prompt","ps.enhance","interpreter"):
  mod,err,tb=try_import(name)
  if mod is not None:
   extra=""
   if name=="model":
    ms=getattr(mod,"мс",None);extra=f"  мс={len(ms) if ms is not None else 'MISSING'}  м={getattr(mod, 'м', 'MISSING')!r}"
   print(OK+name+extra)
  else:
   print(BAD+name+"  ->  "+err)
   if tb:
    print("        "+tb.strip().replace("\n","\n        "))
 print();print("Web UI database:")
 try:
  from webui import store;cfg=store.load();print(OK+f"providers={len(cfg['providers'])}  models={len(cfg['models'])}  local={len(cfg['local_models'])}");print("     "+str(store.link_status()));rows=store.list_models();print((OK if rows else BAD)+f"models the UI will show: {len(rows)}")
  for r in rows[:15]:
   print(f"        {r['name']}  ({r['provider']})")
 except BaseException as e:
  print(BAD+f"{type(e).__name__}: {e}")
if __name__=="__main__":
 main()
