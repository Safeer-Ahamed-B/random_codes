"""Local, explicitly launched diagnostic console. No network listener."""
from core.brain import Brain
brain=Brain()
print("Typed mode bypasses the microphone. Enter a command without the wake word. Type exit to quit.")
while True:
    try:
        text=input("> ").strip()
        if text.lower() in {"exit","quit"}:
            break
        if text:
            print(brain.respond(text,print))
    except (KeyboardInterrupt,EOFError):
        break
    except Exception as exc:
        print(type(exc).__name__,exc)
