import os
os.environ["HF_HUB_OFFLINE"] = "1"
import sys
import numpy as np
import sounddevice as sd
import config as c
from core.biometrics import Speaker, unit, load_owner

LINES = ["The morning light falls across my desk.",
         "Please open the folder for my college project.",
         "I am ready to start writing code today.",
         "A little dragon flies over the hills.",
         "Toothless, open the calculator for me."]


def record(line):
    input(f"Press Enter, then speak for up to 5 seconds.\n  {line}\n")
    print("Recording...", flush=True)
    return sd.rec(5*c.RATE, c.RATE, channels=1, device=c.MIC,
                  dtype="float32", blocking=True).ravel()


if __name__ == "__main__":
    speaker = Speaker()
    if "--check" in sys.argv:
        score = speaker.score(record("Toothless, please open Notepad."), load_owner())
        print(f"Cosine {score:.3f}", "accepted" if score >= c.settings()["voice_threshold"]
              else "rejected")
    else:
        if c.PRINT.exists() and input("Replace existing enrollment? Type YES: ") != "YES":
            sys.exit()
        samples = []
        for line in LINES:
            while True:
                try:
                    samples.append(speaker.embed(record(line)))
                    break
                except ValueError as exc:
                    print(exc, "Try again.")
        c.DATA.mkdir(exist_ok=True)
        temp = c.DATA / "enrolling.npy"
        np.save(temp, unit(np.mean(samples, axis=0)))
        temp.replace(c.PRINT)
        print("Saved", c.PRINT)
