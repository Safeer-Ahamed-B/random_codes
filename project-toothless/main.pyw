"""Run with python for diagnostics or pythonw for the tray."""
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = sys.stdout
if "--preview" not in sys.argv:
    import torch  # load native libraries before Qt on Windows
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon
from PyQt6.QtGui import QIcon
from ui.dragon_overlay import Dragon
from core.ears import Ears
from core.voice import Voice
from core.brain import Brain
import config as c


class Status(QObject):
    notice = pyqtSignal(str)


stop = threading.Event()
muted = threading.Event()


def listen(state, notice):
    try:
        if not c.PRINT.is_file():
            notice("Run enroll_voice.py first, then restart.")
            return
        ears, brain, voice = Ears(), Brain(), Voice()
        with ThreadPoolExecutor(1) as reasoning, ThreadPoolExecutor(1) as playback:
            notice("Ready. Say your wake phrase and command together.")
            while not stop.is_set():
                if muted.is_set():
                    stop.wait(.15)
                    continue
                clip = ears.capture(stop, muted)
                if clip is None or muted.is_set() or stop.is_set():
                    continue
                state("CHECKING")
                try:
                    command = ears.recognize(clip, state)
                finally:
                    state("CHECKED")
                if command is None or muted.is_set() or stop.is_set():
                    continue
                try:
                    result = (reasoning.submit(brain.respond, command, state).result()
                              if command else "Say my name and command together.")
                    if stop.is_set():
                        break
                    elapsed = time.perf_counter() - ears.last_voice
                    print(f"Speech end to action result: {elapsed:.2f}s", flush=True)
                    notice(result)
                    playback.submit(voice.say, result).result()
                    stop.wait(.35)
                except Exception as error:
                    notice("Action or speech failed. " + type(error).__name__)
                    import traceback
                    traceback.print_exc()
    except Exception as error:
        notice("Listener stopped. Check setup and restart. " + type(error).__name__)
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    dragon = Dragon()
    dragon.show()
    tray = QSystemTrayIcon(QIcon(dragon.grab()), app)
    menu = QMenu()
    mute = menu.addAction("Pause microphone")
    mute.setCheckable(True)
    mute.toggled.connect(lambda paused: muted.set() if paused else muted.clear())
    menu.addAction("Breathe fire").triggered.connect(lambda: dragon.set_state("FIRING"))
    menu.addAction("Quit").triggered.connect(app.quit)
    tray.setContextMenu(menu)
    tray.setToolTip("Project Toothless")
    tray.show()
    status = Status()

    def show_notice(message):
        print(message, flush=True)
        tray.showMessage("Project Toothless", message[:240])

    status.notice.connect(show_notice)
    app.aboutToQuit.connect(stop.set)
    if "--preview" not in sys.argv:
        threading.Thread(target=listen, args=(dragon.change.emit, status.notice.emit),
                         daemon=True).start()
    sys.exit(app.exec())
