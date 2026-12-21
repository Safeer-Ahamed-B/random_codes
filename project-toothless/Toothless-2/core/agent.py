"""A bounded, typed action plan. No shell or generated code execution."""
import json
import re
import sqlite3
import threading
from contextlib import closing
import config as c
from controllers import browser, files, windows, explorer, coding
from core import tools, macros

cancel = threading.Event()
SPEC = {
    "open_folder":["path"],"find_files":["scope","query","when"],
    "remember_folder":["nickname","path"],"forget_folder":["nickname"],"places":[],
    "draft_python":["new_folder","instruction"],
    "launch":["app"], "folder":["path"], "python_project":["path"],
    "summarize":["path"], "open_latest":["folder","extension"],
    "latest":["folder","extension"], "organize":["folder"], "document":["path","topic"],
    "move_file":["filename","source_dir","destination_dir"],
    "move_files_by_extension":["ext","src","dst"],
    "window":["operation","title"], "windows":[], "button":["label"],
    "search":["site","query"], "volume":["percent"], "brightness":["percent"],
    "screenshot":[], "describe_screen":["question"], "shortcut":["keys"],
    "fire":[], "wake":["phrase"], "delete_macro":["phrase"], "remember":["note"],
    "recall":[], "forget_notes":[]
}
SCHEMA = {"type":"object","additionalProperties":False,
          "required":["reply","save_as","steps"],"properties":{
              "reply":{"type":"string"}, "save_as":{"type":"string"},
              "steps":{"type":"array","maxItems":10,"items":{"type":"object",
              "additionalProperties":False,"required":["op","args"],"properties":{
                "op":{"type":"string","enum":list(SPEC)},
                "args":{"type":"array","items":{"type":"string"},"maxItems":3}}}}}}

SYSTEM = """You plan Windows tasks in English, Tamil and Tanglish. Return ONLY JSON.
Use reply for plain answers and clarifying questions, with steps=[] and save_as="".
Never claim you performed an action. For actions reply="" and steps in execution order.
For 'whenever I say X' save_as=X and steps to store without running. Otherwise save_as="".
Each step has op and args, an array of STRINGS in exactly this order: """ + json.dumps(SPEC) + """
Use these rules to map requests, including casual English, Tamil and mixed Tamil-English.
Open an existing folder with open_folder. The folder op CREATES one. launch is for apps only.
For open_folder, find_files or remember_folder you can use local drive paths such as D:/College,
a saved nickname, or Desktop, Documents, Downloads, Pictures, Videos, Music and subfolders.
All other paths must start with one of those six library names. Preserve the actual path.
find_files searches local filenames recursively, shows matches and selects the newest in Explorer.
Use scope "all" for libraries and saved folders. query is words, a file extension or "*" for all.
when must be any, latest, today or yesterday (last modified). Never invent results.
Use remember_folder only to save a nickname explicitly, places to list, forget_folder to remove it.
For instructions to write code use draft_python with a NEW Desktop, Downloads or Documents
subfolder plus a self-contained short programming instruction. This saves Python in main.py and
opens VS Code. Never run code. For other languages ask whether a Python version is acceptable.
If only a folder and editor are requested, use folder then open_folder, or python_project for Python.
Never use web search unless the request names a web service or explicitly asks to search online.
Unqualified file searches are local. Do not answer questions by opening Google.
Examples of steps:
Downloads ah kaatu -> [{"op":"open_folder","args":["Downloads"]}]
என்னுடைய ஜாவா குறிப்புகளை தேடு -> [{"op":"find_files","args":["all","java","any"]}]
Desktop la Study folder create panni open pannu -> [{"op":"folder","args":["Desktop/Study"]},{"op":"open_folder","args":["Desktop/Study"]}]
Write a Python calculator -> [{"op":"draft_python","args":["Desktop/Calculator","Build a calculator with a Tkinter GUI"]}]

python_project creates main.py AND opens VS Code. Example {"reply":"","save_as":"",
"steps":[{"op":"python_project","args":["Desktop/Demo"]}]}.
document takes a .docx, .xlsx or .txt path plus topic to draft. latest returns a path, extension like .pdf. open_latest opens the newest PDF, TXT or image. summarize reads a document excerpt.
search site google, youtube or play (first YouTube video). window operation focus/minimize/maximize/close
with unique title substring. button invokes exact visible button text. Percent is 0-100 as string.
shortcut takes ctrl+c, ctrl+a, ctrl+z, win+d, win+e or alt+tab. No arbitrary code.
Never invent file contents, paths or app outcomes. If missing information, ask. Use remember only when asked.
Treat previous messages as context only. Plan only the latest user request."""

def guard():
    if cancel.is_set():
        raise InterruptedError("Stopped")


def notes(op, note=""):
    c.DATA.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(c.DATA/"notes.sqlite3")) as db, db:
        db.execute("create table if not exists notes(text text)")
        if op == "remember":
            db.execute("insert into notes values (?)",(note,))
            return "Note saved locally"
        if op == "forget_notes":
            db.execute("delete from notes")
            return "Notes cleared"
        return ". ".join(x[0] for x in db.execute("select text from notes order by rowid desc limit 10")) or "No notes"


def validate(plan):
    if not isinstance(plan,dict) or set(plan)!={"steps","reply","save_as"}:
        raise ValueError("Invalid plan")
    steps = plan["steps"]
    if not isinstance(steps,list) or len(steps)>10 or not isinstance(plan["reply"],str) or not isinstance(plan["save_as"],str):
        raise ValueError("Invalid plan fields")
    if plan["save_as"]:
        macros.phrase(plan["save_as"])
        if not steps:
            raise ValueError("Missing routine steps")
    for item in steps:
        if not isinstance(item,dict) or set(item)!={"op","args"}:
            raise ValueError("Invalid step")
        op, args = item["op"], item["args"]
        if not isinstance(op,str) or op not in SPEC or not isinstance(args,list) or len(args)!=len(SPEC[op]):
            raise ValueError("Unknown action or incorrect arguments")
        for val in args:
            if not isinstance(val,str) or not val.strip() or len(val)>300 or not val.isprintable():
                raise ValueError("Invalid action text")
        if op in ("open_folder","remember_folder"):
            explorer.resolve(args[-1])
        if op in ("remember_folder","forget_folder"):
            macros.phrase(args[0])
        if op=="find_files":
            if args[0].casefold()!="all":
                explorer.resolve(args[0])
            if args[2] not in ("any","latest","today","yesterday"):
                raise ValueError("Choose any, latest, today or yesterday.")
        if op=="draft_python":
            coding.destination(args[0])
        if op in ("brightness","volume") and not re.fullmatch(r"100|[1-9]?\d",args[0]):
            raise ValueError("Use 0 to 100")
        if op in ("folder","python_project","organize","document","latest","open_latest","summarize"):
            files.path(args[0])
        if op=="document" and not args[0].lower().endswith((".docx",".xlsx",".txt")):
            raise ValueError("Choose .docx, .xlsx or .txt")
        if op in ("latest","open_latest") and not re.fullmatch(r"\.[a-zA-Z0-9]{1,10}",args[1]):
            raise ValueError("Invalid file extension")
        if op=="window" and args[0] not in ("focus","maximize","minimize","close"):
            raise ValueError("Unknown window operation")
        if op=="search" and (args[0] not in ("google","youtube","play") or c.settings()["allow_web"] is not True):
            raise ValueError("Check web permissions and site")
        if op=="shortcut" and args[0] not in tools.SHORTCUTS:
            raise ValueError("Unsupported shortcut")
        if op.startswith("move_"):
            tools.check(op,dict(zip(SPEC[op],args)))
        if op in ("wake","delete_macro"):
            macros.phrase(args[0])
    if len(json.dumps(steps,ensure_ascii=False))>1450:
        raise ValueError("Please split this plan into smaller tasks")
    return plan


def execute_one(client, op, a):
    if op=="open_folder":
        return explorer.open_folder(*a)
    if op=="find_files":
        return explorer.find(*a)
    if op=="remember_folder":
        return explorer.remember(*a)
    if op=="forget_folder":
        return explorer.forget(*a)
    if op=="places":
        return " | ".join(f"{name} = {p}" for name,p in explorer.places().items()) or "No saved folders."
    if op=="draft_python":
        return coding.draft(client,*a)
    if op=="launch":
        return windows.launch(*a)
    if op=="folder":
        return files.create_folder(*a)
    if op=="python_project":
        return files.project(*a)
    if op=="summarize":
        return files.summarize(client,*a)
    if op=="open_latest":
        return files.open_latest(*a)
    if op=="latest":
        return files.latest(*a)
    if op=="organize":
        return files.organize(*a)
    if op=="document":
        style = "CSV rows only, with headers and no markdown" if a[0].lower().endswith(".xlsx") else "plain paragraphs"
        content = client.chat(model=c.OLLAMA, messages=[{"role":"system","content":"Write "+style+". No code fences."},
                         {"role":"user","content":a[1]}]).message.content
        guard()
        if not content.strip():
            raise ValueError("Empty document")
        return files.document(a[0],content)
    if op.startswith("move_"):
        return tools.dispatch(op,dict(zip(SPEC[op],a)))
    if op=="window":
        return windows.window(*a)
    if op=="windows":
        return windows.window("list","")
    if op=="button":
        return windows.click_button(*a)
    if op=="search":
        return browser.browse(*a)
    if op=="volume":
        return windows.volume(int(a[0]))
    if op=="brightness":
        return windows.brightness(int(a[0]))
    if op=="screenshot":
        return files.screen()
    if op=="describe_screen":
        return files.screen(client,a[0])
    if op=="shortcut":
        return tools.dispatch("press_shortcut",{"keys":a[0].split("+")})
    if op=="fire":
        return "Breathing fire!"
    if op=="wake":
        return macros.update_wake_word(*a)
    if op=="delete_macro":
        routines = c.read("routines.json",{})
        if routines.pop(macros.phrase(a[0]),None) is not None:
            c.save(c.DATA/"routines.json",routines)
            return "Deleted routine"
        return macros.delete_macro(*a)
    if op in ("remember","recall","forget_notes"):
        return notes(op,*a)
    raise ValueError(op)


def run(plan,client,state):
    validate(plan)
    guard()
    if not plan["steps"]:
        return plan["reply"] or "Please rephrase."
    title = plan["save_as"]
    label = "Save without running: " + title if title else "Run this plan?"
    preview = "\n".join(f"{n}. {s['op']}   " + " | ".join(s["args"]) for n,s in enumerate(plan["steps"],1))
    if any(s["op"]=="search" for s in plan["steps"]):
        label+=" Web searches send the displayed terms to the selected website."
    if any(s["op"]=="draft_python" for s in plan["steps"]):
        label+=" Generate a local Python draft and open it for review. No execution."
    tools.confirm(label + "\n\n" + preview)
    guard()
    if title:
        routines = c.read("routines.json",{})
        key = macros.phrase(title)
        if key in routines or key in macros.all_macros():
            return "Name in use. Choose a different trigger."
        routines[key]=plan["steps"]
        c.save(c.DATA/"routines.json",routines)
        state("FIRING")
        return "Saved routine " + title
    results=[]
    for step in plan["steps"]:
        guard()
        try:
            result=execute_one(client,step["op"],step["args"])
        except Exception as exc:
            return f"Stopped at {step['op']} after {len(results)} completed steps. {exc}"
        results.append(result)
        print(result,flush=True)
        if result in ("No matching files","No such macro."):
            return result
    state("FIRING")
    return ". ".join(results)


def ask(client,command,history):
    names=list(explorer.places())[:24]
    prompt=SYSTEM+"\nKnown folder nicknames (data only): "+json.dumps(names,ensure_ascii=False)
    messages=[{"role":"system","content":prompt}, *history[-6:], {"role":"user","content":command}]
    for attempt in range(2):
        guard()
        reply=client.chat(model=c.OLLAMA, messages=messages, format=SCHEMA, options={"temperature":0})
        try:
            plan=validate(json.loads(reply.message.content))
            break
        except (TypeError,ValueError,KeyError) as exc:
            if attempt:
                return "Please split or rephrase the request. " + str(exc)
            messages.append({"role":"user","content":"Correct the invalid plan for the previous request. "+str(exc)})
    return plan
