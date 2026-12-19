# Project Toothless | Windows voice assistant

Say **“Toothless, open Notepad”** in one continuous sentence. A local speaker check gates transcription. An exact saved macro runs directly. Other requests go to a local Ollama model. A transparent, click-through copper and jade dragon hovers, flies, listens and breathes fire. The artwork is original and drawn by PyQt6.

## 1. Put the files in your existing folder

Use Windows 10/11 x64 and a normal user account. Extract the ZIP somewhere temporary. Copy the **contents** of project-toothless into your chosen folder, including .gitignore. Keep any existing .git folder. If a README or .gitignore already exists, merge the files or use a subfolder. Back up any existing data directory before updating. Use a local folder outside OneDrive if you want voice data to stay on this laptop.

Install [64-bit Python 3.11](https://www.python.org/downloads/release/python-3119/) with the launcher and Add Python to PATH, [Ollama for Windows](https://ollama.com/download/windows) and [Git for Windows](https://git-scm.com/download/win). Open Ollama. Allow desktop apps microphone access in Windows Settings. Open the project folder in Explorer, type powershell in its address bar and press Enter.

## 2. Install once while online

Check that the following commands work. The last command must show True.

```powershell
py -3.11 --version
ollama list
git --version
Test-Path .\main.pyw
```

Run the included script after reviewing it. Downloads take several GB. Keep Ollama running. If scripts are blocked use the manual commands below.

```powershell
.\setup.ps1
```

The equivalent manual procedure is below. Use either method. Activation is optional because the commands specify the virtual environment directly.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest -v
ollama pull qwen2.5:7b
.\.venv\Scripts\python.exe prepare_models.py
```

Provisioning fetches SpeechBrain spkrec-ecapa-voxceleb, Faster-Whisper base.en and Piper en_US-lessac-medium.onnx with its .onnx.json. Silero comes with its package. Keep models/ and assets/voices/ in place. Review the model providers' licenses before redistribution. To use llama3.1:8b, pull it separately and change OLLAMA in config.py. To use small.en change WHISPER and rerun prepare_models.py.

## 3. Enroll and check your voice

```powershell
.\.venv\Scripts\python.exe enroll_voice.py
.\.venv\Scripts\python.exe enroll_voice.py --check
```

In a quiet room press Enter before each of five lines and speak at your usual distance. Only the averaged normalized 192-value vector is written to data/owner_voiceprint.npy. The check prints cosine similarity without invoking any tool. Repeat several times and compare with a consenting second speaker if possible. The initial 0.75 threshold is a starting point. Higher values reject more speech. Re-enroll before lowering it. Overlapping scores mean this setup cannot reliably separate the voices. The system has no liveness check. Recorded or synthesized speech may pass. Keep the voiceprint private, use the Windows lock screen and quit the assistant when unattended. Quit before re-enrollment. Delete the .npy to forget enrollment.

## 4. Preview, run and test

```powershell
.\.venv\Scripts\python.exe main.pyw --preview
```

Right-click the dragon **tray icon** near the clock (check hidden icons), test Breathe fire, then Quit. Preview skips the microphone and models. Start the complete app from PowerShell for diagnostics.

```powershell
.\.venv\Scripts\python.exe main.pyw
```

Wait for Ready. Speak English, use the wake phrase at the start of every request, and avoid long pauses within a command. Wait for the reply to finish. Test in this order.

1. “Toothless, open Notepad.” Confirm that Notepad opens.
2. “Toothless, change your wake word to Hey Shadow.” Inspect data/settings.json.
3. “Hey Shadow, whenever I say coding mode, open Notepad and then open Calculator.” Check data/macros.json for both steps.
4. “Hey Shadow, coding mode.” Both apps should launch in sequence. Quit and restart to test persistence.
5. “Hey Shadow, delete the coding mode macro.” Confirm the trigger disappears.
6. Try a request without the wake phrase. It should do nothing. Disconnect Wi-Fi to test local operation with Ollama running.

If a new phrase is hard to recognize, edit wake_word in data/settings.json and save valid JSON. Missing files are initialized locally. For a deterministic test, put the following entry inside the outer object of an empty data/macros.json.

```json
{
  "coding mode": [
    {"tool": "open_application", "args": {"app_name": "notepad"}},
    {"tool": "open_application", "args": {"app_name": "calculator"}}
  ]
}
```

Speech and model routing can make mistakes. Inspect saved steps before use. The tray can pause future microphone capture or quit. Pausing does not cancel an action already in progress. Responses appear in notifications and the diagnostic console. Set speak to false to disable Piper playback. Avoid sensitive requests on a shared screen.

## 5. Tools, privacy and limits

- The microphone feeds 16 kHz mono audio to Silero in 512-sample frames. A pause of about 0.77 seconds ends the utterance. Very short, overflowing or roughly 20-second-plus requests are discarded. Speaker verification covers the entire clip. Whisper runs on accepted clips even when they contain no wake word. Capture pauses during inference, actions and playback.
- Ollama uses 127.0.0.1 on port 11434. No cloud inference is configured. Offline operation requires downloaded models. Apps you launch may independently access the network. Web search is disabled unless you explicitly set allow_web to true and approve the query in Windows.
- App aliases are notepad, calculator, explorer, vscode, chrome and spotify. Edit APPS in core/tools.py for other installation paths. Shortcuts are limited to Ctrl+C, Ctrl+A, Ctrl+Z, Win+D, Win+E and Alt+Tab. They affect the active window.
- Moves require a confirmation. Use relative paths such as Downloads and Documents/Study. Only Downloads, Documents, Desktop, Pictures, Music and Videos under your home folder are supported. Redirected folders, links, unusual filenames and overwrites are refused. Moving all .pdf files is nonrecursive. Start with disposable copies. Moves and macros stop on errors and do not undo completed steps.
- Scripts are disabled by default. To enable a trusted fixed Python file, set SCRIPTS in config.py to a mapping like `{"study": Path(r"C:\LocalScripts\study.py")}`. A prompt appears before running it. No arbitrary shell commands. Leave this empty unless you understand the script.
- The assistant accepts one tool call per model response. Teach a macro for multiple steps. A macro has 1–12 actions and cannot invoke another macro. Delete an existing trigger before replacing it.
- Optional custom art goes in assets/sprites/fly, idle, listen, fire or rejected as transparent right-facing 320×200 PNGs named 001.png, 002.png and so on. The built-in drawing handles missing states. Optional assets/sounds/fire.wav plays on fire. Flight uses the primary display.

## 6. Silent startup after successful tests

Run `.\startup.ps1` to create a shortcut for your account. Remove it with `.\startup.ps1 -Remove`. Alternatively press Win+R, enter shell:startup, and create a shortcut with this target, changing both paths.

```text
"C:\Projects\project-toothless\.venv\Scripts\pythonw.exe" "C:\Projects\project-toothless\main.pyw"
```

Keep Ollama enabled at login. Run only one assistant instance at a time. Use the tray to quit before troubleshooting.

## 7. Upload to your existing GitHub repository

From the project folder, first check the current repository.

```powershell
git rev-parse --show-toplevel
git remote -v
git branch --show-current
git status --short
```

If the expected repository and origin appear, keep them. If your remote already has commits but your folder is not a clone, clone into a new sibling directory first with `git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git` and copy the source into that clone. Preserve existing work. If both the remote and local folder have no Git history, use the following once, replacing the URL.

```powershell
git init -b main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
```

In the correct project directory stage the source. These commands use the current branch, including master if that is your branch.

```powershell
git add -- .gitignore README.md requirements.txt config.py enroll_voice.py prepare_models.py main.pyw setup.ps1 startup.ps1 core ui tests assets
git diff --cached --name-only
git status --short
git check-ignore data/owner_voiceprint.npy data/settings.json data/macros.json
```

Review all staged files. Only commit if the list contains intended source and permitted assets. All three private paths should be ignored. Git ignores do not protect files previously tracked. Never upload your voiceprint, personalized JSON, models, recordings, environment or credentials. Then run the following.

```powershell
git commit -m "Build modular Project Toothless Windows assistant"
git push -u origin HEAD
git status -sb
```

Complete Git's browser sign-in if prompted. Open your repository on GitHub and check the pushed branch. If rejected because the remote is ahead, fetch and review changes before integrating them. Avoid force pushing.

## Troubleshooting and module map

- No microphone input? Run `.\.venv\Scripts\python.exe -m sounddevice` and set MIC in config.py to the input device number. Check Windows microphone permissions and 16 kHz compatibility.
- Missing models? Rerun prepare_models.py online. For an Ollama connection error start Ollama and check ollama list. Use ollama serve only if no server is running.
- No spoken reply? Check the two Piper files, Windows default output and speak setting. If startup fails, run main.pyw from PowerShell and read the traceback.
- config.py manages local paths and JSON. enroll_voice.py and core/biometrics.py own enrollment and scoring. core/ears.py segments and recognizes audio. core/brain.py routes macros and Ollama requests. core/macros.py persists triggers. core/tools.py checks arguments and controls Windows. core/voice.py speaks replies. main.pyw coordinates workers and the tray. ui/dragon_overlay.py runs the Qt event loop animation.
- Tests use temporary folders, mock model calls and offscreen rendering. They do not establish Windows hardware compatibility, real speaker accuracy or live model reliability.
