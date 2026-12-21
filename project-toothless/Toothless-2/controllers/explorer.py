"""Read-only navigation and search. Never run a file returned by a search."""
import ctypes
import json
import os
import re
import stat
import subprocess
import time
from datetime import date
from pathlib import Path, PureWindowsPath
from itertools import islice

import config as c
from controllers import files
from core import tools, macros

PLACES = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Toothless-3" / "places.json"
SKIP = {"node_modules", "__pycache__", "$recycle.bin", "system volume information",
        "appdata", "windows", "program files", "program files (x86)", "programdata"}
LIMIT = 40000

def places():
    if not PLACES.exists():
        return {}
    obj = json.loads(PLACES.read_text(encoding="utf8"))
    if not isinstance(obj, dict) or not all(isinstance(k,str) and isinstance(v,str) for k,v in obj.items()):
        raise ValueError("Invalid local places file.")
    return obj

def link(p):
    try:
        info = p.lstat()
    except FileNotFoundError:
        return False
    # Windows junctions can redirect an apparently local path.
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", 0) in (0xA0000003,0xA000000C)

def absolute(value):
    return bool(re.match(r"^[A-Za-z]:[\\/]",value))

def resolve(value):
    value = value.strip().strip('"')
    if not value or any(ord(ch)<32 for ch in value):
        raise ValueError("Missing or invalid folder.")
    if "/" not in value and "\\" not in value and ":" not in value:
        key = macros.normalize(value)
        if key not in tools.FOLDERS:
            value = places().get(key,value)
    v = value.replace("\\","/")
    if v.startswith("/") or ":" in v[2:] or any(p==".." for p in v.split("/")):
        raise ValueError("Use a local folder. Network paths and parent traversal are disabled.")
    if absolute(v):
        if os.name!="nt" or ctypes.windll.kernel32.GetDriveTypeW(v[:2]+"\\") not in (2,3):
            raise ValueError("Use a local fixed or removable drive.")
        root=Path(v[:2]+"/")
        rest=v[3:].rstrip("/").split("/") if v[3:].rstrip("/") else []
    else:
        name,*rest=v.rstrip("/").split("/")
        root=files.path(name)
    if link(root):
        raise ValueError("Choose a folder without junctions or links.")
    p=root
    for part in rest:
        if (not part or part.startswith(" ") or part.endswith((" ",".")) or
            any(ch in part for ch in '<>:"|?*') or PureWindowsPath(part).is_reserved()):
            raise ValueError("Invalid folder component.")
        p=p/part
        if link(p):
            raise ValueError("Choose a folder without junctions or links.")
    return p

def directory(value):
    p=resolve(value)
    if not p.is_dir():
        raise ValueError("Folder not found: "+str(p))
    return p

def open_folder(value):
    p=directory(value)
    os.startfile(str(p), "explore")
    return "Requested folder in Explorer: "+str(p)

def remember(name,value):
    key=macros.phrase(name)
    if key in tools.FOLDERS or key in tools.APPS or key in {"youtube","browser","google","github","all"}:
        raise ValueError("Choose a unique nickname.")
    p=directory(value)
    old=places()
    saved=value if value.replace(chr(92),"/").split("/")[0].casefold() in tools.FOLDERS else str(p)
    if key in old and old[key]!=saved:
        raise ValueError("Nickname already exists. Forget it before replacing it.")
    old[key]=saved
    c.save(PLACES,old)
    return "Remembered "+key+" as "+str(p)

def forget(name):
    old=places()
    key=macros.phrase(name)
    if old.pop(key,None) is None:
        raise ValueError("Unknown folder nickname.")
    c.save(PLACES,old)
    return "Forgot nickname "+key+". Folder unchanged."

def scan(scope,query,when):
    from core.agent import guard
    if scope.casefold()=="all":
        roots=[]
        for name in ["Downloads","Documents","Desktop","Pictures","Music","Videos",*places()]:
            try:
                root=directory(name)
            except (OSError,ValueError):
                continue
            if root not in roots:
                roots.append(root)
    else:
        roots=[directory(scope)]
    if not roots:
        raise ValueError("No accessible folders to search.")
    words=[w.casefold() for w in query.split() if w!="*"]
    suffix=next((w for w in words if re.fullmatch(r"\.[a-z0-9]{1,10}",w)),None)
    if suffix:
        words.remove(suffix)
    today=date.today()
    start=time.monotonic()
    hits={}
    count=0
    partial=False
    stack=list(reversed(roots))
    while stack:
        guard()
        folder=stack.pop()
        try:
            with os.scandir(folder) as children:
                for entry in children:
                    count+=1
                    if count%64==0:
                        guard()
                    if count>LIMIT or time.monotonic()-start>5:
                        return sorted(hits,key=hits.get,reverse=True),True
                    if entry.name.startswith(".") or entry.name.lower() in SKIP:
                        continue
                    p=Path(entry.path)
                    if link(p):
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        stack.append(p)
                        continue
                    if not entry.is_file(follow_symlinks=False):
                        continue
                    if suffix and p.suffix.casefold()!=suffix:
                        continue
                    if not all(w in entry.name.casefold() for w in words):
                        continue
                    stamp=entry.stat(follow_symlinks=False).st_mtime
                    days=(today-date.fromtimestamp(stamp)).days
                    if when in ("today","yesterday") and days!=int(when=="yesterday"):
                        continue
                    hits[p]=stamp
        except OSError:
            partial=True
    return sorted(hits,key=hits.get,reverse=True),partial

def find(scope,query,when):
    from core.agent import guard
    hits,partial=scan(scope,query,when)
    suffix=" (partial scan)" if partial else ""
    if not hits:
        raise ValueError("No matching files"+suffix)
    guard()
    target=hits[0]
    if not target.is_file() or link(target):
        raise ValueError("Result changed. Please search again.")
    # Select the newest match in Explorer without executing its contents.
    exe=Path(os.environ["SystemRoot"])/"explorer.exe"
    subprocess.Popen([str(exe),"/select,",str(target)])
    return f"Found {len(hits)}{suffix}. Selected newest by modification time. "+ " | ".join(
        str(p) for p in islice(hits,5))
