"""Draft small Python projects locally. Never run generated source."""
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from controllers import files, explorer
from core import tools

MODEL = "qwen2.5-coder:7b"
SCHEMA={"type":"object","required":["source"],"additionalProperties":False,
        "properties":{"source":{"type":"string"}}}
PROMPT="""Write a self-contained Python 3.11 application for the user's request.
Return JSON with source containing the complete main.py as plain code.
Use the standard library if possible. Never include a markdown fence, setup commands,
subprocesses, remote services or installation steps. Use a main guard."""

def destination(value):
    parts=value.replace(chr(92),"/").split("/")
    if len(parts)<2 or parts[0].casefold() not in {"desktop","documents","downloads"}:
        raise ValueError("Use a new project under Desktop, Documents or Downloads.")
    for part in parts[1:]:
        tools.component(part)
    p=files.path(value)
    if p.exists() or explorer.link(p):
        raise ValueError("Choose a new project folder. Existing projects are left alone.")
    return p

def generate(client,request):
    from core.agent import guard
    messages=[dict(role="system",content=PROMPT),dict(role="user",content=request)]
    for attempt in range(2):
        guard()
        reply=client.chat(model=MODEL,format=SCHEMA,messages=messages,
                          options={"temperature":.15,"num_ctx":4096,"num_predict":2900})
        guard()
        try:
            source=json.loads(reply.message.content)["source"]
            if not isinstance(source,str) or not 1<=len(source)<=48000:
                raise ValueError("Invalid code length")
            tree=ast.parse(source)
            if not tree.body:
                raise ValueError("Empty program")
            compile(tree,"main.py","exec")
            return source.rstrip()+"\n"
        except (ValueError,SyntaxError,TypeError,KeyError) as exc:
            if attempt:
                raise ValueError("Coder returned invalid Python twice. Try a smaller project.") from exc
            messages.append(dict(role="user",content="Return a shorter complete valid Python program as JSON."))
            
def draft(client,value,request):
    from core.agent import guard
    folder=destination(value)
    source=generate(client,request)
    guard()
    folder=destination(value)
    folder.mkdir(parents=True,exist_ok=False)
    target=folder/"main.py"
    try:
        with target.open("x",encoding="utf8") as out:
            out.write(source)
    except OSError:
        if not any(folder.iterdir()):
            folder.rmdir()
        raise
    msg=f"Saved {target}. Syntax checked only. Review before running."
    for env,rel in tools.APPS["vscode"]:
        if os.getenv(env):
            exe=Path(os.environ[env])/rel
            if exe.is_file():
                guard()
                try:
                    subprocess.Popen([str(exe),str(target)])
                except OSError:
                    return msg+" Could not launch VS Code."
                return msg+" Requested VS Code."
    return msg+" VS Code was not found."
