import sys as _sys;from pathlib import Path as _Path;_ROOT=str(_Path(__file__).resolve().parent.parent)
if _ROOT not in _sys.path:
 _sys.path.insert(0,_ROOT)
def start(*args,**kwargs):
 from.server import start as _start;return _start(*args,**kwargs)
def stop():
 from.server import stop as _stop;return _stop()
