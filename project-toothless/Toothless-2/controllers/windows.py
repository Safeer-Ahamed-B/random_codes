"""Windows adapters. Never interpolate a model response into a shell command."""
import ctypes
import json
import os
import re
import subprocess
from functools import lru_cache
from pathlib import Path
from core import tools


def powershell(script):
    system = Path(os.environ["SystemRoot"]) / "System32"
    exe = system / "WindowsPowerShell/v1.0/powershell.exe"
    prefix = "$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; "
    return subprocess.check_output([str(exe), "-NoProfile", "-NonInteractive",
        "-Command", prefix + script], encoding="utf-8-sig", timeout=15,
        creationflags=0x08000000).strip()


@lru_cache(maxsize=1)
def catalog():
    raw = powershell("ConvertTo-Json -Compress -InputObject @(Get-StartApps | Select-Object Name,AppID)")
    return json.loads(raw)


def key(text):
    return re.sub(r"[^a-z0-9\u0b80-\u0bff]", "", text.casefold())


def launch(name):
    alias = {"visualstudiocode":"vscode","fileexplorer":"explorer",
             "googlechrome":"chrome","calc":"calculator"}.get(key(name), key(name))
    if alias in tools.APPS:
        try:
            return tools.open_application(alias)
        except FileNotFoundError:
            pass
    target = {"vscode":"visualstudiocode","chrome":"googlechrome"}.get(alias, alias)
    if not target:
        raise ValueError("Missing app name")
    apps = catalog()
    matches = [a for a in apps if key(a["Name"]) == target]
    if not matches and len(target) >= 3:
        matches = [a for a in apps if target in key(a["Name"])]
    if len(matches) != 1:
        options = ", ".join(a["Name"] for a in matches[:5])
        raise ValueError("Use an exact Start menu name. " + (options or "App not found: " + name))
    app = matches[0]
    tools.confirm("Open installed app " + app["Name"] + "?")
    os.startfile("shell:AppsFolder\\" + app["AppID"])
    return "Requested " + app["Name"]


def window(operation, title):
    import win32gui as gui
    import win32con as wc
    found = []
    def collect(hwnd, _):
        text = gui.GetWindowText(hwnd)
        if text and gui.IsWindowVisible(hwnd) and title.casefold() in text.casefold():
            found.append((hwnd, text))
        return True
    gui.EnumWindows(collect, None)
    if operation == "list":
        return "Windows: " + ", ".join(t for _, t in found[:12])
    if len(found) != 1 or not title:
        raise ValueError("Specify one unique window title")
    hwnd, text = found[0]
    if operation == "close":
        tools.confirm("Request a normal close for " + text + "? Save any edits first.")
        if gui.GetWindowText(hwnd) != text:
            raise ValueError("Window changed")
        gui.PostMessage(hwnd, wc.WM_CLOSE, 0, 0)
    else:
        gui.ShowWindow(hwnd, {"minimize":wc.SW_MINIMIZE, "maximize":wc.SW_MAXIMIZE,
                              "focus":wc.SW_RESTORE}[operation])
        if operation == "focus":
            gui.SetForegroundWindow(hwnd)
    return "Requested " + operation + " for " + text


def volume(level):
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    import comtypes
    comtypes.CoInitialize()
    try:
        device = AudioUtilities.GetSpeakers()
        if hasattr(device, "EndpointVolume"):
            control = device.EndpointVolume
        else:
            interface = device.Activate(IAudioEndpointVolume._iid_, comtypes.CLSCTX_ALL, None)
            control = ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))
        if level > 75:
            tools.confirm(f"Raise system volume to {level}%?")
        control.SetMasterVolumeLevelScalar(level/100, None)
        return f"Volume {round(control.GetMasterVolumeLevelScalar()*100)}%"
    finally:
        comtypes.CoUninitialize()


def brightness(level):
    import screen_brightness_control as sbc
    if level < 10:
        tools.confirm("Set brightness below 10%?")
    sbc.set_brightness(level, display=0)
    return f"Display brightness {sbc.get_brightness(display=0)[0]}%"


def click_button(label):
    from pywinauto import Desktop
    import win32gui
    import comtypes
    comtypes.CoInitialize()
    try:
        return _invoke(Desktop,win32gui,label)
    finally:
        comtypes.CoUninitialize()


def _invoke(Desktop,win32gui,label):
    front = Desktop(backend="uia").window(handle=win32gui.GetForegroundWindow()).wrapper_object()
    matches = [x for x in front.descendants(control_type="Button")
               if x.window_text().casefold() == label.casefold() and x.is_visible() and x.is_enabled()]
    if len(matches) != 1:
        raise ValueError("Need one visible button with that exact label")
    tools.confirm(f'Click "{label}" in "{front.window_text()}"?')
    if matches[0].window_text().casefold() != label.casefold():
        raise ValueError("Button changed")
    matches[0].invoke()
    return "Invoked " + label
