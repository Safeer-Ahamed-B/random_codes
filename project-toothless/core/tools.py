"""Only registered functions are callable. No shell or model-generated code."""
import ctypes
import inspect
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlencode
import webbrowser
import config as c
from core.macros import create_macro, delete_macro, update_wake_word

HOME = Path.home()
FOLDERS = {"downloads", "documents", "desktop", "pictures", "music", "videos"}
APPS = {
    "notepad": [("SystemRoot", "System32/notepad.exe")],
    "calculator": [("SystemRoot", "System32/calc.exe")],
    "explorer": [("SystemRoot", "explorer.exe")],
    "chrome": [(base, "Google/Chrome/Application/chrome.exe")
               for base in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")],
    "vscode": [("LOCALAPPDATA", "Programs/Microsoft VS Code/Code.exe"),
               ("ProgramFiles", "Microsoft VS Code/Code.exe")],
    "spotify": [("APPDATA", "Spotify/Spotify.exe")],
}
SHORTCUTS = ("ctrl+c", "ctrl+a", "ctrl+z", "win+d", "win+e", "alt+tab")


def confirm(text):
    if ctypes.windll.user32.MessageBoxW(None, text, "Project Toothless", 0x10124) != 6:
        raise PermissionError("Cancelled")


def open_application(app_name: str):
    for env, relative in APPS[app_name]:
        if os.getenv(env):
            exe = Path(os.environ[env]) / relative
            if exe.is_file():
                subprocess.Popen([str(exe)])
                return "Launched " + app_name
    raise FileNotFoundError(app_name)


def search_web(query: str):
    if c.settings()["allow_web"] is not True:
        raise PermissionError("Web disabled")
    confirm("Send this search to your browser?\n" + query)
    if not webbrowser.open("https://www.google.com/search?" + urlencode({"q": query})):
        raise RuntimeError("Browser unavailable")
    return "Opened web search"


def run_script(name: str):
    script = Path(c.SCRIPTS[name])
    if not script.is_absolute() or not script.is_file() or script.suffix != ".py":
        raise ValueError("Invalid script")
    confirm(f"Run {script}?")
    subprocess.run([sys.executable, str(script)], check=True, timeout=60)
    return "Script finished"


def press_shortcut(keys: list[str]):
    import pyautogui
    pyautogui.hotkey(*keys)
    return "Pressed " + "+".join(keys)


def component(name):
    if (not re.fullmatch(r"[\w .()-]+", name) or name.endswith((".", " "))
            or name.startswith((" ", ".")) or Path(name).is_reserved()):
        raise ValueError("Invalid path component")


def folder(name):
    parts = name.replace(chr(92), "/").split("/")
    if parts[0].lower() not in FOLDERS:
        raise ValueError("Use a supported home folder")
    path = HOME.resolve()
    for part in parts:
        component(part)
        path /= part
        if path.resolve() != path:
            raise ValueError("Redirected folders are disabled")
    return path


def move(names, src, dst):
    if not names:
        return "No matching files"
    for name in names:
        component(name)
        source = src / name
        if not source.is_file() or source.is_symlink() or (dst/name).exists():
            raise ValueError("Missing file, link, or name conflict")
    confirm(f"Move {len(names)} file(s) from {src} to {dst}?\n" +
            "\n".join(names[:10]))
    dst.mkdir(parents=True, exist_ok=True)
    for name in names:
        # Windows rename fails if a target appears after the preflight check.
        (src/name).rename(dst/name)
    return f"Moved {len(names)} files"


def move_file(filename: str, source_dir: str, destination_dir: str):
    return move([filename], folder(source_dir), folder(destination_dir))


def move_files_by_extension(ext: str, src: str, dst: str):
    source = folder(src)
    names = sorted(p.name for p in source.iterdir()
                   if p.is_file() and p.suffix.lower() == ext.lower())
    return move(names, source, folder(dst))


ACTIONS = {"open_application": open_application, "search_web": search_web,
           "move_file": move_file, "move_files_by_extension": move_files_by_extension,
           "press_shortcut": press_shortcut, "run_script": run_script}
TOOLS = {**ACTIONS, "update_wake_word": update_wake_word,
         "create_macro": create_macro, "delete_macro": delete_macro}


def check(tool, args, action_only=False):
    func = (ACTIONS if action_only else TOOLS)[tool]
    if not isinstance(args, dict) or set(args) != set(inspect.signature(func).parameters):
        raise ValueError("Unexpected tool arguments")
    for key, value in args.items():
        if key == "keys":
            if not isinstance(value, list) or "+".join(value) not in SHORTCUTS or any(
                    "+" in k for k in value):
                raise ValueError("Unsupported keys")
        elif key != "steps" and (not isinstance(value, str) or not 0 < len(value) <= 300):
            raise ValueError("Expected short text")
        if key in ("src", "dst", "source_dir", "destination_dir"):
            folder(value)
        if key == "filename":
            component(value)
        if key == "ext" and not re.fullmatch(r"\.[a-zA-Z0-9]{1,12}", value):
            raise ValueError("Invalid extension")
        if key == "app_name" and value not in APPS:
            raise ValueError("Unknown app")
        if key == "name" and value not in c.SCRIPTS:
            raise ValueError("Unknown script")
    return func


def dispatch(tool, args):
    return check(tool, args)(**args)
