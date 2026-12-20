"""Install in a child folder of the existing working project."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent
os.chdir(root)
parent = root.parent
py = parent / ".venv/Scripts/python.exe"
if not py.is_file() or not (parent / "models/small/model.bin").is_file():
    sys.exit("Place Toothless-2 inside your current project beside its main.pyw and models.")
if not (parent / "data/owner_voiceprint.npy").is_file():
    sys.exit("Missing existing voiceprint. Enroll in the parent project first.")
data = root / "data"
data.mkdir(exist_ok=True)
for name in ("owner_voiceprint.npy","settings.json","macros.json"):
    src = parent/"data"/name
    if src.is_file() and not (data/name).exists():
        shutil.copyfile(src, data/name)
extra = root / ".extras"
if not extra.exists():
    with tempfile.TemporaryDirectory(dir=root) as td:
        target=Path(td)/"packages"
        subprocess.run([str(py),"-m","pip","install","--no-compile","--target",str(target),"-r","extras.txt"],check=True)
        target.rename(extra)
subprocess.run([str(py),"-c","import config; import win32gui, pywinauto, pycaw, playwright, openpyxl, docx, PIL, screen_brightness_control"],check=True)
subprocess.run([str(py),"-m","unittest","discover","-v"],check=True)
print("Ready. Use Start.cmd to launch Toothless 2.")
