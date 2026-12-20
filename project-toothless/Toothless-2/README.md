# Toothless 2 • Windows upgrade

This build runs from a **Toothless-2** folder inside your working project. Keep the original folder in place. Quit the old tray app before launching this one.

## Install once

1. Extract this ZIP into the folder containing the original main.pyw, .venv, models and data. Check that Toothless-2/Install.cmd is one level below the original main.pyw.
2. Double-click Install.cmd. It uses the original virtual environment, copies settings, macros and the enrolled voiceprint locally on first use, installs new packages under Toothless-2/.extras and runs tests. Internet is required for these downloads. No administrator access is needed.
3. Wait for Ready. Use Start.cmd on future runs. Type.cmd opens a separate local console without microphone checks. Use it only at your own keyboard. Enter commands without the wake word there. Close it with exit. Never run both versions of the voice listener together.

If installation fails, read the console. A missing models/small/model.bin usually means the folder is nested too deeply. The install expects the existing multilingual small model, Speaker, Piper and Ollama qwen2.5:7b setup. GPU DLLs come from the parent virtual environment. If GPU warmup fails with a recoverable runtime error the program tries CPU mode. Python-only tests cannot verify Windows drivers. The optional screen description requires running **ollama pull moondream** once in PowerShell. It sends a screenshot to the configured local Ollama endpoint after confirmation. No screen image is saved by the description tool.

## First five minutes

Try these from Type.cmd before testing with your microphone. Use a fresh project name for each attempt.

| Request | Check |
| --- | --- |
| open Calculator | Uses the direct launcher without waiting for AI |
| open Paint | Checks Start menu apps and asks before launching a discovered app |
| Create a Python project named Demo in Desktop and open it in VS Code | Look for python_project with Desktop/Demo in the preview. It includes main.py and opens the folder if VS Code is found. |
| Make a Word document about stacks in Documents/Stacks.docx | Check the document topic and destination before accepting |
| Create Documents/Budget.xlsx with columns Item and Price and 3 sample rows | Generated spreadsheet values are text, with formulas disabled |
| Find the latest PDF in Downloads | Returns the latest modified matching file directly in the folder |
| Summarize Documents/Notes.pdf | Reads up to 5 pages and 5,000 characters. No OCR. |
| Organize Downloads | Groups supported files by type after confirming each category. Test on a sample folder first. |
| Set volume to 35 percent | Check the preview and Windows volume |
| Set brightness to 60 percent | Requires a supported first display |
| List visible windows | Find a unique title, then try Minimize the window titled Notepad |
| Play Tamil songs on YouTube | Opens an isolated Edge window. Consent, login, region and autoplay can require manual input. |
| Whenever I say revision time, open Notepad and Calculator | Review the save preview. Then say revision time to review and run it. |
| Remember that my preferred editor is VS Code | Saves a plain local note. Ask to recall my notes or forget notes. |
| Describe my screen | Requires the optional vision model and permission |

## Voice and controls

Use the configured wake phrase before a command. Examples include “Toothless, calculator open pannu”, “Toothless, breathe fire”, and “Toothless, coding mode”. To speak in two turns, say “Toothless”, wait for the spoken acknowledgement to finish and give the next command within ten seconds. After each accepted follow-up the window renews. Say “go to sleep” during that window to end it. The speaker check remains active. The microphone waits during actions and spoken playback. No voice interruption during speech. Piper remains the existing English voice. Tamil and Tanglish transcription can be inaccurate. Do not lower the speaker threshold to force a match. Speaker similarity cannot prevent recorded playback.

Ctrl+Alt+F12 or the tray's Stop and pause action requests cancellation and mutes listening. Uncheck Pause microphone to resume. It does not undo completed operations, terminate applications, dismiss an open confirmation dialog or forcibly stop an in-flight model call. Choose No on any pending prompt. The typed console uses Ctrl+C instead.

Common app launches, direct browser searches, existing macros and fire commands use local shortcuts. Other tasks require Ollama running locally on port 11434. It can combine up to ten supported steps. A malformed plan gets one repair attempt before any actions. All generated action plans are previewed. Check every destination, query and button before choosing Yes. The agent stops on a step error. Earlier steps can remain completed. A launch request does not guarantee the app loaded. Read console timing as time to action result, excluding speech playback. No guaranteed three-second bound.

## Boundaries and privacy

The agent supports exact visible button labels, window controls, approved shortcuts, app discovery, folders, file moves, documents, screenshots, system volume, brightness, web search, YouTube playback, notes and routines. It does not perform arbitrary mouse navigation, delete files, execute generated code, install software, automate purchases or send email. UI automation can fail on elevated, protected or custom controls. On Windows, recent changes to installed apps may require restarting. Web searches go to Google or YouTube if enabled. Voice transcripts print to the local console. The last three chat exchanges stay in RAM; say clear conversation to remove them. Notes use local SQLite and are not automatically inserted into prompts. Do not use notes for secrets.

Your original data stays in place. New settings, routines, notes and the copy of your voiceprint live under Toothless-2/data. This may be synced by OneDrive if the project is on your OneDrive Desktop. Keep data, .extras, models, .venv and private recordings out of Git. This archive contains none of the runtime data. To revert, quit this version and start the original main.pyw. Original automatic startup is unchanged. If you later use startup.ps1, first disable the original startup link to avoid duplicate listeners. The optional shortcut can be removed with startup.ps1 -Remove.

## Developer map

- main.pyw handles tray actions, follow-up windows and timing.
- core/ears.py verifies the owner, decodes Tamil and English and resolves short commands.
- core/brain.py routes direct actions, existing macros and model requests.
- core/agent.py defines the JSON schema, validates plans, previews steps, runs actions and stores local notes.
- controllers/windows.py, files.py and browser.py implement Windows, document and browser actions.
- ui/dragon_overlay.py retains the supplied roaming dragon and its fire states.
- Run tests from Toothless-2 with ..\\.venv\\Scripts\\python.exe -m unittest discover -v.
