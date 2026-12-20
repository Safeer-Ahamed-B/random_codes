"""Patch only the overlay. Never touch voice files, models or assistant settings."""
from pathlib import Path
from shutil import copy2
import sys
from tempfile import NamedTemporaryFile

here = Path(__file__).resolve().parent
project = here.parent
target = project/"ui"/"dragon_overlay.py"
backup = target.with_suffix(".py.before-obsidian")
if not target.is_file() or not (project/"main.pyw").is_file():
    sys.exit("Place Dragon-Upgrade inside Toothless-2 next to main.pyw and quit the tray app.")

def put(src, dest):
    with NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
        tmp.write(src.read_bytes())
    Path(tmp.name).replace(dest)

if sys.argv[1:] == ["restore"]:
    if not backup.is_file():
        sys.exit("No previous overlay found.")
    put(backup, target)
    print("Restored the original overlay. Restart Toothless.")
else:
    src=here/"ui"/"dragon_overlay.py"
    compile(src.read_bytes(),str(src),"exec")
    if not backup.exists():
        copy2(target,backup)
    folder=target.parent/"obsidian"
    folder.mkdir(exist_ok=True)
    for name in ("portrait.png","action.png","flight.png"):
        put(here/"ui"/"obsidian"/name,folder/name)
    put(src,target)
    print("Installed the dragon in",target)
    print("Original saved as",backup)
    try:
        code = project/"core"/"brain.py"
        if code.exists():
            compile(code.read_bytes(),str(code),"exec")
    except SyntaxError as exc:
        print("Your existing brain.py has a syntax error on line",exc.lineno,
              "The separate dragon preview still works. Fix brain.py before starting voice mode.")
